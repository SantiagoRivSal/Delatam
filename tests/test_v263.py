"""Isolated fictional fixtures; never included in runtime data."""
import sys, pathlib, datetime as dt, tempfile, json
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"back"))
import sector_policy as s,radar_policy as r,news,north,server
assert s.classify({'title':'Desarrollo de software','org':'Ayuntamiento de Bilbao'})['sector']==s.UNKNOWN
assert s.classify({'title':'Desarrollo de software','org':'Osakidetza'})['sector']=='Sanidad'
assert s.classify({'title':'Digitalización de trámites administrativos'})['sector']=='Administración digital'
assert s.classify({'title':'Gestión de expedientes de justicia'})['sector']=='Justicia'
assert s.classify({'title':'Plan de gestión tributaria'})['sector']=='Hacienda y finanzas públicas'
assert s.classify({'title':'Plan de movilidad y sanidad'})['sector']==s.MULTI
sol,_=r.evaluate('La Xunta de Galicia pone en marcha un software de gestión hospitalaria','','','Galicia');assert sol['category']=='Solución implantada según fuente' and sol['sector']=='Sanidad' and 'Navarra' in sol['candidate_targets'] and 'Galicia' not in sol['candidate_targets']
need,_=r.evaluate('El Gobierno de Navarra prepara un plan de gestión hospitalaria por las listas de espera','','','Navarra');assert need['category']=='Necesidad pública'
other,_=r.evaluate('El Ayuntamiento de Zaragoza implanta una plataforma digital de atención ciudadana','','','Aragón');assert other['reference_region']=='Aragón'
tech,_=r.evaluate('IA generativa en los servicios públicos: nuevas herramientas para la administración pública','','',north.NATIONAL);assert tech['category']=='Referencia tecnológica'
future,_=r.evaluate('El Ayuntamiento de Bilbao prevé implantar una plataforma digital','','','Euskadi');assert future['category']=='Iniciativa pública'
assert not r.evaluate('Empresa privada presenta un nuevo software para videojuegos','','',north.NATIONAL)[0]
today=dt.date.today();pub=(today-dt.timedelta(days=90)).isoformat();assert r.active({'news':{'strategic':sol},'published':pub});assert not r.active({'news':{'strategic':need},'published':pub})
assert news.article_link('https://datos.gob.es/es/noticias/prueba','https://datos.gob.es/es/noticias')
assert news.article_link('https://administracionelectronica.gob.es/pae_Home/pae_Actualidad/pae_Noticias/2026/prueba.html','https://administracionelectronica.gob.es/pae_Home/pae_Actualidad/pae_Noticias.html')
# Test full collector from a controlled HTTP response, then DB scope separation.
root='https://datos.gob.es/es/noticias';url=root+'/prueba';title='IA generativa en los servicios públicos: nuevas herramientas para la administración pública'
def fake(u,*args):
 html=f'<a href="{url}">{title}</a>' if u==root else f'<h1>{title}</h1><meta property="article:published_time" content="{today.isoformat()}"><p>Herramientas para la administración pública.</p>'
 return html.encode(),'text/html',{},u
raw,items=news.collect(('Datos test',north.NATIONAL,root,'html'),fake);assert len(items)==1,(raw,items)
assert items[0]['region']==north.NATIONAL and items[0]['amount'] is None
base={'id':'TEST-tender','title':'Consultoría de digitalización','region':'Madrid','kind':'Licitación','acquisition':'api_live','retrieved_at':server.stamp()}
assert north.opportunity_region(base) is None
assert north.opportunity_region(items[0])==north.NATIONAL
with tempfile.TemporaryDirectory() as d:
 old=server.ROOT;server.ROOT=pathlib.Path(d);(server.ROOT/'data').mkdir();(server.ROOT/'data'/'seed_v2.json').write_bytes((ROOT/'data'/'seed_v2.json').read_bytes());server.init()
 server.commit_source('Noticias · test',raw,items)
 with server.connect() as c:
  state=server.load(c);assert len(state['db']['opportunities'])==1;assert state['db']['opportunities'][0]['region']==north.NATIONAL
  state['db']['opportunities'].append(base);server.store(c,state)
 with server.connect() as c:assert len(server.load(c)['db']['opportunities'])==1
 server.ROOT=old
print('OK 2.6.3: sectores, radar de referencia, captación simulada, ventanas y separación territorial SQL')
