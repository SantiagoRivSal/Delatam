"""Exporta copias internas de búsquedas sustituidas de SQLite, sin modificar la base."""
import argparse
import json
from pathlib import Path
import sqlite3
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]

def export_archives(database, output, section='all'):
    path = Path(database).resolve()
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as conn:
        prefix = 'search_archive|' + ('' if section == 'all' else section + '|')
        records = [json.loads(payload) for (payload,) in conn.execute(
            'SELECT payload FROM raw_records WHERE id LIKE ? ORDER BY id', (prefix + '%',))]
    with Path(output).open('x', encoding='utf-8') as file:
        json.dump(records, file, ensure_ascii=False, indent=2)
    return len(records)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', default=ROOT / 'data' / 'delatam_v23.sqlite', type=Path)
    parser.add_argument('--output', default=Path('copias_busquedas.json'), type=Path)
    parser.add_argument('--section', choices=['all', 'tenders', 'news'], default='all')
    args = parser.parse_args()
    count = export_archives(args.database, args.output, args.section)
    print(f'{count} copias exportadas a {args.output}. La base no ha cambiado.')

if __name__ == '__main__':
    main()
