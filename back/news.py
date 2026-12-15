"""Public press discovery: regional HTML sections and Irekia RSS, no login/paywall bypass.
Only articles retrieved from the network and with a public-sector signal become candidates.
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
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.pages=[];self.archive_anchors=[];self.archive_a=None;self.a=None;self.meta={};self.head=[];self.h=False;self.p=False;self.paras=[];self.current=[];self.skip=0
 def handle_starttag(self,t,attrs):
  d=dict(attrs)
  if t in ('script','style','nav','footer','header'):self.skip+=1
  if t=='meta':
   k=d.get('property') or d.get('name') or d.get('itemprop');v=d.get('content')
   if k and v:self.meta[k.lower()]=v
  if t=='time' and d.get('datetime'):self.meta.setdefault('datepublished',d['datetime'])
  if t in ('a','link') and 'next' in d.get('rel','').lower().split():self.pages.append(d.get('href',''))
  if t=='a':self.archive_a=[d.get('href',''),'']
  if t=='a' and not self.skip:self.a=[d.get('href',''),'']
  if t=='h1' and not self.skip:self.h=True
  if t=='p' and not self.skip:self.p=True;self.current=[]
 def handle_endtag(self,t):
  if t in ('script','style','nav','footer','header'):self.skip=max(0,self.skip-1)
  if t=='a' and self.archive_a:self.archive_anchors.append(tuple(self.archive_a));self.archive_a=None
  if t=='a' and self.a:self.links.append(tuple(self.a));self.a=None
  if t=='h1':self.h=False
  if t=='p' and self.p:self.paras.append(' '.join(self.current));self.p=False
 def handle_data(self,d):
  if self.archive_a:self.archive_a[1]+=' '+d.strip()
  if self.skip:return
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
def parse_date(s):
 try:return dt.datetime.fromisoformat(s.replace('Z','+00:00')).date().isoformat()
 except (ValueError,TypeError,AttributeError):
  try:return parsedate_to_datetime(s).date().isoformat()
  except (ValueError,TypeError,AttributeError):
   try:return dt.datetime.strptime(s.strip(),'%d/%m/%Y').date().isoformat()
   except (ValueError,TypeError,AttributeError):return None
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
 q=dict(u.parse_qsl(p.query));pagination=any(re.search(r'(^page$|^paged$|^p$|_cur$|^offset$|^start$)',k,re.I) for k in q)
 numbered=bool(re.fullmatch(r'\d+|siguiente|next|anterior|mas noticias|ver mas|›|»|→',norm(text).strip()))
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
     links=[(h,t,(m.group(1) if (m:=re.match(r'^(\d{2}/\d{2}/\d{4})(?:\s|$)',t)) else '')) for h,t,_ in links]
   queue.pop(0);visited.add(page);visited.add(actual);pages+=1
   for h,t,explicit in nextlinks:
    nxt=archive_link(h,t,actual,root,explicit)
    if nxt and nxt not in visited and nxt not in queue:queue.append(nxt)
   for href,title,published in links:
    url=article_link(href,actual)
    if not url or url in seen or len(title)<16:continue
    seen.add(url)
    if not (re.search(policy.SIGNAL,norm(title)) or re.search(policy.REFERENCE,norm(title))):continue
    candidates.append((url,title,published));new_count+=1
  except Exception as e:
   issues.append({'url':page,'message':str(e)[:250]});break
 candidates.sort(key=lambda x: -int(any(re.search(pat,norm(x[1])) for _,pat,_ in policy.RULES)))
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
   schema_date=re.search(r'"datePublished"\s*:\s*"([^"]+)"',html,re.I)
   pub=parse_date(p.meta.get('article:published_time') or p.meta.get('datepublished') or p.meta.get('date') or (schema_date.group(1) if schema_date else '') or published)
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
   found.append(dict(id='NEWS-'+hashlib.sha256(url.encode()).hexdigest()[:20],title=title,kind=kind,sector=sector,org=label,region=strategic['reference_region'],description=desc,skills=skills,requirements=[],amount=None,deadline=None,url=url,origin='Público',gate='Por contrastar',weeks=None,updated=dt.date.today().isoformat(),published=pub,source=label,source_id=url,source_status='Señal periodística · no licitación',requirement_origin='Clasificación heurística de noticia pública',acquisition='web_live',retrieved_at=retrieved,news={'publisher':label,'published':pub,'retrieved_at':retrieved,'section':root,'trigger':trigger,'territory_terms':places,'content_basis':'Titular y contenido público disponible; sin inferir un contrato','sha256':hashlib.sha256(data).hexdigest(),'strategic':strategic}))
  except Exception as e:read_errors+=1;issues.append({'url':url,'message':str(e)[:250]})
  finally:progress(discovered=new_count,checked=checked,selected=len(found),rejected=dict(rejected),pending=total-checked,target=limit,pages=pages,read_errors=read_errors)
 return {'section':actual,'target':limit,'window_settings':settings,'discovered':new_count,'checked':checked,'rejected':rejected,'pending':total-checked,'pages':pages,'read_errors':read_errors,'next':queue[0] if queue else None,'cursor':{'pages':queue,'visited':sorted(visited),'seen':sorted(seen),'candidates':candidates[checked:]},'issues':issues,'signals':[{'url':x['url'],'published':x['published'],'sha256':x['news']['sha256']} for x in found]},found
