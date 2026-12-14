"""Offline publication test: temporary data, not included in distributed index."""
import datetime as dt, json, os, pathlib, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'back')]
import collect_pages,build_pages
import server
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp:
    tmp=pathlib.Path(tmp);os.environ['DELATAM_DB_PATH']=str(tmp/'test.sqlite');server.init()
    future=(server.ex.now().date()+dt.timedelta(days=30)).isoformat()
    def make(uid,title,date,opened=True):
        return server.ex.make(title,'Organismo ficticio de prueba','Euskadi',uid,'https://example.org/'+uid,'Fuente de prueba','Publicado',deadline=date,value=150000,opened=opened,description='Consultoría de inteligencia artificial')
    good=make('a','Consultoría de inteligencia artificial para sanidad',future)
    closed=make('b','Consultoría de inteligencia artificial para sanidad cerrada','2000-01-01')
    bad=make('c','Servicio de limpieza de edificios',future)
    server.commit_source('Fuente de prueba',{'scanned':3,'pages':1},[good,closed,bad])
    with server.connect() as c:state=server.load(c)
    snap=collect_pages.public_snapshot(state,{'id':'test','status':'done','elapsed':1},{},server)
    assert len(snap['opportunities'])==1 and snap['opportunities'][0]['title']==good['title'],snap
    assert snap['audit_counts']['total']==3
    assert 'raw' not in snap and 'people' not in snap and 'decisions' not in snap
    f=tmp/'snapshot.json';f.write_text(json.dumps(snap));build_pages.build(tmp/'site',f)
    errors=[];requests=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('DELATAM_TEST_CHROMIUM') or ('/usr/bin/chromium' if pathlib.Path('/usr/bin/chromium').exists() else None),headless=True,args=['--no-sandbox'])
        page=browser.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url))
        page.set_content((tmp/'site/index.html').read_text());page.wait_for_selector('#view h1')
        assert page.evaluate('ranking().length')==1
        assert page.locator('#preview-banner').is_visible()
        for module in ['tenders','radar','data','compare','people','products','history','decisions','config']:
            page.evaluate(f"go('{module}')")
        assert not errors,errors
        assert not any('/api/' in r for r in requests),requests
        browser.close()
assert not json.loads((ROOT/'data/seed_v2.json').read_text())['opportunities']
print('OK: ETL temporal, filtro abierto, exportación pública, interfaz estática, sin llamadas a API local.')
