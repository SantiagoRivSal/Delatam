"""Local controlled tests only; all invented content is isolated in temporary DB."""
import sys,pathlib,tempfile,time,threading,datetime as dt,json
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"back"))
import server as s,news,radar_policy as r,sector_policy as sp,north,tender_policy as tp
now=dt.date.today();pub=(now-dt.timedelta(days=90)).isoformat()
root='https://datos.gob.es/es/noticias';url=root+'/prueba';title='El Gobierno de Navarra prepara un plan de gestión hospitalaria por las listas de espera'
def fake(u,*args):
 html=f'<a href="{url}">{title}</a>' if u==root else f'<h1>{title}</h1><meta property="article:published_time" content="{pub}"><p>El Gobierno de Navarra prepara un plan de gestión hospitalaria.</p>'
 return html.encode(),'text/html',{},u
source=('Prueba',north.NATIONAL,root,'html');events=[]
raw,items=news.collect(source,fake,settings={'needs':120,'references':180},progress=lambda **kw:events.append(kw));assert len(items)==1,(raw,items);assert events[0]['checked']==0 and events[-1]['checked']==1 and events[-1]['selected']==1
assert not r.active(items[0]);assert r.active(items[0],settings={'needs':120});assert not news.collect(source,fake)[1]
for obj,expected in [({'title':'Consultoría de procesos','org':'Osasunbidea'},'Sanidad'),({'title':'Consultoría tecnológica','org':'Lantik'},'Administración digital'),({'title':'Consultoría de procesos','cpv':['75230000']},'Justicia'),({'title':'Consultoría estratégica','org':'Ayuntamiento de Bilbao'},'Gestión pública transversal')]:
 tp.annotate(obj);sp.annotate(obj);assert obj['sector']==expected,obj
assert obj['sector_classification']['provisional']
with tempfile.TemporaryDirectory() as t:
 old=s.ROOT;s.ROOT=pathlib.Path(t);(s.ROOT/'data').mkdir();(s.ROOT/'data/seed_v2.json').write_bytes((ROOT/'data/seed_v2.json').read_bytes());s.init()
 old_sources=news.SOURCES;old_collect=news.collect;release=threading.Event()
 news.SOURCES=[source,('Lenta',*source[1:]),('Error',*source[1:])]
 def mocked(src,settings=None,progress=None,check=None):
  if src[0]=='Error':raise RuntimeError('HTTP 406 prueba')
  if src[0]=='Lenta':
   progress(discovered=3,checked=1,selected=0)
   while not release.wait(.03):check()
   return {'discovered':3,'checked':1,'pending':2},[]
  return old_collect(src,fake,settings=settings,progress=progress,check=check)
 news.collect=mocked
 j=s.start_news_job({'needs':120,'references':365});assert j['running']
 end=time.monotonic()+8
 while time.monotonic()<end:
  status=s.news_job_status();a=status['sources'];
  if a['Noticias · Prueba']['status']=='done' and a['Noticias · Error']['status']=='error' and a['Noticias · Lenta'].get('checked')==1:break
  time.sleep(.05)
 assert s.news_job_status()['running'];assert a['Noticias · Prueba']['status']=='done' and a['Noticias · Error']['status']=='error' and a['Noticias · Lenta']['checked']==1,a
 with s.connect() as c:
  d=s.load(c)['db'];assert len(d['opportunities'])==1 and d['radar_windows']=={'needs':120,'references':365};assert not d.get('tender_sources')
 assert s.start_news_job()['id']==j['id'];s.cancel_news_job()
 while s.news_job_status()['running'] and time.monotonic()<end:time.sleep(.05)
 assert s.news_job_status()['status']=='cancelled';assert s.set_radar_windows({'needs':45,'references':180})['settings']['needs']==45
 with s.connect() as c:assert len(s.load(c)['db']['opportunities'])==1
 news.SOURCES=old_sources;news.collect=old_collect;s.ROOT=old
assert json.loads((ROOT/'data/seed_v2.json').read_text())['opportunities']==[]
print('OK v2.6.4: ventanas configurables, progreso por artículo, guardado por fuente, cancelación, clasificación y conservación SQL')
