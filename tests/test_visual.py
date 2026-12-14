import os
"""Browser regression checks on isolated fixtures; no records are shipped or saved to the app database."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('DELATAM_TEST_CHROMIUM'),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1500,'height':1000}, device_scale_factor=1)
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content((root/'front'/'index.html').read_text());page.wait_for_selector('#view h1')
    assert page.evaluate('db.opportunities.length')==0
    # Fixtures exist only in this isolated browser context and are never exported.
    page.evaluate('''() => {const base={id:'TEST-VISUAL',title:'PRUEBA DE INTERFAZ · Consultoría de datos e IA',org:'Organismo de prueba',region:'Euskadi',kind:'Licitación',sector:'Administración digital',description:'Caso ficticio exclusivo de prueba de interfaz',skills:['ia','datos','integración'],requirements:[],amount:250000,deadline:'2099-12-30',url:'https://example.org/prueba',source:'Fixture de prueba',origin:'Público',gate:'Pendiente',acquisition:'api_live',retrieved_at:'2026-12-12T12:00:00Z'};db.opportunities=[base,{...base,id:'TEST-NEWS',kind:'Necesidad',amount:null,title:'PRUEBA DE INTERFAZ · Necesidad sanitaria',sector:'Sanidad',news:{trigger:'plan',territory_terms:['Bilbao']},published:'2026-12-12',deadline:null}];openOp(base.id)}''')
    page.wait_for_selector('#plan-section')
    assert 'N/D' in page.locator('#view').inner_text() and page.locator('.v-gauge').count()==1
    assert page.evaluate('planning(db.opportunities[0]).needed')==4
    assert page.evaluate('planning(db.opportunities[0]).team.length')==4
    assert page.evaluate('analyze(db.opportunities[0]).score') is None
    assert page.evaluate('analyze(db.opportunities[0]).coverage') is None
    assert page.evaluate('planning(db.opportunities[0]).income')==225000
    assert page.evaluate('(()=>{let p=planning(db.opportunities[0]);return p.profit===p.income-p.execution-p.prepCost})()')
    assert 'Riesgos a gestionar' in page.locator('#view').inner_text()
    assert 'Oportunidades a explorar' in page.locator('#view').inner_text()
    page.locator('#pweeks').fill('24');page.get_by_role('button',name='Recalcular escenario').click();assert page.evaluate('planning(db.opportunities[0]).config.weeks')==24
    page.get_by_role('button',name='Restablecer hipótesis').click();assert page.evaluate('planning(db.opportunities[0]).config.weeks')==12
    page.locator('#phours').fill('41');page.get_by_role('button',name='Recalcular escenario').click();assert page.evaluate('planning(db.opportunities[0]).config.hours')==16
    page.locator('#phours').fill('16');page.evaluate('openOp("TEST-NEWS")');assert page.evaluate('planning(db.opportunities[1]).profit') is None
    page.locator('#pincome').fill('150000');page.get_by_role('button',name='Recalcular escenario').click();assert page.evaluate('planning(db.opportunities[1]).income')==150000
    page.evaluate('openOp("TEST-VISUAL")');page.evaluate('document.querySelectorAll(".toast").forEach(e=>e.remove());window.scrollTo(0,0)')
    page.locator('#plan-section').scroll_into_view_if_needed()
    page.locator('#plan-economy').scroll_into_view_if_needed()
    assert not errors,errors
    browser.close()
print('OK: base vacía, fichas de prueba, matching de escenario, cálculos, edición, riesgos, noticias con importe desconocido y separación de datos contractuales.')
