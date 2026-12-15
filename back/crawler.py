"""Bounded public-document crawler. HTTP first, optional isolated browser fallback for public document controls."""
import collections, hashlib, io, re, time, urllib.parse as u, urllib.request as req, urllib.robotparser, pathlib, unicodedata, socket, ipaddress
from html.parser import HTMLParser
from .documentary import extract, PATTERNS
UA='DelatamAcademicPoC/2.4'
ALLOWED=('euskadi.eus','euskadi.net','navarra.es','jcyl.es','xunta.gal','contratosdegalicia.gal','gal','contrataciondelestado.es','contrataciondelsectorpublico.gob.es','asturias.es','cantabria.es','larioja.org','larioja.es','boe.es','datos.gob.es','gob.es','europa.eu','eldiario.es','deia.eus','noticiasdenavarra.com','lavozdegalicia.es','rtpa.es','bizkaia.eus')
# Only explicit public institutional host suffixes; do not allow arbitrary .gal or .gob.es subdomains without DNS validation.
ALLOWED=tuple(x for x in ALLOWED if x!='gal')
MAX_PAGES=12; MAX_DOCS=35; MAX_DEPTH=3; MAX_TOTAL=85_000_000; MAX_FILE=60_000_000; MAX_SECONDS=85
DOC_RE=re.compile(r'\.(?:pdf|zip)(?:$|[?#])',re.I)
KEY_RE=re.compile(r'pliego|car[aá]tula|anexo|adjunt|ficher|document|aclaraci|rectificaci|expediente|trazabilidad|hist[oó]rico|descarg|memoria|resoluci|licitaci[oó]n|download|attachment|fitxategi|agiri|planificaci|estrategia|programa|proyecto|informe|estudio|noticia',re.I)
SKIP_RE=re.compile(r'login|logout|autentic|registro|KPELicitacion|mailto:|javascript:|tel:|calendar|twitter|facebook|linkedin|instagram|youtube|teams\.microsoft|/buscador|/search',re.I)
def canon(url,base=''):
 try:
  x=u.urlsplit(u.urljoin(base,url.strip()));h=(x.hostname or '').lower().rstrip('.')
  if x.scheme not in ('http','https') or x.username or x.password or x.port not in (None,80,443):return ''
  if not any(h==a or h.endswith('.'+a) for a in ALLOWED):return ''
  return u.urlunsplit((x.scheme,h,x.path or '/',x.query,''))
 except (ValueError,AttributeError):return ''
def ensure_public(url):
 if not canon(url):raise PermissionError('URL fuera de fuentes institucionales permitidas')
 host=u.urlsplit(url).hostname
 for record in socket.getaddrinfo(host,None,type=socket.SOCK_STREAM):
  if not ipaddress.ip_address(record[4][0]).is_global:raise PermissionError('Destino no público')
