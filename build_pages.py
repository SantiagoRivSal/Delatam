"""Genera docs/index.html para GitHub Pages sin modificar la versión local.
Ejecutar desde la raíz de Delatam: python3 build_pages.py
"""
import hashlib
import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# La publicación siempre lee SQLite local, nunca una base remota.
os.environ.pop('DATABASE_URL', None)
from back import server


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'No se encontró exactamente una vez: {old[:80]}')
    return text.replace(old, new, 1)


def build():
    if not (ROOT / 'data' / 'delatam_v23.sqlite').is_file():
        raise FileNotFoundError('Falta data/delatam_v23.sqlite')
    with server.connect() as conn:
        conn.execute('PRAGMA query_only = ON')
        state = server.load(conn)
    seed = state['db']
    # Copia de los datos visibles en /api/state; no se publica el archivo SQLite.
    raw = json.dumps(seed, ensure_ascii=False, separators=(',', ':'))
    revision = hashlib.sha256(json.dumps(state, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
    initial = json.dumps({'decisions': state['decisions'], 'logs': state['logs']}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    script = (ROOT / 'front' / 'app.js').read_text(encoding='utf-8')
    start = script.index('try{const saved=JSON.parse(localStorage.getItem(')
    end = script.index('function toast(', start)
    script = script[:start] + f'''const pagesRevision={json.dumps(revision)}, pagesKey='delatam-pages:'+location.pathname.replace(/index\\.html$/, '')+':'+pagesRevision;
const initialPagesState={initial};
decisions=initialPagesState.decisions;logs=initialPagesState.logs;
try{{const saved=JSON.parse(localStorage.getItem(pagesKey)||'null');if(saved){{
const changes=saved.people||{{}};for(const p of db.people)if(changes[p.id])Object.assign(p,changes[p.id]);
for(const k of ['weights','asof','staffing','radar_windows'])if(saved[k]!==undefined)db[k]=saved[k];
if(saved.cleaned)clean();decisions=saved.decisions||decisions;logs=saved.logs||logs;
}}const logo=localStorage.getItem('delatam-logo');if(logo)$('brand').innerHTML='<img alt="Delatam" src="'+logo+'">';}}catch{{}}
enforceScope();
function save(){{enforceScope();try{{const people={{}};const original=new Map(seed.people.map(p=>[p.id,p]));for(const p of db.people){{const q=original.get(p.id);if(q&&(p.available!==q.available||p.future!==q.future))people[p.id]={{available:p.available,future:p.future}};}}
localStorage.setItem(pagesKey,JSON.stringify({{people,weights:db.weights,asof:db.asof,staffing:db.staffing,radar_windows:db.radar_windows,cleaned:pagesCleaned,decisions,logs}}));}}catch(e){{toast('No se pudo guardar en este navegador: '+e.message);}}}}
''' + script[end:]
    # El estado completo supera la cuota habitual de localStorage; solo guardamos cambios.
    script = replace_once(script, 'const initialPagesState=', 'let pagesCleaned=false;const initialPagesState=')
    script = replace_once(script, 'if(saved.cleaned)clean();', 'if(saved.cleaned){pagesCleaned=true;clean();}')
    script = replace_once(script, 'function clean(){const seen=', 'function clean(){pagesCleaned=true;const seen=')
    a = script.index('async function init(){')
    b = script.index('\n// Real tenders', a)
    script = script[:a] + "async function init(){$('mode').textContent='GitHub Pages · Datos publicados';render();}" + script[b:]
    # Los botones originales delegan al mismo backend vía workflow cuando están en Pages.
    script = replace_once(script, "if(!server)return toast('Inicia server.py para consultar las fuentes públicas.');", "if(!server)return cloudLaunch(more?'tenders-more':'tenders',{source});")
    script = replace_once(script, "if(!server)return toast('Inicia server.py para consultar fuentes públicas.');", "if(!server){try{return cloudLaunch('news',readRadarWindows())}catch(e){return toast(e.message)}}")
    script = replace_once(script, "if(!server)return toast('Inicia server.py para conectar con páginas y APIs públicas.');", "if(!server)return cloudLaunch('all');")
    script = replace_once(script, "if(!server)return toast('Inicia server.py para rastrear páginas y documentos desde Internet.');", "if(!server)return cloudLaunch(path.includes('?op=')?'crawl-one':'crawl-batch',path.includes('?op=')?{opportunity:selected}:{});")
    script = replace_once(script, "async function runETL(){const message=clean();", "async function runETL(){return cloudLaunch('etl');}async function runBrowserETL(){const message=clean();")
    script = script.replace("${server?'':'disabled'}", "")
    script = script.replace('Modo autónomo', 'GitHub Pages')
    script = script.replace('Sin búsqueda activa</span>', 'Seguimiento en Actions</span>')
    script = script.replace('Los resultados de cada fuente aparecerán al completarse; la plataforma estatal se incorpora por bloques de páginas.', 'Consulta el estado en GitHub Actions. Recarga la página al finalizar la publicación.')
    script = script.replace('Inicia server.py para consultar fuentes públicas.', 'Captación bajo demanda mediante GitHub Actions.')
    script = script.replace('Abre el proyecto con server.py para rastrear Internet. El HTML autónomo no realiza descargas automáticas.', 'Rastreo bajo demanda mediante GitHub Actions.')
    script = script.replace('Sin búsqueda activa. Los resultados se guardan al terminar cada fuente.', 'Consulta el progreso en GitHub Actions; los datos se publican al terminar.')
    script = "function cloudLaunch(operation,options={}){const p=new URLSearchParams({operation,...options});window.open('cloud.html?'+p.toString(),'_blank','noopener,noreferrer');}\n" + script
    template = (ROOT / 'front' / 'template.html').read_text(encoding='utf-8')
    template = template.replace('Modo local', 'GitHub Pages · Datos publicados')
    template = template.replace('<div class="wrap" id="view"></div>', '<div class="wrap"><p class="notice" style="margin-bottom:14px">Versión web · Captación y rastreo bajo demanda con GitHub Actions. Los datos recopilados se comparten al publicarse. Las decisiones y los cambios manuales se guardan únicamente en este navegador. <a href="cloud.html" target="_blank" rel="noopener noreferrer">Centro de actualización / seguimiento</a>.</p></div><div class="wrap" id="view"></div>')
    content = (template.replace('__CSS__', (ROOT / 'front' / 'styles.css').read_text(encoding='utf-8'))
               .replace('__JS__', script).replace('__SEED__', raw.replace('</', '<\\/')))
    docs = ROOT / 'docs'
    docs.mkdir(exist_ok=True)
    (docs / 'index.html').write_text(content, encoding='utf-8')
    (docs / '.nojekyll').touch()
    for filename in ('cloud.html', 'cloud.css', 'cloud.js'):
        shutil.copyfile(ROOT / 'front' / filename, docs / filename)
    cfg = {'repo': os.environ.get('DELATAM_PAGES_REPO', ''), 'branch': os.environ.get('DELATAM_PAGES_BRANCH', 'main')}
    (docs / 'cloud-config.js').write_text('window.DELATAM_CLOUD = ' + json.dumps(cfg) + ';\n', encoding='utf-8')
    (docs / 'publication.json').write_text(json.dumps({'revision': revision, 'published_at': server.stamp(), 'run': os.environ.get('DELATAM_PAGES_RUN', ''), 'opportunities': len(seed['opportunities'])}), encoding='utf-8')
    print(f'Publicación: {len(seed["opportunities"])} oportunidades, {len(seed["people"])} perfiles. {docs / "index.html"}')

if __name__ == '__main__':
    build()
