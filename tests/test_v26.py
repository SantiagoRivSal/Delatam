"""Deterministic fixtures; no artificial notices ever enter the distributed database."""
import sys,pathlib,tempfile,time,threading,datetime as dt,json
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"back"))
import server as s, expansion as ex, connectors_north as cn
future=(ex.now().date()+dt.timedelta(days=15)).isoformat()
assert ex.make('Suministro de material de oficina','Entidad de prueba','Euskadi','A','https://example.org/a','Fixture','PUB',future,opened=True)['relevance']=='Por evaluar'
with tempfile.TemporaryDirectory() as t:
 old=s.ROOT;s.ROOT=pathlib.Path(t);(s.ROOT/'data').mkdir();(s.ROOT/'data/seed_v2.json').write_bytes((ROOT/'data/seed_v2.json').read_bytes());s.init()
 def o(uid):return cn.make('Suministro de prueba '+uid,'Entidad','Euskadi',uid,cn.EUS_JSON,'Fixture','PUB',future)
 a,b=o('a'),o('b');assert a and b and not s.same_op(a,b)
 release=threading.Event()
 def slow():release.wait(8);return {'scanned':1},[b]
 def fast():return {'scanned':1,'pages':1},[a]
 def error():raise RuntimeError('HTTP 406 prueba')
 prev=s.tender_sources;s.tender_sources=lambda:[('rápida',fast),('lenta',slow),('fallo',error)]
 j=s.start_job();assert j['running']
 deadline=time.monotonic()+5
 while time.monotonic()<deadline:
  status=s.job_status()
  if status['sources']['rápida']['status']=='done' and status['sources']['fallo']['status']=='error':break
  time.sleep(.05)
 assert s.job_status()['running'] and s.job_status()['sources']['rápida']['status']=='done' and s.job_status()['sources']['fallo']['status']=='error'
 with s.connect() as c:assert len(s.load(c)['db']['opportunities'])==1
 assert s.start_job()['id']==j['id']
 release.set()
 while s.job_status()['running'] and time.monotonic()<deadline+5:time.sleep(.05)
 assert not s.job_status()['running']
 with s.connect() as c:
  state=s.load(c);assert len(state['db']['opportunities'])==2;assert state['db']['tender_sources']['fallo']['error'];assert 'news_sources' in state['db']
 s.update_sources([('Noticias · prueba',error)])
 with s.connect() as c:
  db=s.load(c)['db'];assert 'Noticias · prueba' in db['news_sources'] and 'Noticias · prueba' not in db['tender_sources'];assert len(db['opportunities'])==2
 # cancellation is cooperative and preserves committed rows
 def slow_cancel():
  while True:s.check_cancel();time.sleep(.03)
 s.tender_sources=lambda:[('cancelable',slow_cancel)]
 s.start_job();s.cancel_job()
 deadline=time.monotonic()+5
 while s.job_status()['running'] and time.monotonic()<deadline:time.sleep(.05)
 assert s.job_status()['status']=='cancelled';assert s.job_status()['sources']['cancelable']['status']=='cancelled'
 with s.connect() as c:assert len(s.load(c)['db']['opportunities'])==2
 s.tender_sources=prev;s.ROOT=old
assert json.loads((ROOT/'data/seed_v2.json').read_text())['opportunities']==[]
print('OK v2.6: resultados progresivos SQL, errores aislados, deduplicación, captación sin filtro temático, ejecución única, cancelación cooperativa y diagnóstico de noticias separado.')
