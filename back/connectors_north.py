"""Bounded read-only connectors; no credentials; uncertain data remain signals, not open tenders."""
import os,json,hashlib,datetime as dt,re,urllib.parse,xml.etree.ElementTree as ET
from .north import region, NUTS, norm
from . import sector_policy
DOC='https://opendata.euskadi.eus/webopd00-apicontract/es/?api=procurements'
BASE=os.getenv('EUSKADI_PROCUREMENTS_BASE','https://api.euskadi.eus/procurements').rstrip('/')
NAV='https://datosabiertos.navarra.es/es/api/3/action/datastore_search?resource_id=dda1af7c-0dcd-4992-9852-ded6b1e7625d&limit=100'
CYL='https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-ordinarios/records?limit=100'
GAL='https://abertos.xunta.gal/es/catalogo/administracion-publica/-/dataset/0288/ultimos-dias-presentacion-ofertas-plataforma/101/acceso-los-datos.rss'
EUS_JSON='https://opendata.euskadi.eus/contenidos/ds_contrataciones/ultimas_contrataciones_admin/opendata/contratos.json'
PLACSP='https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom'
AGG='https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_1044/PlataformasAgregadasSinMenores.atom'
TECH=['consultor','software','digital','informatic','tecnolog','datos','ciber','inteligencia artificial','automat','sistema','estrateg','innovacion','interoperab','analit','desarrollo','transformacion','gestion','cloud','sap','planificacion','telemedicina','aplicacion','asistencia tecnica','estudio','oficina tecnica']
def text(v):
 if isinstance(v,str):return v.strip()
 if isinstance(v,dict):return text(v.get('es') or v.get('spa') or v.get('nameEs') or v.get('name') or '')
 if isinstance(v,(int,float)):return str(v)
 return ''
def pick(row,*keys):
 d={norm(k).replace('_','').replace('-',''):v for k,v in row.items()}
 for k in keys:
  v=d.get(norm(k).replace('_','').replace('-',''));s=text(v)
  if s:return s
 return ''
def date(v):
 for f in ('%Y-%m-%d','%d/%m/%Y','%d-%m-%Y'):
  try:return dt.datetime.strptime(v[:10],f).date().isoformat()
  except (ValueError,TypeError):pass
 return None
def amount(v):
 try:
  s=str(v).strip().replace('€','').replace(' ','');s=s.replace('.','').replace(',','.') if ',' in s else s
  n=float(s);return n if 0<=n<1e12 else None
 except (ValueError,TypeError):return None
def relevant(t):return any(k in norm(t) for k in TECH)
def make(title,org,reg,uid,url,source,status='',deadline=None,value=None,description='',kind=None):
 if not title or not reg:return None
 deadline_raw=deadline or '';deadline=date(deadline_raw);st=re.sub(r'[^a-z0-9]+',' ',norm(status)).strip()
 # Only confirmed opening status and known future deadline can enter the active ranking.
 opened=st in {'pub','publicada','publicado','abierta','abierto','en plazo','en plazo de presentacion de ofertas','abierto plazo de presentacion','open','published','licitacion abierta','abierto plazo de presentacion de ofertas','abierto plazo de presentacion de solicitudes','abierto plazo de presentacion','en plazo de presentacion'}
 kind=kind or ('Licitación' if opened and deadline and deadline>=dt.date.today().isoformat() else 'Referencia')
 skills=[]; t=norm(title+' '+description)
 for skill,terms in {'datos':['datos','analit'],'ia':['inteligencia artificial','machine learning'],'ciberseguridad':['ciber','seguridad'],'procesos':['gestion','procedimiento','automat'],'integración':['sistema','interoperab'],'desarrollo':['software','desarrollo','aplicacion'],'estrategia':['estrateg','planificacion'],'cloud':['cloud','nube']}.items():
  if any(k in t for k in terms):skills.append(skill)
 return sector_policy.annotate(dict(id='N-'+hashlib.sha256((source+'|'+uid).encode()).hexdigest()[:20],title=title,org=org or source,region=reg,kind=kind,sector=sector_policy.UNKNOWN,description=(description+' · Estado publicado: '+(status or 'no determinado')).strip(),skills=skills or ['gestión'],requirements=[],amount=value,deadline=deadline,url=url,origin='Público',gate='Pendiente',weeks=None,updated=dt.date.today().isoformat(),requirement_origin='Requisitos no verificados; rastrear documentación pública',source=source,source_id=uid,source_status=status,deadline_time=(re.search(r'[T ](\d{2}:\d{2}(?::\d{2})?)',deadline_raw).group(1) if re.search(r'[T ](\d{2}:\d{2}(?::\d{2})?)',deadline_raw) else None),opening_confirmed=opened,relevance='Potencial' if relevant(title+' '+description) else 'Por evaluar'))