class NoRedirect(req.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
class Network:
 def __init__(self,request_timeout=9):self.robots={};self.last={};self.opener=req.build_opener(NoRedirect());self.request_timeout=request_timeout
 def raw(self,url,limit,seconds):
  ensure_public(url)
  host=u.urlsplit(url).netloc;wait=.25-(time.monotonic()-self.last.get(host,0))
  if wait>0:time.sleep(wait)
  self.last[host]=time.monotonic()
  try:
   with self.opener.open(req.Request(url,headers={'User-Agent':UA,'Accept':'text/html,application/pdf,application/zip,application/json;q=0.8,*/*;q=0.3'}),timeout=max(1,min(self.request_timeout,seconds))) as r:
    if int(r.headers.get('Content-Length') or 0)>limit:raise ValueError('Archivo supera límite')
    data=r.read(limit+1)
    if len(data)>limit:raise ValueError('Archivo supera límite')
    return data,r.headers.get('Content-Type',''),r.headers.get('Content-Disposition',''),None
  except urllib.error.HTTPError as e:
   if e.code in (301,302,303,307,308):return b'','','',e.headers.get('Location')
   raise
 def allowed(self,url,seconds):
  p=u.urlsplit(url);base=p.scheme+'://'+p.netloc
  if base not in self.robots:
   rp=urllib.robotparser.RobotFileParser()
   try:
    body,_,_,redirect=self.raw(base+'/robots.txt',500_000,seconds)
    if redirect:raise PermissionError('robots.txt redirige; verificar manualmente')
    rp.parse(body.decode('utf-8','replace').splitlines())
   except urllib.error.HTTPError as e:
    if e.code==404:rp.parse([])
    else:raise
   self.robots[base]=rp
  return self.robots[base].can_fetch(UA,url)
 def __call__(self,url,limit,seconds):
  for _ in range(5):
   if not self.allowed(url,seconds):raise PermissionError('robots.txt no permite la ruta')
   data,mime,disposition,redirect=self.raw(url,limit,seconds)
   if not redirect:return data,mime,disposition,url
   url=canon(redirect,url)
   if not url:raise PermissionError('Redirección fuera de fuentes autorizadas')
  raise ValueError('Demasiadas redirecciones')
class Page(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.a=None;self.text=[];self.skip=0
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag in ('script','style','nav','footer','header'):self.skip+=1
  if tag=='a' and not self.skip:self.a=[d.get('href') or d.get('data-href') or '',d.get('title','') or '']
  if tag in ('iframe','embed','object') and not self.skip:
   self.links.append((d.get('src') or d.get('data') or '',d.get('title','') or ''))
  # Extract only literal GET links from attributes; never execute JavaScript or submit forms.
  if tag=='a' and not self.skip and d.get('onclick'):
   for literal in re.findall(r"['\"]([^'\"]+)['\"]",d['onclick']):
    if (literal.startswith(('https://','http://','/','./','../')) or DOC_RE.search(literal)) and (DOC_RE.search(literal) or KEY_RE.search(literal)):self.links.append((literal,'Descarga indicada en atributo'))
  # Some portals expose downloads as a data attribute; no JavaScript execution.
  for k in ('data-url','data-download','data-file','data-href'):
   if not self.skip and d.get(k) and (DOC_RE.search(d[k]) or KEY_RE.search(d[k])):self.links.append((d[k],d.get('title','') or ''))
 def handle_endtag(self,tag):
  if tag in ('script','style','nav','footer','header'):self.skip=max(0,self.skip-1)
  if tag=='a' and self.a:self.links.append(tuple(self.a));self.a=None
  if tag in ('p','div','li','tr','h1','h2','h3','br'):self.text.append('\n')
 def handle_data(self,d):
  if self.a:self.a[1]+=' '+d.strip()
  if not self.skip:self.text.append(d)
def portal_id(url):
 s=u.unquote(url or '');m=re.search(r'expjaso(\d+)|/trazabilidad/(\d+)|[?&]idExpediente=(\d+)',s,re.I)
 return next((x for x in m.groups() if x),None) if m else None
def notice_identity(url):
 """Portal notice identity, including municipal expgebizkaia and other exp prefixes."""
 try:
  p=u.urlsplit(url or '')
  if p.hostname not in ('www.contratacion.euskadi.eus','contratacion.euskadi.eus','www.euskadi.eus','euskadi.eus','www.euskadi.net','euskadi.net'):return None
  m=re.search(r'/((?:exp)[a-z]+[0-9]+)/',u.unquote(p.path)+'/',re.I)
  if m:return m[1].lower()
  pid=portal_id(url)
  return 'expjaso'+pid if pid else None
 except ValueError:return None

def roots(o):
 out=[]
 for link in [o.get('url',''),*o.get('document_links',[]),*o.get('source_urls',[])]:
  if isinstance(link,str):
   c=canon(link)
   if not c:continue
   # Skip general API/catalog/home pages; they are not the expediente.
   p=u.urlsplit(c)
   if p.path in ('','/','/inicio/') or 'webopd00-apicontract' in p.path or '/api/' in p.path or '/apidata/' in p.path or '/dataset/anuncios-licitaciones' in p.path or p.path.endswith('/contratos.json'):continue
   if c not in out:out.append(c)
   pid=portal_id(c)
   if pid and 'euskadi' in p.netloc:
    for q in (f'https://www.contratacion.euskadi.eus/contenidos/anuncio_contratacion/expjaso{pid}/es_doc/',f'https://www.contratacion.euskadi.eus/ac70cPublicidadWar/trazabilidad/{pid}?R01HNoPortal=true&idioma=es',f'https://www.contratacion.euskadi.eus/ac70cPublicidadWar/historicoAnuncios?idExpediente={pid}&idioma=es'):
     if q not in out:out.append(q)
 return out[:8]
def classify(name):
 s=unicodedata.normalize('NFKD',name.lower());s=''.join(c for c in s if not unicodedata.combining(c))
 for label,pat in [('Aclaración / modificación','aclaraci|rectificaci|modificaci'),('Carátula','caratula'),('Anexo','anexo'),('Pliego administrativo','pcap|administrativ'),('Pliego técnico','pptp|tecnic'),('Memoria','memoria'),('Resolución','resoluci|adjudicaci'),('Ficha del expediente','fichaexpediente')]:
  if re.search(pat,s):return label
 return 'Documento asociado'
def filename(url,disposition,ext):
 m=re.search(r"filename\*=UTF-8''([^;]+)|filename\s*=\s*\"?([^;\"]+)",disposition,re.I)
 n=u.unquote(next((x for x in m.groups() if x),'')) if m else u.unquote(u.urlsplit(url).path.rsplit('/',1)[-1]);n=pathlib.PurePosixPath(n.replace('\\','/')).name[:220] or 'documento'
 return n if n.lower().endswith(ext) else n+ext
def candidates(text,doc,sha,url):
 lines=[x.strip() for x in text.splitlines() if x.strip()];out=[]
 for j,line in enumerate(lines):
  for kind,pattern in PATTERNS.items():
   if re.search(pattern,line,re.I) and not any(x['kind']==kind for x in out):out.append({'kind':kind,'document':doc,'page':None,'sha256':sha,'excerpt':' '.join(lines[max(0,j-1):j+7])[:900],'status':'Pendiente de revisión','url':url})
 return out
def crawl(o,fetch=None,archive=None,max_seconds=MAX_SECONDS,browser_fetch=None):
 if browser_fetch is None and fetch is None:
  from .browser_download import retrieve
  browser_fetch=retrieve
 fetch=fetch or Network(); start=time.monotonic();rs=roots(o);prior=o.get('crawl',{});resume=bool(prior.get('remaining'));queue=collections.deque(tuple(x) for x in prior['remaining']) if resume else collections.deque((x,0,None,'origen') for x in rs);seen=set(prior.get('visited_urls',[])) if resume else set();baseline=len(seen);docs={};pages=[];fragments=[];issues=[];total=0;downloads=0;truncated=False;pid=next((portal_id(x) for x in rs if portal_id(x)),None);root_hosts={u.urlsplit(x).hostname for x in rs};visited_pages=0
 depth_skipped=set();browser_attempts=set();browser_downloads=0
 def enqueue(href,label,parent,depth):
  c=canon(href,parent)
  if not c or c in seen or SKIP_RE.search(c):return
  p=u.urlsplit(c);other=portal_id(c)
  if pid and other and pid!=other:return
  doc=bool(DOC_RE.search(c) or re.search(r'descarg|download|attachment|fichero',p.path,re.I))
  # Only linked documents or topic-related pages; skip general navigation, foreign portals and search results.
  if o.get('news') and not doc and not re.search(r'document|informe|estudio|plan|anexo|adjunt|proyecto',label,re.I):return
  if o.get('news') and not doc and re.search(r'\.html?$|/noticia/',p.path,re.I):return
  if not doc and not KEY_RE.search(c+' '+label) and not (p.hostname in root_hosts and p.path.startswith(u.urlsplit(parent).path.rstrip('/')+'/')):return
  if p.path in ('','/','/inicio/') and not p.query:return
  if depth>MAX_DEPTH:depth_skipped.add(c);return
  if doc:queue.appendleft((c,depth,parent,label))
  else:queue.append((c,depth,parent,label))
 def add_file(data,final,n,parent,depth):
  nonlocal downloads
  downloads+=1;parsed=extract(data,n)
  for d in parsed['documents']:
   if d['sha256'] in docs:continue
   d.update(url=final,discovered_from=parent,category=classify(d['name']));docs[d['sha256']]=d
  for e in parsed['candidates']:e['url']=final;fragments.append(e)
  if data.startswith(b'%PDF-'):
   import fitz
   with fitz.open(stream=data,filetype='pdf') as pdf:
    for p in pdf:
     for l in p.get_links():
      if l.get('uri'):enqueue(l['uri'],'documento PDF vinculado',final,depth+1)
 def add_page(data,final,parent,label,depth):
  page=Page();page.feed(data.decode('utf-8','replace'));text='\n'.join(' '.join(t.split()) for t in ''.join(page.text).splitlines() if t.strip());sha=hashlib.sha256(text.encode()).hexdigest()
  if not any(p['sha256']==sha and p['url']==final for p in pages):
   pages.append({'url':final,'discovered_from':parent,'sha256':sha,'text':text[:250000],'links':len(page.links),'label':label});fragments.extend(candidates(text,'Página web',sha,final))
  for href,lab in page.links:enqueue(href,lab,final,depth+1)
  return text
 if not rs:issues.append({'url':o.get('url',''),'message':'No se dispone de una URL concreta de expediente o artículo en las fuentes permitidas.'})
 while queue:
  if time.monotonic()-start>=max_seconds or total>=MAX_TOTAL or (visited_pages>=MAX_PAGES and downloads>=MAX_DOCS):truncated=True;break
  url,depth,parent,label=queue.popleft()
  if url in seen:continue
  seen.add(url)
  if len(seen)-baseline>MAX_PAGES+MAX_DOCS+12:seen.discard(url);queue.appendleft((url,depth,parent,label));truncated=True;break
  try:
   if DOC_RE.search(url) and downloads>=MAX_DOCS:seen.discard(url);queue.appendleft((url,depth,parent,label));truncated=True;break
   if not DOC_RE.search(url) and visited_pages>=MAX_PAGES:seen.discard(url);queue.appendleft((url,depth,parent,label));truncated=True;break
   data,mime,disposition,final=fetch(url,min(MAX_FILE,MAX_TOTAL-total),max_seconds-(time.monotonic()-start));total+=len(data)
   final=canon(final) or url;seen.add(final)
   if data.startswith(b'%PDF-') or data.startswith(b'PK\x03\x04'):
    if downloads>=MAX_DOCS:seen.discard(url);seen.discard(final);queue.appendleft((url,depth,parent,label));truncated=True;break
    ext='.pdf' if data.startswith(b'%PDF-') else '.zip';n=filename(final,disposition,ext)
    add_file(data,final,n,parent,depth)
   elif 'html' in mime.lower() or data.lstrip().lower().startswith((b'<!doctype',b'<html')):
    visited_pages+=1;text=add_page(data,final,parent,label,depth)
    # Trigger on explicit public download controls or document tab on the tender page.
    if browser_fetch and not o.get('news') and len(browser_attempts)<2 and final not in browser_attempts and re.search(r'descarga de los ficheros|descargar (?:los |todos los )?(?:ficheros|documentos|archivos)|descarga de documentaci[oó]n|fitxategiak deskargatu',text,re.I) and max_seconds-(time.monotonic()-start)>5:
     browser_attempts.add(final)
     try:
      retrieved,html,notices=browser_fetch(final,fetch,min(MAX_FILE,MAX_TOTAL-total),min(35,max_seconds-(time.monotonic()-start)))
      for src,raw,n in retrieved:
       if len(raw)>min(MAX_FILE,MAX_TOTAL-total):raise ValueError('Límite acumulado de descargas')
       if downloads>=MAX_DOCS:truncated=True;break
       total+=len(raw);ext='.pdf' if raw.startswith(b'%PDF-') else '.zip';n=filename(src,'filename="'+n.replace('"','')+'"',ext);add_file(raw,src,n,final,depth);browser_downloads+=1
      for src,body,lab in html:
       if len(body)>min(MAX_FILE,MAX_TOTAL-total):truncated=True;break
       total+=len(body);add_page(body,src,final,lab,depth)
      for message in notices:issues.append({'url':final,'message':message})
     except Exception as e:issues.append({'url':final,'message':'Navegador documental: '+str(e)[:250]})
   else:issues.append({'url':final,'message':'Formato no interpretado: '+mime[:120]})
  except Exception as e:issues.append({'url':url,'message':str(e)[:350]})
 if queue:truncated=True
 if depth_skipped:
  truncated=True;issues.append({'url':rs[0] if rs else '', 'message':f'{len(depth_skipped)} enlaces relacionados fuera de la profundidad máxima; revisar manualmente.'})
 if pages and not docs and not resume and any(re.search(r'pliego|fichero|documentaci[oó]n',p['text'],re.I) for p in pages):
  issues.append({'url':rs[0], 'message':'La página menciona documentación, pero no se recuperó ningún PDF. Puede requerir una descarga dinámica no accesible; consultar incidencias.'})
 remaining=[];queued=set()
 for item in queue:
  if item[0] not in seen and item[0] not in queued and len(remaining)<120:queued.add(item[0]);remaining.append(list(item))
 return {'resumed':resume,'remaining':remaining,'visited_urls':sorted(seen)[-300:],'roots':rs,'pages':pages,'documents':list(docs.values()),'candidates':fragments,'issues':issues,'truncated':truncated,'bytes':total,'download_count':downloads,'browser_downloads':browser_downloads,'browser_attempts':len(browser_attempts),'visited':len(seen),'status':'Parcial / revisar' if issues or truncated else 'Documentos encontrados' if docs else 'Sin PDF localizados'}
