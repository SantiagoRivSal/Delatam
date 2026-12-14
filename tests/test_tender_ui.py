import os
"""Browser test: only synthetic data in the isolated test context."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('DELATAM_TEST_CHROMIUM'),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1500,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content((root/'front'/'index.html').read_text());page.wait_for_selector('#view h1')
    assert page.evaluate('db.opportunities.length')==0
    page.evaluate('''() => {let b={id:'a',title:'PRUEBA CONSULTORIA',org:'Prueba',region:'Euskadi',kind:'Licitación',opening_confirmed:true,deadline:'2099-12-30',sector:'Administración digital',description:'Prueba',skills:['datos'],requirements:[],amount:250000,url:'https://example.org/a',origin:'Público',acquisition:'api_live',retrieved_at:'2026-12-12T12:00:00Z',tender_policy:{policy_version:'2.6.2',status:'admitida',theme:'Datos, IA y analítica',reason:'Objeto relevante',field:'título',evidence:'PRUEBA CONSULTORIA',cpv:[]}};db.opportunities=[b,{...b,id:'b',title:'PRUEBA LIMPIEZA',tender_policy:{policy_version:'2.6.2',status:'excluida',reason:'Prestación rutinaria'}},{...b,id:'c',title:'PRUEBA AMBIGUA',tender_policy:{policy_version:'2.6.2',status:'revision',reason:'Objeto genérico'}},{...b,id:'d',title:'PRUEBA VENCIDA',deadline:'2000-01-01'}];go('tenders')}''')
    assert page.evaluate('ranking().length')==1
    assert page.evaluate('tenderRefs().length')==1
    view=page.locator('#view');assert 'PRUEBA CONSULTORIA' in view.inner_text();assert 'PRUEBA LIMPIEZA' not in view.inner_text();assert 'PRUEBA AMBIGUA' not in view.inner_text();assert 'PRUEBA VENCIDA' not in view.inner_text()
    page.evaluate("openOp('a')");assert 'Encaje estratégico' in view.inner_text();assert 'Objeto relevante' in view.inner_text()
    page.evaluate("go('data')");page.locator('#data-panel-tenders > summary').click();assert 'Filtro estratégico de contratación' in view.inner_text();page.get_by_text('Ver casos ambiguos (hasta 30)').click();assert 'PRUEBA AMBIGUA' in view.inner_text()
    page.evaluate("go('compare')");assert 'PRUEBA LIMPIEZA' not in view.inner_text()
    assert not errors,errors
    browser.close()
print('OK UI: filtro de abiertas, referencias, detalle, comparador y auditoría separada')
