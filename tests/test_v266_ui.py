import os
"""Browser tests with isolated fictional fixtures, never shipped in the runtime seed."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('DELATAM_TEST_CHROMIUM'),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1500,'height':1000})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((root/'front'/'index.html').read_text());page.wait_for_selector('#view h1')
    assert page.evaluate('seed.opportunities.length')==0
    page.evaluate('''() => {let a={id:'a',title:'PRUEBA A · Consultoría de datos para servicios públicos',org:'Organismo ficticio A',region:'Euskadi',kind:'Licitación',opening_confirmed:true,deadline:'2099-12-30',sector:'Gestión pública transversal',description:'Prueba aislada',skills:['datos'],requirements:[],amount:250000,url:'https://example.org/a',origin:'Público',acquisition:'api_live',retrieved_at:'2026-12-12T12:00:00Z',tender_policy:{policy_version:'2.6.2',status:'admitida',theme:'Datos, IA y analítica'}};let b={...a,id:'b',title:'PRUEBA B · Transformación digital de los sistemas de información de un organismo sanitario de prueba',org:'Organismo ficticio B',region:'Navarra',sector:'Sanidad',skills:['cloud','integración'],amount:80000};db.opportunities=[a,b,{...a,id:'c',title:'PRUEBA C · Sin importe',amount:null},{...a,id:'old',deadline:'2000-01-01'}];go('compare')}''')
    assert page.locator('#cmp-select-0 option').count()==4
    page.select_option('#cmp-select-0','a');page.select_option('#cmp-select-1','b')
    cards=page.locator('.cmp-pick');a,b=[cards.nth(i).bounding_box() for i in [0,1]];assert abs(a['width']-b['width'])<1 and abs(a['height']-b['height'])<1
    assert page.locator('.cmp-priority').count()==2
    for label in ['Capacidad y autonomía del equipo','Economía de la oportunidad','Plazo, tecnología y experiencia','Riesgos y oportunidades','Conflicto de recursos']:
        assert page.get_by_role('heading',name=label,exact=True).is_visible()
    assert page.get_by_text('Si priorizas A',exact=True).is_visible() and page.get_by_text('Si priorizas B',exact=True).is_visible()
    assert page.locator('#cmp-select-0 option[value=b]').count()==0
    if os.environ.get('DELATAM_COMPARE_PREVIEW'):
        page.screenshot(path=os.environ['DELATAM_COMPARE_PREVIEW'])
    page.get_by_role('button',name='Intercambiar').click();assert page.locator('#cmp-select-0').input_value()=='b'
    page.get_by_role('button',name='Quitar oportunidad A').click();assert page.locator('#cmp-select-0').input_value()=='' and page.locator('#cmp-select-1').input_value()=='a'
    page.select_option('#cmp-select-0','c');assert 'N/D' in page.locator('.cmp-section').nth(1).inner_text();assert page.evaluate('db.opportunities.length')==4
    page.get_by_role('button',name='Limpiar comparación').click();assert page.locator('#cmp-select-0').input_value()=='' and page.locator('#cmp-select-1').input_value()==''
    assert page.evaluate('db.opportunities.length')==4
    page.evaluate("addCompare('a');addCompare('b');addCompare('c')");assert page.evaluate('compare')==['a','b']
    page.evaluate("clearComparison(0);addCompare('c')");assert page.evaluate('compare')==['c','b']
    page.set_viewport_size({'width':650,'height':900});a,b=[cards.nth(i).bounding_box() for i in [0,1]];assert abs(a['width']-b['width'])<1
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    page.get_by_role('button',name='Ver ficha y decidir').first.click();assert page.get_by_role('heading',name='Decisión humana').is_visible()
    assert not errors,errors
    browser.close()
print('OK v2.6.6: comparación simétrica, controles, N/D, prioridad, escenarios, conflictos en ambos sentidos, navegación y responsive')
