"""Exercise the restructured app over HTTP; no external calls or market fixtures."""
import base64, json, os, pathlib, subprocess, sys, tempfile, time, urllib.request, urllib.error, socket
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'back'))
from cloud_access import AccessPolicy
policy=AccessPolicy('test','a'*24,'https://app.example.org')
assert policy.authorized('Basic '+base64.b64encode(b'test:'+b'a'*24).decode())
assert not policy.authorized('Basic bad') and not policy.authorized('Bearer xxx')
assert not policy.same_origin({'Origin':'https://example.org'})
assert policy.same_origin({'Origin':'https://app.example.org','Sec-Fetch-Site':'same-origin'})
try:AccessPolicy().require_for_bind('0.0.0.0');raise AssertionError('unsafe bind allowed')
except SystemExit:pass
with tempfile.TemporaryDirectory() as td:
    temp=pathlib.Path(td)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}';env=os.environ.copy();env.update(DELATAM_DB_PATH=str(temp/'persistent'/'app.sqlite'),DELATAM_USER='test',DELATAM_PASSWORD='a'*24,DELATAM_HOST='127.0.0.1',PORT=str(port),DELATAM_ORIGIN=url)
    auth='Basic '+base64.b64encode(b'test:'+b'a'*24).decode()
    def request(path,method='GET',authorized=True,headers=None,data=None):
        h={'Authorization':auth} if authorized else {};h.update(headers or {})
        r=urllib.request.Request(url+path,method=method,headers=h,data=data)
        try:
            with urllib.request.urlopen(r,timeout=5) as res:return res.status,res.read(),dict(res.headers)
        except urllib.error.HTTPError as e:return e.code,e.read(),dict(e.headers)
    def start():
        p=subprocess.Popen([sys.executable,str(ROOT/'back/server.py')],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(60):
            if p.poll() is not None:raise AssertionError('server failed to start')
            try:
                if request('/healthz',authorized=False)[0]==200:return p
            except OSError:pass
            time.sleep(.1)
        p.terminate();p.wait();raise AssertionError('health timeout')
    p=start()
    try:
        assert request('/api/state',authorized=False)[0]==401
        assert request('/',authorized=False)[0]==401
        assert request('/api/jobs/tenders/start',method='POST',authorized=False)[0]==401
        assert request('/api/jobs/tenders/start',method='POST',headers={'Origin':'https://untrusted.example'})[0]==403
        assert request('/api/state',method='OPTIONS',authorized=False)[0]==403
        code,body,h=request('/');assert code==200 and b'Delatam' in body and h.get('Cache-Control')=='no-store'
        code,body,h=request('/api/state');state=json.loads(body);assert code==200 and len(state['db']['people'])==1000 and not state['db']['opportunities']
        # Optional real navigation: some sandboxed Chromium policies block loopback.
        if os.environ.get('DELATAM_HTTP_BROWSER_TEST')=='1':
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('DELATAM_TEST_CHROMIUM'))
                context=browser.new_context(http_credentials={'username':'test','password':'a'*24})
                page=context.new_page();page.goto(url+'/');page.wait_for_function('server === true',timeout=15000)
                assert 'SQL conectado' in page.locator('#mode').inner_text()
                assert page.evaluate("save(); localStorage.getItem('delatam-cloud-v267')") is None
                context.close();browser.close()
        state['db']['asof']='2027-01-01';assert request('/api/state',method='POST',headers={'Origin':url,'Content-Type':'application/json'},data=json.dumps(state).encode())[0]==200
        assert request('/api/etl',method='POST',headers={'Origin':url})[0]==200
    finally:p.terminate();p.wait(timeout=10)
    p=start()
    try:
        state=json.loads(request('/api/state')[1]);assert state['db']['asof']=='2027-01-01';assert state['logs'];assert (temp/'persistent'/'app.sqlite').exists()
    finally:p.terminate();p.wait(timeout=10)
    subprocess.run([sys.executable,str(ROOT/'scripts/build_front.py'),'--pages',str(temp/'pages')],check=True,env={**os.environ,'DELATAM_APP_URL':'https://app.example.org'})
    pages=temp/'pages';assert 'https://app.example.org' in (pages/'index.html').read_text();assert "const staticDemo = 'pages' === 'pages'" in (pages/'demo/index.html').read_text();assert not list(pages.rglob('*.sqlite'))
print('OK cloud: HTTP auth, protected writes, same origin, health, ETL, persistent restart and isolated Pages build')
