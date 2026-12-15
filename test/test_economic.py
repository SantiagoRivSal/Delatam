import unittest, sys, pathlib, json, datetime as dt
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from back import connectors_north as cn, expansion as ex, server, tender_policy

class EconomicTest(unittest.TestCase):
 def test_visible_fields(self):
  raw='''<div>Valor estimado: <span>136.212</span></div><div>Presupuesto del contrato sin IVA: <span>136.212</span></div><div>Presupuesto del contrato con IVA: <span>164.816,52</span></div><div>Importe de la garantía definitiva: 5%</div>'''
  self.assertEqual(ex.economic_meta(ex.html(raw)),{'budget_net':136212.,'budget_gross':164816.52,'estimated_value':136212.})
  self.assertIsNone(ex.economic_meta(ex.html('Valor estimado: 200.000 Presupuesto del contrato con IVA: 121.000'))['budget_net'])
  self.assertIsNone(ex.economic_meta(ex.html('Presupuesto del contrato sin IVA: 100.000 Presupuesto del contrato sin IVA: 200.000'))['budget_net'])
 def row(self):
  base='https://www.contratacion.euskadi.eus/'
  return {'documentName':'Consultoría de transformación digital (prueba)','contratacion_expediente':'PRUEBA-XML','contratacion_estado_tramitacion':'Abierto / Plazo de presentación','contratacion_fecha_limite_presentacion':(dt.date.today()+dt.timedelta(days=10)).strftime('%d/%m/%Y')+' 23:55','physicalUrl':[base+'webkpe00-kpesimpc/es/contenidos/anuncio_contratacion/expgebizkaia3747874/es_doc/index.html'],'friendlyUrl':[base+'anuncio_contratacion/ejemplo/expgebizkaia3747874/webkpe00-kpesimpc/es/'],'dataXML':[base+'contenidos/anuncio_contratacion/expgebizkaia3747874/es_doc/data/es_ejemplo']}
 def test_friendly_gross_precedence(self):
  row=self.row();calls=[];url=row['friendlyUrl'][0]
  def detail(u,a):
   calls.append((u,a));return '<div>Datos Económicos</div><div>Valor estimado: 136.212</div><div>Presupuesto del contrato sin IVA: 100.000</div><div>Presupuesto del contrato con IVA: 121.000</div>'
  meta,items=cn.euskadi_json(lambda u:json.dumps([row]),detail)
  self.assertEqual(calls,[(url,'text/html')]);self.assertEqual(meta['economic_found'],1);o=items[0];self.assertEqual(o['url'],url);self.assertEqual(o['amount'],121000);self.assertEqual(o['economic']['budget_net'],100000);self.assertEqual(o['economic']['source_url'],url);self.assertEqual(o['economic']['amount_field'],'budget_gross')
 def test_screenshot_amount(self):
  row=self.row();_,items=cn.euskadi_json(lambda u:json.dumps([row]),lambda *args:"<div>Datos Económicos</div><div>Valor estimado: 136.212</div><div>Presupuesto del contrato sin IVA: 136.212</div><div>Presupuesto del contrato con IVA: 164.816,52</div>")
  self.assertEqual(items[0]['amount'],164816.52);self.assertEqual(items[0]['economic']['budget_net'],136212)
 def test_string_and_dynamic_tab(self):
  row=self.row();row['friendlyUrl']=row['friendlyUrl'][0];calls=[]
  def browser(url):
   calls.append(url);return {'estimated_value':136212.,'budget_net':None,'budget_gross':164816.52}
  _,items=cn.euskadi_json(lambda u:json.dumps([row]),lambda *args:'<div>Datos Económicos</div>',economic_browser=browser)
  self.assertEqual(calls,[row['friendlyUrl'],row['physicalUrl'][0]]);self.assertEqual(items[0]['amount'],164816.52)
 def test_labelled_fallback(self):
  row=self.row();meta,items=cn.euskadi_json(lambda u:json.dumps([row]),lambda *args:'<p>Presupuesto del contrato sin IVA: 100.000</p>')
  self.assertEqual(items[0]['amount'],100000);self.assertEqual(items[0]['economic']['amount_field'],'budget_net');self.assertEqual(meta['economic_found'],1)
  _,items=cn.euskadi_json(lambda u:json.dumps([row]),lambda *args:'<p>Presupuesto del contrato con IVA: 100.000</p><p>Presupuesto del contrato con IVA: 200.000</p>')
  self.assertIsNone(items[0]['amount'])
  _,items=cn.euskadi_json(lambda u:json.dumps([row]),lambda *args:'<p>Valor estimado: 136.212</p>')
  self.assertEqual(items[0]['amount'],136212);self.assertEqual(items[0]['economic']['amount_field'],'estimated_value')
 def test_existing_amount_and_excluded(self):
  row=self.row();calls=[]
  def detail(*args):calls.append(args);return 'Valor estimado: 136.212'
  _,items=cn.euskadi_json(lambda u:json.dumps([dict(row,budget=12345)]),detail)
  self.assertEqual(items[0]['amount'],12345);self.assertEqual(calls,[])
  _,items=cn.euskadi_json(lambda u:json.dumps([dict(row,documentName='Suministro de equipamiento e instalación de Parque Infantil en Bedia')]),detail)
  self.assertEqual(tender_policy.evaluate(items[0])['status'],'excluida');self.assertEqual(calls,[])
 def test_deadline_and_pending(self):
  row=self.row();rows=[row,dict(row,contratacion_expediente='OTRO')]
  def detail(*args):raise TimeoutError('Límite de tiempo de la fuente alcanzado')
  meta,items=cn.euskadi_json(lambda u:json.dumps(rows),detail)
  self.assertEqual(len(items),2);self.assertEqual(meta['economic_pending'],1);self.assertEqual(meta['economic_checked'],1)
 def test_xml_ambiguous_and_unknown(self):
  for raw in ('<r><valorEstimado>136212</valorEstimado></r>','<r><presupuestoContratoSinIVA>136.212</presupuestoContratoSinIVA></r>','<r><presupuestoSinIVA>100</presupuestoSinIVA><presupuestoSinIVA>200</presupuestoSinIVA></r>','<r><presupuestoConIVA>121</presupuestoConIVA></r>','<!DOCTYPE r [<!ENTITY x "100">]><r><presupuestoSinIVA>&x;</presupuestoSinIVA></r>'):
   self.assertIsNone(ex.economic_xml(raw)['budget_net'])
  self.assertEqual(ex.economic_xml('<r><campo nombre="Presupuesto del contrato sin IVA"><valor>136.212,00</valor></campo></r>')['budget_net'],136212)
 def test_merge_precedence(self):
  old={'id':'A','amount':136212,'economic':{'budget_net':136212}};new={'id':'A','amount':164816.52}
  self.assertEqual(server.merge_notice(old,new)['amount'],136212)
  old={'id':'A','amount':136212,'economic':{'estimated_value':136212,'amount_field':'estimated_value'}};new={'id':'A','amount':100000,'economic':{'budget_net':100000,'amount_field':'budget_net'}}
  self.assertEqual(server.merge_notice(old,new)['amount'],100000)
  self.assertEqual(old['economic']['amount_field'],'budget_net')
  gross={'id':'A','amount':164816.52,'economic':{'budget_gross':164816.52,'budget_net':136212,'amount_field':'budget_gross'}}
  self.assertEqual(server.merge_notice(old,gross)['amount'],164816.52)
  self.assertEqual(server.merge_notice(old,new)['amount'],164816.52)
  self.assertEqual(old['economic']['amount_field'],'budget_gross')
 def test_latest_screenshot_and_json(self):
  row=self.row();_,items=cn.euskadi_json(lambda u:json.dumps([row]),lambda *args:'<p>Valor estimado: 105.040</p><p>Presupuesto del contrato sin IVA: 105.040</p><p>Presupuesto del contrato con IVA: 127.098,4</p>')
  self.assertAlmostEqual(items[0]['amount'],127098.4);self.assertEqual(items[0]['economic']['budget_net'],105040)
  _,items=cn.euskadi_json(lambda u:json.dumps([dict(row,contratacion_presupuesto_sin_iva='105.040',contratacion_presupuesto_con_iva='127.098,4')]))
  self.assertAlmostEqual(items[0]['amount'],127098.4);self.assertEqual(items[0]['economic']['budget_net'],105040)
if __name__=='__main__':unittest.main()