def attachment_links(row):
 # Preserve only explicit links in document/attachment fields, never infer paths from filenames.
 found=[]
 def walk(x,context=False):
  if isinstance(x,dict):
   for k,v in x.items():walk(v,context or bool(re.search(r'document|attachment|fichero|pliego|anexo|adjunt|noticeurl|publicationurl|download',norm(k))))
  elif isinstance(x,list):
   for v in x:walk(v,context)
  elif isinstance(x,str) and x.startswith(('https://','http://')) and (context or re.search(r'\.(pdf|zip)(?:$|[?#])',x,re.I)):
   if x not in found:found.append(x)
 walk(row);return found[:40]
def records(obj):
 if isinstance(obj,list):return [x for x in obj if isinstance(x,dict)]
 if isinstance(obj,dict):
  for k in ('records','results','items','data','content','contracts','contractingNotices','companies','contractingAuthorities','result','contratos','contrataciones','notices','contracting-notices','_embedded','documentos','documents','anuncios'):
   if k in obj:
    found=records(obj[k]);
    if found:return found
 return []
def euskadi(fetch,group,start=None,max_pages=25):
 # Swagger UI is client-rendered. Endpoint routes configurable until verified on live network.
 suffix={'Companies':'companies','Contracting Authorities':'contracting-authorities','Contracting Notices':'contracting-notices','Contracts':'contracts'}[group]
 url=os.getenv('EUSKADI_'+suffix.upper().replace('-','_')+'_URL',BASE+'/'+suffix)
 page=start or url;rr=[];pages=0;issues=[];seen=set();raw=None;last=None
 # Follow explicitly advertised links only; do not guess undocumented page parameters.
 def next_link(obj):
  if not isinstance(obj,dict):return None
  for value in (obj.get('next'),obj.get('nextPage'),(obj.get('_links') or {}).get('next') if isinstance(obj.get('_links'),dict) else None,(obj.get('links') or {}).get('next') if isinstance(obj.get('links'),dict) else None):
   if isinstance(value,dict):value=value.get('href') or value.get('url')
   if isinstance(value,str) and value:return value
  for value in obj.get('links',[]) if isinstance(obj.get('links'),list) else []:
   if isinstance(value,dict) and value.get('rel')=='next':return value.get('href') or value.get('url')
  return None
 while page and pages<max_pages:
  target=urllib.parse.urlsplit(page);base=urllib.parse.urlsplit(url)
  if target.scheme!='https' or target.netloc!=base.netloc or target.path!=base.path or target.username or target.password:
   issues.append('Paginación REST fuera del endpoint autorizado');page=None;break
  if page in seen:issues.append('Paginación REST repetida');page=None;break
  try:raw=json.loads(fetch(page))
  except Exception as exc:
   issues.append(str(exc));break
  chunk=records(raw);pages+=1;seen.add(page)
  if last is not None and chunk and chunk==last:issues.append('Paginación REST devuelve la misma colección');page=None;break
  rr.extend(chunk);last=chunk
  if group in ('Companies','Contracting Authorities'):break
  nxt=next_link(raw)
  if not nxt:
   if chunk:issues.append('Sin enlace next explícito; cobertura REST no acreditada.')
   page=None;break
  page=urllib.parse.urljoin(page,nxt)
 if group in ('Companies','Contracting Authorities'):return {'endpoint':url,'records':len(rr),'note':'Registro de entidades; no equivale a participación ni se importa como oportunidad'},[]
 out=[]
 for row in rr:
  title=pick(row,'titleEs','title','objectEs','object','contractObjectEs','contractObject','descriptionEs','description','objeto','titulo','nombre')
  org=pick(row,'contractingAuthorityNameEs','contractingAuthority','contractingBody','organismo','poderAdjudicador');uid=pick(row,'id','contractId','contractingNoticeId','expediente','fileNumber','reference','numeroExpediente','idExpediente')
  href=pick(row,'url','link','urlEs','publicationUrl','urlAnuncio','enlace','urlFicha','urlDetalle');href=href if href.startswith('https://') else DOC
  if not uid:uid=title+'|'+org
  location=pick(row,'nuts','nutsCode','countrySubentityCode','codigoNUTS','placeOfPerformance','lugarEjecucion');reg=region(location) if location else 'Euskadi'
  if reg!='Euskadi':continue
  o=make(title,org,reg,uid,href,'KontratazioA '+group,pick(row,'status','statusEs','estado','estadoTramitacion','contractingNoticeStatus','statusCode'),pick(row,'submissionDeadline','deadline','fechaLimite','fechaLimitePresentacion','tenderSubmissionDeadline'),amount(pick(row,'budget','estimatedValue','presupuesto','importe')),kind='Referencia' if group=='Contracts' else None)
  if o:
   fields={'budget_gross':amount(pick(row,'budgetWithTax','budgetGross','presupuestoConIVA')),'budget_net':amount(pick(row,'budgetWithoutTax','budgetNet','presupuestoSinIVA')),'estimated_value':amount(pick(row,'estimatedValue','valorEstimado'))}
   value,meta=select_economic(fields,href)
   if meta is not None:o['amount']=value;o['economic']=meta
   o['expediente']=pick(row,'expediente','fileNumber','numeroExpediente','idExpediente') or None
   o['source_urls']=euskadi_links(row,'friendlyUrl','physicalUrl','url','link','publicationUrl','urlAnuncio')
   if o['source_urls'] and href==DOC:o['url']=o['source_urls'][0]
   if group=='Contracts':o['opening_confirmed']=False
   o['document_links']=attachment_links(row);out.append(o)
 if not rr and raw and not issues:raise ValueError('Respuesta sin colección reconocida; revisar OpenAPI')
 if rr and not any(pick(x,'titleEs','title','objectEs','object','contractObjectEs','contractObject','descriptionEs','description','objeto','titulo','nombre') for x in rr):raise ValueError('Campos de anuncio no reconocidos; claves de ejemplo: '+', '.join(map(str,rr[0].keys()))[:400])
 return {'endpoint':url,'scanned':len(rr),'north':len(out),'pages':pages,'payload':{'records':rr},'bounded':bool(page or issues),'next':page,'issues':issues},out
