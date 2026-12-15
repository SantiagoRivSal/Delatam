"""Official sources. No fabricated results; uncertain or expired notices are not active."""
import datetime as dt, json, os, re, time, socket, http.client, urllib.parse as u, urllib.request, urllib.error, xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
from html.parser import HTMLParser
from . import connectors_north as cn
from .north import region, NUTS, norm
MADRID=ZoneInfo('Europe/Madrid')
NAV_LIST='https://hacienda.navarra.es/sicpportal/mtoAnunciosLicitacion.aspx'
GAL_RECENT='https://www.contratosdegalicia.gal/rss/ultimas-publicacions.rss'
GAL_DEADLINE='https://www.contratosdegalicia.gal/rss/ultimos-dias.rss'
GAL_OPEN_DATA={GAL_RECENT:'https://abertos.xunta.gal/catalogo/administracion-publica/-/dataset/0252/actualidade-plataforma-contratos-publicos/001/descarga-directa-ficheiro.rss',GAL_DEADLINE:'https://abertos.xunta.gal/catalogo/administracion-publica/-/dataset/0288/ultimos-dias-presentacion-ofertas-plataforma/101/acceso-aos-datos.rss'}
EUS_RSS='https://www.euskadi.eus/r01hSearchResultWar/r01hPresentationRSS.jsp?r01kLang=es&r01kQry=tC%3Aeuskadi%3BtF%3Aprocedimientos_administrativos%3BtT%3Aanuncio_contratacion%3Bm%3AdocumentCreateDate.LAST.90%2Ccontratacion_estado_tramitacion.IN.%28AL%2CAb%29%2CdocumentLanguage.EQ.es%3Bp%3AInter%3Bpp%3Ar01PageSize.100'
TED='https://api.ted.europa.eu/v3/notices/search'
PORTALS={'Navarra':NAV_LIST,'Galicia':GAL_RECENT,'Euskadi':EUS_RSS}

def now():return dt.datetime.now(MADRID)
def local(x):return x.tag.rsplit('}',1)[-1]
def children(x,k):return [e for e in x.iter() if local(e)==k]
def first(x,k):return next((e.text.strip() for e in children(x,k) if e.text and e.text.strip()),'')
def direct(x,k):return next((e for e in x if local(e)==k),None)
def active(deadline,hour=''):
 if not deadline:return False
 today=now()
 if deadline>today.date().isoformat():return True
 if deadline<today.date().isoformat() or not hour:return False
 try:return (lambda x:x if x.tzinfo else x.replace(tzinfo=MADRID))(dt.datetime.fromisoformat(deadline+'T'+hour))>today
 except ValueError:return False

def north_only(codes):
 codes=[c for c in codes if c]; rs=[region(c) for c in codes]
 return rs[0] if rs and all(rs) else None

def relevant(title,cpv=''):
 return cn.relevant(title) or bool(re.search(r'\b(?:48|72|73|79[134]|75[1-3]|80[45]|98[2])\d{5,6}\b',cpv)) or any(k in norm(title) for k in ('asesor','auditor','evaluacion','estudio','diagnostico','analisis','formacion','redaccion del plan','telecomunic','gobernanza','organizacion','modernizacion','igualdad','calidad','investigacion','sostenibilidad','licencia','consultoria','apoyo tecnico'))

def make(title,org,reg,uid,url,source,status,deadline=None,hour='',value=None,cpv='',description='',opened=False,updated='',expediente=''):
 if not title or not reg or not uid or not url.startswith('https://'):return None
 interest=relevant(title+' '+description,cpv)
 d=cn.date(deadline or '')
 # Use the existing classifier, but allow CPV/expanded terminology to pass its older lexical gate.
 o=cn.make(title,org,reg,uid,url,source,status,d,value,description=(description+' · CPV: '+cpv).strip(),kind='Licitación' if opened and active(d,hour) else 'Referencia')
 if not o:return None
 o.update(deadline_time=hour or None,source_updated=updated or None,expediente=expediente or None,cpv=cpv,source_status=status,market_type='contratación',opening_confirmed=bool(opened),relevance='Potencial' if interest else 'Por evaluar',acquisition='api_live')
 return o

def atom_transient(exc):
 # Only temporary transport/server failures. Never retry access denial or authentication.
 if isinstance(exc,urllib.error.HTTPError):return exc.code in (408,429,500,502,503,504)
 if isinstance(exc,urllib.error.URLError):return atom_transient(exc.reason) if isinstance(exc.reason,BaseException) else any(k in str(exc.reason).lower() for k in ('timed out','connection reset','temporarily unavailable'))
 return isinstance(exc,(TimeoutError,ConnectionError,http.client.IncompleteRead,http.client.RemoteDisconnected))

