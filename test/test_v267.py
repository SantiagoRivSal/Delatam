"""Offline regression fixtures only. No market data distributed."""
import sys,pathlib,datetime as dt,json,tempfile,urllib.error,unittest.mock as mock,time
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from back import connectors_north as cn, expansion as ex, server as s, news
future=(ex.now().date()+dt.timedelta(days=7)).isoformat(); today=ex.now().date().isoformat()
row={'documentName':'Anuncio de prueba','documentDescription':'Documento de prueba','contratacion_titulo_contrato':'Consultoría de procesos de prueba','contratacion_objeto_contrato':'Modernización de sistemas','contratacion_expediente':'PRUEBA-001','contratacion_fecha_de_publicacion_documento':today,'contratacion_estado_tramitacion':'Abierto','contratacion_tipo_anuncio':'Licitación'}
meta,items=cn.euskadi_json(lambda u:json.dumps([row,dict(row,contratacion_expediente='PRUEBA-002',contratacion_fecha_limite_presentacion_ofertas=future),dict(row,contratacion_expediente='PRUEBA-003',contratacion_estado_tramitacion='Código desconocido',contratacion_fecha_limite_presentacion_ofertas=future)]).encode())
assert len(items)==3 and meta['active']==1 and items[0]['title']==row['contratacion_titulo_contrato'] and items[0]['deadline'] is None and items[0]['kind']=='Referencia' and items[2]['kind']=='Referencia'
assert items[0]['source_updated']==today and meta['issues']
# Retry the same URL after transient reset; do not retry an access block.
base=cn.PLACSP;next_url='https://contrataciondelsectorpublico.gob.es/sindicacion/test-next.atom';calls=[]
def reset_once(u,a):
 calls.append(u)
 if len(calls)==1:raise urllib.error.URLError(ConnectionResetError(54,'reset'))
 return b'<feed/>'
ex.atom_read(reset_once,base,sleep=lambda _:None);assert calls==[base,base]
calls=[]
def blocked(u,a):
 calls.append(u);raise urllib.error.HTTPError(u,406,'WAF Forbidden',None,None)
try:ex.atom_read(blocked,base,sleep=lambda _:None)
except urllib.error.HTTPError:pass
assert calls==[base]
# Failing page remains the cursor even if no page was read in this block.
real_read=ex.atom_read
def immediate(fetch,page,check=None):return real_read(fetch,page,check,sleep=lambda _:None)
with mock.patch.object(ex,'atom_read',immediate):
 def fetch(u,a):
  if u==base:return f'<feed><link rel="next" href="{next_url}"/></feed>'.encode()
  raise TimeoutError('read timed out')
 raw,out=ex.placsp(fetch,max_pages=2);assert raw['pages']==1 and raw['next']==next_url and raw['issues']
 raw0,out=ex.placsp(fetch,start=next_url,max_pages=2);assert raw0['pages']==0 and raw0['next']==next_url and raw0['issues']
 with tempfile.TemporaryDirectory() as t:
  old=s.ROOT;s.ROOT=pathlib.Path(t);(s.ROOT/'data').mkdir();(s.ROOT/'data/seed_v2.json').write_bytes((ROOT/'data/seed_v2.json').read_bytes());s.init()
  label='PLACSP ATOM · Norte';s.commit_source(label,raw,[]);m,_=s.commit_source(label,raw0,[],append_meta=True);assert m['pages']==1 and m['next']==next_url and m['status']=='partial'
  m,_=s.commit_source(label,{'pages':1,'scanned':0,'next':None,'issues':[]},[],append_meta=True);assert m['pages']==2 and m['next'] is None and not m['issues']
  s.commit_source('Noticias · Deia',None,[],'HTTP Error 406: WAF Forbidden')
  with s.connect() as c:
   db=s.load(c)['db'];assert 'Noticias · Deia' not in db.get('news_sources',{}) and 'Noticias · Deia' in db['news_sources_archived']
  s.ROOT=old
# The public alternatives are distinct sources, with article routes supported and no bypass.
assert not any(x[0] in ('Deia','Diario de Noticias') for x in news.SOURCES)
nav='https://www.navarra.es/es/-/nota-prensa/prueba';biz='https://www.bizkaia.eus/es/web/comunicacion/noticias/-/news/detailView/prueba?_News_newId=prueba&_News_render=detailView&_News_cur=1'
assert news.article_link(nav,nav)==nav and '_News_newId=prueba' in news.article_link(biz,biz) and '_News_cur' not in news.article_link(biz,biz)
assert not json.loads((ROOT/'data/seed_v2.json').read_text())['opportunities']
print('OK v2.6.7: esquema Euskadi, fechas desconocidas, reintentos, cursores y alternativas públicas; fixtures locales.')
# Verify the official source uses a visible date in the index when the article has no date metadata.
root='https://www.navarra.es/es/sala-de-prensa'; headline='El Gobierno de Navarra prepara un plan de gestión hospitalaria por las listas de espera'
def sample(u,*args):
 html=f'<a href="{nav}">{dt.date.today():%d/%m/%Y} {headline}</a>' if u==root else f'<h1>{headline}</h1><p>El Gobierno de Navarra prepara un plan de gestión hospitalaria.</p>'
 return html.encode(),'text/html',{},u
raw,items=news.collect(('Gobierno de Navarra · Sala de prensa','Navarra',root,'html'),sample);assert len(items)==1,(raw,items)
print('OK v2.6.7: fecha visible de sala de prensa y filtro del radar.')
