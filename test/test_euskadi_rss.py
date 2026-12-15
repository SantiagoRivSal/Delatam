"""Regression fixtures for the RSS route reported by the user; no external traffic."""
import unittest,datetime as dt,json,pathlib,sys,tempfile,shutil
from unittest.mock import patch
from xml.sax.saxutils import escape
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from back import expansion as ex, connectors_north as cn, server as s, crawler

URL='https://www.contratacion.euskadi.eus/anuncio_contratacion/auditoria-azpilur/expgebizkaia999999/webkpe00-kpesimpc/es/' # synthetic URL, not asserted to be live
PHYSICAL='https://www.contratacion.euskadi.eus/webkpe00-kpesimpc/es/contenidos/anuncio_contratacion/expgebizkaia999999/es_doc/index.html'
TITLE='Contrato de Auditoría del Sistema de Gestión Ambiental (EMAS III) y del Sistema de Gestión de la Calidad del Grupo Azpilur'
RSS=f'<rss><channel><item><title>{escape(TITLE)}</title><link>{URL}</link><guid>AZPILUR21/2026</guid></item></channel></rss>'
DEADLINE=(dt.date.today()+dt.timedelta(days=12)).strftime('%d/%m/%Y')
HEADER=f'<div>Expediente: AZPILUR21/2026</div><div>Estado de la tramitación: Abierto / Plazo de presentación</div><div>Fecha límite de presentación de ofertas: {DEADLINE} 23:55</div><div>Poder adjudicador: AZPILUR EUSKADI, S.A.M.P.</div><div>Entidad impulsora: AZPILUR</div><div>CPV: 79212000</div>'
ECON='<table><tr><th>Valor estimado:</th><td>136.212</td></tr><tr><th>Presupuesto del contrato sin IVA:</th><td>136.212</td></tr><tr><th>Presupuesto del contrato con IVA:</th><td>164.816,52</td></tr></table>'
VALUES={'budget_net':136212.,'budget_gross':164816.52,'estimated_value':136212.}
class RSSRegression(unittest.TestCase):
 def fetch(self, page):
  return lambda url,accept: RSS if url==ex.EUS_RSS else page
 def test_actual_rss_source_wiring_dynamic(self):
  calls=[]
  def browser(url):calls.append(url);return VALUES
  with patch.object(s,'public_fetcher',return_value=self.fetch(HEADER)),patch.object(s,'euskadi_economic_browser',side_effect=browser):
   fn=dict(s.tender_sources())['Euskadi RSS oficial'];meta,items=fn()
  self.assertEqual(calls,[URL]);o=items[0];self.assertEqual(o['amount'],164816.52);self.assertEqual(o['economic']['budget_net'],136212);self.assertEqual(o['source'],'Euskadi RSS oficial');self.assertEqual(o['expediente'],'AZPILUR21/2026');self.assertEqual(o['kind'],'Licitación');self.assertEqual(meta['economic_found'],1)
 def test_static_rss_no_browser_needed(self):
  def browser(u):self.fail('All values already in HTML')
  meta,items=ex.regional_rss(self.fetch(HEADER+ECON),ex.EUS_RSS,'Euskadi','Euskadi RSS oficial',browser)
  self.assertEqual(items[0]['amount'],164816.52);self.assertEqual(items[0]['economic']['estimated_value'],136212.)
 def test_header_net_still_triggers_tab(self):
  meta,items=ex.regional_rss(self.fetch(HEADER+'<div>Presupuesto del contrato sin IVA: 136.212</div>'),ex.EUS_RSS,'Euskadi','Euskadi RSS oficial',lambda u:VALUES)
  self.assertEqual(items[0]['amount'],164816.52)
 def test_failure_is_diagnostic_and_preserves_partial(self):
  def fail(u):raise RuntimeError('Chromium no disponible')
  meta,items=ex.regional_rss(self.fetch(HEADER+'<div>Presupuesto del contrato sin IVA: 136.212</div>'),ex.EUS_RSS,'Euskadi','Euskadi RSS oficial',fail)
  self.assertEqual(items[0]['amount'],136212);self.assertIn('Chromium no disponible',str(items[0]['economic_attempt']));self.assertEqual(items[0]['economic_attempt']['status'],'partial');self.assertTrue(meta['issues'])
 def test_merge_portal_municipal_and_secondary_feed(self):
  _,items=ex.regional_rss(self.fetch(HEADER+ECON),ex.EUS_RSS,'Euskadi','Euskadi RSS oficial')
  old=items[0];other=dict(old,id='OTHER',url=PHYSICAL,amount=None,economic=None)
  self.assertTrue(s.same_op(old,other));self.assertEqual(s.merge_notice(old,other)['amount'],164816.52);self.assertEqual(crawler.notice_identity(URL),crawler.notice_identity(PHYSICAL))
 def test_retry_persists_to_sqlite(self):
  root=s.ROOT;job=s.JOB
  with tempfile.TemporaryDirectory() as tmp:
   try:
    s.ROOT=pathlib.Path(tmp);s.JOB=None;(s.ROOT/'data').mkdir();shutil.copy2(root/'data'/'seed_v2.json',s.ROOT/'data');s.init()
    _,items=ex.regional_rss(self.fetch(HEADER),ex.EUS_RSS,'Euskadi','Euskadi RSS oficial')
    oid=items[0]['id'];s.commit_source('Euskadi RSS oficial',{'pages':1},items)
    with patch.object(s,'public_fetcher',return_value=self.fetch(HEADER+ECON)):
     answer=s.retry_euskadi_economics(oid)
    self.assertEqual(answer['economic_result']['status'],'ok')
    with s.connect() as c:
     o=next(x for x in s.load(c)['db']['opportunities'] if x['id']==oid)
    self.assertEqual(o['amount'],164816.52);self.assertEqual(o['economic']['budget_net'],136212.)
   finally:s.ROOT=root;s.JOB=job
if __name__=='__main__':unittest.main()