def atom_read(fetch,page,check=None,sleep=time.sleep):
 check=check or (lambda:None)
 for attempt in range(3):
  check()
  try:return ET.fromstring(fetch(page,'application/atom+xml'))
  except Exception as exc:
   check()
   if not atom_transient(exc) or attempt==2:raise
   delay=2**(attempt+1)
   if isinstance(exc,urllib.error.HTTPError) and exc.headers and exc.headers.get('Retry-After'):
    # Do not retry early if the server requested a longer or nonnumeric delay.
    val=exc.headers.get('Retry-After','')
    if not val.isdigit() or int(val)>15:raise
    delay=max(delay,int(val))
   for _ in range(delay*4):check();sleep(.25)

def placsp(fetch,url=cn.PLACSP,max_pages=None,start=None,check=None):
 max_pages=max_pages or int(os.getenv('DELATAM_ATOM_PAGES','25')); max_pages=max(1,min(max_pages,100))
 label='PLACSP agregada' if url==cn.AGG else 'PLACSP'; page=start or url; visited=set(); latest={}; scanned=0; north=0; issues=[]; oldest=None
 lookback=int(os.getenv('DELATAM_LOOKBACK_DAYS','0'));cutoff=(now().date()-dt.timedelta(days=lookback)).isoformat() if lookback>0 else None
 while page and len(visited)<max_pages:
  if page in visited:issues.append('Paginación repetida; se detiene para evitar bucle');page=None;break
  parsed=u.urlsplit(page)
  if parsed.scheme!='https' or parsed.hostname not in ('contrataciondelsectorpublico.gob.es','contrataciondelestado.es') or '/sindicacion/' not in parsed.path:issues.append('Enlace next fuera del dominio oficial');break
  try:root=atom_read(fetch,page,check)
  except Exception as e:
   # Keep the failing cursor, including failure on the first page of a new block.
   # Cancellation before any result is still propagated to the job controller.
   if isinstance(e,InterruptedError) and not visited:raise
   issues.append(str(e));break
  visited.add(page); dates=[]
  for e in children(root,'entry'):
   scanned+=1;uid=first(e,'id');updated=first(e,'updated');dates.append(updated[:10]);pp=direct(next(iter(children(e,'ContractFolderStatus')),e),'ProcurementProject')
   if pp is None:pp=next(iter(children(e,'ProcurementProject')),None)
   if pp is None:continue
   locs=children(pp,'RealizedLocation'); codes=[first(l,'CountrySubentityCode') or first(l,'CountrySubentity') for l in locs];reg=north_only(codes)
   regional_links=[v for v in [(x.text or '').strip() for x in e.iter()]+[x.get('href','') for x in e.iter()] if v.startswith('https://') and re.match(r'https://(?:www\.)?(?:contratosdegalicia\.gal/[^?#]*licitacion|hacienda\.navarra\.es/[^?#]*mtoanunciosmodalidad\.aspx)(?:[?#]|$)',v,re.I)]
   region_basis='lugar de ejecución'
   if not reg and not any(codes):
    possible={'Navarra' if 'hacienda.navarra.es/' in v else 'Galicia' for v in regional_links}
    if len(possible)==1:reg=possible.pop();region_basis='portal autonómico; lugar de ejecución no acreditado'
   if not reg:continue
   north+=1
   title=first(pp,'Name') or first(e,'title');orgs=children(e,'LocatedContractingParty');org=first(orgs[0],'Name') if orgs else ''
   # Prefer PartyName over names of parent authority or address.
   if orgs:
    pn=children(orgs[0],'PartyName');org=first(pn[0],'Name') if pn else org
   status=first(e,'ContractFolderStatusCode');terms=children(e,'TenderSubmissionDeadlinePeriod');d=first(terms[0],'EndDate') if terms else '';hour=first(terms[0],'EndTime') if terms else ''
   link=next((x.get('href','') for x in e if local(x)=='link' and x.get('rel','alternate')=='alternate'),'');link=link.replace('http://contrataciondelestado.es/','https://contrataciondelestado.es/').replace('http://contrataciondelsectorpublico.gob.es/','https://contrataciondelsectorpublico.gob.es/')
   cpv=' '.join(x.text.strip() for x in children(pp,'ItemClassificationCode') if x.text)
   # The project's monetary total, not a random amount from an individual lot.
   monetary=direct(pp,'BudgetAmount')
   fields={'budget_net':cn.amount(first(monetary,'TaxExclusiveAmount')) if monetary is not None else cn.amount(first(pp,'TaxExclusiveAmount')), 'budget_gross':cn.amount(first(monetary,'TotalAmount')) if monetary is not None else None, 'estimated_value':cn.amount(first(monetary,'EstimatedOverallContractAmount')) if monetary is not None else cn.amount(first(pp,'EstimatedOverallContractAmount'))}
   val,economic=cn.select_economic(fields,link)
   exp=first(e,'ContractFolderID');opened=norm(status) in ('pub','abierto','publicado','publicada','en plazo')
   # Preserve newest notice even if it is now closed; do not resurrect older open notices.
   key=uid or (org+'|'+exp if exp and org else link)
   if not key:continue
   if key in latest and latest[key][0]>=updated:continue
   o=make(title,org,reg,key,link,label,status,d,hour,val,cpv,opened=opened,updated=updated,expediente=exp)
   if o:
    if economic is not None:o['economic']=economic
    o['regions']=list(dict.fromkeys(region(c) for c in codes if region(c)));o['document_links']=list(dict.fromkeys(x.text.strip() for x in children(e,'URI') if x.text and x.text.strip().startswith('https://')))[:40]
    if reg!='Euskadi':
     o['source_urls']=list(dict.fromkeys(regional_links))[:30];o['region_basis']=region_basis
   latest[key]=(updated,o)
  dates=[d for d in dates if re.fullmatch(r'\d{4}-\d{2}-\d{2}',d)];oldest=min(dates) if dates else oldest
  nxt=next((x.get('href','') for x in root if local(x)=='link' and (x.get('rel')=='next' or x.get('ref')=='next')),None)
  page=u.urljoin(page,nxt) if nxt else None
  if page and page.startswith('http://'):page='https://'+page[7:]
  if cutoff and oldest and oldest<cutoff:page=None
 out=[o for _,o in latest.values() if o]
 return {'pages':len(visited),'scanned':scanned,'north':north,'selected':len(out),'active':sum(o['kind']=='Licitación' for o in out),'oldest':oldest,'next':page,'issues':issues,'bounded':bool(page)},out

