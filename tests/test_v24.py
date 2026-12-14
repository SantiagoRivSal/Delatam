import os
"""Isolated fixtures: no fixture records are shipped as data."""
import sys,pathlib,io,zipfile,os,tempfile,base64
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"back"))
import crawler,browser_download,fitz
from playwright.sync_api import sync_playwright
root='https://www.contratacion.euskadi.eus/contenidos/anuncio_contratacion/expjaso12345/es_doc/'
pdf=fitz.open();p=pdf.new_page();p.insert_text((50,50),'Duracion del contrato: 21 meses. Equipo minimo de 3 personas.');raw=pdf.tobytes();pdf.close();z=io.BytesIO()
with zipfile.ZipFile(z,'w') as f:f.writestr('Pliego.pdf',raw)
# Mock actual browser network at route level, including JavaScript-generated download.
# Test Chromium interaction directly with a data fixture in isolated context.
chromium=os.environ.get('DELATAM_TEST_CHROMIUM') or os.environ.get('DELATAM_CHROMIUM')
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=chromium,headless=True)
 ctx=browser.new_context(accept_downloads=True)
 page=ctx.new_page();payload=base64.b64encode(z.getvalue()).decode()
 page.set_content(f'<button id="dl">Descarga de los ficheros</button><script>document.getElementById("dl").onclick=()=>{{let a=document.createElement("a");a.href=URL.createObjectURL(new Blob([Uint8Array.from(atob("{payload}"), c=>c.charCodeAt(0))],{{type:"application/zip"}}));a.download="pliegos.zip";a.click()}}</script>')
 with page.expect_download(timeout=8000) as ev:page.get_by_role('button',name=browser_download.BUTTON).click()
 path=pathlib.Path(ev.value.path());assert path.read_bytes()==z.getvalue();ctx.close();assert not path.exists();browser.close()
# Full crawler integration with injected browser adapter, no actual public requests.
def http(url,*args):
 if url!=root:raise ValueError('fixture no disponible')
 return b'<html><button>Descarga de los ficheros</button></html>','text/html','',url
def dyn(url,net,limit,seconds):return [(root+'descargar.zip',z.getvalue(),'pliegos.zip')],[(root,b'<html><p>Documentos recuperados</p></html>','Ficheros')],[]
r=crawler.crawl({'url':root},fetch=http,browser_fetch=dyn);assert r['browser_downloads']==1 and len(r['documents'])==1 and r['candidates'];assert r['documents'][0]['url'].endswith('descargar.zip')
# Test team priority and conditional economic scenario in browser.
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=chromium,headless=True);page=browser.new_page(viewport={'width':1500,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content((ROOT/'front'/'index.html').read_text());page.wait_for_selector('#view h1');assert page.evaluate('db.opportunities.length')==0
 page.evaluate('''() => {let op={id:'TEST-V24',title:'PRUEBA · Consultoría de IA',org:'Organismo de prueba',region:'Euskadi',kind:'Licitación',sector:'Administración digital',description:'Fixture aislada',skills:['ia','datos','integración'],requirements:[],amount:250000,deadline:'2099-12-30',url:'https://example.org/prueba',source:'Fixture',origin:'Público',gate:'Pendiente',acquisition:'api_live',retrieved_at:'2026-12-12T12:00:00Z'};db.opportunities=[op];db.people.filter(p=>staffTier(p)===0&&p.role==='Especialista IA').forEach(p=>p.future=0);openOp(op.id)}''')
 page.wait_for_selector('#staff-options');assert page.evaluate('planning(db.opportunities[0]).team.every(p=>!p.external)');assert page.evaluate('planning(db.opportunities[0]).alternatives.some(r=>r.role==="Especialista IA"&&r.people.length)')
 page.locator('#staff-options input[type=checkbox]').first.check();assert page.evaluate('planning(db.opportunities[0]).external.length')==1
 assert page.evaluate('(()=>{let p=planning(db.opportunities[0]);return p.transferCost===p.premiumCost+p.coordinationCost&&p.transferCost>0&&p.profit===p.income-p.execution-p.prepCost})()');assert page.evaluate('analyze(db.opportunities[0]).score') is None
 page.locator('#staff-options').scroll_into_view_if_needed();page.locator('#plan-economy').scroll_into_view_if_needed();page.locator('#staff-options input[type=checkbox]:checked').first.click();assert page.evaluate('planning(db.opportunities[0]).external.length')==0
 page.evaluate('go("config")');page.get_by_text('Equipo propio y movilidad interna').wait_for();assert not errors,errors;browser.close()
print('OK v2.4: Chromium descarga temporal, borrado de archivo, integración ZIP, prioridad propia, elección externa, recargos, escenarios y configuración. Sin acceso HTTP real.')
