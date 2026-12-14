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
from north import scope,region,opportunity_region
import connectors_north as cn
import expansion as ex
from documentary import extract, explicit_findings
import crawler
import news
import radar_policy
import tender_policy
import sector_policy
CRAWL_LOCK=threading.Lock()
ROOT=pathlib.Path(__file__).resolve().parents[1]

# Runtime DB path can point to a persistent cloud disk without moving the seed.
def sqlite_path():
 path=pathlib.Path(os.environ.get("DELATAM_DB_PATH") or ROOT/"data"/"delatam_v23.sqlite")
 path.parent.mkdir(parents=True,exist_ok=True)
 return path
PG=os.environ.get('DATABASE_URL'); LOCK=threading.RLock()
if PG:
 import psycopg
 def connect(): return psycopg.connect(PG)
else:
 def connect(): return sqlite3.connect(sqlite_path(), timeout=20)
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
 db=rows(c,'reference','settings')[0];db['version']='2.6.7';db['radar_windows']=radar_policy.windows(db.get('radar_windows'))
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
 links=[o.get('url',''),*o.get('source_urls',[])]
 return {crawler.portal_id(x) for x in links if isinstance(x,str) and crawler.portal_id(x)}
def same_op(a,b):
 if a['id']==b['id'] or b['id'] in a.get('source_aliases',[]):return True
 if a.get('region')==b.get('region') and not a.get('news') and not b.get('news'):
  if a.get('url') and a.get('url')==b.get('url') and ('mtoAnunciosModalidad' in a['url'] or crawler.portal_id(a['url'])):return True
  if a.get('expediente') and b.get('expediente') and norm(a['expediente'])==norm(b['expediente']) and norm(a.get('org'))==norm(b.get('org')):return True
 if a.get('region')!=b.get('region') or a.get('origin')!='Público' or b.get('origin')!='Público':return False
 ia,ib=identity(a),identity(b)
 if ia and ib:return bool(ia&ib)
 if a.get('source') and a.get('source')==b.get('source') and a.get('source_id') and a.get('source_id')==b.get('source_id'):return True
 if a.get('url') and a.get('url')==b.get('url') and a.get('news') and b.get('news'):return True
 return False
def merge_notice(old,new):
 # Keep stable id, documentary work, manual fields and confirmed metadata; record every source.
 reviewed=False
 old_deadline=old.get('deadline');old_time=old.get('deadline_time')
 # Older versions of the same official stream cannot resurrect a closed notice.
 if old.get('source')==new.get('source') and old.get('source_updated') and new.get('source_updated') and old['source_updated']>new['source_updated']:return old
 # A secondary feed without a deadline cannot erase an explicit current deadline.
 if old.get('kind')=='Licitación' and new.get('kind')=='Referencia' and not new.get('deadline') and norm(new.get('source_status','')) not in ('adj','res','ev','anul','formalizado','adjudicado','cancelado','suspendido','desierto'):
  new=dict(new);new.pop('kind',None);new.pop('source_status',None)
 old['sources_seen']=list(dict.fromkeys([*old.get('sources_seen',[]),old.get('source',''),new.get('source','')]))
 old['source_urls']=list(dict.fromkeys(x for x in [old.get('url'),*old.get('source_urls',[]),new.get('url'),*new.get('source_urls',[])] if x))[:30]
 old['document_links']=list(dict.fromkeys([*old.get('document_links',[]),*new.get('document_links',[])]))[:80]
 old['source_aliases']=list(dict.fromkeys([*old.get('source_aliases',[]),new['id']]))[:80]
 for k in ('source_status','updated','source','source_id','acquisition','retrieved_at','news','published','source_updated','expediente','cpv','market_type','opening_confirmed','relevance','regions'):
  if new.get(k):old[k]=new[k]
 for k in ('amount','deadline','deadline_time','kind','title','org','sector','description','skills'):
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
 with urllib.request.urlopen(req,timeout=22 if accept=='application/atom+xml' else 12) as res:
  raw=res.read(20_000_001)
  if len(raw)>20_000_000:raise ValueError('Respuesta demasiado grande')
  return raw