class HTML(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.words=[];self.href=None;self.anchor=[];self.skip=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag in ('script','style'):self.skip+=1
  if tag=='a':self.href=a.get('href');self.anchor=[]
  if tag=='link' and 'canonical' in a.get('rel','').lower().split():self.links.append((a.get('href',''),'canonical'))
  if tag=='iframe':self.links.append((a.get('src',''),'iframe'))
 def handle_endtag(self,tag):
  if tag in ('script','style') and self.skip:self.skip-=1
  if tag=='a' and self.href:self.links.append((self.href,' '.join(self.anchor).strip()));self.href=None
 def handle_data(self,s):
  if not self.skip and s.strip():self.words.append(s.strip());self.anchor.append(s.strip()) if self.href else None

def html(raw):
 p=HTML();p.feed(raw.decode('utf-8','replace') if isinstance(raw,bytes) else raw);return p

def economic_meta(content):
 """Read and keep all three explicit Spanish economic fields separately."""
 s=' '.join(content.words);n=norm(s)
 number=r'(?:[0-9]{1,3}(?:[.\s][0-9]{3})+|[0-9]+)(?:,[0-9]{1,2})?'
 def field(pattern):
  vals=[]
  for m in re.finditer(r'(?:'+pattern+r')\s*:?\s*(?:€\s*)?('+number+r')(?![\d.,])',n):
   v=cn.amount(re.sub(r'[.\s]','',m[1]).replace(',','.'))
   if v is not None:vals.append(v)
  return vals[0] if vals and len(set(vals))==1 else None
 return {'budget_net':field(r'precio licitacion iva excluido|presupuesto del contrato sin iva|presupuesto de licitacion sin iva|presupuesto base de licitacion sin iva'), 'budget_gross':field(r'presupuesto del contrato con iva|presupuesto de licitacion con iva'), 'estimated_value':field(r'valor estimado(?: del contrato)?')}

def enrich_euskadi_economics(o, fetch, economic_browser=None, links=None, initial=None, check=None):
 """One read-only extractor for every Euskadi notice, irrespective of feed.
 Keep explicit amounts, record failures separately from absence of a budget.
 initial maps a URL to a parsed HTML page already obtained by RSS.
 """
 from .crawler import canon
 from . import crawler
 check=check or (lambda:None)
 initial=initial or {};existing=o.get('economic') or {}
 fields={k:existing.get(k) for k,_ in cn.ECONOMIC_FIELDS}
 urls=cn.euskadi_links({'links':links if links is not None else [o.get('url'),*o.get('source_urls',[])]},'links')
 # Prefer human-facing notice routes; skip XML, metadata and unrelated files.
 urls=[x for x in urls if not re.search(r'/r01Index/|/es_doc/data/|\.(?:xml|pdf|zip|jpg|png)(?:$|[?#])',x,re.I)]
 urls.sort(key=lambda x:('/contenidos/' in u.urlsplit(x).path,))
 result={'status':'no_link','pages':0,'issues':[],'attempted_urls':[]}
 source=existing.get('source_url');seen=set();recovered=set()
 def merge(values,link):
  nonlocal source
  if any(values.get(k) is not None for k in fields):
   for k in fields:
    if values.get(k) is not None:fields[k]=values[k];recovered.add(k)
   source=link
 def issue(link,e):result['issues'].append(f'{link}: {str(e)[:250]}')
 for link in urls:
  if link in seen:continue
  seen.add(link);result['attempted_urls'].append(link)
  try:
   check()
   doc=initial.get(link)
   if doc is None:result['pages']+=1;doc=html(fetch(link,'text/html'))
   merge(economic_meta(doc),link)
   # Follow only explicit canonical/iframe notice URLs for the SAME expediente.
   pid=crawler.notice_identity(link)
   for href,label in doc.links:
    if label not in ('canonical','iframe'):continue
    candidate=canon(href,link)
    if candidate and pid and crawler.notice_identity(candidate)==pid and cn.euskadi_links({'url':candidate},'url') and candidate not in urls:urls.append(candidate)
  except InterruptedError:raise
  except Exception as e:
   issue(link,e)
   if isinstance(e,TimeoutError) and 'Límite de tiempo de la fuente' in str(e):result['timeout']=True;break
  if any(k not in recovered for k in fields) and economic_browser:
   try:
    check();result['pages']+=1;merge(economic_browser(link),link)
   except InterruptedError:raise
   except Exception as e:
    issue(link,e)
    if isinstance(e,TimeoutError) and 'Límite de tiempo de la fuente' in str(e):result['timeout']=True;break
  if len(recovered)==len(fields):break
 if not result.get('timeout') and all(v is None for v in fields.values()):
  structured=(o.get('economic_source_links') or {}).get('dataXML',[])
  for link in cn.euskadi_links({'links':structured},'links'):
   if '/es_doc/data/' not in u.urlsplit(link).path:continue
   try:
    check();result['pages']+=1
    values=economic_xml(fetch(link,'text/html'))
    merge({k:v for k,v in values.items() if fields.get(k) is None},link)
   except InterruptedError:raise
   except Exception as e:
    issue(link,e)
    if isinstance(e,TimeoutError) and 'Límite de tiempo de la fuente' in str(e):result['timeout']=True;break
   if all(v is not None for v in fields.values()):break
 value,meta=cn.select_economic(fields,source)
 if meta:
  o['amount']=value;o['economic']=meta
  result['status']='ok' if len(recovered)==len(fields) else ('partial' if recovered or not result['issues'] else 'failed')
 elif urls:result['status']='failed' if result['issues'] else 'not_found'
 o['economic_attempt']={k:v for k,v in result.items() if k!='pages'}
 return result

def economic_xml(raw):
 """Read explicit economic field names only. Unknown schemas fall back to HTML.
 XML decimal dot is canonical; a single dot followed by three digits is ambiguous
 and is not accepted unless the value is explicitly formatted with a decimal comma.
 """
 empty={'budget_net':None,'budget_gross':None,'estimated_value':None}
 if re.search(br'<!\s*(?:DOCTYPE|ENTITY)',raw if isinstance(raw,bytes) else raw.encode(),re.I):return empty
 try:root=ET.fromstring(raw)
 except (ET.ParseError,ValueError):return empty
 aliases={
  'budget_net':('presupuestodelcontratosiniva','presupuestocontratosiniva','presupuestosiniva','presupuestolicitacionsiniva','presupuestodelicitacionsiniva','presupuestobasedelicitacionsiniva','preciolicitacionivaexcluido'),
  'budget_gross':('presupuestodelcontratoconiva','presupuestocontratoconiva','presupuestoconiva','presupuestolicitacionconiva','presupuestodelicitacionconiva'),
  'estimated_value':('valorestimado','valorestimadodelcontrato')}
 def key(s):return re.sub(r'[^a-z0-9]','',norm(s.rsplit('}',1)[-1])).removeprefix('contratacion')
 def money(s):
  s=s.strip().replace('€','').strip()
  if re.fullmatch(r'(?:\d{1,3}(?:[. ]\d{3})+|\d+),\d{1,2}',s):s=s.replace('.','').replace(' ','').replace(',','.')
  elif not re.fullmatch(r'\d+(?:\.\d{1,2})?',s):return None
  return cn.amount(s)
 collected={k:[] for k in aliases}
 for e in root.iter():
  names=[key(e.tag)]+[key(v) for k,v in e.attrib.items() if key(k) in ('name','nombre','id','key','label','campo')]
  for k,options in aliases.items():
   if any(n in options for n in names):
    value=(e.text or '').strip() or next((v for a,v in e.attrib.items() if key(a) in ('value','valor')), '') or next(((c.text or '').strip() for c in e if key(c.tag) in ('value','valor')), '')
    v=money(value)
    if v is not None:collected[k].append(v)
 return {k:vs[0] if vs and len(set(vs))==1 else None for k,vs in collected.items()}

def regional_economic(content):
 from types import SimpleNamespace
 n=norm(' '.join(content.words))
 n=re.sub(r'valor estimado iva excluido incluyendo todas sus prorrogas u opciones','valor estimado',n)
 n=re.sub(r'orzamento (?:base )?(?:de licitacion|do contrato) (?:sen|excluido) ive','presupuesto del contrato sin iva',n)
 n=re.sub(r'orzamento (?:base )?(?:de licitacion|do contrato) (?:con|incluido) ive','presupuesto del contrato con iva',n)
 return economic_meta(SimpleNamespace(words=[n]))

def submission_window(content):
 """Explicit labelled offer dates only. Never use contract execution dates."""
 n=re.sub(r'\s+',' ',norm(' '.join(content.words))).strip()
 label=r'(?:plazo|prazo) (?:de )?presentacion (?:de )?(?:solicitudes de participacion u ofertas|solicitudes de participacion|ofertas|propostas|propuestas)'
 datepat=r'(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4}-\d{2}-\d{2})'
 hourpat=r'(\d{1,2}:\d{2}(?::\d{2})?)'
 def parse_date(s):
  for fmt in ('%d/%m/%Y','%d-%m-%Y','%Y-%m-%d'):
   try:return dt.datetime.strptime(s,fmt).date().isoformat()
   except ValueError:pass
 def parse_hour(s):
  if not s:return ''
  try:return dt.time.fromisoformat(s.zfill(5)).isoformat(timespec='minutes')
  except ValueError:return ''
 def range_matches(prefix):
  pat=prefix+label+r'\s*[:.]?\s*(?:del|desde|do)\s+'+datepat+r'(?:\s+(?:a las|as)?\s*'+hourpat+r')?\s+(?:al|hasta|ao|ata)\s+'+datepat+r'(?:\s+(?:a las|as)?\s*'+hourpat+r')?'
  return [(parse_date(m[1]),parse_hour(m[2]),parse_date(m[3]),parse_hour(m[4])) for m in re.finditer(pat,n)]
 matches=range_matches(r'(?:nuevo|novo) ') or range_matches(r'(?<!nuevo )(?<!novo )')
 if not matches:
  pat=r'(?:fecha limite (?:de )?presentacion(?: de ofertas)?|data limite (?:de )?presentacion(?: de ofertas)?|'+label+r')\s*[:.]?\s*'+datepat+r'(?:\s+(?:a las|as)?\s*'+hourpat+r')?'
  matches=[(None,'',parse_date(m[1]),parse_hour(m[2])) for m in re.finditer(pat,n)]
 matches=list(dict.fromkeys(v for v in matches if v[2]))
 if len(matches)!=1:return None,'',None,''
 return matches[0]

def window_started(day,hour):
 if not day:return True
 if day!=now().date().isoformat():return day<now().date().isoformat()
 if not hour:return True
 try:return dt.datetime.fromisoformat(day+'T'+hour).replace(tzinfo=MADRID)<=now()
 except ValueError:return False

def detail_meta(content,region_name):
 s=' '.join(content.words);n=norm(s)
 # Only explicit submission deadline labels; don't use arbitrary dates or execution period.
 pat=r'(?:nuevo\s+)?plazo\s+(?:de\s+)?presentaci[oó]n\s+(?:de\s+)?(?:solicitudes\s+de\s+participaci[oó]n\s+u\s+ofertas|ofertas|propuestas)(?:\s*[:.]?\s*)del\s+\d{2}/\d{2}/\d{4}\s+a\s+las\s+\d{2}:\d{2}\s+al\s+(\d{2}/\d{2}/\d{4})\s+a\s+las\s+(\d{2}:\d{2})'
 m=re.search(pat,s,re.I)
 if not m:m=re.search(r'(?:fecha\s+l[ií]mite\s+(?:de\s+)?presentaci[oó]n(?:\s+de\s+ofertas(?:\s+o\s+solicitudes\s+de\s+participaci[oó]n)?)?|plazo\s+(?:de\s+)?presentaci[oó]n\s+de\s+ofertas|prazo\s+(?:de\s+)?presentaci[oó]n\s+de\s+ofertas)\s*:?\s*(\d{2}/\d{2}/\d{4})(?:\s+(?:a las\s+)?(\d{2}:\d{2}))?',s,re.I)
 d=cn.date(m[1]) if m else None;hour=(m[2] or '') if m else ''
 start=sh=None
 if region_name in ('Navarra','Galicia'):
  start,sh,d,hour=submission_window(content)
 bad=bool(re.search(r'(?:estado(?: de la tramitacion)?\s*:\s*(?:cancelad|suspendid|adjudicad|formalizad|desiert)|anuncio\s+cancelado\s*[:.]|plazo\s+finalizado)',n))
 org=re.search(r'(?:Órgano de contratación|Poder adjudicador|Convocante)\s*:\s*(.*?)(?=\s+(?:¿El órgano|Modalidad|Tipo de contrato|Entidad impulsora|Órgano de contratación)\s*[:?]|$)',s,re.I)
 price=re.search(r'(?:Precio licitación IVA excluido|Presupuesto del contrato sin IVA|Presupuesto de licitación sin IVA)\s*:\s*([\d.,]+)',s,re.I)
 cpv=' '.join(re.findall(r'\b\d{8}\b',s))[:1000]
 codes=re.findall(r'\bES\d{2,3}\b',s)
 reg=north_only(codes) if codes else region_name
 open_signal=bool(re.search(r'(?:estado(?: de la tramitacion)?\s*:?\s*(?:abierto|en plazo)|en prazo de presentacion de ofertas)',n)) or (region_name=='Navarra' and bool(d) and not bad and window_started(start,sh))
 return d,hour,not bad and open_signal,org[1][:220] if org else '',economic_meta(content)['budget_net'],cpv,reg

def nav_portal(fetch, search=None, check=None):
 out=[];issues=[];seen=set();count=0;pages=0;check=check or (lambda:None)
 links=[];search_completed=False
 if search:
  try:
   listings=search()
   if isinstance(listings,tuple):listings,search_issues=listings;issues.extend(search_issues)
   pages+=len(listings);search_completed=bool(listings)
   for page in listings:links.extend(html(page).links)
  except Exception as exc:issues.append('Buscador de plazos abiertos: '+str(exc))
 if not search_completed:
  p=html(fetch(NAV_LIST,'text/html'));pages+=1;links=p.links
  issues.append('Solo listado de últimas publicaciones; cobertura de abiertos no acreditada.')
 for href,title in links:
  url=u.urljoin(NAV_LIST,href);v=u.urlsplit(url)
  if v.hostname!='hacienda.navarra.es' or not v.path.lower().endswith('/mtoanunciosmodalidad.aspx') or not title or url in seen:continue
  seen.add(url);count+=1
  try:
   check();doc=html(fetch(url,'text/html'));d,h,ok,org,val,cpv,reg=detail_meta(doc,'Navarra');uid=u.parse_qs(v.query).get('Cod',u.parse_qs(v.query).get('cod',[url]))[0]
   o=make(title,org,reg,uid,url,'Navarra portal oficial','Anuncio con plazo publicado' if d and ok else 'Estado pendiente o cerrado',d,h,val,cpv,opened=ok)
   if o:
    value,meta=cn.select_economic(regional_economic(doc),url)
    if meta is not None:o['amount']=value;o['economic']=meta
    exp=re.search(r'\b(?:Expediente|N[uú]mero de expediente)\s*:\s*([^\s]+)', ' '.join(doc.words),re.I)
    if exp:o['expediente']=exp[1]
    o['acquisition']='web_live';out.append(o)
  except InterruptedError:issues.append('Cancelación solicitada');break
  except Exception as e:issues.append(f'{url}: {e}')
 return {'pages':pages,'listing_pages':pages,'detail_pages':count,'scanned':len(seen),'active':sum(o['kind']=='Licitación' for o in out),'issues':issues},out

def regional_rss(fetch,url,reg,label,economic_browser=None,check=None):
 out=[];issues=[];checked=0
 try:root=ET.fromstring(fetch(url,'application/rss+xml'))
 except Exception as exc:
  if reg!='Galicia' or url not in GAL_OPEN_DATA or isinstance(exc,InterruptedError):raise
  issues.append(f'RSS inicial: {exc}; se utiliza el catálogo de datos abiertos de Xunta.')
  root=ET.fromstring(fetch(GAL_OPEN_DATA[url],'application/rss+xml'))
 entries=children(root,'item')
 economic_checked=economic_found=economic_pending=extra_pages=0;exhausted=False;blocked=False
 check=check or (lambda:None)
 for e in (entries if reg=='Galicia' else entries[:100]):
  title=first(e,'title');href=first(e,'link');desc=first(e,'description');uid=first(e,'guid') or href
  v=u.urlsplit(href);allowed=('euskadi.eus','euskadi.net') if reg=='Euskadi' else ('contratosdegalicia.gal','xunta.gal')
  if v.scheme!='https' or not any(v.hostname==x or (v.hostname or '').endswith('.'+x) for x in allowed):continue
  d=h='';ok=False;org='';val=None;cpv='';r=reg;doc=None
  rss_economic=None
  if reg=='Galicia':
   description=html(desc);start,sh,d,h=submission_window(description)
   n=norm(' '.join(description.words));closed=bool(re.search(r'(?:estado|situacion)\s*:?\s*(?:adjudicad|formalizad|cancelad|desiert|suspendid|pechad)',n))
   ok=not closed and window_started(start,sh) and (bool(re.search(r'(?:en|aberto o) prazo de presentacion|en plazo de presentacion',n)) or (url==GAL_DEADLINE and bool(d)))
   org=first(e,'contractingAuthority') or first(e,'organismo') or first(e,'organoContratacion')
   rss_economic=regional_economic(description)
   val,_=cn.select_economic(rss_economic,href)
  if not exhausted and not blocked and (reg in ('Euskadi','Galicia')):
   try:
    check();checked+=1;doc=html(fetch(href,'text/html'));dd,hh,oo,og,vv,cc,rr=detail_meta(doc,reg)
    if reg=='Euskadi':d,h,ok,org,val,cpv,r=dd,hh,oo,og,vv,cc,rr
    else:
     if dd:d,h,ok=dd,hh,oo
     org,val,cpv,r=og or org,vv if vv is not None else val,cc or cpv,rr
   except InterruptedError:raise
   except Exception as exc:
    issues.append(f'{href}: {exc}')
    if reg=='Galicia' and 'robots.txt' in str(exc):blocked=True;issues.append('Detalle bloqueado por robots.txt; se conservan referencias RSS para cruce con PLACSP.')
    if isinstance(exc,TimeoutError) and 'Límite de tiempo de la fuente' in str(exc):exhausted=True
  if not d:
   d=cn.date(first(e,'submissionDeadline') or first(e,'fechaLimitePresentacion') or first(e,'EndDate'))
   h=first(e,'EndTime') or h
   status=norm(first(e,'ContractFolderStatusCode') or first(e,'estado'))
   ok=ok or status in ('pub','abierto','abierta','en plazo','abierto / plazo de presentacion')
  if reg=='Galicia':
   status=norm(first(e,'ContractFolderStatusCode') or first(e,'estado'))
   if status in ('adj','res','ev','anul','formalizado','adjudicado','cancelado','suspendido','desierto'):ok=False
   elif d and (status in ('pub','abierto','abierta','en plazo','aberto','en prazo') or url==GAL_DEADLINE) and not closed:ok=window_started(start,sh)
  o=make(title,org,r,uid,href,label,'Plazo publicado' if d and ok else 'Anuncio RSS; vigencia por verificar',d,h,val,cpv,description=re.sub('<[^>]+>',' ',desc)[:600],opened=ok)
  if o:
   exp=first(e,'ContractFolderID') or first(e,'expediente')
   if exp:o['expediente']=exp
   if reg=='Galicia' and rss_economic:
    value,meta=cn.select_economic(rss_economic,href)
    if meta is not None:o['amount']=value;o['economic']=meta
   if doc is not None:
    value,meta=cn.select_economic(regional_economic(doc) if reg=='Galicia' else economic_meta(doc),href)
    if meta is not None:o['amount']=value;o['economic']=meta
    exp=re.search(r'\bExpediente\s*:\s*([^\s]+)', ' '.join(doc.words),re.I)
    if exp:o['expediente']=exp[1]
   if reg=='Euskadi':
    from . import tender_policy
    if tender_policy.evaluate(o)['status'] in ('admitida','revision') and not all((o.get('economic') or {}).get(k) is not None for k,_ in cn.ECONOMIC_FIELDS):
     if exhausted:economic_pending+=1
     else:
      economic_checked+=1;result=enrich_euskadi_economics(o,fetch,economic_browser,initial={href:doc} if doc is not None else {},check=check)
      extra_pages+=result['pages'];economic_found+=int(o.get('amount') is not None)
      if result.get('timeout'):exhausted=True
      if result['status']!='ok':issues.extend(result['issues'] or [f'{href}: extracción económica {result["status"]}'])
   o['acquisition']='web_live';out.append(o)
 if economic_pending:issues.append(f'{economic_pending} expedientes pendientes de consulta económica por tiempo de fuente.')
 return {'pages':1,'listing_pages':1,'detail_pages':checked+extra_pages,'scanned':len(entries),'active':sum(o['kind']=='Licitación' for o in out),'issues':issues,'economic_checked':economic_checked,'economic_found':economic_found,'economic_pending':economic_pending},out

def values(v):
 if isinstance(v,list):return [x for i in v for x in values(i)]
 if isinstance(v,dict):return [x for i in v.values() for x in values(i)]
 return [str(v)] if v is not None else []
def ted_post(body):
 req=urllib.request.Request(TED,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'DelatamAcademicPoC/2.5'},method='POST')
 with urllib.request.urlopen(req,timeout=20) as res:return json.loads(res.read(12_000_000))
