"""Public press discovery: regional HTML sections and Irekia RSS, no login/paywall bypass.
Recognizable public article links become candidates; relevance is assessed after reading.
"""
import re, json, hashlib, datetime as dt, urllib.parse as u, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from .north import REGIONS, REFERENCE_REGIONS, NATIONAL, norm
from .crawler import Network, canon
from . import radar_policy as policy
SECTIONS={'Euskadi':'euskadi','Navarra':'navarra','Cantabria':'cantabria','Asturias':'asturias','Galicia':'galicia','La Rioja':'la-rioja','Castilla y León':'castilla-y-leon'}
SOURCES=[(f'elDiario.es · {r}',r,'https://www.eldiario.es/'+slug+'/','html') for r,slug in SECTIONS.items()]+[
 ('Bizkaia · Comunicación','Euskadi','https://www.bizkaia.eus/es/web/comunicacion/noticias','html'),('Gobierno de Navarra · Sala de prensa','Navarra','https://www.navarra.es/es/sala-de-prensa','html'),('La Voz de Galicia','Galicia','https://www.lavozdegalicia.es/galicia/','html'),('RTPA','Asturias','https://www.rtpa.es/noticias-asturias','html'),('Irekia','Euskadi','https://www.irekia.euskadi.eus/es/news.rss','rss'),('PAe · Actualidad',NATIONAL,'https://administracionelectronica.gob.es/actualidad/noticias','html'),('Datos.gob.es · Noticias',NATIONAL,'https://datos.gob.es/es/noticias','html'),('Datos.gob.es · Blog',NATIONAL,'https://datos.gob.es/es/blog','html')]+[(f'elDiario.es · {r}',r,'https://www.eldiario.es/'+slug+'/','html') for r,slug in {'Madrid':'madrid','Cataluña':'catalunya','Aragón':'aragon','Comunidad Valenciana':'comunitat-valenciana','Andalucía':'andalucia'}.items()]
