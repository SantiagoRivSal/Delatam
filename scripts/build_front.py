"""Build the self-contained front and optionally the public Pages site."""
import argparse, html, json, os, pathlib, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parents[1]

def build(mode):
    src = ROOT/'front'/'src'
    seed = json.loads((ROOT/'data'/'seed_v2.json').read_text())
    assert not seed['opportunities'], 'The distributed seed must not contain market opportunities.'
    seed['version'] = '2.6.7'
    return ((src/'template.html').read_text()
            .replace('__CSS__',(src/'styles.css').read_text())
            .replace('__JS__',(src/'app.js').read_text().replace('__DEPLOY_MODE__', mode))
            .replace('__SEED__',json.dumps(seed,ensure_ascii=False).replace('</','<\\/')))

def pages(output):
    output.mkdir(parents=True,exist_ok=True)
    (output/'demo').mkdir(exist_ok=True)
    (output/'demo'/'index.html').write_text(build('pages'),encoding='utf-8')
    url=os.environ.get('DELATAM_APP_URL','').strip()
    if url:
        u=urllib.parse.urlsplit(url)
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment:
            raise ValueError('DELATAM_APP_URL debe ser una URL HTTPS pública sin credenciales ni parámetros')
        link=f'<a class="primary" href="{html.escape(url,quote=True)}" rel="noreferrer">Abrir aplicación funcional →</a>'
    else:
        link='<p class="note">Aplicación funcional aún no configurada. El administrador debe desplegar el backend y definir DELATAM_APP_URL.</p>'
    page=(ROOT/'front'/'src'/'pages.html').read_text().replace('__APP_LINK__',link)
    (output/'index.html').write_text(page,encoding='utf-8')
    (output/'.nojekyll').touch()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--pages',type=pathlib.Path);args=p.parse_args()
    (ROOT/'front'/'index.html').write_text(build('app'),encoding='utf-8')
    if args.pages:pages(args.pages)