def commit_source(label,raw,items,error=None,append_meta=False):
 """Commit each source/batch independently; failures are visible even when another source stalls."""
 with LOCK,connect() as c:
  state=load(c);db=state['db'];db['asof']=ex.now().date().isoformat()
  key='news_sources' if label.startswith('Noticias') else 'tender_sources'
  diag=db.setdefault(key,{})
  # Migrate legacy mixed diagnostics without losing news errors.
  for k in list(db.get('tender_sources',{})):
   if k.startswith('Noticias'):db.setdefault('news_sources',{})[k]=db['tender_sources'].pop(k)
  old=diag.get(label,{}) if append_meta else {}
  meta={k:v for k,v in raw.items() if k in ('pages','scanned','north','active','oldest','next','issues','bounded','endpoint','discovered','checked','rejected','pending','target','window_settings')} if isinstance(raw,dict) else {}
  if error:
   meta=dict(old,error=error,time=stamp(),status='error');message='ERROR: '+error
  else:
   if raw is not None:upsert(c,name('raw','records'),hashlib.sha256((label+stamp()+uuid.uuid4().hex).encode()).hexdigest(),{'source':label,'time':stamp(),'payload':raw})
   added=0;selected=0;opened=0;strategic_open=0;excluded=0;review=0
   for o in items:
    if o.get('news') and not radar_policy.active(o,settings=db.get('radar_windows')):continue
    if not opportunity_region(o):continue
    o['acquisition']=o.get('acquisition') or 'api_live';o['retrieved_at']=o.get('retrieved_at') or stamp();o['requirements']=[];o['weeks']=None
    if o.get('kind')=='Licitación' and (not ex.active(o.get('deadline'),o.get('deadline_time') or '') or o.get('opening_confirmed') is False):o['kind']='Referencia'
    if not o.get('news'):
     o['market_type']='contratación';tender_policy.annotate(o);sector_policy.annotate(o)
     status=o['tender_policy']['status'];strategic_open+=int(status=='admitida' and o.get('kind')=='Licitación');excluded+=int(status=='excluida');review+=int(status=='revision')
    selected+=1;opened+=int(o.get('kind')=='Licitación')
    existing=next((x for x in db['opportunities'] if same_op(x,o)),None)
    if existing:merge_notice(existing,o)
    else:db['opportunities'].append(o);added+=1
   meta.update(active=opened,selected=selected,added=added,time=stamp(),status='partial' if meta.get('issues') or meta.get('bounded') or meta.get('next') or (key=='news_sources' and meta.get('pending')) else 'done')
   if key=='tender_sources':meta.update(strategic_open=strategic_open,excluded=excluded,review=review)
   if append_meta:
    for k in ('pages','scanned','north','selected','active','added','strategic_open','excluded','review'):
     if isinstance(meta.get(k),int):meta[k]+=old.get(k,0) or 0
    # Earlier incidents remain in ETL logs; active diagnosis describes the latest block.
    if not meta.get('oldest') and old.get('oldest'):meta['oldest']=old['oldest']
   if label in ATOM_LABELS and meta.get('issues') and not meta.get('pages'):
    meta.update(status='error',error=str(meta['issues'][0]))
   message=(f'{selected} señales estratégicas, {added} nuevas; {sum(meta.get("rejected",{}).values())} descartadas por el filtro.' if key=='news_sources' else f'{selected} referencias del Norte, {opened} con plazo vigente y apertura según fuente; {strategic_open} abiertas con encaje temático, {excluded} fuera de alcance, {review} por revisar; {added} nuevas.')
   if meta.get('issues'):message+=' Incidencias: '+str(meta['issues'][:3])[:500]
   if meta.get('next'):message+=' Quedan páginas por consultar.'
  diag[label]=meta
  log={'time':stamp(),'name':label,'message':message};state['logs'].append(log)
  store(c,state)
 return meta,log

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

def news_sources():
 with LOCK,connect() as c:settings=load(c)['db']['radar_windows']
 return [('Noticias · '+x[0],lambda src=x:news.collect(src,settings=settings)) for x in news.SOURCES]
def refresh_news():return update_sources(news_sources())
def public_fetcher():
 net=crawler.Network()
 def get(url,accept='application/json'):
  check_cancel()
  if accept=='text/html':return net(url,3_000_000,12)[0]
  return fetch(url,accept)
 return get
def ted_checked():
 def post(body):
  check_cancel();return ex.ted_post(body)
 return ex.ted(post)
