"""Generate Pages directly at /Delatam/; no backend requests."""
import argparse,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
def build(output,snapshot=None):
    src=ROOT/'front/src';seed=json.loads((ROOT/'data/seed_v2.json').read_text())
    assert not seed['opportunities']
    if snapshot:
        data=json.loads(snapshot.read_text());assert data['version']==1
        for key in ('opportunities','tender_sources','news_sources','radar_windows'):seed[key]=data[key]
        seed['pages_snapshot']={k:v for k,v in data.items() if k not in ('opportunities','tender_sources','news_sources','radar_windows')}
        seed['asof']=data['generated_at'][:10]
    else:seed['pages_snapshot']={'generated_at':None}
    html=(src/'template.html').read_text().replace('__CSS__',(src/'styles.css').read_text()).replace('__JS__',(src/'app.js').read_text().replace('__DEPLOY_MODE__','pages')).replace('__SEED__',json.dumps(seed,ensure_ascii=False).replace('</','<\\/'))
    output.mkdir(parents=True,exist_ok=True);(output/'index.html').write_text(html,encoding='utf-8');(output/'.nojekyll').touch()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--snapshot',type=pathlib.Path);a=p.parse_args();build(a.output,a.snapshot)
