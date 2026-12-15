"""Prueba opcional de renderizado Chromium, sin red ni escritura de datos."""
import os
from pathlib import Path
import shutil
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

class UITest(unittest.TestCase):
    def test_navigation(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('Instala Playwright para la prueba de interfaz.')
        with sync_playwright() as pw:
            executable = os.getenv('DELATAM_TEST_CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
            kwargs = {'executable_path': executable} if executable else {}
            browser = pw.chromium.launch(headless=True, **kwargs)
            try:
                page = browser.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.set_content((ROOT / 'front' / 'index.html').read_text(encoding='utf-8'), wait_until='domcontentloaded')
                for section in ['dashboard','tenders','radar','people','products','history','compare','decisions','data','config']:
                    page.evaluate('(section)=>go(section)', section)
                    self.assertGreater(page.locator('#view h1').count(), 0, section)
                # La búsqueda de licitaciones empieza a cero aunque existan registros históricos.
                page.evaluate("""() => {
                    const day=new Date(Date.now()+864000000).toISOString().slice(0,10);
                    const sample=id=>({id,title:'Consultoría de prueba '+id,org:'Fuente pública',region:'Euskadi',sector:'Gestión pública transversal',origin:'Público',acquisition:'api_live',retrieved_at:day+'T12:00:00Z',kind:'Licitación',deadline:day,opening_confirmed:true,skills:[],requirements:[],tender_policy:{policy_version:'2.6.2',status:'admitida'},amount:10000,gate:'Pendiente'});
                    db.opportunities=[];
                    tenderJob={id:'test-tenders',running:true,status:'running',elapsed:0,accepted_ids:[],sources:{A:{status:'running'}}};globalThis.fixtureTender=sample;go('tenders');
                }""")
                tm=page.locator('#tender-monitor')
                self.assertEqual(tm.locator('.kpi').nth(2).locator('.number').inner_text(),'0')
                self.assertEqual(page.locator('#tender-kpis .number').nth(0).inner_text(),'0')
                self.assertEqual(page.locator('#view tr.click').count(),0)
                page.evaluate("""() => {db.opportunities=[fixtureTender('NEW'),fixtureTender('SHARED')];tenderJob.accepted_ids=['NEW','SHARED'];tenderJob.running=false;tenderJob.status='done';render()}""")
                self.assertEqual(tm.locator('.kpi').nth(2).locator('.number').inner_text(),'2')
                self.assertEqual(page.locator('#tender-kpis .number').nth(0).inner_text(),'2')
                self.assertEqual(page.locator('#view tr.click').count(),2)
                # Simula una búsqueda sin consultar fuentes externas.
                page.evaluate("""() => {
                    newsJob={id:'test-radar',running:true,status:'running',elapsed:12,
                        sources:{'Fuente de prueba':{status:'running',discovered:10,checked:4,selected:2}}};
                    newsCollapsed=false; go('radar');
                }""")
                monitor = page.locator('#news-monitor')
                self.assertTrue(monitor.get_by_text('Fuente de prueba', exact=True).is_visible())
                monitor.get_by_role('button', name='Minimizar detalle de fuentes').click()
                self.assertEqual(monitor.locator('table').count(), 0)
                self.assertTrue(monitor.get_by_text('Artículos revisados', exact=True).is_visible())
                self.assertTrue(monitor.get_by_role('button', name='Cancelar búsqueda').is_visible())
                self.assertEqual(monitor.get_by_role('button', name='Mostrar detalle de fuentes').get_attribute('aria-expanded'), 'false')
                # El refresco del monitor y la navegación respetan el estado plegado.
                page.evaluate("""() => {newsJob.sources['Fuente de prueba'].checked=8; $('news-monitor').innerHTML=newsMonitorView();}""")
                self.assertEqual(monitor.locator('table').count(), 0)
                page.evaluate("() => {go('dashboard'); go('radar');}")
                self.assertEqual(monitor.locator('table').count(), 0)
                monitor.get_by_role('button', name='Mostrar detalle de fuentes').click()
                self.assertTrue(monitor.get_by_text('Fuente de prueba', exact=True).is_visible())
                self.assertIn('8 /', monitor.locator('table').inner_text())
                self.assertEqual(monitor.get_by_role('button', name='Minimizar detalle de fuentes').get_attribute('aria-expanded'), 'true')
                # Tres registros históricos, dos pertenecen a la búsqueda actual.
                page.evaluate("""() => {
                    const day=new Date().toLocaleDateString('sv-SE',{timeZone:'Europe/Madrid'});
                    const sample=(id,category)=>({id,title:'Señal '+id,org:'Fuente pública',region:'Navarra',sector:'Sanidad',origin:'Público',acquisition:'web_live',retrieved_at:day+'T12:00:00Z',kind:'Problema',skills:[],requirements:[],published:day,news:{strategic:{policy_version:'2.6.3',status:'admitida',category}}});
                    db.opportunities=[sample('NEWS-A','Necesidad pública'),sample('NEWS-B','Iniciativa pública')];
                    newsBusy=false;newsJob={id:'test-radar',running:false,status:'done',elapsed:2,settings:{needs:730,references:730},accepted_ids:['NEWS-A','NEWS-B'],sources:{A:{status:'done',selected:2},B:{status:'done',selected:1}}};
                    go('radar');
                }""")
                self.assertEqual(page.locator('#radar-kpis .number').all_text_contents(), ['1','1','0','0'])
                self.assertEqual(monitor.locator('.kpi').nth(2).locator('.number').inner_text(),'2')
                self.assertEqual(page.locator('#view tr.click').count(),2)
                self.assertEqual(errors, [])
            finally:
                browser.close()

if __name__ == '__main__':
    unittest.main()
