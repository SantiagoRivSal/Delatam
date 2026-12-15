"""Read-only public document download fallback. Chromium isolated per page, no credentials.
The caller receives bytes; temporary browser downloads are deleted on exit.
"""
import re, pathlib, tempfile, time, urllib.parse as u
BUTTON=re.compile(r'^\s*(?:descarga de los ficheros|descargar (?:todos los )?(?:ficheros|documentos|archivos)|descargar documentación|descarga de documentación|fitxategiak deskargatu)\s*$',re.I)
TAB=re.compile(r'^\s*(?:Ficheros|Documentos|Documentación|Tablón Anuncios|Aclaraciones)\s*$',re.I)
DENY=re.compile(r'login|logout|autentic|KPELicitacion|/oferta/|/inscripcion|/registro|/firma|/suscri',re.I)
def retrieve(url,network,limit,seconds):
 from playwright.sync_api import sync_playwright,TimeoutError as PWTimeout
 from .crawler import canon,ensure_public,UA
 if not canon(url) or DENY.search(url):raise PermissionError('URL no apta para navegador documental')
 if not network.allowed(url,seconds):raise PermissionError('robots.txt impide la consulta')
 ensure_public(url);start=time.monotonic(); host=u.urlsplit(url).hostname
 def remaining():return max(1,int((seconds-(time.monotonic()-start))*1000))
 def family(h):
  # Allow only the same public host and its parent institutional domain (Euskadi uses several subdomains).
  return h==host or (host.endswith('.euskadi.eus') and h.endswith('.euskadi.eus'))
 files=[];pages=[];issues=[]
 with tempfile.TemporaryDirectory(prefix='delatam-doc-') as tmp,sync_playwright() as pw:
  import os
  opts={'headless':True,'downloads_path':tmp,'timeout':min(remaining(),15000)}
  if os.environ.get('DELATAM_CHROMIUM'):opts['executable_path']=os.environ['DELATAM_CHROMIUM']
  browser=pw.chromium.launch(**opts)
  context=browser.new_context(accept_downloads=True,user_agent=UA,service_workers='block')
  permitted={};requests=[0];clicking=[False]
  def guard(route):
   r=route.request;v=r.url;h=u.urlsplit(v).hostname or '';requests[0]+=1
   # POST is not necessary for normal crawling; allow download-only POST explicitly, never tender submission.
   if requests[0]>180 or remaining()<=1 or not canon(v) or not family(h) or DENY.search(v) or r.method not in ('GET','HEAD') and not (clicking[0] and r.method=='POST' and re.search(r'descarg|download|ficher|zip',u.urlsplit(v).path,re.I)):
    route.abort();return
   try:
    if v not in permitted:
     ensure_public(v);permitted[v]=network.allowed(v,max(1,remaining()/1000))
    if not permitted[v]:route.abort();return
    route.continue_()
   except Exception:route.abort()
  context.route('**/*',guard)
  try:
   page=context.new_page();page.set_default_timeout(4000)
   page.goto(url,wait_until='domcontentloaded',timeout=min(remaining(),15000))
   def snapshot(label):
    if canon(page.url) and family(u.urlsplit(page.url).hostname or ''):pages.append((page.url,page.content().encode('utf-8'),label))
   snapshot('Página dinámica')
   # Prefer the bulk button. Only named controls, not arbitrary scripts/forms.
   def find_control(pattern):
    for loc in (page.get_by_role('link',name=pattern),page.get_by_role('button',name=pattern),page.get_by_text(pattern,exact=True)):
     for i in range(min(loc.count(),8)):
      if loc.nth(i).is_visible():return loc.nth(i)
    return None
   control=find_control(BUTTON)
   if control is not None and remaining()>1000:
    try:
     clicking[0]=True
     with page.expect_download(timeout=min(remaining(),12000)) as pending:control.click(timeout=min(remaining(),4000))
     dl=pending.value
     # Browser downloads into its private temp directory. Read only bounded bytes.
     path=pathlib.Path(dl.path());size=path.stat().st_size
     if size>limit:raise ValueError('Descarga dinámica supera el límite')
     source=canon(dl.url) or canon(page.url)
     if not source or not family(u.urlsplit(source).hostname or ''):raise PermissionError('Descarga fuera del portal')
     raw=path.read_bytes()
     if not (raw.startswith(b'%PDF-') or raw.startswith(b'PK\x03\x04')):raise ValueError('Descarga no es PDF ni ZIP')
     files.append((source,raw,dl.suggested_filename));dl.delete()
    except PWTimeout:issues.append('El botón público no produjo una descarga en el tiempo permitido.')
    finally:clicking[0]=False
   else:issues.append('No se encontró un botón público de descarga visible.')
   # Read explicit document tabs, not other actions. The crawler follows links found here.
   for name in ('Ficheros','Documentación','Documentos','Tablón Anuncios','Aclaraciones'):
    if remaining()<1500:break
    loc=find_control(re.compile(r'^\s*'+re.escape(name)+r'\s*$',re.I))
    if loc is None:continue
    try:loc.click(timeout=min(remaining(),2500));page.wait_for_timeout(min(350,remaining()));snapshot('Pestaña '+name)
    except Exception:continue
  finally:
   context.close();browser.close()
 return files,pages,issues


