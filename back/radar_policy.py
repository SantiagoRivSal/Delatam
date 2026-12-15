"""Conservative thematic gate for regional public-sector news. No generative claims.
Policy is a project assumption, not an official Deloitte service catalogue.
"""
import re, datetime as dt
from .north import norm,REGIONS,REFERENCE_REGIONS,NATIONAL
from . import sector_policy
VERSION='2.6.3'
PUBLIC=r'\b(?:gobierno\w*|ayuntamiento\w*|diputacion\w*|consejer\w*|administracion\w* publica\w*|administracion\w* digital\w*|administracion\w* autonomica\w*|administracion\w* local\w*|administracion\w* municipal\w*|administraciones? publica\w*|administracion general del estado|gobierno abierto|datos publicos|sector publico|servicio\w* publico\w*|funcion publica|hacienda publica|principado|xunta|junta de castilla y leon|ministerio\w*|osakidetza|osasunbidea|sacyl|sergas|sespa|hospital\w* publico\w*|sanidad publica|universidad\w* publica\w*|transporte publico|euskal trenbide sarea|lanbide|ente publico|organismo\w* publico\w*|municipio\w*)\b'
SIGNAL=r'\b(?:plan\w*|estrategia\w*|inversion\w*|programa\w*|moderniz\w*|digitaliz\w*|automatiz\w*|proyecto\w*|mejor\w*|renov\w*|implant\w*|necesit\w*|necesidad\w*|reforz\w*|financi\w*|transform\w*|desarroll\w*|reform\w*|optimiz\w*|impuls\w*|contrat\w*|lanz\w*|reorganiz\w*|desplieg\w*|satur\w*|brecha\w*|lista\w* de espera|colaps\w*|atasco\w*|deficien\w*|retras\w*|problema\w*|falta|carencia\w*|ciberataque\w*|interrupcion\w*|incidencia\w*)\b'
PROBLEM=r'\b(?:lista\w* de espera|satur\w*|colaps\w*|atasco\w*|brecha\w*|deficien\w*|retras\w*|problema\w*|falta|carencia\w*|ciberataque\w*|interrupcion\w*)\b'
# Each rule names a possible consulting workstream; keywords alone do not prove demand.
RULES=[
 ('Transformación digital y modernización',r'\b(?:digitaliz\w*|transformacion digital|modernizacion (?:de la )?(?:administracion|gestion|servicios|sistemas)|administracion electronica|sede electronica|tramita\w* electronic\w*|automatiz\w*|interoperabilidad|servicios digitales|identidad digital|sistemas de informacion|plataforma digital|brecha digital|software|aplicacion movil|chatbot|asistente virtual|plataforma tecnologica|herramienta digital)\b',['procesos','integración','automatización']),
 ('Datos, IA y analítica',r'\b(?:inteligencia artificial|ia generativa|ia agentica|ia generativa|agentes (?:autonomos|de ia)|espacios? de datos|alfabetizacion en ia|gobernanza del dato|tecnologias cuanticas|agentes autonomos|machine learning|analitica (?:predictiva|avanzada|de datos)|gobernanza de datos|gobierno del dato|oficina del dato|datos abiertos|plataforma de datos|big data|gemelo digital|sistemas predictivos)\b',['datos','ia','analítica']),
 ('Ciberseguridad y resiliencia tecnológica',r'\b(?:ciberseguridad|ciberataque\w*|seguridad de la informacion|resiliencia digital|continuidad de negocio|proteccion de datos|infraestructura cloud|migracion a la nube)\b',['ciberseguridad','cloud']),
 ('Estrategia, organización y eficiencia pública',r'\b(?:simplificacion administrativa|burocracia|cargas administrativas|reforma administrativa|modernizacion administrativa|transformacion organizativa|reorganizacion (?:de |del )?(?:servicios|administracion|departamento|organismo)|modelo (?:de gestion|operativo|organizativo)|eficiencia (?:administrativa|operativa|del gasto)|evaluacion (?:de politicas|de programas|del impacto)|plan estrategico|gestion del cambio|planificacion estrategica|contratacion publica|gestion de fondos europeos|gestion de subvenciones|gestion presupuestaria|atencion ciudadana|gestion de expedientes|gestion de recursos humanos|gobierno abierto|transparencia publica|calidad de los servicios publicos|evaluacion de impacto|gestion de ayudas|competencias digitales)\b',['estrategia','procesos','gestión']),
 ('Transformación sanitaria y asistencial',r'\b(?:listas? de espera|plan(?:es)? sanitario\w*|gestion (?:hospitalaria|asistencial|de citas|de pacientes|de la demanda)|historia clinica|salud digital|telemedicina|interoperabilidad sanitaria|saturacion (?:hospitalaria|asistencial|de urgencias)|planificacion asistencial|escasez de personal sanitario|demoras asistenciales|falta de medicos|atencion primaria|gestion de la demanda sanitaria)\b',['datos','procesos','gestión']),
 ('Movilidad y operación inteligente',r'\b(?:movilidad sostenible|movilidad inteligente|gestion (?:del trafico|de la movilidad|del transporte)|plan(?:es)? de movilidad|planificacion (?:ferroviaria|del transporte)|operacion ferroviaria|sistemas de transporte inteligente|integracion tarifaria|transporte publico a demanda|gestion de incidencias ferroviarias)\b',['datos','integración','gestión']),
 ('Sostenibilidad y gestión ambiental',r'\b(?:transicion energetica|eficiencia energetica|plan(?:es)? (?:climatico\w*|de descarbonizacion|de adaptacion climatica)|gestion (?:de residuos|del agua|energetica)|economia circular|monitorizacion ambiental|inventario de emisiones|adaptacion (?:al cambio climatico|climatica))\b',['estrategia','datos','gestión']),
 ('Servicios sociales, educación y empleo',r'\b(?:gestion (?:de la dependencia|de prestaciones|de servicios sociales|de vivienda publica|educativa)|retrasos? (?:en (?:la )?)?(?:dependencia|prestaciones|ayudas)|plan(?:es)? (?:de vivienda publica|de servicios sociales|de empleo|de inclusion social)|intervencion social|digitalizacion (?:educativa|de servicios sociales)|planificacion educativa|listas? de espera (?:de dependencia|en dependencia)|orientacion laboral|politicas activas de empleo|evaluacion educativa|competencias digitales|inclusion digital)\b',['procesos','datos','estrategia']),
 ('Gestión de infraestructuras públicas',r'\b(?:gestion (?:de infraestructuras|de activos|de mantenimiento)|mantenimiento predictivo|planificacion de infraestructuras|monitorizacion de infraestructuras|gestion de obras publicas|gestion patrimonial)\b',['gestión','datos','integración'])]
