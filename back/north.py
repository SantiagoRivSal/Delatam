"""Territorial policy: initial northern operating perimeter, independent of staff location."""
import unicodedata,re
REGIONS={
'Euskadi': ['euskadi','pais vasco','bilbao','donostia','san sebastian','vitoria','vitoria-gasteiz','alava','araba','bizkaia','vizcaya','gipuzkoa','guipuzcoa'],
'Navarra':['navarra','pamplona','iruña','tudela'],
'Cantabria':['cantabria','santander','torrelavega'],
'Asturias':['asturias','principado de asturias','oviedo','gijon','aviles'],
'Galicia':['galicia','a coruña','la coruña','vigo','lugo','ourense','orense','pontevedra','santiago de compostela','ferrol'],
'La Rioja':['la rioja','logroño'],
'Castilla y León':['castilla y leon','valladolid','burgos','leon','palencia','soria','segovia','avila','zamora','salamanca']}
NUTS={'ES11':'Galicia','ES12':'Asturias','ES13':'Cantabria','ES21':'Euskadi','ES22':'Navarra','ES23':'La Rioja','ES41':'Castilla y León'}
def norm(x):return ''.join(c for c in unicodedata.normalize('NFD',str(x).lower().strip()) if unicodedata.category(c)!='Mn')
ALIASES={norm(a):r for r,aa in REGIONS.items() for a in [r,*aa]}
def region(value):
 s=str(value or '').strip();m=re.fullmatch(r'(ES\d{2,3})(?:\s*[-–:]\s*[^;]+)?',s,re.I);return ALIASES.get(norm(s)) or (NUTS.get(m[1][:4].upper()) if m else None)
# Only strategic news may use the wider reference geography; never expand tender scope.
REFERENCE_REGIONS={'Madrid':['madrid','comunidad de madrid'],'Cataluña':['cataluña','catalunya','barcelona','girona','lleida','tarragona'],'Aragón':['aragon','zaragoza','huesca','teruel'],'Comunidad Valenciana':['comunidad valenciana','valencia','alicante','castellon'],'Andalucía':['andalucia','sevilla','malaga','granada','cordoba','cadiz','huelva','jaen','almeria'],'Castilla-La Mancha':['castilla-la mancha','toledo','albacete','ciudad real','cuenca','guadalajara'],'Extremadura':['extremadura','badajoz','caceres'],'Murcia':['murcia','cartagena'],'Canarias':['canarias','tenerife','gran canaria','las palmas'],'Baleares':['baleares','mallorca','palma de mallorca','ibiza'],'Ceuta':['ceuta'],'Melilla':['melilla']}
NATIONAL='España · referencia nacional'
def opportunity_region(o):
 r=region(o.get('region'))
 if r:return r
 if o.get('news') and o.get('kind')!='Licitación' and o.get('news',{}).get('strategic',{}).get('policy_version')=='2.6.3':
  if o.get('region') in (*REFERENCE_REGIONS,NATIONAL):return o['region']
 return None
def scope(db):
 before=len(db['opportunities']);valid=[]
 for o in db['opportunities']:
  r=opportunity_region(o)
  if r: o['region']=r;valid.append(o)
 db['opportunities']=valid
 return before-len(valid)
