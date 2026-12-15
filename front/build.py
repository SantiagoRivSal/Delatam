"""Genera el HTML autónomo; no requiere Node ni conexión a Internet."""
import json
from pathlib import Path

FRONT = Path(__file__).resolve().parent
ROOT = FRONT.parent

def build():
    seed = json.loads((ROOT / 'data' / 'seed_v2.json').read_text(encoding='utf-8'))
    seed['version'] = '2.6.8'
    # Conserva la configuración que ya tenía el index.html entregado.
    seed.setdefault('radar_windows', {'needs': 45, 'references': 180})
    template = (FRONT / 'template.html').read_text(encoding='utf-8')
    content = (template.replace('__CSS__', (FRONT / 'styles.css').read_text(encoding='utf-8'))
                       .replace('__JS__', (FRONT / 'staffing_model.js').read_text(encoding='utf-8') + '\n' + (FRONT / 'app.js').read_text(encoding='utf-8'))
                       .replace('__SEED__', json.dumps(seed, ensure_ascii=False).replace('</', '<\\/')))
    (FRONT / 'index.html').write_text(content, encoding='utf-8')
    return FRONT / 'index.html'

if __name__ == '__main__':
    print(build())
