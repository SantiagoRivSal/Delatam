import os
"""Centro de datos: browser tests with isolated UI fixtures; seed stays empty."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('DELATAM_TEST_CHROMIUM'),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1500,'height':1000})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((root/'front'/'index.html').read_text());page.wait_for_selector('#view h1')
    page.evaluate("go('data')")
    assert page.locator('.dc-panel').count()==5
    assert page.locator('.dc-panel[open]').count()==0
    assert page.get_by_role('heading',name='Centro de datos',exact=True).is_visible()
    assert not page.get_by_role('heading',name='Diagnóstico de captación de licitaciones').is_visible()
    if os.environ.get('DELATAM_PREVIEW_PATH'):
        page.screenshot(path=os.environ['DELATAM_PREVIEW_PATH'])
    page.evaluate('''() => {let b={id:'a',title:'PRUEBA',org:'Prueba',region:'Euskadi',kind:'Licitación',opening_confirmed:true,deadline:'2099-12-30',sector:'Gestión pública transversal',description:'Prueba',skills:['datos'],requirements:[],amount:250000,url:'https://example.org/a',origin:'Público',acquisition:'api_live',retrieved_at:'2026-12-12T12:00:00Z',tender_policy:{policy_version:'2.6.2',status:'admitida',theme:'Datos, IA y analítica'}};db.opportunities=[b,{...b,id:'old',deadline:'2000-01-01'}];tenderJob={id:'test',running:true,elapsed:20,sources:{'FUENTE PRUEBA':{status:'error',error:'HTTP 500'}}};newsJob={id:'news',running:false,elapsed:10,sources:{'NOTICIAS PRUEBA':{status:'done',checked:3}}};render()}''')
    assert page.locator('.dc-kpis .kpi').nth(0).locator('.number').inner_text()=='1'
    assert page.locator('.dc-kpis .kpi').nth(3).locator('.number').inner_text()=='1'
    page.locator('#data-panel-tenders > summary').click();assert page.locator('#data-panel-tenders').get_attribute('open') is not None
    assert page.get_by_role('heading',name='Diagnóstico de captación de licitaciones').is_visible()
    page.evaluate('render()');assert page.locator('#data-panel-tenders').get_attribute('open') is not None
    page.locator('#data-panel-tenders > summary').click();assert not page.get_by_role('heading',name='Diagnóstico de captación de licitaciones').is_visible()
    page.evaluate("go('tenders')");page.get_by_role('button',name='Ver diagnóstico de fuentes').click();assert page.locator('#data-panel-tenders').get_attribute('open') is not None
    page.evaluate("go('radar')");page.get_by_role('button',name='Ver diagnóstico de noticias').click();assert page.locator('#data-panel-radar').get_attribute('open') is not None
    assert page.locator('.dc-panel[open]').count()==1
    assert page.locator('#radar-needs').is_visible()
    for key in ['documents','activity','reference']:
        page.locator('#data-panel-'+key+' > summary').click();assert page.locator('#data-panel-'+key).get_attribute('open') is not None
    assert page.get_by_role('button',name='Continuar rastreo pendiente').is_visible()
    assert page.get_by_role('button',name='Exportar datos JSON').is_visible()
    assert page.get_by_role('heading',name='Registro de procesamiento').is_visible()
    assert not errors,errors
    browser.close()
print('OK v2.6.5: resumen real, cinco paneles, navegación directa, estado al renderizar y acciones técnicas conservadas')