def navarra(fetch):
 raw=json.loads(fetch(NAV));
 if not raw.get('success'):raise ValueError('CKAN no devolvió success')
 out=[]
 result=raw.get('result',{});rr=list(result.get('records',[]));total=result.get('total',len(rr));offset=len(rr);issues=[];pages=1
 while offset and offset<total:
  try:page=json.loads(fetch(NAV+'&offset='+str(offset)))
  except Exception as exc:issues.append(str(exc));break
  chunk=page.get('result',{}).get('records',[])
  if not page.get('success') or not chunk:issues.append('CKAN: bloque vacío o no válido antes del total');break
  if chunk==rr[-len(chunk):]:issues.append('CKAN repite el bloque; se detiene para evitar bucle');break
  rr.extend(chunk);offset+=len(chunk);pages+=1
 for r in rr:
  title=pick(r,'BreveDescripcion'); org=pick(r,'Organo','Entidad'); uid=pick(r,'_id')+'|'+title+'|'+pick(r,'FechaPublicacion'); code=pick(r,'codigoNUTS');place=pick(r,'LugarEjecucion');reg=region(code) or region(place)
  if not reg:continue # no inferred geography from the source alone
  href=pick(r,'url','enlace','urlLicitacion','enlacePublicacion');href=href if href.startswith(('https://','http://')) else 'https://datosabiertos.navarra.es/es/dataset/anuncios-licitaciones'
  status=pick(r,'Estado');deadline=pick(r,'FechaLimite','FechaFinPresentacion','PlazoPresentacion','FechaLimitePresentacion','FechaLimitePresentacionOfertas','FechaFinPresentacionOfertas');o=make(title,org,reg,uid,href,'Navarra CKAN',status,deadline,amount(pick(r,'PrecioLicitacion')),description='Lugar de ejecución: '+place+' · CPV: '+pick(r,'CPV'))
  if o:
   o['expediente']=pick(r,'Expediente','NumeroExpediente','CodigoExpediente') or None
   o['published']=date(pick(r,'FechaPublicacion'));o['publication_age_days']=(dt.date.today()-dt.date.fromisoformat(o['published'])).days if o['published'] else None
   o['deadline_verification']='published' if o.get('deadline') else 'pending' if o.get('opening_confirmed') else 'not_open'
   o['document_links']=attachment_links(r);out.append(o)
 return {'scanned':len(rr),'pages':pages,'active':sum(o['kind']=='Licitación' for o in out),'issues':issues+([f'{sum(o.get("opening_confirmed") and not o.get("deadline") for o in out)} referencias con apertura indicada pero sin plazo verificable.'] if any(o.get('opening_confirmed') and not o.get('deadline') for o in out) else []),'bounded':len(rr)<total},out