HOSTS=('eldiario.es','deia.eus','noticiasdenavarra.com','lavozdegalicia.es','rtpa.es','irekia.euskadi.eus','administracionelectronica.gob.es','datos.gob.es','bizkaia.eus','navarra.es')
PUBLIC=r'\b(gobierno|ayuntamiento|alcald[ei]a?|alcaldesa|consejer\w*|departamento|diputacion|administracion|principado|xunta|junta|ministerio|parlamento|servicio publico|hospital|osakidetza|osasunbidea|sacyl|sergas|sespa|universidad publica|centros escolares|sanidad publica|etsi?)\b'
PROBLEM=r'\b(falta|carencia\w*|retras\w*|lista\w* de espera|satur\w*|colaps\w*|deficien\w*|problema\w*|brecha\w*|averia\w*|insuficien\w*|escasez|demora\w*|denuncia\w*)\b'
PLAN=r'\b(plan\w*|estrategia\w*|inversion\w*|presupuesto\w*|programa\w*|moderniz\w*|digitaliz\w*|automatiz\w*|proyecto\w*|mejor\w*|renov\w*|implant\w*|necesit\w*|necesidad\w*|reforz\w*|ampli\w*|financi\w*)\b'
TOPICS=[('Sanidad',r'salud|sanitari|sanidad|hospital|osakidetza|os[aá]sunbidea|sergas|sespa|sacyl|lista[s]? de espera',['datos','procesos']),('Movilidad',r'transport|ferrovi|movilidad|trafico|autobus|carretera',['datos','integración']),('Educación',r'educacion|escolar|colegio|universidad|alumn',['datos','procesos']),('Energía y medio ambiente',r'energia|climatic|medio ambiente|agua|residuo|emisiones',['datos','estrategia']),('Servicios sociales',r'vivienda|dependencia|servicios sociales|empleo|cuidados',['procesos','datos']),('Infraestructura',r'infraestructura|obra publica|equipamiento',['gestión','datos']),('Administración digital',r'digital|tecnolog|inteligencia artificial|ciberseguridad|datos|tramite|administracion|servicio publico|gestion',['procesos','datos'])]
class Parser(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.pages=[];self.archive_anchors=[];self.archive_a=None;self.a=None;self.meta={};self.head=[];self.h=False;self.p=False;self.paras=[];self.current=[];self.skip=0;self.visible=[];self.times=[];self.jsonld=[];self.ld=None;self.anchor_hint=""
 def handle_starttag(self,t,attrs):
  d=dict(attrs)
  if t in ('script','style','nav','footer'):self.skip+=1
  if t=='script' and d.get('type','').lower()=='application/ld+json':self.ld=[]
  if t=='meta':
   k=d.get('property') or d.get('name') or d.get('itemprop');v=d.get('content')
   if k and v:self.meta[k.lower()]=v
  if t=='time' and d.get('datetime') and not self.skip:self.times.append((d['datetime'],d.get('itemprop','')+' '+d.get('class','')))
  if t=='a':self.anchor_hint=d.get('aria-label') or d.get('title') or ''
  if t in ('a','link') and 'next' in d.get('rel','').lower().split():self.pages.append(d.get('href',''))
  if t=='a':self.archive_a=[d.get('href',''),self.anchor_hint]
  if t=='a' and not self.skip:self.a=[d.get('href',''),'']
  if t=='img' and self.a and not self.a[1].strip():self.a[1]=d.get('alt','')
  if t=='h1' and not self.skip:self.h=True
  if t=='p' and not self.skip:self.p=True;self.current=[]
 def handle_endtag(self,t):
  if t=='script' and self.ld is not None:self.jsonld.append(''.join(self.ld));self.ld=None
  if t in ('script','style','nav','footer'):self.skip=max(0,self.skip-1)
  if t=='a' and self.archive_a:self.archive_anchors.append(tuple(self.archive_a));self.archive_a=None
  if t=='a' and self.a:self.links.append(tuple(self.a));self.a=None
  if t=='h1':self.h=False
  if t=='p' and self.p:self.paras.append(' '.join(self.current));self.p=False
 def handle_data(self,d):
  if self.archive_a:self.archive_a[1]+=' '+d.strip()
  if self.ld is not None:self.ld.append(d)
  if self.skip:return
  if d.strip():self.visible.append(d.strip())
  if self.a:self.a[1]+=' '+d.strip()
  if self.h:self.head.append(d)
  if self.p:self.current.append(d.strip())
def clean(s):return ' '.join(re.sub('<[^>]+>',' ',str(s or '')).split())
def hostok(url):
 h=u.urlsplit(url).hostname or '';return any(h==x or h.endswith('.'+x) for x in HOSTS)
def article_link(url,root):
 c=canon(url,root)
 if not c or not hostok(c):return ''
 p=u.urlsplit(c);path=p.path
 if not re.search(r'\.html?$|/noticia/|/noticias:|/news/\d+|/es/(?:noticias|blog)/[^/]+$|/pae_Noticias/[^/]+|/actualidad/noticias/[^/]+|/-/nota-prensa/[^/]+|/noticias/-/news/detailView/[^/]+',path,re.I):return ''
 if 'administracionelectronica.gob.es' in p.netloc and not re.search(r'/pae_Noticias/[^/]+|/actualidad/noticias/[^/]+',path,re.I):return ''
 if re.search(r'contacto|rss|suscrip|hemeroteca|/opinion/|/deportes/|/fotos/|/video',path,re.I):return ''
 # Preserve only routing parameters required by the official Bizkaia news detail view.
 query=''
 if p.hostname and p.hostname.endswith('bizkaia.eus') and '/news/detailView/' in path:
  routing={'_News_newId','_News_render','_News_redirectPlid','_News_redirectPortletName','p_p_id','p_p_lifecycle','p_p_state','p_p_mode'}
  query=u.urlencode(sorted((k,v) for k,v in u.parse_qsl(p.query) if k in routing))
 return u.urlunsplit((p.scheme,p.netloc,p.path,query,''))
MONTHS={m:i for i,m in enumerate(('enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'),1)}
MONTHS['setiembre']=9
DATE_TOKEN=r'(?:\d{4}-\d{2}-\d{2}|\d{1,2}[./-]\d{1,2}[./-]\d{4}|\d{1,2}\s+(?:de\s+)?(?:'+ '|'.join(MONTHS)+r')\s+(?:de\s+)?\d{4})'
def parse_date(s):
 s=str(s or '').strip()
 try:return dt.datetime.fromisoformat(s.replace('Z','+00:00')).date().isoformat()
 except ValueError:pass
 try:return parsedate_to_datetime(s).date().isoformat()
 except (ValueError,TypeError,AttributeError):pass
 m=re.match(r'(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)',s)
 if not m:m=re.match(r'(\d{1,2})\s+(?:de\s+)?('+'|'.join(MONTHS)+r')\s+(?:de\s+)?(\d{4})(?!\d)',norm(s))
 if m:
  try:return dt.date(int(m[3]),MONTHS[m[2]] if m[2] in MONTHS else int(m[2]),int(m[1])).isoformat()
  except ValueError:return None
 return None

def publication_date(p,listed=''):
 # Explicit publication metadata first; never substitute dateModified or today's date.
 for key in ('article:published_time','datepublished','date_published','dc.date.issued','dcterms.issued','publication_date','publishdate','pubdate'):
  if (d:=parse_date(p.meta.get(key))):return d,'metadato '+key
 def nodes(x):
  if isinstance(x,list):
   for item in x:yield from nodes(item)
  elif isinstance(x,dict):
   yield x
   if '@graph' in x:yield from nodes(x['@graph'])
 for block in p.jsonld:
  try:
   for node in nodes(json.loads(block)):
    if (d:=parse_date(node.get('datePublished'))):return d,'JSON-LD datePublished'
  except (ValueError,TypeError):pass
 text=norm(' '.join(p.visible))
 m=re.search(r'(?:fecha\s+(?:de\s+)?publicacion|fecha\s+de\s+la\s+publicacion|publicad[oa](?:\s+el)?|fecha\s+de\s+noticia)\s*[:·–-]?\s*('+DATE_TOKEN+r')',text)
 if m and (d:=parse_date(m[1])):return d,'fecha de publicación visible'
 if (d:=parse_date(listed)):return d,'fecha de la fuente o listado'
 for value,hint in p.times:
  if re.search(r'publish|publica|issued',norm(hint)) and (d:=parse_date(value)):return d,'elemento time de publicación'
 if (d:=parse_date(p.meta.get('date'))):return d,'metadato date (fecha declarada por fuente)'
 if len(p.times)==1 and not re.search(r'modif|updat|actualiz',norm(p.times[0][1])) and (d:=parse_date(p.times[0][0])):return d,'elemento time único (fecha declarada por fuente)'
 # A generic date/time can be an update or unrelated event, so do not guess.
 return None,None
def region_evidence(text,expected):
 t=norm(text);return [a for a in REGIONS[expected] if re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',t)]
def classify(title,summary,body,expected):
 result,_=policy.evaluate(title,summary,body,expected)
 if not result:return None
 return (result['kind'],result['sector'],result['skills'],result['territory_terms'],result['trigger'])

def depth(value=None):
 value=value or {};out={}
 for k,default,maximum in [('articles',100,500),('pages',5,30)]:
  n=int(value.get(k,default))
  if not 1<=n<=maximum:raise ValueError(f'{k}: límite entre 1 y {maximum}')
  out[k]=n
 return out

def archive_link(href,text,current,root,explicit=False):
 url=canon(href,current)
 if not url or not hostok(url):return ''
 p,r=u.urlsplit(url),u.urlsplit(root)
 if p.hostname!=r.hostname:return ''
 # Follow only exposed same-section pagination, never invent historical URLs.
 base=r.path.rstrip('/')
 if not (p.path.rstrip('/')==base or p.path.startswith(base+'/')):return ''
 q=dict(u.parse_qsl(p.query));pagination=any(re.search(r'(^page$|^paged$|^p$|_cur$|^offset$|^start$|^pageNumber$|_page$)',k,re.I) for k in q)
 numbered=bool(re.search(r'^(?:pagina\s+)?\d+$|\b(?:siguiente|next|anterior|mas noticias|ver mas|pagina siguiente)\b|^[›»→]$',norm(text).strip()))
 if not (explicit or (pagination and numbered) or (numbered and re.search(r'/(?:page|pagina)/\d+/?$',p.path))):return ''
 return url if url!=current else ''

def collect(source,fetch=None,settings=None,progress=None,check=None,limits=None,cursor=None):
 settings=policy.windows(settings);limits=depth(limits);progress=progress or (lambda **kw:None);check=check or (lambda:None)
 label,reg,root,mode=source;fetch=fetch or Network();issues=[];found=[];rejected={};checked=0;read_errors=0;pages=0
 cursor=cursor or {};queue=list(cursor.get('pages',[root]));visited=set(cursor.get('visited',[]));seen=set(cursor.get('seen',[]));candidates=[tuple(x) for x in cursor.get('candidates',[])];actual=root;new_count=0
 while queue and pages<limits['pages']:
  page=queue[0]
  if page in visited:queue.pop(0);continue
  try:
   check();raw,mime,_,actual=fetch(page,3_000_000,9)
   if not hostok(actual):raise ValueError('Redirección a medio no autorizado')
   nextlinks=[]
   if mode=='rss':
    doc=ET.fromstring(raw);links=[(x.findtext('link',''),clean(x.findtext('title','')),x.findtext('pubDate','')) for x in doc.findall('.//item')]
    nextlinks=[(x.get('href',''),'',True) for x in doc.iter() if x.tag.split('}')[-1]=='link' and x.get('rel')=='next']
   else:
    parser=Parser();parser.feed(raw.decode('utf-8','replace'));links=[(h,clean(t),'') for h,t in parser.links]
    nextlinks=[(h,'',True) for h in parser.pages]+[(h,t,False) for h,t in parser.archive_anchors]
    if label in ('Gobierno de Navarra · Sala de prensa','Bizkaia · Comunicación'):
     links=[(h,t,(m.group(1) if (m:=re.match(r'^('+DATE_TOKEN+r')(?:\s|$)',norm(t))) else '')) for h,t,_ in links]
   queue.pop(0);visited.add(page);visited.add(actual);pages+=1
   for h,t,explicit in nextlinks:
    nxt=archive_link(h,t,actual,root,explicit)
    if nxt and nxt not in visited and nxt not in queue:queue.append(nxt)
   for href,title,published in links:
    url=article_link(href,actual)
    if not url or url in seen or len(title)<12:continue
    seen.add(url)
    candidates.append((url,title,published));new_count+=1
  except Exception as e:
   issues.append({'url':page,'message':str(e)[:250]});break
 candidates.sort(key=lambda x: -(2*int(any(re.search(pat,norm(x[1])) for _,pat,_ in policy.RULES))+int(bool(re.search(policy.SIGNAL,norm(x[1])) or re.search(policy.REFERENCE,norm(x[1]))))))
 limit=min(len(candidates),limits['articles']);total=len(candidates)
 progress(discovered=new_count,checked=0,selected=0,rejected={},pending=total,target=limit,pages=pages,read_errors=0)
 for url,headline,published in candidates[:limit]:
  try:check()
  except (InterruptedError,TimeoutError) as e:issues.append({'url':root,'message':str(e)});break
  checked+=1
  try:
   data,ctype,_,final=fetch(url,2_000_000,9)
   if not hostok(final) or 'html' not in ctype.lower():raise ValueError('Artículo no HTML o redirigido')
   html=data.decode('utf-8','replace');p=Parser();p.feed(html);title=clean(p.meta.get('og:title') or ' '.join(p.head))
   if not title:raise ValueError('No se pudo leer titular del artículo')
   summary=clean(p.meta.get('description') or p.meta.get('og:description'));body='\n'.join(p.paras[:12])[:5500]
   if not summary and not body:raise ValueError('Artículo sin contenido público legible')
   pub,date_basis=publication_date(p,published)
   if not pub:raise ValueError('Fecha de publicación no localizada')
   age=(dt.date.today()-dt.date.fromisoformat(pub)).days
   if age<0 or age>max(settings.values()):
    rejected['fuera_de_plazo']=rejected.get('fuera_de_plazo',0)+1;continue
   strategic,reason=policy.evaluate(title,summary,body,reg)
   if not strategic:
    rejected[reason]=rejected.get(reason,0)+1;continue
   strategic['window_days']=policy.window_for(strategic['category'],settings)
   if age>strategic['window_days']:
    rejected['fuera_de_plazo']=rejected.get('fuera_de_plazo',0)+1;continue
   kind,sector,skills,places,trigger=(strategic[k] for k in ('kind','sector','skills','territory_terms','trigger'))
   url=article_link(final,url) or url;retrieved=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
   desc=f'{strategic["category"]}: {sector}. Línea de exploración: {strategic["theme"]}; señal: «{trigger}». Sin licitación asociada verificada; no acredita demanda, financiación ni ausencia de la solución en otro territorio.'
   found.append(dict(id='NEWS-'+hashlib.sha256(url.encode()).hexdigest()[:20],title=title,kind=kind,sector=sector,org=label,region=strategic['reference_region'],description=desc,skills=skills,requirements=[],amount=None,deadline=None,url=url,origin='Público',gate='Por contrastar',weeks=None,updated=dt.date.today().isoformat(),published=pub,source=label,source_id=url,source_status='Señal periodística · no licitación',requirement_origin='Clasificación heurística de noticia pública',acquisition='web_live',retrieved_at=retrieved,news={'publisher':label,'published':pub,'publication_basis':date_basis,'retrieved_at':retrieved,'section':root,'trigger':trigger,'territory_terms':places,'content_basis':'Titular y contenido público disponible; sin inferir un contrato','sha256':hashlib.sha256(data).hexdigest(),'strategic':strategic}))
  except (InterruptedError,TimeoutError) as e:
   checked-=1;issues.append({'url':url,'message':str(e)[:250]});break
  except Exception as e:read_errors+=1;issues.append({'url':url,'message':str(e)[:250]})
  finally:progress(discovered=new_count,checked=checked,selected=len(found),rejected=dict(rejected),pending=total-checked,target=limit,pages=pages,read_errors=read_errors)
 if pages and not queue and not seen:issues.append({'url':root,'message':'No se localizaron enlaces de artículos reconocibles; cobertura no acreditada'})
 return {'section':actual,'coverage':'páginas pendientes' if queue else 'sin más páginas enlazadas reconocidas','target':limit,'window_settings':settings,'discovered':new_count,'checked':checked,'rejected':rejected,'pending':total-checked,'pages':pages,'read_errors':read_errors,'next':queue[0] if queue else None,'cursor':{'pages':queue,'visited':sorted(visited),'seen':sorted(seen),'candidates':candidates[checked:]},'issues':issues,'signals':[{'url':x['url'],'published':x['published'],'sha256':x['news']['sha256']} for x in found]},found