def tender_sources():
 return [('Euskadi API · Contracting Notices',lambda:cn.euskadi(fetch,'Contracting Notices')),('Euskadi API · Contracts',lambda:cn.euskadi(fetch,'Contracts')),('Euskadi JSON 90 días',lambda:cn.euskadi_json(fetch)),('Euskadi RSS oficial',lambda:ex.regional_rss(public_fetcher(),ex.EUS_RSS,'Euskadi','Euskadi RSS oficial')),('Navarra CKAN',lambda:cn.navarra(fetch)),('Navarra portal oficial',lambda:ex.nav_portal(public_fetcher())),('Castilla y León API · histórico',lambda:cn.cyl(fetch)),('Galicia RSS oficial · últimas publicaciones',lambda:ex.regional_rss(public_fetcher(),ex.GAL_RECENT,'Galicia','Galicia RSS oficial')),('Galicia RSS oficial · cierre próximo',lambda:ex.regional_rss(public_fetcher(),ex.GAL_DEADLINE,'Galicia','Galicia RSS oficial')),('PLACSP ATOM · Norte',lambda:ex.placsp(fetch)),('PLACSP agregada ATOM · Norte',lambda:ex.placsp(fetch,cn.AGG)),('TED UE · Norte',ted_checked)]
ATOM_LABELS={'PLACSP ATOM · Norte':cn.PLACSP,'PLACSP agregada ATOM · Norte':cn.AGG}
def job_status():
 with JOBS_LOCK:
  if JOB is None:return {'running':False,'sources':{},'elapsed':0,'status':'idle'}
  j=copy.deepcopy(JOB);j['elapsed']=round((j.get('ended') or time.time())-j['started']);return j

def mark(label,**kw):
 with JOBS_LOCK:JOB['sources'][label].update(kw)

def run_job_source(label,fn,more=False):
 LOCAL.cancel=CANCEL;LOCAL.end=time.monotonic()+max(30,min(int(os.getenv('DELATAM_SOURCE_SECONDS','300' if label in ATOM_LABELS else '180')),900))
 mark(label,status='running',started=time.time())
 try:
  check_cancel()
  if label in ATOM_LABELS:
   url=ATOM_LABELS[label];start=None
   if more:
    with LOCK,connect() as c:start=load(c)['db'].get('tender_sources',{}).get(label,{}).get('next')
    if not start:mark(label,status='done',note='No quedan páginas');return
   limit=max(1,min(int(os.getenv('DELATAM_ATOM_PAGES','25')),100));pages=0;batch=0
   while pages<limit:
    check_cancel();raw,items=ex.placsp(fetch,url,max_pages=min(2,limit-pages),start=start,check=check_cancel)
    meta,_=commit_source(label,raw,items,append_meta=more or batch>0);batch+=1;pages+=raw.get('pages',0)
    mark(label,**dict(meta,status='running'))
    nxt=raw.get('next')
    if not nxt or nxt==start or not raw.get('pages') or raw.get('issues'):break
    start=nxt
   mark(label,**dict(meta,status='cancelled' if CANCEL.is_set() else meta['status']))
  else:
   raw,items=fn();meta,_=commit_source(label,raw,items);mark(label,**meta)
 except Exception as e:
  msg=str(e);meta,_=commit_source(label,None,[],msg,append_meta=True)
  mark(label,**dict(meta,status='cancelled' if CANCEL.is_set() else 'error'))
 finally:
  LOCAL.cancel=None;LOCAL.end=0

def start_job(more=False,only=None):
 global JOB
 with JOBS_LOCK:
  if JOB and JOB['running']:return job_status()
  pairs=tender_sources()
  if more:
   with LOCK,connect() as c:diag=load(c)['db'].get('tender_sources',{})
   pairs=[(k,v) for k,v in pairs if k in ATOM_LABELS and diag.get(k,{}).get('next')]
  if only:pairs=[(k,v) for k,v in pairs if k==only]
  if only and not pairs:raise ValueError('Fuente desconocida o sin páginas pendientes')
  CANCEL.clear();JOB={'id':uuid.uuid4().hex,'running':bool(pairs),'status':'running' if pairs else 'done','started':time.time(),'sources':{k:{'status':'queued'} for k,_ in pairs},'mode':'more' if more else 'new'}
  if not pairs:JOB['ended']=time.time();return job_status()
 def run():
  try:
   with ThreadPoolExecutor(max_workers=5) as pool:
    for f in as_completed([pool.submit(run_job_source,k,v,more) for k,v in pairs]):f.result()
  finally:
   with JOBS_LOCK:
    JOB['running']=False;JOB['status']='cancelled' if CANCEL.is_set() else 'done';JOB['ended']=time.time()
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
  if NEWS_JOB is None:return {'running':False,'sources':{},'elapsed':0,'status':'idle'}
  j=copy.deepcopy(NEWS_JOB);j['elapsed']=round((j.get('ended') or time.time())-j['started']);return j

