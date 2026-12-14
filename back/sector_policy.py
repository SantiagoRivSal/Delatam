"""Conservative public-service domain classification, independent of consulting line.
No sector is inferred solely from generic IT or consulting vocabulary.
"""
import re
from .north import norm
VERSION='2.6.4'
UNKNOWN='Sector por determinar'
MULTI='Multisectorial'
# Explicit domain signals in the object of the contract (or its description).
RULES=[
 ('Sanidad',r'\b(?:sanidad|sanitari[oa]s?|salud|hospital\w*|asistencial\w*|cl[ií]nic\w*|pacientes|atencion primaria|farmaci\w*|osakidetza|sacyl|sergas)\b'),
 ('Educación',r'\b(?:educacion|educativ\w*|escolar\w*|docencia|docente\w*|universidad\w*|universitari\w*|formacion profesional|ensenanza|centros? de ensenanza)\b'),
 ('Movilidad',r'\b(?:movilidad|transporte\w*|ferroviari\w*|ferrocarril\w*|metro bilbao|trafico|carreteras|autobuses|portuari\w*|puertos?|aeropuertos?)\b'),
 ('Servicios sociales',r'\b(?:servicios sociales|dependencia|discapacidad|inclusion social|proteccion social|prestaciones sociales|atencion social|infancia|personas mayores|cuidados de larga duracion)\b'),
 ('Energía y medio ambiente',r'\b(?:energia|energetic\w*|medio ambiente|ambiental\w*|climat\w*|descarbonizacion|residuos|economia circular|agua potable|saneamiento|biodiversidad|huella de carbono|emisiones)\b'),
 ('Infraestructura',r'\b(?:infraestructuras? (?:publicas?|urbanas?|civiles?|hidraulicas?|viarias?)|obras publicas|gestion de activos publicos|gestion patrimonial|edificios publicos|urbanismo|planificacion urbanistica|ordenacion del territorio|modelado bim)\b'),
 ('Justicia',r'\b(?:justicia|judicial\w*|juzgados?|tribunales? de justicia|fiscalia|administracion de justicia|registro civil)\b'),
 ('Seguridad y emergencias',r'\b(?:seguridad ciudadana|policia\w*|proteccion civil|emergencias|bomberos|ertzain\w*|seguridad publica)\b'),
 ('Hacienda y finanzas públicas',r'\b(?:hacienda|tribut\w*|fiscalidad|recaudacion|gestion presupuestaria|presupuestos publicos|contabilidad publica|tesoreria|finanzas publicas)\b'),
 ('Economía, industria y empleo',r'\b(?:empleo|mercado laboral|politicas activas de empleo|desarrollo economico|industria|industrial\w*|competitividad empresarial|comercio|emprendimiento|tejido empresarial)\b'),
 ('Cultura, turismo y deporte',r'\b(?:cultur\w*|turis\w*|deport\w*|museos?|bibliotecas?|patrimonio cultural|archivos historicos)\b'),
 ('Vivienda',r'\b(?:vivienda\w*|alquiler social|rehabilitacion residencial|parque residencial)\b'),
 ('Agricultura y desarrollo rural',r'\b(?:agricultur\w*|agrari\w*|ganader\w*|pesca|pesquer\w*|desarrollo rural|sector primario|forestal\w*)\b'),
]
ADMIN=r'\b(?:administracion (?:digital|electronica)|sede electronica|tramites administrativos|expediente electronico|interoperabilidad administrativa|registro electronico|servicios publicos digitales|oficina de atencion ciudadana|plataforma digital de atencion ciudadana|modernizacion administrativa|digitalizacion de (?:la administracion|tramites|expedientes administrativos))\b'
GENERAL=r'\b(?:organizacion administrativa|gestion publica|administracion publica|politicas publicas|funcion publica|recursos humanos (?:publicos|de la administracion)|contratacion publica|gestion municipal|plan estrategico municipal|gestion de fondos europeos)\b'
ORG_RULES=[
 ('Sanidad',r'\b(?:osakidetza|sacyl|sergas|sespa|servicio (?:navarro|cantabro|gallego|vasco|riojano|asturiano) de salud|hospital\w*|consejeria de salud|departamento de salud|conselleria de sanidade|servicio de salud)\b'),
 ('Educación',r'\b(?:universidad\w*|universidade|consejeria de educacion|departamento de educacion|conselleria de educacion)\b'),
 ('Movilidad',r'\b(?:euskal trenbide sarea|euskotren|renfe|adif|metro bilbao|autoridad portuaria|consorcio de transportes|ferrocarriles|consejeria de movilidad)\b'),
 ('Hacienda y finanzas públicas',r'\b(?:hacienda foral|agencia tributaria|consejeria de hacienda|departamento de hacienda|tribunal de cuentas)\b'),
 ('Servicios sociales',r'\b(?:servicios sociales|instituto de mayores y servicios sociales|imserso|departamento de derechos sociales)\b'),
 ('Justicia',r'\b(?:consejeria de justicia|departamento de justicia|tribunal superior de justicia)\b'),
 ('Seguridad y emergencias',r'\b(?:policia\w*|ertzain\w*|proteccion civil|bomberos)\b'),
 ('Energía y medio ambiente',r'\b(?:ente vasco de la energia|agencia vasca del agua|confederacion hidrografica|consejeria de medio ambiente|instituto energetico)\b'),
 ('Economía, industria y empleo',r'\b(?:lanbide|servicio publico de empleo|consejeria de industria|agencia de desarrollo economico)\b'),
 ('Cultura, turismo y deporte',r'\b(?:museos?|bibliotecas?|consejeria de cultura|instituto de turismo)\b'),
 ('Vivienda',r'\b(?:alokabide|visesa|instituto de vivienda|agencia de vivienda)\b'),
 ('Agricultura y desarrollo rural',r'\b(?:consejeria de agricultura|departamento de agricultura|conselleria do medio rural)\b'),
]
def matches(text,rules):
 return [(sector,m.group()) for sector,pattern in rules if (m:=re.search(pattern,norm(text)))]