def economic_tab(url,network,seconds=15):
 """Read the public Datos Económicos tab; no downloads, forms or submissions."""
 from playwright.sync_api import sync_playwright
 from .crawler import canon,ensure_public,UA
 from .expansion import economic_meta
 from types import SimpleNamespace
 import os
 hosts=('www.contratacion.euskadi.eus','contratacion.euskadi.eus','www.euskadi.eus','euskadi.eus')
 if not canon(url) or u.urlsplit(url).hostname not in hosts or '/anuncio_contratacion/' not in u.urlsplit(url).path or DENY.search(url):raise PermissionError('Ficha económica no autorizada')
 ensure_public(url)
 if not network.allowed(url,seconds):raise PermissionError('robots.txt impide la consulta')
 end=time.monotonic()+seconds
 def ms():return max(1,int((end-time.monotonic())*1000))
 with sync_playwright() as pw:
  opts={'headless':True,'timeout':ms()}
  if os.environ.get('DELATAM_CHROMIUM'):opts['executable_path']=os.environ['DELATAM_CHROMIUM']
  browser=pw.chromium.launch(**opts)
  context=browser.new_context(user_agent=UA,service_workers='block',accept_downloads=False)
  count=0;allowed={}
  def guard(route):
   nonlocal count
   count+=1;r=route.request;v=r.url;h=u.urlsplit(v).hostname or ''
   try:
    if count>120 or ms()<=1 or not canon(v) or not (h=='euskadi.eus' or h.endswith('.euskadi.eus')) or DENY.search(v) or r.method not in ('GET','HEAD') or r.resource_type in ('image','font','media'):return route.abort()
    if v not in allowed:
     ensure_public(v);allowed[v]=network.allowed(v,max(1,ms()/1000))
    if allowed[v]:return route.continue_()
   except Exception:pass
   route.abort()
  context.route('**/*',guard)
  try:
   page=context.new_page();page.goto(url,wait_until='domcontentloaded',timeout=ms())
   pattern=re.compile(r'^\s*Datos\s+Econ[oó]micos\s*$',re.I)
   clicked=False;best={'estimated_value':None,'budget_net':None,'budget_gross':None}
   # Some portals render the notice in an iframe; only inspect approved institutional frames.
   def frames():return [f for f in page.frames if u.urlsplit(f.url).hostname in hosts]
   def sample():
    for frame in frames():
     try:
      panels=frame.locator('[role=tabpanel]:visible')
      text=' '.join(panels.all_inner_texts()) if panels.count() else frame.locator('body').inner_text(timeout=min(1000,ms()))
      # A visible summary may contain net while the tab contains gross and estimated.
      found=economic_meta(SimpleNamespace(words=[text]))
      for k in best:
       if found.get(k) is not None:best[k]=found[k]
     except Exception:continue
   sample()
   if all(v is not None for v in best.values()):return best
   for frame in frames():
    for locator in (frame.get_by_role('tab',name=pattern),frame.get_by_role('link',name=pattern),frame.get_by_role('button',name=pattern),frame.get_by_text(pattern,exact=True)):
     for i in range(min(locator.count(),8)):
      control=locator.nth(i)
      if control.is_visible():
       try:control.click(timeout=min(3000,ms()));clicked=True;break
       except Exception:continue
     if clicked:break
    if clicked:break
   # Wait for the actual economic values, not the net label already visible in the summary.
   until=min(end,time.monotonic()+(6 if clicked else 2))
   while time.monotonic()<until:
    sample()
    if all(v is not None for v in best.values()):break
    page.wait_for_timeout(min(250,ms()))
   if u.urlsplit(page.url).hostname not in hosts:raise PermissionError('Navegación fuera del portal')
   if not any(v is not None for v in best.values()):raise ValueError('No se localizaron importes en la pestaña económica visible')
   return best

  finally:
   context.close();browser.close()

