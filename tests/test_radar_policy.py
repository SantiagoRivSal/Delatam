"""Synthetic headlines for testing only; no fixtures in the runtime data."""
import pathlib,sys,datetime as dt,json,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"back"))
import radar_policy as p,server
accept=[('El Gobierno Vasco impulsa la digitalización de trámites en Euskadi','','','Transformación digital y modernización'),('El Ayuntamiento de Bilbao lanza un plan de inteligencia artificial','','','Datos, IA y analítica'),('Osakidetza prepara un plan para reducir las listas de espera en Bilbao','','','Transformación sanitaria y asistencial'),('El Gobierno de Navarra impulsa la eficiencia energética','','','Sostenibilidad y gestión ambiental'),('El Ayuntamiento de Santander desarrolla un plan de movilidad sostenible','','','Movilidad y operación inteligente')]
for title,summary,body,theme in accept:
 reg='Navarra' if 'Navarra' in title else 'Cantabria' if 'Santander' in title else 'Euskadi'
 r,e=p.evaluate(title,summary,body,reg);assert r and r['theme']==theme,(title,r,e)
reject=[('El Ayuntamiento de Bilbao invierte en un festival de música','',''),('El Gobierno Vasco anuncia un proyecto de fiestas patronales en Bilbao','',''),('El Ayuntamiento de Bilbao estudia un plan de obras en un parque','',''),('Un accidente de tráfico genera retrasos en Bilbao','El Ayuntamiento informa.',''),('Empresa privada lanza un plan de inteligencia artificial en Bilbao','',''),('El Gobierno de Madrid anuncia un plan de digitalización','',''),('El Gobierno Vasco anuncia un proyecto en Bilbao','','Enlaces relacionados: inteligencia artificial y ciberseguridad.'),('Un nuevo restaurante abre en Bilbao','','')]
for title,summary,body in reject:
 r,e=p.evaluate(title,summary,body,'Euskadi');assert r is None,(title,r)
r,_=p.evaluate(accept[0][0],'','','Euskadi');today=dt.date.today();op={'news':{'strategic':r},'published':today.isoformat()};assert p.active(op);assert not p.active({'news':{},'published':today.isoformat()});assert not p.active(dict(op,published=(today-dt.timedelta(days=46)).isoformat()))
# Legacy content is retained by SQL, not admitted by the new gate.
with tempfile.TemporaryDirectory() as t:
 old=server.ROOT;server.ROOT=pathlib.Path(t);(server.ROOT/'data').mkdir();(server.ROOT/'data'/'seed_v2.json').write_bytes((ROOT/'data'/'seed_v2.json').read_bytes());server.init()
 with server.connect() as c:
  state=server.load(c);legacy={'id':'NEWS-test','title':'Noticia de prueba','region':'Euskadi','kind':'Necesidad','news':{'publisher':'Prueba'},'published':today.isoformat(),'acquisition':'web_live','retrieved_at':server.stamp()};state['db']['opportunities']=[legacy];server.store(c,state)
 with server.connect() as c:
  assert len(server.load(c)['db']['opportunities'])==1
 assert not p.active(legacy);server.ROOT=old
print('OK radar 2.6.1: selección temática, contexto público y territorial, noticias irrelevantes, antigüedad y conservación SQL de anteriores.')
