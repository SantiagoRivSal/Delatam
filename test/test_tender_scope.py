"""El monitor no hereda registros ni contadores de búsquedas anteriores."""
import datetime as dt
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from back import server as s

def sample(id):
 return dict(id=id,title='Consultoría de transformación digital',org='Entidad de prueba',region='Euskadi',kind='Licitación',sector='Gestión pública transversal',description='Consultoría de procesos y modernización digital',skills=[],requirements=[],amount=10000,deadline=(s.ex.now().date()+dt.timedelta(days=10)).isoformat(),opening_confirmed=True,origin='Público',source='Prueba',source_id=id,gate='Pendiente',url='https://example.test/'+id)

class TenderScope(unittest.TestCase):
 def test_execution_ids_and_continuation(self):
  oldroot,oldjob=s.ROOT,s.JOB
  gate=threading.Event()
  with tempfile.TemporaryDirectory() as tmp:
   try:
    s.ROOT=Path(tmp);(s.ROOT/'data').mkdir();(s.ROOT/'data/seed_v2.json').write_bytes((ROOT/'data/seed_v2.json').read_bytes());s.JOB=None;s.init()
    label='PLACSP ATOM · Norte';cursor='https://example.test/page2'
    s.commit_source(label,{'pages':5,'scanned':100,'next':cursor},[sample('OLD'),sample('SHARED')])
    def finish():
     deadline=time.monotonic()+15
     while time.monotonic()<deadline:
      j=s.job_status()
      if not j['running']:return j
      time.sleep(.025)
     self.fail('La búsqueda no terminó')
    def collect():
     gate.wait(5);return {'scanned':3},[sample('SHARED'),sample('NEW')]
    def fail():raise RuntimeError('fallo simulado')
    s.commit_source('Error',{'scanned':99},[sample('OTHER')])
    # First search is fresh; the ATOM source leaves a cursor for continuation.
    def initial_atom(*args,**kw):
     gate.wait(5);return {'pages':2,'scanned':3,'next':cursor},[sample('SHARED'),sample('NEW')]
    s.commit_source('Noticias · test',{},[])
    with s.connect() as c:
     state=s.load(c);state['decisions'].append({'id':'OLD','title':'Decisión antigua','time':'2026-01-01','action':'No presentar'});s.store(c,state)
    with patch.object(s,'tender_sources',return_value=[('A',collect),(label,lambda:None),('Error',fail)]),patch.object(s.ex,'placsp',side_effect=initial_atom),patch.dict(s.os.environ,{'DELATAM_ATOM_PAGES':'2'}):
     j=s.start_job();self.assertEqual(j['accepted_ids'],[])
     with s.connect() as c:
      state=s.load(c);self.assertEqual(state['db']['opportunities'],[]);self.assertEqual(len(state['decisions']),1)
      archives=[v for v in s.rows(c,'raw','records') if v.get('type')=='search_archive'];self.assertEqual({o['id'] for o in archives[0]['opportunities']},{'OLD','SHARED','OTHER'})
     gate.set();j=finish()
     self.assertEqual(j['accepted_ids'],['NEW','SHARED']);self.assertEqual(sum(v.get('selected',0) for v in j['sources'].values()),4);self.assertEqual(j['sources']['Error'].get('scanned',0),0)
    def placsp(*args,**kw):
     if kw['start']==cursor:return {'pages':2,'scanned':3,'next':cursor+'b'},[sample('SHARED'),sample('MORE')]
     return {'pages':1,'scanned':2,'next':None},[sample('MORE'),sample('LAST')]
    with patch.object(s,'tender_sources',return_value=[(label,lambda:None)]),patch.object(s.ex,'placsp',side_effect=placsp):
     s.start_job(more=True);j=finish();self.assertEqual(j['accepted_ids'],['LAST','MORE','NEW','SHARED']);self.assertEqual(j['sources'][label]['scanned'],5);self.assertEqual(j['sources'][label]['pages'],3)
    with s.connect() as c:db=s.load(c)['db']
    self.assertEqual(db['tender_sources'][label]['scanned'],8);self.assertEqual({o['id'] for o in db['opportunities']},{'LAST','MORE','NEW','SHARED'})
    s.JOB=None;self.assertEqual(s.job_status()['accepted_ids'],j['accepted_ids'])
    # A subsequent empty successful search really replaces the active results.
    with patch.object(s,'tender_sources',return_value=[('Empty',lambda:({'scanned':0},[]))]):
     s.start_job();self.assertEqual(finish()['accepted_ids'],[])
    with s.connect() as c:self.assertEqual(s.load(c)['db']['opportunities'],[])
   finally:gate.set();s.ROOT=oldroot;s.JOB=oldjob

if __name__=='__main__':unittest.main()
