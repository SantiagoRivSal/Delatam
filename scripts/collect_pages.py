"""Run original ETL once on a disposable SQLite DB, export public metadata only."""
import argparse, datetime as dt, json, os, pathlib, sys, tempfile, time, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'back'))


def https_url(value):
    try:
        u=urllib.parse.urlsplit(value or '')
        return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password
    except (ValueError,TypeError):
        return False


def public_snapshot(state, tender_job, news_job, server):
    db=state['db']; out=[]; counts={'total':0,'admitted':0,'excluded':0,'review':0}
    for o in db['opportunities']:
        if not o.get('news'):
            counts['total']+=1
            status=o.get('tender_policy',{}).get('status')
            counts[{'admitida':'admitted','excluida':'excluded'}.get(status,'review')]+=1
            if status!='admitida' or o.get('kind')!='Licitación' or o.get('opening_confirmed') is not True or not server.ex.active(o.get('deadline'),o.get('deadline_time') or ''):
                continue
        elif not server.radar_policy.active(o,settings=db.get('radar_windows')):
            continue
        if not https_url(o.get('url')) or not o.get('retrieved_at') or o.get('acquisition') not in ('api_live','web_live'):continue
        # No raw response, full news text, personal data, decisions or documents.
        keys=('id','title','org','region','kind','sector','description','skills','amount','deadline','deadline_time','url','origin','gate','updated','published','source','source_status','source_updated','opening_confirmed','expediente','cpv','acquisition','retrieved_at','requirement_origin','market_type','relevance','tender_policy','sector_classification')
        item={k:o[k] for k in keys if k in o};item.update(requirements=[],weeks=None)
        if o.get('news'):
            n=o['news']; strategic=dict(n.get('strategic',{}));strategic.pop('evidence',None)
            item['news']={k:n[k] for k in ('publisher','published','retrieved_at','trigger','territory_terms','content_basis','sha256') if k in n};item['news']['strategic']=strategic
        out.append(item)
    def diagnostics(rows):
        safe={}
        for name,v in rows.items():
            d={k:v[k] for k in ('status','pages','scanned','north','selected','active','added','strategic_open','excluded','review','discovered','checked','pending','rejected','target','bounded','oldest','time','window_settings') if k in v}
            if v.get('error'):d['error']='Error de consulta; ver ejecución de Actions.'
            if v.get('issues'):d['issues']=['Incidencia de consulta; ver ejecución de Actions.']*min(len(v['issues']),20)
            if v.get('next'):d['next']=True
            safe[name]=d
        return safe
    def job(j,diag):
        return {k:j[k] for k in ('id','status','elapsed','settings') if k in j}|{'running':False,'sources':diag}
    td=diagnostics(db.get('tender_sources',{}));nd=diagnostics(db.get('news_sources',{}))
    return {'version':1,'generated_at':server.stamp(),'opportunities':out,'radar_windows':db['radar_windows'],'tender_sources':td,'news_sources':nd,'tender_job':job(tender_job,td),'news_job':job(news_job,nd),'audit_counts':counts}


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--needs',type=int,default=90);p.add_argument('--references',type=int,default=365);args=p.parse_args()
    if not all(1<=n<=730 for n in (args.needs,args.references)):p.error('Días entre 1 y 730')
    os.environ.pop('DATABASE_URL',None)
    with tempfile.TemporaryDirectory(prefix='delatam-pages-') as tmp:
        os.environ['DELATAM_DB_PATH']=str(pathlib.Path(tmp)/'snapshot.sqlite')
        import server
        server.init();server.start_job();server.start_news_job({'needs':args.needs,'references':args.references})
        while True:
            t,n=server.job_status(),server.news_job_status()
            for label,j in [('Contratación',t),('Radar',n)]:
                done=sum(v.get('status') not in ('queued','running') for v in j['sources'].values());print(f'{label}: {done}/{len(j["sources"])} fuentes',flush=True)
            if not (t['running'] or n['running']):break
            time.sleep(15)
        with server.connect() as c:
            state=server.load(c);server.etl(state['db']);server.store(c,state)
        snap=public_snapshot(state,t,n,server)
        print('Fuentes:',json.dumps({**snap['tender_sources'],**snap['news_sources']},ensure_ascii=False),flush=True)
        for label, meta in {**state['db'].get('tender_sources',{}),**state['db'].get('news_sources',{})}.items():
            if meta.get('error') or meta.get('issues'):print(json.dumps({'source':label,'error':str(meta.get('error',''))[:300],'issues':str(meta.get('issues',''))[:500]},ensure_ascii=False),flush=True)
        if not any(v.get('status') in ('done','partial') for v in [*snap['tender_sources'].values(),*snap['news_sources'].values()]):
            raise RuntimeError('No se pudo completar ninguna fuente; no publicar un lote vacío por error.')
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(snap,ensure_ascii=False),encoding='utf-8');print(f'{len(snap["opportunities"])} registros publicados',flush=True)

if __name__=='__main__':main()