def classify(o):
 title=str(o.get('title') or '');desc=str(o.get('description') or '');org=str(o.get('org') or '')
 desc=re.split(r'\s*·\s*(?:Estado publicado|CPV|Lugar de ejecución):',desc,flags=re.I)[0].strip()
 if re.match(r'^(?:CPV|Lugar de ejecuci[oó]n|Estado publicado):',desc,re.I):desc=''
 def result(sector,field,evidence,terms,reason):
  return dict(version=VERSION,sector=sector,field=field,evidence=evidence[:650],terms=terms,reason=reason)
 # Extra aliases for specialist buyers, including regional names and shared-service bodies.
 org_aliases=[('Sanidad',r'\b(?:osasunbidea|servizo galego de saude|servicio riojano de salud|salud de castilla y leon|sanidade|instituto de salud|instituto de investigacion sanitaria|servicio cantabro de salud)\b'),('Movilidad',r'\b(?:bidegi|interbiak|euskotren|consorcio de transportes|aena|puertos del estado|ferrocarrils)\b'),('Economía, industria y empleo',r'\b(?:spr[ií]|sodena|igape|sepe|lanbide|idepa|sodercan|agencia de desarrollo|instituto de competitividad)\b'),('Energía y medio ambiente',r'\b(?:ihobe|enusa|sogama|nilsa|urra? agentzia|tracasa medio ambiente|mancomunidad de aguas|consorcio de aguas)\b'),('Administración digital',r'\b(?:ejie|lantik|izfe|tracasa instrumental|amtega|agencia para la modernizacion tecnologica|sociedad informatica|informatica municipal)\b'),('Infraestructura',r'\b(?:nasuvinsa|sociedad de infraestructuras|agencia de infraestructuras)\b')]
 # Object takes precedence over buyer; a health IT purchase is health, not generic IT.
 for field,text in [('título',title),('descripción',desc)]:
  hits=matches(text,RULES)
  if hits:
   return result(hits[0][0] if len(hits)==1 else MULTI,field,text,[h[1] for h in hits], 'Ámbito explícito del objeto' if len(hits)==1 else 'Varios ámbitos explícitos; revisar sector principal')
 # Administrative digital transformation explicitly mentioned in object is not a default.
 for field,text in [('título',title),('descripción',desc)]:
  if (m:=re.search(ADMIN,norm(text))):return result('Administración digital',field,text,[m.group()],'Modernización administrativa explícita')
 hits=matches(org,ORG_RULES+org_aliases)
 if hits:
  return result(hits[0][0] if len(hits)==1 else MULTI,'organismo',org,[h[1] for h in hits],'Inferencia por organismo especializado; verificar objeto')
 for field,text in [('título',title),('descripción',desc)]:
  if (m:=re.search(GENERAL,norm(text))):return result('Gestión pública transversal',field,text,[m.group()],'Gestión pública sin ámbito sectorial específico')
 # Use domain-specific CPV only where the code indicates a service domain, not generic IT.
 cpv=str(o.get('cpv') or '')+' '+ ' '.join(re.findall(r'CPV:\s*([^·]*)',str(o.get('description') or ''),re.I))
 cpv_codes=re.findall(r'(?<!\d)\d{8}(?:-\d)?(?!\d)',cpv)
 prefixes=[('Sanidad',('851',)),('Educación',('801','802','803','804')),('Movilidad',('601','602','604','606','637')),('Servicios sociales',('8531','8532')),('Energía y medio ambiente',('907','904','905')),('Hacienda y finanzas públicas',('792','661')),('Justicia',('7523',)),('Cultura, turismo y deporte',('925','926','923')),('Agricultura y desarrollo rural',('771','772','775'))]
 hits=[(sec,c) for sec,ps in prefixes for c in cpv_codes if c.startswith(ps)]
 if len({h[0] for h in hits})==1:return result(hits[0][0],'CPV',cpv,[h[1] for h in hits],'Inferencia por código contractual sectorial; verificar destinatario')
 if len({h[0] for h in hits})>1:return result(MULTI,'CPV',cpv,[h[1] for h in hits],'Varios sectores en códigos publicados')
 # General public corporate services are a functional grouping, not a claim about a specialist recipient.
 if o.get('tender_policy',{}).get('status')=='admitida':
  theme=o['tender_policy'].get('theme','');r=result('Gestión pública transversal','objeto / línea de consultoría',title,[theme] if theme else [],'Agrupación funcional provisional: objeto estratégico sin destinatario sectorial específico acreditado');r['provisional']=True;return r
 return result(UNKNOWN,'sin evidencia',title,[],'No hay evidencia suficiente del sector destinatario; no se presume administración digital')
def annotate(o):
 if not o.get('news'):
  o.setdefault('sector_original',o.get('sector'))
  o['sector_classification']=classify(o)
  o['sector']=o['sector_classification']['sector']
 return o
