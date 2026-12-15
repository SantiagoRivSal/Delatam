"""Delatam local demonstration server. Python 3.10+; PostgreSQL optional via DATABASE_URL."""
import os, json, sqlite3, pathlib, hashlib, datetime as dt, re, unicodedata, threading, urllib.request, urllib.robotparser, urllib.parse, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor, as_completed
import time, copy, uuid
JOBS_LOCK=threading.RLock()
JOB=None
CANCEL=threading.Event()
LOCAL=threading.local()
from .north import scope,region,opportunity_region
from . import connectors_north as cn
from . import expansion as ex
from .documentary import extract, explicit_findings
from . import crawler
from . import news
from . import radar_policy
from . import tender_policy
from . import sector_policy
CRAWL_LOCK=threading.Lock()
ROOT=pathlib.Path(__file__).resolve().parents[1]
VERSION='2.6.9'
BUILD='captacion-r4'
PG=os.environ.get('DATABASE_URL'); LOCK=threading.RLock()
if PG:
 import psycopg
 def connect(): return psycopg.connect(PG)
else:
 def connect(): return sqlite3.connect(ROOT/'data'/'delatam_v23.sqlite', timeout=20)
Q='%s' if PG else '?'
def query(conn,sql,params=()): return conn.execute(sql,params)
TABLES={'people':'professionals','products':'products','history':'historical_projects','opportunities':'opportunities'}
def name(s,t):return f'delatam23_{s}.{t}' if PG else f'{s}_{t}'
def init():
 with connect() as c:
  if PG:
   for s in ('raw','core','reference','analytics','decisions','audit'):query(c,'CREATE SCHEMA IF NOT EXISTS delatam23_'+s)
   for t in TABLES.values():query(c,f'CREATE TABLE IF NOT EXISTS {name("core",t)} (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
   for s,t in [('raw','records'),('reference','settings'),('decisions','human_decisions'),('audit','etl_logs'),('analytics','analysis_snapshots'),('core','tender_documents'),('core','document_evidence')]:query(c,f'CREATE TABLE IF NOT EXISTS {name(s,t)} (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
  else:
   c.executescript((pathlib.Path(__file__).resolve().parents[1]/'sql'/'schema_sqlite.sql').read_text(encoding='utf-8'))
  if not query(c,f'SELECT COUNT(*) FROM {name("reference","settings")}').fetchone()[0]:
   store(c,{'db':json.loads((ROOT/'data'/'seed_v2.json').read_text()),'decisions':[],'logs':[]})
def upsert(c,table,id,payload):query(c,f'INSERT INTO {table} (id,payload) VALUES ({Q},{Q}) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',(id,json.dumps(payload,ensure_ascii=False)))
def store(c,state):
 db=state['db'];scope(db);db['opportunities']=[o for o in db['opportunities'] if o.get('acquisition') in ('api_live','web_live') and o.get('retrieved_at')]
 for o in db['opportunities']:
  tender_policy.annotate(o);sector_policy.annotate(o)
 for k,t in TABLES.items():
  table=name('core',t);query(c,f'DELETE FROM {table}')
  for x in db[k]:upsert(c,table,x['id'],x)
 for o in db['opportunities']:
  d=o.get('documentary',{})
  for doc in d.get('documents',[]):upsert(c,name('core','tender_documents'),o['id']+'|'+doc['sha256'],dict(doc,opportunity=o['id']))
  for ev in d.get('candidates',[]):
   key=hashlib.sha256(json.dumps(ev,sort_keys=True).encode()).hexdigest();upsert(c,name('core','document_evidence'),o['id']+'|'+key,dict(ev,opportunity=o['id']))
 upsert(c,name('reference','settings'),'settings',{k:v for k,v in db.items() if k not in TABLES})
 for i,d in enumerate(state.get('decisions',[])):
  key=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest();upsert(c,name('decisions','human_decisions'),key,d);upsert(c,name('analytics','analysis_snapshots'),key,{'opportunity':d['id'],'score':d.get('score'),'priority':d.get('priority'),'weights':d.get('weights'),'coverage':d.get('coverage'),'time':d['time']})
 for d in state.get('logs',[]):upsert(c,name('audit','etl_logs'),hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest(),d)
def rows(c,s,t):return [json.loads(x[0]) for x in query(c,f'SELECT payload FROM {name(s,t)} ORDER BY id').fetchall()]
def load(c):
 db=rows(c,'reference','settings')[0];db['version']=VERSION;db['radar_windows']=radar_policy.windows(db.get('radar_windows'))
 for k in list(db.get('tender_sources',{})):
  if k.startswith('Noticias'):db.setdefault('news_sources',{})[k]=db['tender_sources'].pop(k)
 for k in ('Noticias · Deia','Noticias · Diario de Noticias'):
  if k in db.get('news_sources',{}):
   db.setdefault('news_sources_archived',{})[k]=db['news_sources'].pop(k)
 for k,t in TABLES.items():db[k]=rows(c,'core',t)
 scope(db);db['opportunities']=[o for o in db['opportunities'] if o.get('acquisition') in ('api_live','web_live') and o.get('retrieved_at')]
 for o in db['opportunities']:
  if o.get('kind')=='Licitación' and (not ex.active(o.get('deadline'),o.get('deadline_time') or '') or o.get('opening_confirmed') is False):o['kind']='Referencia';o['market_type']='contratación'
  tender_policy.annotate(o);sector_policy.annotate(o)
 return {'db':db,'decisions':sorted(rows(c,'decisions','human_decisions'),key=lambda x:x['time']),'logs':sorted(rows(c,'audit','etl_logs'),key=lambda x:x['time']),'engine':'PostgreSQL' if PG else 'SQLite'}
def stamp():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def norm(v):return ''.join(ch for ch in unicodedata.normalize('NFD',str(v).strip().lower()) if unicodedata.category(ch)!='Mn')
def identity(o):
 links=[o.get('url',''),*o.get('source_urls',[]),*o.get('document_links',[])]
 ids={crawler.notice_identity(x) for x in links if isinstance(x,str) and crawler.notice_identity(x)}
 for x in links:
  if not isinstance(x,str):continue
  try:
   p=urllib.parse.urlsplit(x);q=urllib.parse.parse_qs(p.query)
   if p.hostname in ('www.contratosdegalicia.gal','contratosdegalicia.gal') and p.path.strip('/').lower()=='licitacion' and len(q.get('N',q.get('n',[])))==1 and q.get('N',q.get('n',[]))[0].isdigit():ids.add('galicia:'+q.get('N',q.get('n',[]))[0])
   if p.hostname=='hacienda.navarra.es' and p.path.lower().endswith('/mtoanunciosmodalidad.aspx'):
    codes=[v for k,vs in q.items() if k.lower()=='cod' for v in vs]
    if len(codes)==1 and re.fullmatch(r'[A-Za-z0-9]+',codes[0]):ids.add('navarra:'+codes[0].lower())
  except ValueError:pass
 return ids
def authority_key(v):
 return re.sub(r'^\s*[a-z]\d{7}[a-z0-9]\s*[-–:]\s*','',norm(v or ''))
def same_op(a,b):
 if a['id']==b['id'] or b['id'] in a.get('source_aliases',[]):return True
 if a.get('region')==b.get('region') and not a.get('news') and not b.get('news'):
  if a.get('url') and a.get('url')==b.get('url') and ('mtoAnunciosModalidad' in a['url'] or crawler.notice_identity(a['url'])):return True
  if a.get('expediente') and b.get('expediente') and norm(a['expediente'])==norm(b['expediente']) and authority_key(a.get('org')) and authority_key(a.get('org'))==authority_key(b.get('org')):return True
 if a.get('region')!=b.get('region') or a.get('origin')!='Público' or b.get('origin')!='Público':return False
 ia,ib=identity(a),identity(b)
 if ia and ib:return bool(ia&ib)
 if a.get('source') and a.get('source')==b.get('source') and a.get('source_id') and a.get('source_id')==b.get('source_id'):return True
 if a.get('url') and a.get('url')==b.get('url') and a.get('news') and b.get('news'):return True
 return False
def match_keys(o):
 keys={('id',o['id']),*(('id',x) for x in o.get('source_aliases',[]))}
 reg=o.get('region');url=o.get('url');org=authority_key(o.get('org'))
 if url and (o.get('news') or 'mtoAnunciosModalidad' in url or crawler.notice_identity(url)):keys.add(('url',reg,url))
 if o.get('expediente') and org:keys.add(('exp',reg,norm(o['expediente']),org))
 if o.get('source') and o.get('source_id'):keys.add(('source',reg,o['source'],o['source_id']))
 keys.update(('identity',reg,x) for x in identity(o))
 return keys

class NoticeIndex:
 def __init__(self,items):
  self.by_key={};self.order={}
  for o in items:self.add(o)
 def add(self,o):
  oid=o['id'];self.order.setdefault(oid,len(self.order))
  for key in match_keys(o):self.by_key.setdefault(key,{})[oid]=o
 def find(self,o):
  candidates={}
  for k in match_keys(o):candidates.update(self.by_key.get(k,{}))
  return next((v for v in sorted(candidates.values(),key=lambda v:self.order[v['id']]) if same_op(v,o)),None)

def merge_notice(old,new):
 # Keep stable id, documentary work, manual fields and confirmed metadata; record every source.
 reviewed=False
 old_deadline=old.get('deadline');old_time=old.get('deadline_time')
 # Older versions of the same official stream cannot resurrect a closed notice.
 if old.get('region') in ('Navarra','Galicia') and old.get('source_updated') and new.get('source_updated') and old['source_updated']>new['source_updated']:return old
 if old.get('source')==new.get('source') and old.get('source_updated') and new.get('source_updated') and old['source_updated']>new['source_updated']:return old
 # A secondary feed without a deadline cannot erase an explicit current deadline.
 if old.get('kind')=='Licitación' and new.get('kind')=='Referencia' and not new.get('deadline') and norm(new.get('source_status','')) not in ('adj','res','ev','anul','formalizado','adjudicado','cancelado','suspendido','desierto'):
  new=dict(new);new.pop('kind',None);new.pop('source_status',None);new.pop('opening_confirmed',None)
 old['sources_seen']=list(dict.fromkeys([*old.get('sources_seen',[]),old.get('source',''),new.get('source','')]))
 old['source_urls']=list(dict.fromkeys(x for x in [old.get('url'),*old.get('source_urls',[]),new.get('url'),*new.get('source_urls',[])] if x))[:30]
 old['document_links']=list(dict.fromkeys([*old.get('document_links',[]),*new.get('document_links',[])]))[:80]
 old['source_aliases']=list(dict.fromkeys([*old.get('source_aliases',[]),new['id']]))[:80]
 if old.get('region') in ('Navarra','Galicia') and new.get('opening_confirmed') is False and new.get('kind')=='Referencia':old['opening_confirmed']=False
 for k in ('source_status','updated','source','source_id','acquisition','retrieved_at','news','published','source_updated','expediente','cpv','market_type','opening_confirmed','relevance','regions'):
  if new.get(k):old[k]=new[k]
 # Preserve the explicitly selected Euskadi VAT-inclusive budget against secondary feeds.
 old_field=(old.get('economic') or {}).get('amount_field');new_field=(new.get('economic') or {}).get('amount_field')
 priority={None:0,'estimated_value':1,'budget_net':2,'budget_gross':3}
 keep_gross=priority.get(old_field,0)>priority.get(new_field,0)
 if new.get('economic'):
  old_e=old.get('economic') or {};new_e=new['economic']
  # The stronger display basis must not erase the other explicit fields.
  combined={k:(old_e.get(k) if keep_gross and old_e.get(k) is not None else new_e.get(k) if new_e.get(k) is not None else old_e.get(k)) for k,_ in cn.ECONOMIC_FIELDS}
  _,merged=cn.select_economic(combined,(old_e if keep_gross else new_e).get('source_url'))
  if merged:old['economic']=merged
  else:old['economic']=old_e if keep_gross else new_e
 if new.get('economic_attempt') and (not old.get('economic_attempt') or not keep_gross):old['economic_attempt']=new['economic_attempt']
 if new.get('economic_source_links'):
  old['economic_source_links']={k:list(dict.fromkeys([*(old.get('economic_source_links') or {}).get(k,[]),*v])) for k,v in new['economic_source_links'].items()}
 for k in ('amount','deadline','deadline_time','kind','title','org','sector','description','skills'):
  if k=='amount' and (keep_gross or (old.get('economic') and not new.get('economic'))):continue
  if new.get(k) is not None and (not reviewed or k in ('deadline','deadline_time')):old[k]=new[k]
 # An updated published deadline or budget that conflicts with reviewed data needs validation, not silent replacement.
 if reviewed and ((new.get('amount') is not None and new['amount']!=old.get('amount')) or (new.get('deadline') and new['deadline']!=old_deadline) or (new.get('deadline_time') and new['deadline_time']!=old_time)):
  old['documentary']['status']='Pendiente de revisión';old['documentary']['warning']='Importe o fecha de la fuente distinto del revisado; comprobar versiones.';old['gate']='Pendiente'
 return old
def integrate_documents(c,o,parsed,crawl_result=None):
 prev=o.get('documentary') or {};old_docs={d['sha256']:d for d in prev.get('documents',[])};docs=dict(old_docs);new=[]
 for doc in parsed.get('documents',[]):
  sha=doc['sha256'];upsert(c,name('raw','records'),o['id']+'|'+sha,doc)
  meta={k:v for k,v in doc.items() if k!='page_text'};meta['acquisition']='web_live';meta['retrieved_at']=stamp()
  if sha not in docs:new.append(sha);docs[sha]=meta
  else:docs[sha].update({k:v for k,v in meta.items() if k in ('url','discovered_from','category') and v})
 candidates=list(prev.get('candidates',[]));keys={(x.get('sha256'),x.get('page'),x.get('kind'),x.get('excerpt')) for x in candidates}
 for e in parsed.get('candidates',[]):
  e=dict(e,acquisition='web_live',retrieved_at=stamp());key=(e.get('sha256'),e.get('page'),e.get('kind'),e.get('excerpt'))
  if key not in keys:keys.add(key);candidates.append(e)
 changed_pages=[]
 if crawl_result is not None:
  prior={x['url']:x for x in o.get('crawl',prev.get('crawl',{})).get('pages',[])}
  for page in crawl_result['pages']:
   if not o.get('news') and o.get('region')=='Euskadi' and crawler.canon(page['url']) and urllib.parse.urlsplit(page['url']).hostname=='www.contratacion.euskadi.eus' and (page['url'] in [o.get('url'),*o.get('source_urls',[])] or (crawler.notice_identity(page['url']) and crawler.notice_identity(page['url']) in identity(o))):
    import types
    econ=ex.economic_meta(types.SimpleNamespace(words=[page.get('text','')]))
    if econ.get('budget_gross') is not None and (o.get('amount') is None or (o.get('economic') and (o['economic'].get('amount_field')!='budget_gross' or page['url']==o['economic'].get('source_url')))):
     o['amount']=econ['budget_gross'];o['economic']={**econ,'source_url':page['url'],'basis':'Presupuesto del contrato con IVA','amount_field':'budget_gross'}
   if page['url'] in prior and prior[page['url']]['sha256']!=page['sha256']:changed_pages.append(page['url'])
   upsert(c,name('raw','records'),o['id']+'|web|'+page['sha256'],page)
  manifest={k:v for k,v in crawl_result.items() if k not in ('documents','candidates','pages')}
  manifest['pages']=[{k:v for k,v in x.items() if k!='text'} for x in crawl_result['pages']];
  if crawl_result.get('resumed'):
   manifest['pages']=list({x['url']:x for x in [*o.get('crawl',{}).get('pages',[]),*manifest['pages']]}.values())[-100:];manifest['issues']=[*o.get('crawl',{}).get('issues',[]),*manifest['issues']][-100:]
  if manifest['issues']:manifest['status']='Parcial / revisar'
  manifest['time']=stamp();manifest['new_pdf']=len(new);manifest['changed_pages']=changed_pages
  o['crawl']=manifest
 else:manifest=prev.get('crawl')
 # unchanged hashes do not invalidate existing manual review. New material or changed known pages require review.
 invalidate=bool(new or changed_pages)
 if not prev and not docs and not candidates:return len(new),False
 d=dict(prev);d['documents']=list(docs.values());d['candidates']=candidates[:1000]
 if manifest:d['crawl']=manifest
 if invalidate or not prev:
  d['status']='Pendiente de revisión';d['warning']='Nuevas evidencias o cambios detectados. Revisión humana obligatoria; no se confirma ningún requisito automáticamente.';o['gate']='Pendiente';o['requirement_origin']='Documentación pendiente de revisión'
 d['auto_findings']=explicit_findings(d['candidates']);d['status']='Extraído automáticamente · por contrastar';d.pop('previous_review',None);d.pop('evidence',None);d.pop('checks',None);d.pop('functions',None);o['requirements']=[];o['documentary']=d
 return len(new),invalidate
def crawl_op(oid,fetch=None):
 with LOCK,connect() as c:
  state=load(c);o=next((x for x in state['db']['opportunities'] if x['id']==oid),None)
  if not o or o.get('origin') not in ('Público','Público + simulación') or not opportunity_region(o):raise ValueError('Solo oportunidades públicas del ámbito permitido')
 with CRAWL_LOCK:
  result=crawler.crawl(o,fetch=fetch)
 with LOCK,connect() as c:
  state=load(c);o=next(x for x in state['db']['opportunities'] if x['id']==oid);n,invalid=integrate_documents(c,o,result,result)
  log={'time':stamp(),'name':'Rastreo documental','message':f'{oid}: {len(result["pages"])} páginas web; {len(result["documents"])} PDF únicos; {n} nuevos; {len(result["issues"])} incidencias. {result["status"]}. '+('Revisión invalidada.' if invalid else 'Sin nuevos PDF o cambios conocidos.')}
  state['logs'].append(log);store(c,state)
 return {'db':state['db'],'logs':[log]}
def etl(db):
 rejected=scope(db);before=len(db['opportunities']);db['opportunities']=[o for o in db['opportunities'] if o.get('acquisition') in ('api_live','web_live') and o.get('retrieved_at')];rejected+=before-len(db['opportunities']);seen=set();valid=[]
 for o in db['opportunities']:
  key=o.get('id')
  if not o.get('id') or not o.get('title') or key in seen:rejected+=1;continue
  duplicate=next((x for x in valid if same_op(x,o)),None)
  if duplicate:
   merge_notice(duplicate,o)
   rejected+=1;continue
  seen.add(key);o['title']=o['title'].strip();o['skills']=list(dict.fromkeys(norm(s) for s in o.get('skills',[]) if s.strip()));valid.append(o)
 db['opportunities']=valid
 return {'time':stamp(),'name':'ETL SQL','message':f'{len(valid)} oportunidades válidas; {rejected} duplicados, inválidos o fuera del ámbito permitido excluidos. Nulos preservados.'}
UA='DelatamAcademicPoC/1.0'
def check_cancel():
 if getattr(LOCAL,'cancel',None) and LOCAL.cancel.is_set():raise InterruptedError('Cancelación solicitada')
 if getattr(LOCAL,'end',0) and time.monotonic()>LOCAL.end:raise TimeoutError('Límite de tiempo de la fuente alcanzado')
def fetch(url,accept='application/json'):
 check_cancel()
 req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept':accept})
 request_timeout=max(5,int(os.getenv('DELATAM_ATOM_REQUEST_SECONDS','90'))) if accept=='application/atom+xml' else 12
 remaining=getattr(LOCAL,'end',0)-time.monotonic() if getattr(LOCAL,'end',0) else request_timeout
 with urllib.request.urlopen(req,timeout=max(0.1,min(remaining,request_timeout))) as res:
  raw=res.read(20_000_001)
  if len(raw)>20_000_000:raise ValueError('Respuesta demasiado grande')
  return raw
def commit_source(label,raw,items,error=None,append_meta=False,job_batch=False):
 """Commit each source/batch independently; failures are visible even when another source stalls."""
 with LOCK,connect() as c:
  state=load(c);db=state['db'];db['asof']=ex.now().date().isoformat()
  key='news_sources' if label.startswith('Noticias') else 'tender_sources'
  diag=db.setdefault(key,{})
  # Migrate legacy mixed diagnostics without losing news errors.
  for k in list(db.get('tender_sources',{})):
   if k.startswith('Noticias'):db.setdefault('news_sources',{})[k]=db['tender_sources'].pop(k)
  old=diag.get(label,{}) if append_meta else {}
  meta={k:v for k,v in raw.items() if k in ('pages','scanned','north','active','oldest','next','issues','bounded','endpoint','discovered','checked','rejected','pending','target','window_settings','read_errors','cursor','economic_checked','economic_found','economic_pending','listing_pages','detail_pages','coverage')} if isinstance(raw,dict) else {}
  if error:
   meta=dict(old,error=error,time=stamp(),status='partial' if old.get('pages') or old.get('selected') else 'error');message='INCIDENCIA: '+error
  else:
   if raw is not None:upsert(c,name('raw','records'),hashlib.sha256((label+stamp()+uuid.uuid4().hex).encode()).hexdigest(),{'source':label,'time':stamp(),'payload':raw})
   accepted_ids=[];added=0;selected=0;opened=0;strategic_open=0;excluded=0;review=0;index=NoticeIndex(db['opportunities'])
   for o in items:
    if o.get('news') and not radar_policy.active(o,settings=db.get('radar_windows')):continue
    if not opportunity_region(o):continue
    o['acquisition']=o.get('acquisition') or 'api_live';o['retrieved_at']=o.get('retrieved_at') or stamp();o['requirements']=[];o['weeks']=None
    if o.get('kind')=='Licitación' and (not ex.active(o.get('deadline'),o.get('deadline_time') or '') or o.get('opening_confirmed') is False):o['kind']='Referencia'
    if not o.get('news'):
     o['market_type']='contratación';tender_policy.annotate(o);sector_policy.annotate(o)
     status=o['tender_policy']['status'];strategic_open+=int(status=='admitida' and o.get('kind')=='Licitación');excluded+=int(status=='excluida');review+=int(status=='revision')
    selected+=1;opened+=int(o.get('kind')=='Licitación')
    existing=index.find(o)
    if existing:merge_notice(existing,o)
    else:db['opportunities'].append(o);added+=1
    index.add(existing or o)
    accepted_ids.append((existing or o)['id'])
   meta['accepted_ids']=sorted(set(accepted_ids))
   meta.update(active=opened,selected=selected,added=added,time=stamp(),status='partial' if meta.get('issues') or meta.get('bounded') or meta.get('next') or (key=='news_sources' and meta.get('pending')) else 'done')
   if key=='news_sources' and meta.get('issues') and not meta.get('pages') and not meta.get('checked'):
    meta.update(status='error',error=meta['issues'][0]['message'])
   if key=='tender_sources':meta.update(strategic_open=strategic_open,excluded=excluded,review=review)
   batch_meta=copy.deepcopy(meta)
   if append_meta:
    for k in ('pages','scanned','north','selected','active','added','strategic_open','excluded','review','economic_checked','economic_found','economic_pending','listing_pages','detail_pages'):
     if isinstance(meta.get(k),int):meta[k]+=old.get(k,0) or 0
    # Earlier incidents remain in ETL logs; active diagnosis describes the latest block.
    if not meta.get('oldest') and old.get('oldest'):meta['oldest']=old['oldest']
   if label in (ATOM_LABELS.keys() | REST_LABELS.keys()) and meta.get('issues') and not meta.get('pages') and not old.get('pages'):
    meta.update(status='error',error=str(meta['issues'][0]))
   message=(f'{selected} señales estratégicas, {added} nuevas; {sum(meta.get("rejected",{}).values())} descartadas por el filtro.' if key=='news_sources' else f'{selected} referencias del Norte, {opened} con plazo vigente y apertura según fuente; {strategic_open} abiertas con encaje temático, {excluded} fuera de alcance, {review} por revisar; {added} nuevas.')
   if meta.get('issues'):message+=' Incidencias: '+str(meta['issues'][:3])[:500]
   if meta.get('next'):message+=' Quedan páginas por consultar.'
  diag[label]=meta
  log={'time':stamp(),'name':label,'message':message};state['logs'].append(log)
  if job_batch and not error:
   changed=set(accepted_ids)
   for o in db['opportunities']:
    if o['id'] in changed:
     tender_policy.annotate(o);sector_policy.annotate(o);upsert(c,name('core','opportunities'),o['id'],o)
   upsert(c,name('reference','settings'),'settings',{k:v for k,v in db.items() if k not in TABLES})
   upsert(c,name('audit','etl_logs'),hashlib.sha256(json.dumps(log,sort_keys=True).encode()).hexdigest(),log)
  else:store(c,state)
 return (batch_meta if job_batch and not error else meta),log

def update_sources(sources):
 def run(pair):
  label,fn=pair
  try:raw,items=fn();return label,raw,items,None
  except Exception as e:return label,None,[],str(e)
 newlogs=[]
 with ThreadPoolExecutor(max_workers=5) as pool:
  for future in as_completed([pool.submit(run,pair) for pair in sources]):
   label,raw,items,error=future.result();meta,log=commit_source(label,raw,items,error);newlogs.append(log)
 with LOCK,connect() as c:
  state=load(c);log=etl(state['db']);state['logs'].append(log);store(c,state);newlogs.append(log)
 return {'db':state['db'],'logs':newlogs}

def replace_search_results(c,state,kind):
 """Archive previous active records, then reset only this section in the same transaction."""
 db=state['db'];is_news=kind=='news';key='news_sources' if is_news else 'tender_sources';job_key='radar_last_job' if is_news else 'tender_last_job'
 old=[o for o in db['opportunities'] if bool(o.get('news'))==is_news]
 diagnostics=db.get(key,{})
 if old or diagnostics or db.get(job_key):
  archive_id='search_archive|'+kind+'|'+stamp()+'|'+uuid.uuid4().hex
  upsert(c,name('raw','records'),archive_id,{'type':'search_archive','section':kind,'time':stamp(),'opportunities':old,'sources':diagnostics,'job':db.get(job_key)})
 db['opportunities']=[o for o in db['opportunities'] if bool(o.get('news'))!=is_news]
 db[key]={};db.pop(job_key,None)
 state['logs'].append({'time':stamp(),'name':'Nueva búsqueda · '+('Radar' if is_news else 'Licitaciones'),'message':f'{len(old)} registros activos anteriores archivados. Se inicia una búsqueda desde cero.'})

def save_job(c,db,key,job):
 db[key]=copy.deepcopy(job)
 upsert(c,name('reference','settings'),'settings',{k:v for k,v in db.items() if k not in TABLES})

def persisted_job(c,key):
 # A process killed during a search cannot still be running after restart.
 j=load(c)['db'].get(key)
 if j and j.get('running'):
  j['running']=False;j['status']='interrupted';j['ended']=j.get('ended') or time.time()
  for v in j['sources'].values():
   if v.get('status') in ('queued','running'):v['status']='cancelled'
 return j

def news_sources():
 with LOCK,connect() as c:settings=load(c)['db']['radar_windows']
 return [('Noticias · '+x[0],lambda src=x:news.collect(src,settings=settings)) for x in news.SOURCES]
def refresh_news():return update_sources(news_sources())
def public_fetcher(regional=False):
 net=crawler.Network(request_timeout=45) if regional else crawler.Network()
 def get(url,accept='application/json'):
  check_cancel()
  if accept=='text/html':
   remaining=getattr(LOCAL,'end',0)-time.monotonic() if getattr(LOCAL,'end',0) else 45 if regional else 12
   for attempt in range(3 if regional else 1):
    try:return net(url,3_000_000,max(1,min(45 if regional else 12,remaining)))[0]
    except Exception as exc:
     if not regional or attempt==2 or not ex.atom_transient(exc) or isinstance(exc,urllib.error.HTTPError) and exc.code==429:raise
     check_cancel();time.sleep(2**attempt);check_cancel()
  return fetch(url,accept)
 return get
def euskadi_economic_browser(url):
 from .browser_download import economic_tab
 check_cancel()
 remaining=getattr(LOCAL,'end',0)-time.monotonic() if getattr(LOCAL,'end',0) else 15
 if remaining<2:raise TimeoutError('Límite de tiempo de la fuente alcanzado')
 return economic_tab(url,crawler.Network(),min(15,remaining))
def enrich_euskadi_items(raw,items):
 if not isinstance(raw,dict):return raw,items
 get=public_fetcher();checked=found=pending=0;exhausted=False
 for o in items:
  if o.get('news') or o.get('region')!='Euskadi' or o.get('economic_attempt') or o.get('kind')!='Licitación' or tender_policy.evaluate(o)['status'] not in ('admitida','revision'):continue
  if all((o.get('economic') or {}).get(k) is not None for k,_ in cn.ECONOMIC_FIELDS):continue
  if not cn.euskadi_links({'links':[o.get('url'),*o.get('source_urls',[])]},'links'):continue
  if exhausted:pending+=1;continue
  result=ex.enrich_euskadi_economics(o,get,euskadi_economic_browser,check=check_cancel)
  checked+=1;found+=int(o.get('amount') is not None);raw['detail_pages']=raw.get('detail_pages',0)+result['pages']
  if result.get('timeout'):exhausted=True
  if result['status']!='ok':raw.setdefault('issues',[]).extend(result['issues'] or [f'{o.get("url")}: extracción económica {result["status"]}'])
 for key,n in [('economic_checked',checked),('economic_found',found),('economic_pending',pending)]:
  if n:raw[key]=raw.get(key,0)+n
 if pending:raw.setdefault('issues',[]).append(f'{pending} consultas económicas pendientes por tiempo de fuente.')
 return raw,items

def retry_euskadi_economics(oid):
 # Re-read a single existing opportunity without replacing search results or requiring PDFs.
 if job_status()['running']:raise ValueError('Espera a que termine la búsqueda de licitaciones.')
 with LOCK,connect() as c:
  o=next((x for x in load(c)['db']['opportunities'] if x['id']==oid),None)
 if not o or o.get('news') or o.get('region')!='Euskadi':raise ValueError('Ficha de Euskadi no encontrada')
 LOCAL.end=time.monotonic()+60
 try:result=ex.enrich_euskadi_economics(o,public_fetcher(),euskadi_economic_browser,check=check_cancel)
 finally:LOCAL.end=0
 with LOCK,connect() as c:
  state=load(c);current=next((x for x in state['db']['opportunities'] if x['id']==oid),None)
  if current is None:raise ValueError('La ficha cambió durante la consulta; vuelve a abrirla.')
  for k in ('amount','economic','economic_attempt'):
   if k in o:current[k]=o[k]
  log={'time':stamp(),'name':'Datos económicos Euskadi','message':f'{oid}: {result["status"]}. '+(' · '.join(result['issues'])[:1000])}
  state['logs'].append(log);store(c,state)
 return {'db':state['db'],'logs':[log],'economic_result':result}

ECONOMIC_LABEL='Completar datos económicos Euskadi'
def complete_euskadi_pending():
 with LOCK,connect() as c:
  rows=[copy.deepcopy(o) for o in load(c)['db']['opportunities'] if not o.get('news') and o.get('region')=='Euskadi' and o.get('kind')=='Licitación' and tender_policy.evaluate(o)['status'] in ('admitida','revision') and not all((o.get('economic') or {}).get(k) is not None for k,_ in cn.ECONOMIC_FIELDS) and cn.euskadi_links({'links':[o.get('url'),*o.get('source_urls',[])]},'links')]
 rows.sort(key=lambda o:(o.get('economic_attempt',{}).get('last_retry',''),o['id']))
 items=[];issues=[];pages=0;found=0
 for o in rows[:30]:
  try:
   check_cancel();result=ex.enrich_euskadi_economics(o,public_fetcher(),euskadi_economic_browser,check=check_cancel)
  except (InterruptedError,TimeoutError) as e:issues.append(str(e));break
  o['economic_attempt']['last_retry']=stamp();items.append(o);pages+=result['pages'];found+=int(o.get('amount') is not None)
  if result['status']!='ok':issues.extend(result['issues'] or [o['id']+': '+result['status']])
  if result.get('timeout'):break
 return {'pages':0,'detail_pages':pages,'scanned':len(items),'economic_checked':len(items),'economic_found':found,'economic_pending':len(rows)-len(items),'issues':issues,'bounded':len(rows)>len(items)},items

def ted_checked(start=1):
 def post(body):
  check_cancel();return ex.ted_post(body)
 return ex.ted(post,start=start)
def tender_sources():
 return [('Euskadi API · Contracting Notices',lambda:cn.euskadi(fetch,'Contracting Notices')),('Euskadi API · Contracts',lambda:cn.euskadi(fetch,'Contracts')),('Euskadi JSON 90 días',lambda:cn.euskadi_json(fetch,public_fetcher(),economic_browser=euskadi_economic_browser)),('Euskadi RSS oficial',lambda:ex.regional_rss(public_fetcher(),ex.EUS_RSS,'Euskadi','Euskadi RSS oficial',economic_browser=euskadi_economic_browser,check=check_cancel)),('Navarra CKAN',lambda:cn.navarra(fetch)),('Navarra portal oficial',lambda:ex.nav_portal(public_fetcher(regional=True),search=lambda:__import__("back.browser_download",fromlist=["navarra_open_pages"]).navarra_open_pages(crawler.Network(),check_cancel),check=check_cancel)),('Castilla y León API · histórico',lambda:cn.cyl(fetch)),('Galicia RSS oficial · últimas publicaciones',lambda:ex.regional_rss(public_fetcher(regional=True),ex.GAL_RECENT,'Galicia','Galicia RSS oficial')),('Galicia RSS oficial · cierre próximo',lambda:ex.regional_rss(public_fetcher(regional=True),ex.GAL_DEADLINE,'Galicia','Galicia RSS oficial')),('PLACSP ATOM · Norte',lambda:ex.placsp(fetch)),('PLACSP agregada ATOM · Norte',lambda:ex.placsp(fetch,cn.AGG)),('TED UE · Norte',ted_checked)]
REST_LABELS={'Euskadi API · Contracting Notices':'Contracting Notices','Euskadi API · Contracts':'Contracts'}
ATOM_LABELS={'PLACSP ATOM · Norte':cn.PLACSP,'PLACSP agregada ATOM · Norte':cn.AGG}
def job_status():
 with JOBS_LOCK:
  j=JOB
  if j is None:
   with LOCK,connect() as c:j=persisted_job(c,'tender_last_job')
  if j is None:return {'running':False,'sources':{},'elapsed':0,'status':'idle'}
  j=copy.deepcopy(j);j['elapsed']=round((j.get('ended') or time.time())-j['started']);j['accepted_ids']=sorted(set(j.get('prior_ids',[]))|{i for v in j['sources'].values() for i in v.get('accepted_ids',[])})
  return j

def mark(label,**kw):
 with JOBS_LOCK:
  JOB['sources'][label].update(kw)
  if 'time' in kw or kw.get('status') in ('done','partial','error','cancelled'):
   with LOCK,connect() as c:save_job(c,load(c)['db'],'tender_last_job',JOB)

def mark_tender_batch(label,meta):
 # Monitor only this execution, not cumulative diagnostics persisted in SQLite.
 with JOBS_LOCK:
  old=JOB['sources'][label];current=dict(meta)
  for k in ('pages','scanned','north','selected','active','added','strategic_open','excluded','review','economic_checked','economic_found','economic_pending','listing_pages','detail_pages'):
   if isinstance(current.get(k),int):current[k]+=old.get(k,0) or 0
  current['accepted_ids']=sorted(set(old.get('accepted_ids',[]))|set(current.get('accepted_ids',[])))
  old.update(current)
  with LOCK,connect() as c:save_job(c,load(c)['db'],'tender_last_job',JOB)

def run_job_source(label,fn,more=False):
 LOCAL.cancel=CANCEL
 seconds=int(os.getenv('DELATAM_ATOM_SECONDS','0') if label in ATOM_LABELS else os.getenv('DELATAM_REGIONAL_SECONDS','0') if label.startswith(('Navarra','Galicia','Castilla y León','TED UE')) else os.getenv('DELATAM_SOURCE_SECONDS','180'))
 LOCAL.end=time.monotonic()+seconds if seconds>0 else 0
 pages=0;start=None;batch=0
 mark(label,status='running',started=time.time())
 try:
  check_cancel()
  if label in ATOM_LABELS:
   url=ATOM_LABELS[label];start=None
   if more:
    with LOCK,connect() as c:start=load(c)['db'].get('tender_sources',{}).get(label,{}).get('next')
    if not start:mark(label,status='done',note='No quedan páginas');return
   limit=max(0,int(os.getenv('DELATAM_ATOM_PAGES','0')));pages=0;batch=0;visited=set()
   start=start or url
   # Keep a resume cursor even if the first request times out.
   mark(label,next=start)
   while not limit or pages<limit:
    check_cancel()
    if start in visited:raise ValueError('Cursor ATOM repetido entre bloques')
    visited.add(start)
    raw,items=ex.placsp(fetch,url,max_pages=min(2,limit-pages) if limit else 2,start=start,check=check_cancel)
    # ATOM is structured. Never spend the feed budget opening individual HTML pages.
    raw['economic_pending']=sum(o.get('region')=='Euskadi' and o.get('kind')=='Licitación' and o.get('amount') is None for o in items)
    meta,_=commit_source(label,raw,items,append_meta=more or batch>0,job_batch=True);batch+=1;pages+=raw.get('pages',0)
    mark_tender_batch(label,dict(meta,status='running'))
    nxt=raw.get('next')
    if not nxt or nxt==start or not raw.get('pages') or raw.get('issues'):break
    start=nxt
   mark(label,status='cancelled' if CANCEL.is_set() else ('partial' if pages and (meta.get('issues') or meta.get('next')) else 'partial' if more and meta.get('issues') else 'error' if meta.get('issues') and not pages else meta['status']))
  elif label=='TED UE · Norte':
   if more:
    with LOCK,connect() as c:start=load(c)['db'].get('tender_sources',{}).get(label,{}).get('next')
   raw,items=ted_checked(start or 1);meta,_=commit_source(label,raw,items,append_meta=more,job_batch=True);mark(label,**meta)
  elif label in REST_LABELS:
   if more:
    with LOCK,connect() as c:start=load(c)['db'].get('tender_sources',{}).get(label,{}).get('next')
   raw,items=cn.euskadi(fetch,REST_LABELS[label],start=start);meta,_=commit_source(label,raw,items,append_meta=more,job_batch=True);mark(label,**meta)
  else:
   raw,items=fn();raw,items=enrich_euskadi_items(raw,items);meta,_=commit_source(label,raw,items);mark(label,**meta)
 except Exception as e:
  msg=str(e)
  if label in ATOM_LABELS and start:
   raw={'pages':0,'scanned':0,'next':start,'bounded':True,'issues':[msg]}
   meta,_=commit_source(label,raw,[],append_meta=more or batch>0,job_batch=True)
   mark_tender_batch(label,dict(meta,status='cancelled' if CANCEL.is_set() else 'partial' if pages or more else 'error'))
  else:
   meta,_=commit_source(label,None,[],msg,append_meta=True)
   mark(label,error=msg,status='cancelled' if CANCEL.is_set() else meta['status'])
 finally:
  LOCAL.cancel=None;LOCAL.end=0

def start_job(more=False,only=None):
 global JOB
 with JOBS_LOCK:
  if JOB and JOB['running']:return job_status()
  pairs=tender_sources()
  if only==ECONOMIC_LABEL:pairs=[(ECONOMIC_LABEL,complete_euskadi_pending)]
  with LOCK,connect() as c:
   state=load(c);db=state['db'];diag=db.get('tender_sources',{})
   if more:pairs=[(k,v) for k,v in pairs if k in (ATOM_LABELS.keys() | REST_LABELS.keys() | {'TED UE · Norte'}) and diag.get(k,{}).get('next')]
   if only:pairs=[(k,v) for k,v in pairs if k==only]
   if not pairs:raise ValueError('No quedan páginas pendientes' if more else 'Fuente desconocida o sin fuentes configuradas')
   replacing=not more and not only
   if replacing:replace_search_results(c,state,'tenders')
   prior_ids=[o['id'] for o in db['opportunities'] if not o.get('news')]
   CANCEL.clear();JOB={'id':uuid.uuid4().hex,'running':True,'status':'running','started':time.time(),'sources':{k:{'status':'queued'} for k,_ in pairs},'mode':'new' if replacing else 'more' if more else 'source','prior_ids':prior_ids}
   # Persist the new scope before any worker starts, including zero results.
   db['tender_last_job']=copy.deepcopy(JOB);store(c,state)
 def run():
  try:
   with ThreadPoolExecutor(max_workers=5) as pool:
    for f in as_completed([pool.submit(run_job_source,k,v,more) for k,v in pairs]):f.result()
  finally:
   with JOBS_LOCK:
    JOB['running']=False;JOB['status']='cancelled' if CANCEL.is_set() else 'done';JOB['ended']=time.time()
    with LOCK,connect() as c:save_job(c,load(c)['db'],'tender_last_job',JOB)
 threading.Thread(target=run,daemon=True,name='delatam-tenders').start()
 return job_status()

def cancel_job():
 with JOBS_LOCK:
  if JOB and JOB['running']:CANCEL.set();JOB['status']='cancelling'
 return job_status()

NEWS_LOCK=threading.RLock()
NEWS_JOB=None
NEWS_CANCEL=threading.Event()
def news_job_status():
 with NEWS_LOCK:
  j=NEWS_JOB
  if j is None:
   with LOCK,connect() as c:j=persisted_job(c,'radar_last_job')
  if j is None:return {'running':False,'sources':{},'elapsed':0,'status':'idle'}
  j=copy.deepcopy(j);j['elapsed']=round((j.get('ended') or time.time())-j['started'])
  # Cursor is server-side only; the UI receives compact diagnostics and committed ids.
  for v in j['sources'].values():v.pop('cursor',None)
  j['accepted_ids']=sorted({i for v in j['sources'].values() for i in v.get('accepted_ids',[])})
  return j

def start_news_job(settings=None):
 global NEWS_JOB
 options=settings or {};continuing=str(options.get('continue','0'))=='1'
 with NEWS_LOCK:
  if NEWS_JOB and NEWS_JOB['running']:return news_job_status()
  with LOCK,connect() as c:
   state=load(c);db=state['db'];previous=NEWS_JOB or persisted_job(c,'radar_last_job');settings=radar_policy.windows({**db.get('radar_windows',{}),**options});limits=news.depth({**db.get('radar_depth',{}),**options})
   if continuing and (not previous or previous['settings']!=settings):raise ValueError('Para continuar conserva los mismos días; inicia una nueva búsqueda si los cambias.')
   pairs=[('Noticias · '+src[0],src) for src in news.SOURCES]
   previous_sources=copy.deepcopy(previous['sources']) if continuing else {}
   def pending(v):return bool(v.get('next') or v.get('pending') or v.get('status') in ('error','cancelled','queued','running'))
   pairs=[(k,v) for k,v in pairs if not continuing or pending(previous_sources.get(k,{'status':'queued'}))]
   if not pairs:raise ValueError('No quedan páginas o candidatos pendientes de las fuentes accesibles.' if continuing else 'No hay fuentes configuradas.')
   if not continuing:replace_search_results(c,state,'news')
   db['radar_windows']=settings;db['radar_depth']=limits
   sources=copy.deepcopy(previous_sources) if continuing else {}
   for k,_ in pairs:sources[k]=dict(sources.get(k,{}),status='queued',error=None)
   NEWS_CANCEL.clear();NEWS_JOB={'id':previous['id'] if continuing else uuid.uuid4().hex,'running':True,'status':'running','started':time.time(),'settings':settings,'depth':limits,'sources':sources}
   db['radar_last_job']=copy.deepcopy(NEWS_JOB);store(c,state)
 def worker(label,source):
  LOCAL.cancel=NEWS_CANCEL;LOCAL.end=time.monotonic()+max(30,min(int(os.getenv('DELATAM_SOURCE_SECONDS','180')),900))
  old=copy.deepcopy(previous_sources.get(label,{})) if continuing else {}
  def aggregate(kw):
   result=dict(kw)
   for k in ('discovered','checked','selected','target','pages','read_errors','added'):
    if k in result:result[k]=(old.get(k) or 0)+(result[k] or 0)
   if 'rejected' in result:
    rejected=dict(old.get('rejected',{}))
    for k,v in result['rejected'].items():rejected[k]=rejected.get(k,0)+v
    result['rejected']=rejected
   if 'accepted_ids' in result:result['accepted_ids']=sorted(set(old.get('accepted_ids',[]))|set(result['accepted_ids']))
   return result
  def mark(**kw):
   with NEWS_LOCK:
    NEWS_JOB['sources'][label].update(aggregate(kw))
    if 'time' in kw:
     with LOCK,connect() as c:save_job(c,load(c)['db'],'radar_last_job',NEWS_JOB)
  try:
   check_cancel();mark(status='running');raw,items=news.collect(source,settings=settings,progress=mark,check=check_cancel,limits=limits,cursor=old.get('cursor'));meta,_=commit_source(label,raw,items);mark(**dict(meta,status='cancelled' if NEWS_CANCEL.is_set() else meta['status']))
  except Exception as e:
   meta,_=commit_source(label,None,[],str(e));mark(**dict(meta,status='cancelled' if NEWS_CANCEL.is_set() else 'error'))
  finally:LOCAL.cancel=None;LOCAL.end=0
 def run():
  try:
   with ThreadPoolExecutor(max_workers=5) as pool:
    for f in as_completed([pool.submit(worker,k,v) for k,v in pairs]):f.result()
  finally:
   with NEWS_LOCK:
    NEWS_JOB['running']=False;NEWS_JOB['status']='cancelled' if NEWS_CANCEL.is_set() else 'done';NEWS_JOB['ended']=time.time()
    with LOCK,connect() as c:
     db=load(c)['db'];db['radar_last_job']=copy.deepcopy(NEWS_JOB);upsert(c,name('reference','settings'),'settings',{k:v for k,v in db.items() if k not in TABLES})
 threading.Thread(target=run,daemon=True,name='delatam-news').start();return news_job_status()

def cancel_news_job():
 with NEWS_LOCK:
  if NEWS_JOB and NEWS_JOB['running']:NEWS_CANCEL.set();NEWS_JOB['status']='cancelling'
 return news_job_status()

def set_radar_windows(settings):
 with NEWS_LOCK:
  if NEWS_JOB and NEWS_JOB['running']:raise ValueError('Cancela o termina la búsqueda antes de cambiar los días')
  with LOCK,connect() as c:
   state=load(c);state['db']['radar_windows']=radar_policy.windows(settings);store(c,state)
  return {'settings':state['db']['radar_windows']}

def refresh_tenders():return update_sources(tender_sources())
def more_tenders():
 with LOCK,connect() as c:state=load(c)
 sources=[]
 for label,url in [('PLACSP ATOM · Norte',cn.PLACSP),('PLACSP agregada ATOM · Norte',cn.AGG)]:
  next_url=state['db'].get('tender_sources',{}).get(label,{}).get('next')
  if next_url:sources.append((label,lambda url=url,n=next_url:ex.placsp(fetch,url,start=n)))
 return update_sources(sources) if sources else {'db':state['db'],'logs':[{'time':stamp(),'name':'Paginación','message':'No quedan páginas registradas. Actualiza las fuentes para iniciar una búsqueda nueva.'}]}
def refresh():
 start_job();start_news_job()
 while job_status()['running'] or news_job_status()['running']:time.sleep(.25)
 return crawl_batch(only_pending=False)
def crawl_batch(only_pending=True):
 with LOCK,connect() as c:state=load(c)
 pending=[o for o in state['db']['opportunities'] if (radar_policy.active(o,settings=state['db'].get('radar_windows')) if o.get('news') else tender_policy.admitted(o)) and o.get('origin') in ('Público','Público + simulación') and crawler.roots(o) and (not only_pending or not o.get('crawl') or o.get('crawl',{}).get('remaining'))]
 pending.sort(key=lambda o:(bool(o.get('crawl')) and not bool(o.get('crawl',{}).get('remaining')),o.get('crawl',{}).get('time',''),o.get('kind')!='Licitación',o.get('deadline') or '9999'))
 logs=[]
 for o in pending[:2]:
  try:
   enriched=crawl_op(o['id']);logs.extend(enriched['logs']);state['db']=enriched['db']
  except Exception as e:logs.append({'time':stamp(),'name':'Rastreo documental','message':str(e)[:350]})
 return {'db':state['db'],'logs':logs}
class Handler(BaseHTTPRequestHandler):
 def reply(self,obj,status=200):
  body=json.dumps(obj,ensure_ascii=False).encode()
  try:
   self.send_response(status);self.send_header('Cache-Control','no-store');self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
   self.close_connection=True
   self.log_message('Cliente desconectado; los resultados ya guardados se conservan.')
 def do_GET(self):
  if self.path=='/api/version':self.reply({'version':VERSION,'build':BUILD,'engine':'PostgreSQL' if PG else 'SQLite','project':str(ROOT),'pid':os.getpid()})
  elif self.path=='/api/jobs/news':self.reply(news_job_status())
  elif self.path=='/api/jobs/tenders':self.reply(job_status())
  elif self.path=='/api/state':
   with LOCK,connect() as c:
    state=load(c);state['db'].pop('radar_last_job',None);state['db'].pop('tender_last_job',None)
    for v in state['db'].get('news_sources',{}).values():v.pop('cursor',None)
    self.reply(state)
  elif self.path in ('/','/index.html'):
   body=(ROOT/'front'/'index.html').read_bytes();self.send_response(200);self.send_header('Cache-Control','no-store');self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
  else:self.send_error(404)
 def do_POST(self):
  try:
   if self.path=='/api/state':
    n=int(self.headers.get('Content-Length',0));
    if n>15_000_000:raise ValueError('Carga demasiado grande')
    state=json.loads(self.rfile.read(n));
    with LOCK,connect() as c:
     current=load(c);incoming=state.get('db',{});current['db']['people']=incoming.get('people',current['db']['people']);current['db']['weights']=incoming.get('weights',current['db']['weights']);current['db']['staffing']=incoming.get('staffing',current['db'].get('staffing',{}));current['db']['asof']=incoming.get('asof',current['db']['asof']);current['decisions']=state.get('decisions',current['decisions']);store(c,current)
    self.reply({'ok':True})
   elif self.path.startswith('/api/documents?'):self.reply({'error':'Importación manual deshabilitada en modo solo fuentes automáticas.'},403)
   elif self.path.startswith('/api/jobs/tenders/start'):
    args=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query);self.reply(start_job(args.get('more',['0'])[0]=='1',args.get('source',[None])[0]))
   elif self.path=='/api/jobs/tenders/cancel':self.reply(cancel_job())
   elif self.path=='/api/tenders':self.reply(start_job())
   elif self.path=='/api/tenders-more':self.reply(start_job(more=True))
   elif self.path.startswith('/api/jobs/news/start'):
    args=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query);self.reply(start_news_job({k:v[0] for k,v in args.items()} or None))
   elif self.path=='/api/jobs/news/cancel':self.reply(cancel_news_job())
   elif self.path.startswith('/api/radar/windows?'):
    args=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query);self.reply(set_radar_windows({k:v[0] for k,v in args.items()}))
   elif self.path=='/api/news':self.reply(start_news_job())
   elif self.path.startswith('/api/economics?'):
    args=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query);self.reply(retry_euskadi_economics(args.get('op',[''])[0]))
   elif self.path.startswith('/api/crawl?'):
    args=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query);self.reply(crawl_op(args.get('op',[''])[0]))
   elif self.path=='/api/crawl-batch':self.reply(crawl_batch())
   elif self.path=='/api/etl':
    with LOCK,connect() as c:
     state=load(c);log=etl(state['db']);state['logs'].append(log);store(c,state)
    self.reply({'db':state['db'],'logs':[log]})
   elif self.path=='/api/refresh':
    if job_status()['running'] or news_job_status()['running']:self.reply({'error':'Ya hay una búsqueda de licitaciones activa. Usa Actualizar noticias por separado.'},409)
    else:self.reply(refresh())
   else:self.send_error(404)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):self.close_connection=True
  except Exception as e:self.reply({'error':str(e)},400)
def main():
 port=int(os.environ.get('PORT','8766'))
 try:http=ThreadingHTTPServer(('127.0.0.1',port),Handler)
 except OSError as e:raise SystemExit(f'No se puede iniciar Delatam {VERSION} en puerto {port}: {e}. Cierra el servidor que usa ese puerto o elige otro PORT.')
 with http:
  init();print(f'Delatam v{VERSION} ({BUILD}): http://127.0.0.1:{port} | {"PostgreSQL" if PG else "SQLite"} | PID {os.getpid()}\nProyecto: {ROOT}',flush=True)
  try:http.serve_forever()
  except KeyboardInterrupt:print('Servidor detenido.',flush=True)

if __name__=='__main__':
 main()
