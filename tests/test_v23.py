"""Deterministic fixtures, never shipped as production radar records."""
import pathlib,sys,json,datetime as dt, tempfile,io,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"back"))
import server,news,crawler,connectors_north as cn,fitz
from north import region
seed=json.loads((ROOT/'data'/'seed_v2.json').read_text());assert len(seed['people'])==1000 and not seed['opportunities']
assert not (ROOT/'data'/'expediente_ETS.zip').exists()
assert 'P20028496' not in (ROOT/'front'/'index.html').read_text()
assert region('Madrid') is None and region('ES213')=='Euskadi'
source=news.SOURCES[0];base=source[2];url=base+'prueba_1_123456.html';bad=base+'madrid_1_123457.html';old=base+'antigua_1_123458.html';pub=dt.date.today().isoformat()
def art(title,summary,date=pub):
 return f'<html><head><meta property="og:title" content="{title}"><meta name="description" content="{summary}"><meta property="article:published_time" content="{date}"></head><body><h1>{title}</h1><p>{summary}</p></body></html>'.encode()
fixture={base:f'<html><a href="{url}">Hospital de Bilbao necesita un plan contra las listas de espera</a><a href="{bad}">Hospital de Madrid necesita un plan sanitario</a><a href="{old}">Hospital de Bilbao necesita un plan sanitario</a></html>'.encode(),url:art('Hospital de Bilbao necesita un plan contra las listas de espera','Osakidetza analiza un nuevo plan sanitario en Bilbao.'),bad:art('Hospital de Madrid necesita un plan sanitario','El hospital de Madrid estudia un plan.'),old:art('Hospital de Bilbao necesita un plan sanitario','Osakidetza estudia una inversión en Bilbao.','2020-01-01')}
def fake(url,limit,seconds):return fixture[url],'text/html','',url
raw,items=news.collect(source,fake);assert len(items)==1 and items[0]['kind']=='Problema' and items[0]['sector']=='Sanidad' and items[0]['amount'] is None and items[0]['acquisition']=='web_live';assert items[0]['published']==pub and items[0]['url']==url
assert news.classify('Empresa privada presenta un nuevo plan en Bilbao','','','Euskadi') is None
# Crawl a public sample page with a ZIP and a linked PDF, generated solely for test.
root='https://www.contratacion.euskadi.eus/contenidos/anuncio_contratacion/expjaso12345/es_doc/'
pdfurl=root+'pliego.pdf';zipurl=root+'anexos.zip';sub=root+'documentacion/'
d=fitz.open();p=d.new_page();p.insert_text((50,50),'Solvencia tecnica. Equipo minimo y titulacion. Plazo de ejecucion: 21 meses.');pdf=d.tobytes();d.close();z=io.BytesIO()
with zipfile.ZipFile(z,'w') as f:f.writestr('Pliego.pdf',pdf)
web={root:(f'<html><a href="{sub}">Documentacion</a><a href="{pdfurl}">Pliego</a></html>'.encode(),'text/html'),sub:(f'<html><a href="{zipurl}">Anexos ZIP</a></html>'.encode(),'text/html'),pdfurl:(pdf,'application/pdf'),zipurl:(z.getvalue(),'application/zip')}
def webfetch(url,*args):
 b,m=web[url];return b,m,'',url
op=cn.make('Consultoría de sistemas','Organismo de prueba','Euskadi','TEST',root,'Fixture','PUB','2099-01-01',1000);op['acquisition']='api_live';op['retrieved_at']=server.stamp()
result=crawler.crawl(op,fetch=webfetch);assert len(result['documents'])==1 and len(result['pages'])==2 and result['candidates'];assert any(x['url']==pdfurl for x in result['candidates'])
assert crawler.canon('https://www.eldiario.es@localhost/test')==''
with tempfile.TemporaryDirectory() as t:
 oldroot=server.ROOT;server.ROOT=pathlib.Path(t);(server.ROOT/'data').mkdir();(server.ROOT/'data'/'seed_v2.json').write_text(json.dumps(seed));server.init()
 with server.connect() as c:
  assert server.load(c)['db']['opportunities']==[]
  n,changed=server.integrate_documents(c,op,result,result);assert n==1 and changed and op['requirements']==[] and all(x['acquisition']=='web_live' for x in op['documentary']['candidates']);assert all(x.get('url') for x in op['documentary']['candidates'])
  n,changed=server.integrate_documents(c,op,result,result);assert n==0 and not changed
  state=server.load(c);state['db']['opportunities']=[op,items[0],dict(op,id='old-manual',acquisition='manual'),dict(op,id='outside',region='Madrid')];server.store(c,state)
  assert len(server.load(c)['db']['opportunities'])==2
 # Duplicate refresh is not duplicate opportunity.
 out=server.update_sources([('Fixture prensa',lambda:(raw,items))]);assert len(out['db']['opportunities'])==2
 server.ROOT=oldroot
print('OK: seed vacío; señales de prensa, región, antigüedad, deduplicación, rastreo HTML/PDF/ZIP, procedencia, persistencia SQL y exclusión manual. Fixtures sintéticas, no consultas HTTP reales.')
