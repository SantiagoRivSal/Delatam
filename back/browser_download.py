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
