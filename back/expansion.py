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
 cutoff=(now().date()-dt.timedelta(days=int(os.getenv('DELATAM_LOOKBACK_DAYS','120')))).isoformat()
 while page and len(visited)<max_pages:
  if page in visited:break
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
   if not reg:continue
   north+=1
   title=first(pp,'Name') or first(e,'title');orgs=children(e,'LocatedContractingParty');org=first(orgs[0],'Name') if orgs else ''
   # Prefer PartyName over names of parent authority or address.
   if orgs:
    pn=children(orgs[0],'PartyName');org=first(pn[0],'Name') if pn else org
   status=first(e,'ContractFolderStatusCode');terms=children(e,'TenderSubmissionDeadlinePeriod');d=first(terms[0],'EndDate') if terms else '';hour=first(terms[0],'EndTime') if terms else ''
   link=next((x.get('href','') for x in e if local(x)=='link' and x.get('rel','alternate')=='alternate'),'');link=link.replace('http://contrataciondelestado.es/','https://contrataciondelestado.es/').replace('http://contrataciondelsectorpublico.gob.es/','https://contrataciondelsectorpublico.gob.es/')
   cpv=' '.join(x.text.strip() for x in children(pp,'ItemClassificationCode') if x.text)
   # Actual tender budget (not estimated overall value incl. options).
   val=cn.amount(first(pp,'TaxExclusiveAmount'))
   exp=first(e,'ContractFolderID');opened=norm(status) in ('pub','abierto','publicado','publicada','en plazo')
   # Preserve newest notice even if it is now closed; do not resurrect older open notices.
   key=uid or (org+'|'+exp if exp and org else link)
   if not key:continue
   if key in latest and latest[key][0]>=updated:continue
   o=make(title,org,reg,key,link,label,status,d,hour,val,cpv,opened=opened,updated=updated,expediente=exp)
   if o:
    o['regions']=list(dict.fromkeys(region(c) for c in codes if region(c)));o['document_links']=list(dict.fromkeys(x.text.strip() for x in children(e,'URI') if x.text and x.text.strip().startswith('https://')))[:40]
   latest[key]=(updated,o)
  dates=[d for d in dates if re.fullmatch(r'\d{4}-\d{2}-\d{2}',d)];oldest=min(dates) if dates else oldest
  nxt=next((x.get('href','') for x in root if local(x)=='link' and (x.get('rel')=='next' or x.get('ref')=='next')),None)
  page=u.urljoin(page,nxt) if nxt else None
  if page and page.startswith('http://'):page='https://'+page[7:]
  if oldest and oldest<cutoff:page=None
 out=[o for _,o in latest.values() if o]
 return {'pages':len(visited),'scanned':scanned,'north':north,'selected':len(out),'active':sum(o['kind']=='Licitación' for o in out),'oldest':oldest,'next':page,'issues':issues,'bounded':bool(page)},out

