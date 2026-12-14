"""Conservative thematic gate for automatically acquired northern public procurement.
No market record is synthesized or deleted; CPV alone is not evidence of consulting scope.
"""
import re
from .north import norm
VERSION='2.6.2'
RULES=[
 ('Transformación digital y modernización',r'\b(?:digitaliz\w*|transformacion digital|administracion electronica|modernizacion (?:administrativa|tecnologica|de (?:la administracion|los sistemas|servicios publicos))|simplificacion administrativa|automatizacion de (?:procesos|tramites)|interoperabilidad|sede electronica|gestion documental|expediente electronico|implantacion de (?:erp|crm|sap)|robotizacion de procesos)\b'),
 ('Datos, IA y analítica',r'\b(?:inteligencia artificial|machine learning|aprendizaje automatico|gobierno del dato|analitica (?:de datos|avanzada|predictiva)|ciencia de datos|plataforma de datos|integracion de datos|big data|modelos predictivos|cuadros de mando|business intelligence|visualizacion de datos|data warehouse|gemelo digital)\b'),
 ('Ciberseguridad y resiliencia tecnológica',r'\b(?:ciberseguridad|ciberresiliencia|seguridad (?:de la informacion|informatica|de sistemas)|esquema nacional de seguridad|proteccion de datos|respuesta a incidentes (?:informaticos|de seguridad)|centro de operaciones de seguridad|auditoria de seguridad|continuidad de negocio)\b'),
 ('Tecnología y sistemas de información',r'\b(?:software|sistemas? de informacion|desarrollo (?:de aplicaciones|informatico|web)|aplicaciones? (?:informaticas?|moviles?|web)|servicios? (?:informaticos?|tic|cloud)|computacion en la nube|migracion (?:a la nube|de sistemas)|integracion de sistemas|arquitectura (?:tecnologica|de sistemas)|plataforma (?:digital|tecnologica)|infraestructura cloud|oficina tecnica (?:tic|informatica|de sistemas))\b'),
 ('Estrategia, organización y gestión pública',r'\b(?:consultoria|consultor(?:es|ia)? estrategic\w*|asesoramiento (?:estrategico|organizativo|economico|financiero|tecnologico|en gestion)|planificacion estrategica|plan estrategico|transformacion organizativa|redisen[oa] de procesos|mejora (?:de procesos|organizativa|de la gestion)|eficiencia (?:administrativa|operativa)|gestion (?:del cambio|de fondos (?:europeos|publicos)|de proyectos|de riesgos)|evaluacion (?:de politicas publicas|de programas|de servicios publicos)|auditoria (?:financiera|de cuentas|de sistemas|operativa|de procesos)|control de gestion|oficina (?:de gestion|de proyectos)|estudio (?:de viabilidad|socioeconomico)|diagnostico organizativo|analisis de procesos|asistencia tecnica (?:para la gestion|a la gestion|en la gestion|de gestion|para la modernizacion)|gestion de la calidad)\b'),
 ('Transformación sanitaria y asistencial',r'\b(?:salud digital|historia clinica electronica|telemedicina|gestion (?:hospitalaria|asistencial|de listas de espera|de la demanda sanitaria)|planificacion (?:sanitaria|asistencial)|optimizacion (?:asistencial|de recursos sanitarios)|transformacion sanitaria|analitica sanitaria)\b'),
 ('Movilidad y operación inteligente',r'\b(?:movilidad (?:inteligente|sostenible)|plan(?:ificacion)? de movilidad|planificacion (?:del transporte|ferroviaria)|gestion (?:del trafico|del transporte|ferroviaria)|optimizacion (?:del transporte|de rutas)|sistemas inteligentes de transporte|operacion ferroviaria|analitica de movilidad)\b'),
 ('Sostenibilidad y gestión ambiental',r'\b(?:plan (?:de sostenibilidad|de descarbonizacion|de adaptacion climatica|de eficiencia energetica)|estrategia (?:climatica|ambiental|de sostenibilidad)|auditoria (?:energetica|ambiental)|huella de carbono|economia circular|planificacion energetica|gestion energetica|gestion ambiental|evaluacion ambiental|planificacion de residuos|analisis de ciclo de vida)\b'),
 ('Servicios sociales, educación y empleo',r'\b(?:gestion (?:de la dependencia|de prestaciones|de servicios sociales|educativa)|planificacion educativa|evaluacion educativa|competencias digitales|inclusion digital|politicas activas de empleo|transformacion educativa|digitalizacion educativa)\b'),
 ('Gestión de infraestructuras públicas',r'\b(?:gestion (?:de infraestructuras|de activos|patrimonial|de mantenimiento)|mantenimiento predictivo|planificacion de infraestructuras|monitorizacion de infraestructuras|gestion de obras publicas|gestion de activos publicos|modelado bim)\b')]
