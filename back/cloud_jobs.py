"""Ejecuta los mismos procesos que el servidor local, sin iniciar HTTP."""
import argparse
import json
import os
import time
from pathlib import Path

from . import server

OPERATIONS = ('publish', 'tenders', 'tenders-more', 'news', 'crawl-batch', 'crawl-one', 'all', 'etl')


def wait_job(status):
    previous = None
    while True:
        job = status()
        states = {k: v.get('status') for k, v in job.get('sources', {}).items()}
        if states != previous:
            print(json.dumps(states, ensure_ascii=False), flush=True)
            previous = states
        if not job['running']:
            return job
        time.sleep(2)


def run(operation, source='', opportunity='', needs='', references=''):
    if server.PG:
        raise ValueError('El proceso cloud requiere SQLite, no DATABASE_URL')
    server.init()
    result = {'operation': operation, 'started': server.stamp(), 'jobs': []}
    if operation in ('tenders', 'tenders-more', 'all'):
        server.start_job(more=operation == 'tenders-more', only=source or None if operation != 'all' else None)
        result['jobs'].append(wait_job(server.job_status))
    if operation in ('news', 'all'):
        with server.connect() as c:
            windows = server.load(c)['db']['radar_windows']
        for k, value in [('needs', needs), ('references', references)]:
            if value != '':
                n = int(value)
                if not 1 <= n <= 730:
                    raise ValueError('Horizonte: entre 1 y 730 días')
                windows[k] = n
        server.start_news_job(windows)
        result['jobs'].append(wait_job(server.news_job_status))
    if operation in ('crawl-batch', 'all'):
        report = server.crawl_batch(only_pending=operation != 'all')
        result['crawl_logs'] = report['logs']
        # crawl_op guarda sus éxitos; persistir también las incidencias del lote.
        with server.LOCK, server.connect() as c:
            state = server.load(c)
            state['logs'].extend(report['logs'])
            server.store(c, state)
    if operation == 'crawl-one':
        if not opportunity:
            raise ValueError('Indica el ID de la oportunidad')
        result['crawl_logs'] = server.crawl_op(opportunity)['logs']
    if operation == 'etl':
        with server.LOCK, server.connect() as c:
            state = server.load(c)
            log = server.etl(state['db'])
            state['logs'].append(log)
            server.store(c, state)
        result['etl'] = log
    with server.connect() as c:
        state = server.load(c)
        if c.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            raise RuntimeError('SQLite no supera quick_check')
    result.update(finished=server.stamp(), opportunities=len(state['db']['opportunities']),
                  profiles=len(state['db']['people']))
    errors = sum(v.get('status') in ('error', 'cancelled') or bool(v.get('error')) or bool(v.get('issues'))
                 for job in result['jobs'] for v in job.get('sources', {}).values())
    result['source_errors'] = errors
    print(f"{result['opportunities']} oportunidades; {errors} fuentes con incidencias", flush=True)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--operation', choices=OPERATIONS, default='publish')
    for key in ('source', 'opportunity', 'needs', 'references'):
        p.add_argument('--'+key, default='')
    p.add_argument('--report', default='')
    args = vars(p.parse_args())
    report = args.pop('report')
    result = run(**args)
    if report:
        Path(report).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