def navarra_open_pages(network,check=lambda:None):
 """Use the official read-only search form; follow visible pagination controls."""
 from playwright.sync_api import sync_playwright
 from .crawler import canon,ensure_public,UA
 import os
 url='https://hacienda.navarra.es/sicpportal/mtoBuscadorAnuncios.aspx'
 if not network.allowed(url,30):raise PermissionError('robots.txt no permite el buscador')
 pages=[];seen=set()
 with sync_playwright() as pw:
  opts={'headless':True,'timeout':60000}
  if os.getenv('DELATAM_CHROMIUM'):opts['executable_path']=os.environ['DELATAM_CHROMIUM']
  browser=pw.chromium.launch(**opts);context=browser.new_context(user_agent=UA,service_workers='block',accept_downloads=False)
  allowed={}
  def guard(route):
   r=route.request;v=r.url;p=u.urlsplit(v)
   try:
    check()
    if not canon(v) or p.hostname!='hacienda.navarra.es' or r.resource_type in ('image','font','media') or (r.method not in ('GET','HEAD') and not (r.method=='POST' and p.path.lower() in ('/sicpportal/mtobuscadoranuncios.aspx','/sicpportal/mtoanuncioslicitacion.aspx'))):return route.abort()
    if v not in allowed:ensure_public(v);allowed[v]=network.allowed(v,30)
    if allowed[v]:return route.continue_()
   except Exception:pass
   route.abort()
  context.route('**/*',guard)
  try:
   page=context.new_page();page.set_default_timeout(30000);page.goto(url,wait_until='domcontentloaded',timeout=60000)
   checkbox=page.get_by_role('checkbox',name=re.compile('plazo de presentaci[oó]n abierto',re.I))
   if checkbox.count()!=1:checkbox=page.get_by_label(re.compile('plazo de presentaci[oó]n abierto',re.I))
   if checkbox.count()!=1:checkbox=page.locator('input[type=checkbox][id*="plazo" i],input[type=checkbox][name*="plazo" i]')
   if checkbox.count()!=1:raise ValueError('No se reconoció la casilla de plazo abierto')
   checkbox.check()
   button=page.get_by_role('button',name=re.compile(r'^\s*buscar\s*$',re.I))
   if button.count()!=1:raise ValueError('No se reconoció el botón Buscar')
   button.click();page.wait_for_load_state('domcontentloaded')
   while True:
    check()
    links=tuple(sorted(set(page.locator('a[href*="AnunciosModalidad" i]').evaluate_all('(xs)=>xs.map(x=>x.href)'))))
    if links in seen:return pages,['El buscador devolvió una página repetida; cobertura parcial.']
    if not links:
     if re.search(r'no se han encontrado|0\s+(?:anuncios|resultados)',page.locator('body').inner_text(),re.I):return pages+[page.content()]
     raise ValueError('No se reconocieron los resultados del buscador')
    seen.add(links);pages.append(page.content())
    next_control=None
    for loc in (page.get_by_role('button',name=re.compile(r'siguiente|p[aá]gina siguiente|^>+$',re.I)),page.get_by_role('link',name=re.compile(r'siguiente|^>+$',re.I)),page.locator('input[title*="siguiente" i],input[alt*="siguiente" i],input[id*="siguiente" i],input[id*="next" i]')):
     for i in range(loc.count()):
      if loc.nth(i).is_visible() and loc.nth(i).is_enabled():next_control=loc.nth(i);break
     if next_control is not None:break
    if next_control is None:
     # If the page says there are more results, expose failure instead of claiming full coverage.
     m=re.search(r'\b(\d+)\s+de\s+(\d+)\b',page.locator('body').inner_text())
     if m and int(m[1])<int(m[2]):return pages,['Paginación del buscador no reconocida; cobertura parcial.']
     break
    next_control.click();page.wait_for_load_state('domcontentloaded')
   return pages
  except Exception as exc:
   if pages:return pages,[str(exc)]
   raise
  finally:context.close();browser.close()
