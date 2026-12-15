import shutil, os, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class RadarUIR3(unittest.TestCase):
 def test_compact_diagnostics(self):
  try:from playwright.sync_api import sync_playwright
  except ImportError:self.skipTest('Playwright no instalado')
  with sync_playwright() as pw:
   exe=os.getenv('DELATAM_TEST_CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
   browser=pw.chromium.launch(headless=True,**({'executable_path':exe} if exe else {}))
   try:
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((ROOT/'front/index.html').read_text(),wait_until='domcontentloaded')
    page.evaluate('''() => {newsCollapsed=false;newsJob={id:'R3',running:false,status:'done',settings:{needs:730,references:730},sources:{'Noticias · Datos.gob.es · Blog':{status:'partial',discovered:8,checked:8,target:8,pages:2,selected:0,rejected:{sin_encaje_consultoria:2},read_errors:6,pending:0,issues:[{message:'Fecha de publicación no localizada',url:'https://datos.gob.es/es/blog/'+ 'a'.repeat(500)}]}}};go('radar')}''')
    mon=page.locator('#news-monitor');self.assertEqual(mon.locator('h2').inner_text(),'Monitor de búsqueda');self.assertEqual(mon.locator('tbody .chip').inner_text(),'Parcial');self.assertEqual(mon.locator('th').count(),9);self.assertEqual(mon.locator('tbody td').nth(6).inner_text(),'2 / 6');self.assertNotIn('a'*100,mon.inner_text());self.assertFalse(mon.get_by_text('Fecha de publicación no localizada',exact=True).is_visible());mon.get_by_text('Ver detalle',exact=True).click();self.assertTrue(mon.get_by_text('Fecha de publicación no localizada',exact=True).is_visible());self.assertEqual(mon.get_by_role('link',name='Abrir fuente ↗').count(),1)
    self.assertTrue(page.evaluate("() => document.documentElement.scrollWidth <= innerWidth+1"));self.assertEqual(errors,[])
   finally:browser.close()
