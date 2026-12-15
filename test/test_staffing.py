"""Modelo de equipo: pruebas de navegador local, sin red ni credenciales reales."""
import unittest, shutil, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class StaffingTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from playwright.sync_api import sync_playwright
  cls.pw=sync_playwright().start(); exe=os.getenv('DELATAM_TEST_CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome'); cls.browser=cls.pw.chromium.launch(headless=True,**({'executable_path':exe} if exe else {}))
  cls.page=cls.browser.new_page();cls.errors=[];cls.page.on('pageerror',lambda error:cls.errors.append(str(error)))
  cls.page.set_content((ROOT/'front/index.html').read_text(encoding='utf-8'),wait_until='domcontentloaded')
  cls.page.evaluate("""() => {globalThis.staffFixture={id:'STAFF-TEST',title:'Transformación digital y gestión de procesos con IA y datos',skills:['ia','datos','procesos'],sector:'Administración digital',amount:500000,requirements:[],kind:'Licitación',origin:'Público',region:'Euskadi',org:'Prueba',deadline:'2099-01-01',opening_confirmed:true,gate:'Pendiente',tender_policy:{policy_version:'2.6.2',status:'admitida'},description:'Desarrollo de software, seguridad de la información y experiencia de usuario'};}""")
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.pw.stop()
 def test_model_and_cost(self):
  x=self.page.evaluate("""() => {const a=planning(staffFixture),b=planning({...staffFixture,amount:5000000}),s=staffScenario({...staffFixture,amount:5000000,weeks:52});return {needed:a.needed,large:b.needed,roles:a.slots.map(r=>r.role),hours:a.slots.map(r=>r.hours),catalog:STAFF_NAMES.length,valid:a.team.every(p=>p.future>=p.hours),unique:new Set(a.team.map(p=>p.id)).size===a.team.length,counts:a.needed===a.team.length+a.missing,cost:a.costLabor===a.team.reduce((t,p)=>t+p.rate*p.hours*a.config.weeks,0),gap:a.gapCost===a.slots.reduce((t,r)=>t+(r.count-r.matched)*r.rate*r.hours*a.config.weeks,0),largeHours:s.plannedHours};}""")
  self.assertGreater(x['needed'],2);self.assertGreater(x['large'],x['needed']);self.assertEqual(x['catalog'],12);self.assertIn('Ciberseguridad',x['roles']);self.assertIn('UX/UI',x['roles']);self.assertIn('Desarrollador',x['roles']);self.assertGreater(len(set(x['hours'])),1);self.assertTrue(all(x[k] for k in ['valid','unique','counts','cost','gap']));self.assertGreater(x['largeHours'],200)
 def test_document_minima_and_conflicts(self):
  x=self.page.evaluate("""() => {const evidence={acquisition:'web_live',url:'https://example.org/pliego.pdf',kind:'Equipo y adscripción',excerpt:'Equipo mínimo obligatorio compuesto por 4 desarrolladores y dos analistas de negocio.'};const f=(label,value)=>({label,value,evidence});const o={...staffFixture,amount:40000,documentary:{candidates:[evidence],auto_findings:[f('Plazo de ejecución mencionado','6 meses'),f('Número de personas mencionado','12 personas')]},requirements:[{role:'Ciberseguridad',count:3,hours:24,years:5}]};const a=planning(o),b=staffScenario({...o,documentary:{...o.documentary,auto_findings:[f('Plazo de ejecución mencionado','6 meses'),f('Plazo de ejecución mencionado','12 meses')]}});return {weeks:a.config.weeks,total:a.needed,dev:a.slots.find(r=>r.role==='Desarrollador').count,analyst:a.slots.find(r=>r.role==='Analista de negocio').count,security:a.slots.find(r=>r.role==='Ciberseguridad'),valid:a.team.filter(r=>r.role==='Ciberseguridad').every(r=>r.years>=5&&r.hours>=24),conflict:b.doc.warnings.length,loss:a.profit<0};}""")
  self.assertEqual(x['weeks'],26);self.assertGreaterEqual(x['total'],12);self.assertGreaterEqual(x['dev'],4);self.assertGreaterEqual(x['analyst'],2);self.assertGreaterEqual(x['security']['count'],3);self.assertTrue(x['valid']);self.assertGreater(x['conflict'],0);self.assertTrue(x['loss'])
 def test_radar_and_manual_editor(self):
  p=self.page
  x=p.evaluate("""() => {const o={...staffFixture,id:'RADAR-STAFF',news:{strategic:{theme:'Transformación digital'}},amount:10000000};const a=planning(o);return {amount:a.amount,profit:a.profit,needed:a.needed};}""");self.assertIsNone(x['amount']);self.assertIsNone(x['profit']);self.assertGreater(x['needed'],2)
  p.evaluate("""() => {db.opportunities=[staffFixture];openOp(staffFixture.id)}""");self.assertTrue(p.get_by_text('Dimensionamiento por perfil · 12 perfiles de la plantilla').is_visible());self.assertEqual(p.locator('[data-staff-count]').count(),12)
  p.get_by_role('spinbutton',name='Puestos Consultor legal',exact=True).fill('3');p.get_by_role('spinbutton',name='Horas Consultor legal',exact=True).fill('12');p.get_by_role('button',name='Aplicar equipo por perfil').click()
  self.assertEqual(p.evaluate("() => planning(staffFixture).slots.find(r=>r.role==='Consultor legal').count"),3);self.assertEqual(p.evaluate("() => planning(staffFixture).slots.find(r=>r.role==='Consultor legal').hours"),12)
  p.get_by_role('button',name='Volver al equipo automático').click();self.assertFalse(p.evaluate("() => planning(staffFixture).slots.some(r=>r.role==='Consultor legal')"));self.assertEqual(self.errors,[])

 def test_gross_budget_and_net_income(self):
  x=self.page.evaluate("""() => {const o={...staffFixture,amount:164816.52,economic:{amount_field:'budget_gross',budget_net:136212,budget_gross:164816.52,basis:'Presupuesto del contrato con IVA',source_url:'https://example.org'}};const a=planning(o),b=planning({...o,economic:{...o.economic,budget_net:null}});return {amount:a.amount,income:a.income,basis:a.estimate.incomeBasis,formatted:fmt(a.amount),missing:b.income,manual:staffScenario({...o,economic:{...o.economic,budget_net:null}},{income:100000}).income,html:visualPlan(o,a)};}""")
  self.assertEqual(x['amount'],164816.52);self.assertAlmostEqual(x['income'],122590.8);self.assertEqual(x['basis'],136212);self.assertIn('164.816,52',x['formatted']);self.assertIsNone(x['missing']);self.assertEqual(x['manual'],100000);self.assertIn('Presupuesto del contrato con IVA',x['html'])

 def test_net_and_estimated_fallback(self):
  x=self.page.evaluate("""() => {const a=staffScenario({...staffFixture,amount:105040,economic:{amount_field:'budget_net',budget_net:105040}});const b=staffScenario({...staffFixture,amount:105040,economic:{amount_field:'estimated_value',estimated_value:105040}});return {net:a.income,estimated:b.income,scale:b.publishedAmount};}""")
  self.assertAlmostEqual(x['net'],94536);self.assertIsNone(x['estimated']);self.assertEqual(x['scale'],105040)
