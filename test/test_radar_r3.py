"""Radar R3: fechas públicas, profundidad, contexto y presentación. Sin red."""
import datetime as dt
import unittest
from back import news, radar_policy as policy
from back.north import NATIONAL

class RadarR3(unittest.TestCase):
 def date(self,html,listed=''):
  p=news.Parser();p.feed(html);return news.publication_date(p,listed)
 def test_visible_publication_not_update(self):
  self.assertEqual(self.date('<div>Fecha publicación</div><div>31/07/2026</div><div>Fecha actualización</div><div>04/08/2026</div>'),('2026-07-31','fecha de publicación visible'))
  self.assertEqual(self.date('<span>Fecha de publicación:</span> <b>18 de junio de 2026</b>')[0],'2026-06-18')
  self.assertIsNone(self.date('<div>Fecha actualización 04/08/2026</div>')[0])
 def test_jsonld_and_rss_dates(self):
  self.assertEqual(self.date('<script type="application/ld+json">{"@graph":[{"dateModified":"2026-08-04","datePublished":"2026-07-31"}]}</script>')[0],'2026-07-31')
  self.assertEqual(self.date('<p>Texto sin fecha</p>','Fri, 31 Jul 2026 10:00:00 GMT')[0],'2026-07-31')
  self.assertIsNone(self.date('<time class="updated" datetime="2026-08-04"></time>')[0])
 def test_context_discovery_and_public_date(self):
  root='https://datos.gob.es/es/noticias'; article=root+'/estrategias-publicas'; day=dt.date.today().strftime('%d/%m/%Y')
  def fetch(url,*args):
   html=f'<header><a href="{article}">Los próximos retos de las comunidades</a></header>' if url==root else f'<h1>Los próximos retos de las comunidades</h1><div>Fecha publicación {day}</div><p>El Gobierno de Navarra prepara un plan de gobernanza de datos para mejorar los servicios públicos.</p>'
   return html.encode(),'text/html',{},url
  raw,items=news.collect(('Datos.gob.es · Noticias',NATIONAL,root,'html'),fetch,{'needs':730,'references':730})
  self.assertEqual(raw['discovered'],1);self.assertEqual(raw['read_errors'],0);self.assertEqual(len(items),1);self.assertEqual(items[0]['news']['publication_basis'],'fecha de publicación visible')
 def test_no_articles_not_coverage(self):
  root='https://www.bizkaia.eus/es/web/comunicacion/noticias'
  raw,items=news.collect(('Bizkaia · Comunicación','Euskadi',root,'html'),lambda *a:(b'<p>Sin enlaces</p>','text/html',{},root))
  self.assertFalse(items);self.assertTrue(raw['issues']);self.assertIn('cobertura no acreditada',raw['issues'][0]['message'])
 def test_public_pagination_aria(self):
  root='https://datos.gob.es/es/blog';p=news.Parser();p.feed('<nav><a href="?page=1" aria-label="Página siguiente"></a></nav>')
  self.assertEqual(news.archive_link(*p.archive_anchors[0],root,root),root+'?page=1')
  self.assertFalse(news.archive_link('https://datos.gob.es/es/noticias?page=1','Siguiente',root,root))
 def test_rules_keep_noise_out(self):
  self.assertIsNone(policy.evaluate('Concierto en Bilbao','El Ayuntamiento organiza un festival','El gobierno prepara un plan de digitalización de expedientes.','Euskadi')[0])
  result,_=policy.evaluate('Espacios de datos para la transformación sanitaria','El Ministerio impulsa una estrategia de espacios de datos en salud','',NATIONAL)
  self.assertIsNotNone(result)
 def test_timeout_keeps_article(self):
  root='https://datos.gob.es/es/blog';article=root+'/prueba'
  def fetch(url,*args):
   if url!=root:raise TimeoutError('Límite de tiempo')
   return f'<a href="{article}">Plan de datos abiertos</a>'.encode(),'text/html',{},url
  raw,items=news.collect(('Datos.gob.es · Blog',NATIONAL,root,'html'),fetch)
  self.assertFalse(items);self.assertEqual(raw['checked'],0);self.assertEqual(raw['pending'],1);self.assertEqual(raw['cursor']['candidates'][0][0],article)
