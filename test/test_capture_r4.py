"""Regional capture and unbounded ATOM regression tests (no external requests)."""
import datetime as dt, json, os, sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from back import expansion as ex, connectors_north as cn, server as s
from test_tender_scope import sample

class CaptureR4(unittest.TestCase):
 def test_navarra_real_labels(self):
  doc=ex.html('<p>Plazo presentación de ofertas: Del 11/12/2026 a las 12:13 al 11/01/2027 a las 23:59</p><p>Plazo ejecución Fecha inicio: 01/12/2026 Fecha fin: 30/11/2027</p><p>Precio licitación IVA excluido: 2.462.109,30 Euros</p><p>Valor estimado IVA excluido incluyendo todas sus prórrogas u opciones: 10.223.947,33 Euros</p>')
  with patch.object(ex,'now',return_value=dt.datetime(2026,12,15,12,tzinfo=ex.MADRID)):
   d,h,ok,*_=ex.detail_meta(doc,'Navarra');self.assertEqual((d,h,ok),('2027-01-11','23:59',True))
  self.assertEqual(ex.regional_economic(doc)['estimated_value'],10223947.33)
 def test_navarra_new_deadline_and_future_start(self):
  doc=ex.html('Plazo presentación de ofertas: Del 01/12/2026 a las 00:01 al 03/12/2026 a las 23:59 Nuevo plazo presentación de solicitudes de participación u ofertas: Del 20/12/2026 a las 14:44 al 04/01/2027 a las 23:59')
  with patch.object(ex,'now',return_value=dt.datetime(2026,12,15,12,tzinfo=ex.MADRID)):
   d,h,ok,*_=ex.detail_meta(doc,'Navarra');self.assertEqual((d,h,ok),('2027-01-04','23:59',False))
 def test_no_execution_as_deadline(self):
  self.assertEqual(ex.submission_window(ex.html('Fecha publicación: 10/12/2026 Plazo ejecución Fecha fin: 12/12/2027')),(None,'',None,''))
 def test_nav_search_all_results(self):
  pages=['<a href="mtoAnunciosModalidad.aspx?Cod=A1">Consultoría estratégica</a>','<a href="mtoAnunciosModalidad.aspx?Cod=B2">Consultoría de datos</a>']; detail='Plazo presentación de ofertas: Del 11/12/2026 a las 12:13 al 11/01/2027 a las 23:59'
  with patch.object(ex,'now',return_value=dt.datetime(2026,12,15,12,tzinfo=ex.MADRID)):
   meta,items=ex.nav_portal(lambda u,a:detail,search=lambda:pages)
  self.assertEqual(meta['listing_pages'],2);self.assertEqual(meta['active'],2);self.assertEqual(len(items),2)
 def test_galicia_rss_without_detail(self):
  xml='<rss><channel><item><title>Consultoría</title><link>https://www.contratosdegalicia.gal//licitacion?N=829818</link><description><![CDATA[Data límite de presentación de ofertas: 20/12/2026 23:59. Orzamento do contrato con IVE: 121.000,00]]></description></item></channel></rss>'
  def f(url,accept):
   if accept=='text/html':raise PermissionError('robots.txt no permite la ruta')
   return xml
  with patch.object(ex,'now',return_value=dt.datetime(2026,12,15,12,tzinfo=ex.MADRID)):
   meta,items=ex.regional_rss(f,ex.GAL_DEADLINE,'Galicia','Galicia RSS oficial')
  self.assertEqual(items[0]['deadline'],'2026-12-20');self.assertEqual(items[0]['kind'],'Licitación');self.assertEqual(items[0]['amount'],121000);self.assertTrue(meta['issues'])
 def test_nav_identity_case(self):
  a=sample('a');b=sample('b');a.update(region='Navarra',url='https://hacienda.navarra.es/sicpportal/mtoAnunciosModalidad.aspx?Cod=ABC');b.update(region='Navarra',source_urls=['https://hacienda.navarra.es/sicpportal/mtoAnunciosModalidad.aspx?cod=abc'])
  self.assertTrue(s.same_op(a,b));self.assertIs(s.NoticeIndex([a]).find(b),a)
 def test_atom_no_default_age_cutoff(self):
  nxt=cn.PLACSP.replace('.atom','-old.atom');xml=f'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>old</id><updated>2020-01-01T00:00:00Z</updated></entry><link rel="next" href="{nxt}"/></feed>'
  with patch.dict(os.environ,{'DELATAM_LOOKBACK_DAYS':'0'}):
   meta,_=ex.placsp(lambda u,a:xml,max_pages=1)
  self.assertEqual(meta['next'],nxt)
if __name__=='__main__':unittest.main()