def start_news_job(settings=None):
 global NEWS_JOB
 with NEWS_LOCK:
  if NEWS_JOB and NEWS_JOB['running']:return news_job_status()
  with LOCK,connect() as c:
   state=load(c);settings=radar_policy.windows(settings or state['db'].get('radar_windows'));state['db']['radar_windows']=settings;store(c,state)
  pairs=[('Noticias · '+src[0],src) for src in news.SOURCES]
  NEWS_CANCEL.clear();NEWS_JOB={'id':uuid.uuid4().hex,'running':True,'status':'running','started':time.time(),'settings':settings,'sources':{k:{'status':'queued'} for k,_ in pairs}}
 def worker(label,source):
  LOCAL.cancel=NEWS_CANCEL;LOCAL.end=time.monotonic()+max(30,min(int(os.getenv('DELATAM_SOURCE_SECONDS','180')),900))
  def mark(**kw):
   with NEWS_LOCK:NEWS_JOB['sources'][label].update(kw)
  try:
   check_cancel();mark(status='running');raw,items=news.collect(source,settings=settings,progress=mark,check=check_cancel);meta,_=commit_source(label,raw,items);mark(**dict(meta,status='cancelled' if NEWS_CANCEL.is_set() else meta['status']))
  except Exception as e:
   meta,_=commit_source(label,None,[],str(e));mark(**dict(meta,status='cancelled' if NEWS_CANCEL.is_set() else 'error'))
  finally:LOCAL.cancel=None;LOCAL.end=0
 def run():
  try:
   with ThreadPoolExecutor(max_workers=5) as pool:
    for f in as_completed([pool.submit(worker,k,v) for k,v in pairs]):f.result()
  finally:
   with NEWS_LOCK:NEWS_JOB['running']=False;NEWS_JOB['status']='cancelled' if NEWS_CANCEL.is_set() else 'done';NEWS_JOB['ended']=time.time()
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
 result=update_sources(tender_sources()+news_sources());enriched=crawl_batch(only_pending=False)
 return {'db':enriched['db'],'logs':result['logs']+enriched['logs']}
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
from cloud_access import AccessPolicy
ACCESS=AccessPolicy.from_env()

class Handler(BaseHTTPRequestHandler):
 def end_headers(self):
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('X-Frame-Options','DENY')
  self.send_header('Referrer-Policy','no-referrer')
  super().end_headers()
 def authorize(self):
  if ACCESS.authorized(self.headers.get('Authorization','')):return True
  self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Delatam", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
 def do_OPTIONS(self):
  self.send_error(403) # no cross-origin API exposure

 def reply(self,obj,status=200):
  body=json.dumps(obj,ensure_ascii=False).encode()
  try:
   self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
   self.close_connection=True
   self.log_message('Cliente desconectado; los resultados ya guardados se conservan.')
 def do_GET(self):
  if self.path=='/healthz':
   try:
    with LOCK,connect() as c:query(c,'SELECT 1').fetchone()
    self.reply({'status':'ok'})
   except Exception:self.reply({'status':'unavailable'},503)
   return
  if not self.authorize():return
  if self.path=='/api/jobs/news':self.reply(news_job_status())
  elif self.path=='/api/jobs/tenders':self.reply(job_status())
  elif self.path=='/api/state':
   with LOCK,connect() as c:self.reply(load(c))
  elif self.path in ('/','/index.html'):
   body=(ROOT/'front'/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
  else:self.send_error(404)
 def do_POST(self):
  if not self.authorize():return
  if not ACCESS.same_origin(self.headers):self.reply({'error':'Origen no permitido'},403);return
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
  except Exception as e:
   # No stack traces, DB URLs or infrastructure secrets in remote responses.
   self.reply({'error':str(e) if not ACCESS.enabled or isinstance(e,ValueError) else 'Error interno; revisar registros del servidor.'},400)
if __name__=='__main__':
 host=os.environ.get('DELATAM_HOST','127.0.0.1');ACCESS.require_for_bind(host)
 init();port=int(os.environ.get('PORT','8765'));print(f'Delatam: {host}:{port} | {"PostgreSQL" if PG else "SQLite"} | acceso {"protegido" if ACCESS.enabled else "local"}',flush=True);ThreadingHTTPServer((host,port),Handler).serve_forever()
