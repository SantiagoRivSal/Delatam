import datetime as dt, json, os, tempfile, time, unittest, sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from back import server as s, connectors_north as cn, expansion as ex
from test_tender_scope import sample

class CaptureRevision(unittest.TestCase):
 def test_rest_explicit_next(self):
  base=cn.BASE+'/contracting-notices';next_url=base+'?page=2'
  def fetch(url):
   return json.dumps({'records':[{'id':url,'title':'Consultoría de prueba'}], 'next':next_url if url==base else None})
  meta,items=cn.euskadi(fetch,'Contracting Notices',max_pages=1)
  self.assertEqual(meta['next'],next_url);self.assertEqual(len(items),1)
  meta,items=cn.euskadi(fetch,'Contracting Notices');self.assertEqual(meta['pages'],2);self.assertEqual(len(items),2)
 def test_rest_timeout_keeps_cursor(self):
  base=cn.BASE+'/contracts';nxt=base+'?page=2'
  def fetch(url):
   if url==nxt:raise TimeoutError('timeout')
   return json.dumps({'records':[{'id':'1','title':'Consultoría'}],'next':nxt})
  meta,items=cn.euskadi(fetch,'Contracts');self.assertEqual(meta['next'],nxt);self.assertEqual(len(items),1);self.assertTrue(meta['issues'])
 def test_economic_fallback(self):
  host='https://www.contratacion.euskadi.eus';friendly=host+'/anuncio_contratacion/prueba/expjaso123/webkpe00/es/';physical=host+'/contenidos/anuncio_contratacion/expjaso123/es_doc/index.html'
  o={'url':friendly,'source_urls':[physical]}
  result=ex.enrich_euskadi_economics(o,lambda u,a:'Presupuesto del contrato con IVA: 127.098,4' if u==physical else 'Sin datos')
  self.assertEqual(o['amount'],127098.4);self.assertEqual(result['attempted_urls'],[friendly,physical])
 def test_galicia_identity(self):
  a=sample('G1');b=sample('G2');a.update(region='Galicia',url='https://www.contratosdegalicia.gal//licitacion?N=829818');b.update(region='Galicia',document_links=['https://www.contratosdegalicia.gal/licitacion?N=829818'])
  self.assertTrue(s.same_op(a,b))
 def test_atom_timeout_between_batches(self):
  oldroot,oldjob=s.ROOT,s.JOB;label='PLACSP ATOM · Norte';cursor=cn.PLACSP.replace('.atom','-next.atom')
  with tempfile.TemporaryDirectory() as tmp:
   try:
    s.ROOT=Path(tmp);(s.ROOT/'data').mkdir();(s.ROOT/'data/seed_v2.json').write_bytes((ROOT/'data/seed_v2.json').read_bytes());s.JOB=None;s.init()
    def block(*args,**kw):
     if kw['start']==cursor:raise TimeoutError('Límite de tiempo de la fuente alcanzado')
     return {'pages':2,'scanned':790,'next':cursor,'bounded':True},[sample('A')]
    def finish():
     end=time.monotonic()+15
     while time.monotonic()<end:
      j=s.job_status()
      if not j['running']:return j
      time.sleep(.025)
     self.fail('No terminó')
    with patch.object(s,'tender_sources',return_value=[(label,lambda:None)]),patch.object(s.ex,'placsp',side_effect=block),patch.object(s,'enrich_euskadi_items',side_effect=AssertionError('ATOM no debe abrir fichas')),patch.dict(os.environ,{'DELATAM_ATOM_PAGES':'4'}):
     s.start_job();j=finish();self.assertEqual(j['sources'][label]['status'],'partial');self.assertEqual(j['sources'][label]['pages'],2);self.assertEqual(j['accepted_ids'],['A'])
     with s.connect() as c:d=s.load(c)['db']['tender_sources'][label]
     self.assertEqual(d['next'],cursor);self.assertEqual(d['status'],'partial');self.assertEqual(d['scanned'],790)
    with patch.object(s,'tender_sources',return_value=[(label,lambda:None)]),patch.object(s.ex,'placsp',return_value=({'pages':1,'scanned':100,'next':None},[sample('B')])) as collect:
     s.start_job(more=True);j=finish();self.assertEqual(j['accepted_ids'],['A','B']);self.assertEqual(collect.call_args.kwargs['start'],cursor)
   finally:s.ROOT=oldroot;s.JOB=oldjob
if __name__=='__main__':unittest.main()