class HTML(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.words=[];self.href=None;self.anchor=[];self.skip=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag in ('script','style'):self.skip+=1
  if tag=='a':self.href=a.get('href');self.anchor=[]
 def handle_endtag(self,tag):
  if tag in ('script','style') and self.skip:self.skip-=1
  if tag=='a' and self.href:self.links.append((self.href,' '.join(self.anchor).strip()));self.href=None
 def handle_data(self,s):
  if not self.skip and s.strip():self.words.append(s.strip());self.anchor.append(s.strip()) if self.href else None

def html(raw):
 p=HTML();p.feed(raw.decode('utf-8','replace') if isinstance(raw,bytes) else raw);return p

def detail_meta(content,region_name):
 s=' '.join(content.words);n=norm(s)
 # Only explicit submission deadline labels; don't use arbitrary dates or execution period.
 pat=r'(?:nuevo\s+)?plazo\s+(?:de\s+)?presentaci[oó]n\s+(?:de\s+)?(?:solicitudes\s+de\s+participaci[oó]n\s+u\s+ofertas|ofertas|propuestas)(?:\s*[:.]?\s*)del\s+\d{2}/\d{2}/\d{4}\s+a\s+las\s+\d{2}:\d{2}\s+al\s+(\d{2}/\d{2}/\d{4})\s+a\s+las\s+(\d{2}:\d{2})'
 m=re.search(pat,s,re.I)
 if not m:m=re.search(r'(?:fecha\s+l[ií]mite\s+(?:de\s+)?presentaci[oó]n(?:\s+de\s+ofertas(?:\s+o\s+solicitudes\s+de\s+participaci[oó]n)?)?|plazo\s+(?:de\s+)?presentaci[oó]n\s+de\s+ofertas|prazo\s+(?:de\s+)?presentaci[oó]n\s+de\s+ofertas)\s*:?\s*(\d{2}/\d{2}/\d{4})(?:\s+(?:a las\s+)?(\d{2}:\d{2}))?',s,re.I)
 d=cn.date(m[1]) if m else None;hour=(m[2] or '') if m else ''
 bad=bool(re.search(r'(?:estado(?: de la tramitacion)?\s*:\s*(?:cancelad|suspendid|adjudicad|formalizad|desiert)|anuncio\s+cancelado\s*[:.]|plazo\s+finalizado)',n))
 org=re.search(r'(?:Órgano de contratación|Poder adjudicador|Convocante)\s*:\s*(.*?)(?=\s+(?:¿El órgano|Modalidad|Tipo de contrato|Entidad impulsora|Órgano de contratación)\s*[:?]|$)',s,re.I)
 price=re.search(r'(?:Precio licitación IVA excluido|Presupuesto del contrato sin IVA|Presupuesto de licitación sin IVA)\s*:\s*([\d.,]+)',s,re.I)
 cpv=' '.join(re.findall(r'\b\d{8}\b',s))[:1000]
 codes=re.findall(r'\bES\d{2,3}\b',s)
 reg=north_only(codes) if codes else region_name
 open_signal=bool(re.search(r'(?:estado(?: de la tramitacion)?\s*:?\s*(?:abierto|en plazo)|en prazo de presentacion de ofertas)',n)) or (region_name=='Navarra' and bool(m) and not bad)
 return d,hour,not bad and open_signal,org[1][:220] if org else '',cn.amount(price[1].replace('.','') if price and ',' not in price[1] else price[1]) if price else None,cpv,reg

def nav_portal(fetch):
 p=html(fetch(NAV_LIST,'text/html'));out=[];issues=[];seen=set();count=0
 for href,title in p.links:
  url=u.urljoin(NAV_LIST,href);v=u.urlsplit(url)
  if v.hostname!='hacienda.navarra.es' or not v.path.lower().endswith('/mtoanunciosmodalidad.aspx') or not title or url in seen:continue
  seen.add(url)
  if count>=35:break
  count+=1
  try:
   doc=html(fetch(url,'text/html'));d,h,ok,org,val,cpv,reg=detail_meta(doc,'Navarra');uid=u.parse_qs(v.query).get('Cod',u.parse_qs(v.query).get('cod',[url]))[0]
   o=make(title,org,reg,uid,url,'Navarra portal oficial','Anuncio con plazo publicado' if d and ok else 'Estado pendiente o cerrado',d,h,val,cpv,opened=ok and bool(d))
   if o:o['acquisition']='web_live';out.append(o)
  except Exception as e:issues.append(str(e))
 return {'pages':1+count,'scanned':len(seen),'active':sum(o['kind']=='Licitación' for o in out),'issues':issues},out

def regional_rss(fetch,url,reg,label):
 root=ET.fromstring(fetch(url,'application/rss+xml'));out=[];issues=[];checked=0;entries=children(root,'item')
 for e in entries[:100]:
  title=first(e,'title');href=first(e,'link');desc=first(e,'description');uid=first(e,'guid') or href
  v=u.urlsplit(href);allowed=('euskadi.eus','euskadi.net') if reg=='Euskadi' else ('contratosdegalicia.gal','xunta.gal')
  if v.scheme!='https' or not any(v.hostname==x or (v.hostname or '').endswith('.'+x) for x in allowed):continue
  d=h='';ok=False;org='';val=None;cpv='';r=reg
  if checked<35:
   checked+=1
   try:d,h,ok,org,val,cpv,r=detail_meta(html(fetch(href,'text/html')),reg)
   except Exception as ex:issues.append(str(ex))
  o=make(title,org,r,uid,href,label,'Plazo publicado' if d and ok else 'Anuncio RSS; vigencia por verificar',d,h,val,cpv,description=re.sub('<[^>]+>',' ',desc)[:600],opened=ok and bool(d))
  if o:o['acquisition']='web_live';out.append(o)
 return {'pages':1+checked,'scanned':len(entries),'active':sum(o['kind']=='Licitación' for o in out),'issues':issues},out

def values(v):
 if isinstance(v,list):return [x for i in v for x in values(i)]
 if isinstance(v,dict):return [x for i in v.values() for x in values(i)]
 return [str(v)] if v is not None else []
def ted_post(body):
 req=urllib.request.Request(TED,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'DelatamAcademicPoC/2.5'},method='POST')
 with urllib.request.urlopen(req,timeout=20) as res:return json.loads(res.read(12_000_000))
def ted(post=ted_post):
 out=[];count=0;pages=0;issues=[]
 # Official active scope plus competition notices and exact regional performance codes.
 fields=['publication-number','notice-title','buyer-name','place-of-performance','notice-type','deadline-receipt-tender-date-lot','classification-cpv','publication-date']
 query='place-of-performance IN ('+' '.join(NUTS)+') AND notice-type IN (cn-standard cn-social cn-desg)'
 for p in range(1,11):
  try:r=post({'query':query,'fields':fields,'page':p,'limit':100,'scope':'ACTIVE','paginationMode':'PAGE_NUMBER','checkQuerySyntax':False})
  except Exception as e:
   if not pages:raise
   issues.append(str(e));break
  rows=r.get('notices');
  if not isinstance(rows,list):raise ValueError('Respuesta TED sin notices')
  pages+=1;count+=len(rows)
  for x in rows:
   reg=north_only(values(x.get('place-of-performance')));uid=next(iter(values(x.get('publication-number'))),'');title=x.get('notice-title');title=title.get('spa') or title.get('es') or title if isinstance(title,dict) else title;title=next(iter(values(title)),'');org=next(iter(values(x.get('buyer-name'))),'');ds=[cn.date(v) for v in values(x.get('deadline-receipt-tender-date-lot'))];ds=sorted(set(d for d in ds if d));d=ds[0] if len(ds)==1 else None
   typ=next(iter(values(x.get('notice-type'))),'');cpv=' '.join(values(x.get('classification-cpv')));published=next(iter(values(x.get('publication-date'))),'')
   if not re.fullmatch(r'\d{1,8}-\d{4}',uid):continue
   # TED active scope isn't by itself proof of a still-valid national notice; require deadline and competition type.
   o=make(title,org,reg,uid,'https://ted.europa.eu/es/notice/-/detail/'+uid,'TED UE',typ,d,value=None,cpv=cpv,opened=typ in ('cn-standard','cn-social','cn-desg'),updated=published)
   if o:out.append(o)
  if len(rows)<100:break
 return {'pages':pages,'scanned':count,'active':sum(o['kind']=='Licitación' for o in out),'issues':issues},out