def ted(post=ted_post,start=1):
 out=[];count=0;pages=0;issues=[];p=int(start or 1);seen=set();next_page=None
 # Official active scope plus competition notices and exact regional performance codes.
 fields=['publication-number','notice-title','buyer-name','place-of-performance','notice-type','deadline-receipt-tender-date-lot','classification-cpv','publication-date']
 query='place-of-performance IN ('+' '.join(NUTS)+') AND notice-type IN (cn-standard cn-social cn-desg)'
 while True:
  try:r=post({'query':query,'fields':fields,'page':p,'limit':100,'scope':'ACTIVE','paginationMode':'PAGE_NUMBER','checkQuerySyntax':False})
  except Exception as e:
   if not pages:raise
   issues.append(str(e));next_page=p;break
  rows=r.get('notices');
  if not isinstance(rows,list):raise ValueError('Respuesta TED sin notices')
  signature=tuple(str(x.get('publication-number')) for x in rows)
  if signature and signature in seen:issues.append('TED devolvió una página repetida');break
  seen.add(signature);pages+=1;count+=len(rows)
  for x in rows:
   reg=north_only(values(x.get('place-of-performance')));uid=next(iter(values(x.get('publication-number'))),'');title=x.get('notice-title');title=title.get('spa') or title.get('es') or title if isinstance(title,dict) else title;title=next(iter(values(title)),'');org=next(iter(values(x.get('buyer-name'))),'');ds=[cn.date(v) for v in values(x.get('deadline-receipt-tender-date-lot'))];ds=sorted(set(d for d in ds if d));d=ds[0] if len(ds)==1 else None
   typ=next(iter(values(x.get('notice-type'))),'');cpv=' '.join(values(x.get('classification-cpv')));published=next(iter(values(x.get('publication-date'))),'')
   if not re.fullmatch(r'\d{1,8}-\d{4}',uid):continue
   # TED active scope isn't by itself proof of a still-valid national notice; require deadline and competition type.
   o=make(title,org,reg,uid,'https://ted.europa.eu/es/notice/-/detail/'+uid,'TED UE',typ,d,value=None,cpv=cpv,opened=typ in ('cn-standard','cn-social','cn-desg'),updated=published)
   if o:out.append(o)
  if len(rows)<100 or isinstance(r.get('totalNoticeCount'),int) and p*100>=r['totalNoticeCount']:break
  p+=1
 return {'pages':pages,'scanned':count,'active':sum(o['kind']=='Licitación' for o in out),'issues':issues,'next':next_page,'bounded':bool(next_page)},out