def cyl(fetch):
 raw=json.loads(fetch(CYL));out=[]
 for r in raw.get('results',[]):
  title=pick(r,'titulo');uid=pick(r,'codigo_contrato') or title;link=pick(r,'enlace_de_publicacion');link=link if link.startswith('https://') else 'https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-ordinarios/'
  o=make(title,pick(r,'organo'),'Castilla y León',uid,link,'JCyL API','Formalizado',None,amount(pick(r,'presupuesto_de_licitacion_iva_incluido')),kind='Referencia')
  if o:
   value,meta=select_economic({'budget_gross':o['amount'],'budget_net':None,'estimated_value':None},link)
   if meta is not None:o['amount']=value;o['economic']=meta
   o['document_links']=attachment_links(r);out.append(o)
 return {'pages':1,'scanned':len(raw.get('results',[])),'payload':raw,'bounded':len(raw.get('results',[]))>=100,'issues':['Muestra histórica: no acredita cobertura de anuncios vigentes.']},out
def galicia(fetch):
 root=ET.fromstring(fetch(GAL,'application/rss+xml'));out=[];raw=[]
 for r in root.findall('.//item')[:100]:
  title=r.findtext('title','');url=r.findtext('link','');desc=r.findtext('description','');uid=r.findtext('guid') or url or title
  if not url.startswith('https://'):continue
  o=make(title,'Xunta de Galicia','Galicia',uid,url,'Galicia RSS','Últimos días de presentación; fecha exacta pendiente',description=re.sub('<[^>]+>',' ',desc),kind='Referencia')
  if o:out.append(o)
  raw.append({'title':title,'url':url})
 return raw,out
def placsp(fetch,url=PLACSP):
 root=ET.fromstring(fetch(url,'application/atom+xml'));out=[];raw=[]
 def local(el):return el.tag.split('}')[-1]
 def children(e,key):return [x for x in e.iter() if local(x)==key]
 def first(e,key):return next((x.text.strip() for x in children(e,key) if x.text and x.text.strip()),'')
 for e in children(root,'entry')[:500]:
  pp=children(e,'ProcurementProject');locations=children(pp[0],'RealizedLocation') if pp else []
  codes=[first(l,'CountrySubentityCode') for l in locations];rs=[region(c) for c in codes];reg=rs[0] if rs and all(x==rs[0] and x for x in rs) else None
  if not reg:continue # ambiguous or nationwide / outside North
  title=first(pp[0],'Name') if pp else first(e,'title');uid=first(e,'id');link=next((x.get('href','') for x in children(e,'link') if x.get('rel','alternate')=='alternate'),'');link=link if link.startswith('https://') else 'https://contrataciondelestado.es/'
  terms=children(e,'TenderSubmissionDeadlinePeriod');deadline=first(terms[0],'EndDate') if terms else None
  orgs=children(e,'LocatedContractingParty');org=first(orgs[0],'Name') if orgs else 'Órgano contratante'
  status=first(e,'ContractFolderStatusCode');o=make(title,org,reg,uid,link,'PLACSP agregada' if url==AGG else 'PLACSP',status,deadline,amount(first(e,'EstimatedOverallContractAmount')))
  raw.append({'id':uid,'title':title,'region':reg,'status':status,'deadline':deadline})
  if o:out.append(o)
 return raw,out