SECTORS=[('Sanidad',r'\b(?:sanidad|sanitari\w*|hospital\w*|osakidetza|osasunbidea|sergas|sespa|sacyl|asistencial|salud)\b'),('Movilidad',r'\b(?:movilidad|transporte\w*|ferrovi\w*|trafico)\b'),('Educación',r'\b(?:educacion|educativ\w*|escolar\w*|universidad\w*)\b'),('Energía y medio ambiente',r'\b(?:energia|energetic\w*|climat\w*|residuos|agua|emisiones|descarbonizacion|ambiental)\b'),('Servicios sociales',r'\b(?:dependencia|servicios sociales|vivienda|empleo|prestaciones)\b'),('Infraestructura',r'\b(?:infraestructura\w*|obras publicas|mantenimiento predictivo)\b')]
# Routine incidents and political/sports/cultural coverage without a concrete transformation angle.
NOISE=r'\b(?:partido de futbol|liga de futbol|fichaje|golead\w*|derbi|concierto\w*|festival\w*|fiestas patronales|agenda cultural|sorteo\w*|horoscopo|receta\w*|crimen\w*|asesinat\w*|detenid\w*|accidente de trafico|choque de vehiculos|resultados electorales|encuesta electoral|mitin\w*)\b'
STRONG=r'\b(?:digitaliz\w*|modernizacion|transformacion|automatiz\w*|ciberseguridad|interoperabilidad|inteligencia artificial|analitica predictiva|gestion de activos|gestion de incidencias|simplificacion administrativa|evaluacion de politicas|planificacion estrategica)\b'
DEPLOYED=r'\b(?:ya (?:utiliza|usa|funciona|opera|esta disponible)|ha (?:implantado|implementado|puesto en marcha|desplegado|lanzado)|han (?:implantado|implementado|puesto en marcha|desplegado)|(?:pone|ponen) en marcha|(?:implanta|implementa|estrena|inaugura|lanza|despliega)\w*|en funcionamiento|en produccion|entrada en servicio|puesto en marcha|implantad[oa]s?)\b'
TECH=r'\b(?:software|sistema\w*|plataforma\w*|aplicacion\w*|herramienta\w*|chatbot\w*|asistente\w* virtual\w*|inteligencia artificial|ia generativa|ia agentica|ia generativa|agentes (?:autonomos|de ia)|espacios? de datos|alfabetizacion en ia|gobernanza del dato|tecnologias cuanticas|agentes autonomos|gemelo digital|automatiz\w*|analitica predictiva|algoritmo\w*|solucion\w* digital\w*|interoperabilidad|datos abiertos)\b'
FUTURE=r'\b(?:preve|prepara|planea|proyecta|implantara|implementara|lanzara|desplegara|pondra en marcha|futur[oa]s?|propuesta|prototipo|piloto)\b'
REFERENCE=r'\b(?:casos? de uso|buenas practicas|reutiliz\w*|innovacion|tendencias?|tecnolog\w*|herramienta\w*|solucion\w*|plataforma\w*|software|chatbot|asistente virtual|datos abiertos|inteligencia artificial|ia generativa|ia agentica|interoperabilidad)\b'
def evaluate(title,summary,body,expected):
 primary=' '.join((title or '',summary or ''))
 head=norm(primary); paragraphs=[p.strip() for p in (body or '').split('\n') if p.strip()]

 if re.search(NOISE,norm(title)) and not re.search(STRONG,head):return None,'actualidad_general'
 # Permit a specific workstream in an early paragraph only when that paragraph itself
 # contains public evidence and an actionable signal; never qualify from boilerplate alone.
 themes=[(name,pat,skills,re.search(pat,head)) for name,pat,skills in RULES if re.search(pat,head)]
 if not themes:
  for paragraph in paragraphs[:6]:
   t=norm(paragraph)
   if not re.search(PUBLIC,t) or not re.search(SIGNAL,t):continue
   themes=[(name,pat,skills,re.search(pat,t)) for name,pat,skills in RULES if re.search(pat,t)]
   if themes:
    head=norm(primary+' '+paragraph);break
 if not themes:return None,'sin_encaje_consultoria'
 if not re.search(SIGNAL,head) and not re.search(REFERENCE,head):return None,'sin_señal_concreta'
 # Require public client and northern place in the headline/description or the same relevant paragraph.
 evidence=None;places=[]; detected=None
 for fragment in [primary]+[primary+' '+p for p in paragraphs[:12] if any(re.search(pat,norm(p)) for _,pat,_,_ in themes)]:
  t=norm(fragment)
  if not re.search(PUBLIC,t):continue
  all_regions={**REGIONS,**REFERENCE_REGIONS}
  if expected==NATIONAL:
   hits=[(r,[a for a in aa if re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',t)]) for r,aa in all_regions.items()]
   hits=[(r,a) for r,a in hits if a]
   detected,places=hits[0] if len(hits)==1 else (NATIONAL,['Ámbito no localizado de forma unívoca'])
   evidence=fragment;break
  places=[a for a in all_regions.get(expected,[]) if re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',t)]
  if places:evidence=fragment;detected=expected;break
 if not evidence:return None,'sin_evidencia_publica_o_territorial'
 name,pat,skills,match=themes[0]
 sector=sector_policy.classify({'title':title,'description':summary,'org':''})['sector']
 signal=re.search(PROBLEM,head);deployed=re.search(DEPLOYED,head);tech=re.search(TECH,head)
 if signal:category='Necesidad pública';kind='Problema'
 elif deployed and tech and not re.search(FUTURE,head):category='Solución implantada según fuente';kind='Proyecto'
 elif re.search(FUTURE,head) and re.search(SIGNAL,head):category='Iniciativa pública';kind='Necesidad'
 elif tech and (expected==NATIONAL or re.search(REFERENCE,head)):category='Referencia tecnológica';kind='Proyecto'
 else:category='Iniciativa pública';kind='Necesidad'
 if category in ('Necesidad pública','Iniciativa pública') and not re.search(SIGNAL,head):return None,'sin_señal_concreta'
 trigger=signal or deployed or re.search(SIGNAL,head) or tech or match
 targets=[r for r in REGIONS if r!=detected] if category in ('Solución implantada según fuente','Referencia tecnológica') else ([detected] if detected in REGIONS else [])
 return {'policy_version':VERSION,'status':'admitida','theme':name,'themes':[x[0] for x in themes], 'topic_term':match.group(0),'trigger':trigger.group(0),'territory_terms':places,'public_term':re.search(PUBLIC,norm(evidence)).group(0),'evidence':evidence[:650],'kind':kind,'sector':sector,'skills':skills,'category':category,'reference_region':detected,'candidate_targets':targets,'window_days':180 if category in ('Solución implantada según fuente','Referencia tecnológica') else 45,'contract_link':'Sin licitación asociada verificada','gap_status':'No comprobada','reuse_status':'Licencia, derechos y viabilidad por verificar'},None

DEFAULT_WINDOWS={'needs':45,'references':180}
def windows(value=None):
 value=value or {};out={}
 for k,v in DEFAULT_WINDOWS.items():
  n=int(value.get(k,v))
  if not 1<=n<=730:raise ValueError('Los días deben estar entre 1 y 730')
  out[k]=n
 return out
def window_for(category,settings=None):
 return windows(settings)['references' if category in ('Solución implantada según fuente','Referencia tecnológica') else 'needs']
def active(o,today=None,settings=None):
 n=o.get('news') or {};r=n.get('strategic') or {}
 if r.get('policy_version') not in ('2.6.1',VERSION) or r.get('status')!='admitida':return False
 try:age=((today or dt.date.today())-dt.date.fromisoformat(o.get('published') or n.get('published'))).days
 except (TypeError,ValueError):return False
 return 0<=age<=window_for(r.get("category"),settings)
