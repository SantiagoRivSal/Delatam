"""Synthetic cases confined to tests; no data preloaded into the product."""
import pathlib,sys,tempfile,datetime as dt,json
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"back"))
import tender_policy as p,server as s,connectors_north as cn,expansion as ex
admit=['Consultoría para la transformación digital de la administración','Desarrollo e implantación de software de gestión hospitalaria','Servicios de inteligencia artificial para la operación ferroviaria','Auditoría de seguridad de la información','Plan de movilidad sostenible','Evaluación de políticas públicas','Servicios de mantenimiento evolutivo de aplicaciones informáticas','Plan de descarbonización municipal','Consultoría para la gestión de activos públicos','Consultoría estratégica para la organización de servicios sociales']
exclude=['Suministro de material de oficina','Obras de rehabilitación del hospital','Servicio de limpieza de edificios administrativos','Suministro de medicamentos y material sanitario','Servicio de transporte escolar','Adquisición de licencias de software','Servicio de vigilancia y seguridad privada','Suministro de combustible','Mantenimiento de instalaciones de climatización','Recogida de residuos municipales']
review=['Asistencia técnica','Servicio de apoyo técnico','Suministro e implantación de plataforma de datos','Servicios de apoyo','Software']
for title in admit:assert p.evaluate({'title':title})['status']=='admitida',(title,p.evaluate({'title':title}))
for title in exclude:assert p.evaluate({'title':title,'cpv':'72200000'})['status']=='excluida',(title,p.evaluate({'title':title}))
for title in review:assert p.evaluate({'title':title,'cpv':'72200000'})['status']=='revision',(title,p.evaluate({'title':title}))
assert p.evaluate({'title':'Servicio general','description':'Lugar de ejecución: Galicia · CPV: 79400000 · Estado publicado: PUB'})['status']=='revision'
assert p.evaluate({'title':'Servicio de limpieza','description':'Modernización de sistemas de información'})['status']=='excluida'
future=(ex.now().date()+dt.timedelta(days=10)).isoformat()
with tempfile.TemporaryDirectory() as td:
 old=s.ROOT;s.ROOT=pathlib.Path(td);(s.ROOT/'data').mkdir();(s.ROOT/'data'/'seed_v2.json').write_bytes((ROOT/'data'/'seed_v2.json').read_bytes());s.init()
 def o(i,title):return cn.make(title,'Entidad de prueba','Euskadi',i,cn.EUS_JSON,'Fixture','PUB',future)
 entries=[o('a',admit[0]),o('b',exclude[0]),o('c',review[0])]
 meta,_=s.commit_source('Fixture',{'scanned':3},entries)
 assert meta['active']==3 and meta['strategic_open']==1 and meta['excluded']==1 and meta['review']==1,meta
 with s.connect() as c:
  db=s.load(c)['db'];assert len(db['opportunities'])==3;assert sum(p.admitted(x) for x in db['opportunities'])==1
  # Old records are automatically reclassified without a new fetch.
  for x in db['opportunities']:x.pop('tender_policy',None);s.upsert(c,s.name('core','opportunities'),x['id'],x)
 with s.connect() as c:assert all('tender_policy' in x for x in s.load(c)['db']['opportunities'])
 s.ROOT=old
assert json.loads((ROOT/'data/seed_v2.json').read_text())['opportunities']==[]
print('OK v2.6.2: 25+ thematic cases, CPV guard, counters, SQL preservation, legacy reclassification, empty seed')