# The 90-day export uses the public web catalogue's Spanish field names.
# Generic REST aliases are retained for older formats; no dates/status are fabricated.
EUS_TITLE=('contratacion_titulo_contrato','contratacion_objeto_contrato','titulo','title','titleEs','objeto','object','nombre','descripcion','description','objectEs','contractObject','objetoContrato','objetoDelContrato','nombreContrato','documentName')
EUS_OBJECT=('contratacion_objeto_contrato','objetoContrato','contractObject','description','documentDescription')
EUS_ORG=('contratacion_poder_adjudicador','contratacion_poder_adjudicador_titulo','contratacion_organo_contratacion','contratacion_entidad_impulsora','organismo','organo','entidad','contractingAuthority','poderAdjudicador')
EUS_DEADLINE=('contratacion_fecha_limite','contratacion_fecha_limite_presentacion','contratacion_fecha_limite_presentacion_ofertas','contratacion_fecha_limite_presentacion_de_ofertas','contratacion_fecha_fin_presentacion','contratacion_plazo_presentacion_ofertas','fechaLimite','deadline','submissionDeadline','fechaLimitePresentacion','fechaFinPresentacion','plazoPresentacion','tenderSubmissionDeadline')

def euskadi_links(row, *keys):
 """The catalogue may provide URL strings or lists; only official HTTPS notice paths."""
 result=[]
 for key in keys:
  value=row.get(key)
  for link in value if isinstance(value,list) else [value]:
   if not isinstance(link,str):continue
   link=link.strip();parsed=urllib.parse.urlsplit(link)
   if parsed.scheme=='https' and parsed.hostname in ('www.contratacion.euskadi.eus','contratacion.euskadi.eus','www.euskadi.eus','euskadi.eus') and not parsed.username and not parsed.password and '/anuncio_contratacion/' in parsed.path and link not in result:result.append(link)
 return result

ECONOMIC_FIELDS=(('budget_gross','Presupuesto del contrato con IVA'),('budget_net','Presupuesto del contrato sin IVA'),('estimated_value','Valor estimado'))

def localized_amount(v):
 """Spanish grouping for portal labels; canonical decimal dot otherwise."""
 if isinstance(v,str) and re.fullmatch(r'\d{1,3}(?:\.\d{3})+',v.strip()):v=v.replace('.','')
 return amount(v)

def select_economic(fields, source_url):
 """Display gross first, then net, then estimated; keep their bases distinct."""
 for key,label in ECONOMIC_FIELDS:
  value=fields.get(key)
  if isinstance(value,(int,float)) and 0<=value<1e12:
   return value,{**fields,'source_url':source_url,'basis':label,'amount_field':key}
 return None,None