# Direct procurement of goods or routine outsourced operations is not transformation consulting.
ROUTINE=r'\b(?:limpieza (?:de|del|y)|servicio(?:s)? de limpieza|recogida (?:de residuos|de basuras)|transporte escolar|transporte de pacientes|servicio(?:s)? de transporte|vigilancia y seguridad|seguridad privada|control de accesos|jardineria|desbroce|catering|comedor escolar|restauracion colectiva|alimentacion|lavanderia|medicamentos|material (?:sanitario|fungible|de oficina|de limpieza)|mobiliario|vestuario|uniformes|combustible|suministro electrico|suministro de energia|alumbrado publico|mantenimiento (?:de instalaciones|de edificios|de ascensores|de jardines|de vehiculos|de climatizacion)|obras? de (?:construccion|reforma|rehabilitacion|pavimentacion|urbanizacion|reparacion)|ejecucion de obras|redaccion (?:del proyecto de obra|de proyecto de obra|de proyectos? (?:constructivos?|de construccion|de arquitectura))|proyectos? (?:constructivos?|de arquitectura)|estudios? geotecnicos?|levantamientos? topograficos?|direccion facultativa|direccion de obra|coordinacion de seguridad y salud|servicio(?:s)? de (?:hosteleria|ambulancias|socorrismo)|organizacion de (?:fiestas|festivales|eventos))\b'
SUPPLY=r'\b(?:suministro|adquisicion|compra|arrendamiento|alquiler|renovacion de licencias|suscripcion de licencias)\b'
DELIVERY=r'\b(?:consultoria|asesoramiento|auditoria|estudio de viabilidad|diagnostico|evaluacion de politicas|disen[oa] de (?:procesos|estrategia|un plan)|planificacion|plan estrategico|desarrollo (?:de|e)|implantacion|implementacion|integracion|configuracion|migracion|automatizacion|digitalizacion de (?:tramites|procesos|expedientes)|gestion del cambio|oficina (?:tecnica|de proyectos)|mantenimiento (?:evolutivo|correctivo|de software|de aplicaciones|de sistemas de informacion)|soporte (?:tecnico|de aplicaciones|informatico)|servicios? (?:de desarrollo|informaticos|de ciberseguridad|cloud))\b'
# Existing public CPV fields only; broad groups never authorize an opportunity by themselves.
CPV_HINT=r'^(?:722|723|724|725|726|728|794|7921|7931|732|8053)'

def evaluate(o):
 title=str(o.get('title') or '').strip(); desc=str(o.get('description') or '')
 # Connector metadata is not the contractual object. Strip appended labels.
 desc=re.split(r'\s*·\s*(?:Estado publicado|CPV|Lugar de ejecución):',desc,flags=re.I)[0].strip()
 if re.match(r'^(?:CPV|Lugar de ejecuci[oó]n|Estado publicado):',desc,re.I):desc=''
 t=norm(title);d=norm(desc);both=t+' '+d
 cpv_text=str(o.get('cpv') or '')+' '+ ' '.join(re.findall(r'CPV:\s*([^·]*)',str(o.get('description') or ''),re.I))
 cpvs=list(dict.fromkeys(re.findall(r'(?<!\d)\d{8}(?:-\d)?(?!\d)',cpv_text)))
 hints=[c for c in cpvs if re.search(CPV_HINT,c)]
 matches=[(name, m.group(), 'título',title) for name,pat in RULES if (m:=re.search(pat,t))]
 if not matches and desc:
  matches=[(name,m.group(),'descripción',desc) for name,pat in RULES if (m:=re.search(pat,d))]
 routine=re.search(ROUTINE,t);supply=re.search(SUPPLY,t);service=re.search(DELIVERY,t)
 def result(status,reason,hit=None):
  return {'policy_version':VERSION,'status':status,'reason':reason,'theme':hit[0] if hit else None,'themes':[x[0] for x in matches] if status=='admitida' else [],'term':hit[1] if hit else None,'field':hit[2] if hit else 'título','evidence':(hit[3] if hit else title)[:650],'cpv':cpvs,'cpv_support':hints}
 if routine:
  # A consulting service about a routine activity can fit; mixed physical delivery remains under review.
  if matches and service and matches[0][2]=='título' and not supply and not re.search(r'\b(?:ejecucion de obras|obras? de|servicio(?:s)? de limpieza|servicio(?:s)? de transporte|recogida de residuos)\b',t):return result('admitida','Servicio de transformación explícito, no prestación rutinaria',matches[0])
  if matches and service:return result('revision','Objeto mixto: comprobar si la consultoría es el objeto principal',matches[0])
  return result('excluida','Prestación operativa, obra o suministro rutinario')
 if supply and not service:return result('excluida','Compra, alquiler o suministro sin servicio de transformación explícito')
 if matches:
  if supply and service:return result('revision','Contrato mixto de suministro y servicio: verificar alcance',matches[0])
  if matches[0][2]=='descripción' and not (service or hints):return result('revision','Tema en descripción, objeto principal no acreditado',matches[0])
  # A broad technical term without a service/implementation action may denote equipment or licenses.
  if matches[0][0]=='Tecnología y sistemas de información' and not service and not re.search(r'\b(?:servicio\w*|desarrollo|mantenimiento|integracion|migracion|arquitectura)\b',both):return result('revision','Objeto tecnológico ambiguo; verificar prestación',matches[0])
  return result('admitida','Objeto relacionado con consultoría o transformación',matches[0])
 if hints or re.search(r'\b(?:asistencia tecnica|apoyo tecnico|estudio|asesoramiento|servicios profesionales|servicios tecnicos|formacion|investigacion)\b',t):return result('revision','CPV o título genérico sin alcance estratégico suficiente')
 return result('excluida','Sin evidencia temática de consultoría o transformación')

def annotate(o):
 if not o.get('news'):
  o['tender_policy']=evaluate(o)
 return o

def admitted(o):
 return not o.get('news') and evaluate(o)['status']=='admitida'