def euskadi_json(fetch, detail_fetch=None, detail_limit=None, economic_browser=None):
 raw=json.loads(fetch(EUS_JSON));out=[];issues=[]
 rr=records(raw)
 if not rr and isinstance(raw,dict):
  for v in raw.values():
   rr=records(v)
   if rr:break
 if not rr:raise ValueError('Colección JSON no reconocida; comprobar esquema de descarga')
 missing_title=missing_deadline=missing_org=missing_id=0
 checked=found=failed=detail_pages=pending=0
 time_exhausted=False
 for r in rr:
  title=pick(r,*EUS_TITLE);description=pick(r,*EUS_OBJECT);org=pick(r,*EUS_ORG)
  if not title:missing_title+=1;continue
  exp=pick(r,'contratacion_expediente','expediente','numeroExpediente','idExpediente')
  href=pick(r,'documentUrl','documentURL','contratacion_url','contratacion_url_anuncio','url','link','urlEs','publicationUrl','urlAnuncio','enlace','urlFicha','urlDetalle')
  # Some exports carry relative catalogue URLs; only use actual published paths on the official host.
  if href.startswith('/'):href=urllib.parse.urljoin(EUS_JSON,href)
  if not href.startswith('https://'):href=EUS_JSON
  published=pick(r,'contratacion_fecha_de_publicacion_documento','fechaPublicacion','published')
  uid=pick(r,'id','documentId','contractId','contractingNoticeId','reference') or (href if href!=EUS_JSON else '') or ('|'.join((exp,org,title,published)) if exp else '')
  # The catalogue exports physicalUrl/friendlyUrl, not documentUrl in the current schema.
  friendly_urls=euskadi_links(r,'friendlyUrl')
  detail_urls=euskadi_links(r,'friendlyUrl','physicalUrl')
  for link in euskadi_links({'url':href},'url'):
   if link not in detail_urls:detail_urls.append(link)
  xml_urls=[link for link in euskadi_links(r,'dataXML') if '/es_doc/data/' in urllib.parse.urlsplit(link).path]
  metadata_urls=euskadi_links(r,'metadataXML')
  # Refuse structured links for a different notice when the catalogue supplies a detail path.
  def notice_id(link):return urllib.parse.urlsplit(link).path.split('/anuncio_contratacion/',1)[1].split('/es_doc/',1)[0].split('/r01Index/',1)[0] if '/contenidos/' in urllib.parse.urlsplit(link).path else None
  known_ids={notice_id(link) for link in detail_urls if notice_id(link)}
  if known_ids:xml_urls=[link for link in xml_urls if notice_id(link) in known_ids]
  if detail_urls:href=detail_urls[0]
  if not uid:uid=href if detail_urls else ''
  if not uid:missing_id+=1;continue
  location=pick(r,'contratacion_lugar_ejecucion','nuts','nutsCode','codigoNUTS','placeOfPerformance','lugarEjecucion');reg=region(location) if location else 'Euskadi'
  if reg!='Euskadi':continue
  status=pick(r,'contratacion_estado_tramitacion','estado','status','estadoTramitacion','statusCode')
  deadline=pick(r,*EUS_DEADLINE)
  if not date(deadline):missing_deadline+=1
  if not org:missing_org+=1
  # Publication date is metadata, NEVER the submission deadline. A closed/unknown code stays a reference.
  o=make(title,org,reg,uid,href,'Open Data Euskadi JSON',status,deadline,amount(pick(r,'contratacion_presupuesto_sin_iva','contratacion_presupuesto_licitacion_sin_iva','presupuesto','importe','budget')),description=description)
  if o:
   o.update(expediente=exp or None,source_updated=date(published),document_links=attachment_links(r),cpv=pick(r,'contratacion_cpv','cpv','codigoCPV'),notice_type=pick(r,'contratacion_tipo_anuncio'),source_status=status)
   o['source_urls']=detail_urls
   json_fields={'budget_gross':localized_amount(pick(r,'contratacion_presupuesto_con_iva','contratacion_presupuesto_licitacion_con_iva')),'budget_net':localized_amount(pick(r,'contratacion_presupuesto_sin_iva','contratacion_presupuesto_licitacion_sin_iva')),'estimated_value':localized_amount(pick(r,'contratacion_valor_estimado','valorEstimado','estimatedValue'))}
   json_value,json_meta=select_economic(json_fields,EUS_JSON)
   if json_meta is not None:o['amount']=json_value;o['economic']=json_meta
   o['economic_source_links']={'dataXML':xml_urls,'metadataXML':metadata_urls}
   from . import tender_policy
   if detail_fetch and o['amount'] is None and o['kind']=='Licitación' and tender_policy.evaluate(o)['status'] in ('admitida','revision') and detail_urls:
    if time_exhausted or (detail_limit is not None and checked>=detail_limit):pending+=1
    else:
     checked+=1
     from .expansion import enrich_euskadi_economics
     result=enrich_euskadi_economics(o,detail_fetch,economic_browser,links=detail_urls)
     detail_pages+=result['pages'];found+=int(o.get('amount') is not None)
     if result.get('timeout'):time_exhausted=True
     if result.get('status')!='ok':issues.extend(result.get('issues',[])[:2])
     if o['amount'] is None:failed+=1
   out.append(o)
 if failed or pending:issues.append(f'Datos económicos Euskadi: {found}/{checked} fichas con importe económico identificado; {failed} sin recuperar; {pending} pendientes por límite de consulta.')
 if missing_title==len(rr):raise ValueError('Campos de anuncio no reconocidos; claves de ejemplo: '+', '.join(map(str,rr[0].keys()))[:400])
 if missing_title or missing_id:issues.append(f'{missing_title} registros sin título; {missing_id} sin identificador publicable.')
 if missing_deadline:issues.append(f'{missing_deadline} referencias sin fecha límite explícita; no se consideran abiertas.')
 if missing_org:issues.append(f'{missing_org} referencias sin órgano identificado en el JSON.')
 return {'scanned':len(rr),'north':len(out),'pages':1,'listing_pages':1,'detail_pages':detail_pages,'active':sum(o['kind']=='Licitación' for o in out),'payload':raw,'issues':issues,'economic_checked':checked,'economic_found':found,'economic_pending':pending},out
