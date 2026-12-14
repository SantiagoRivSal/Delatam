"""Isolated synthetic HTTP fixtures only; never imported into the production seed."""
import sys,pathlib,datetime as dt,json,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"back"))
import expansion as ex, connectors_north as cn,server
future=(ex.now().date()+dt.timedelta(days=15)).isoformat();past=(ex.now().date()-dt.timedelta(days=2)).isoformat();today=ex.now().date().isoformat();recent=today+'T12:00:00Z';older=past+'T12:00:00Z'
base=cn.PLACSP;next_url='https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/page-test.atom'
def entry(uid,code,deadline,status='PUB',upd=recent,title='Servicios de asesoramiento',cpv='79411000'):
 return f'''<entry><id>{uid}</id><updated>{upd}</updated><title>{title}</title><link href="https://contrataciondelestado.es/wps/portal/{uid}"/><ContractFolderStatus><ContractFolderID>{uid}</ContractFolderID><ContractFolderStatusCode>{status}</ContractFolderStatusCode><LocatedContractingParty><Party><PartyName><Name>Entidad de prueba</Name></PartyName></Party></LocatedContractingParty><ProcurementProject><Name>{title}</Name><RealizedLocation><CountrySubentityCode>{code}</CountrySubentityCode></RealizedLocation><BudgetAmount><TaxExclusiveAmount>12345.50</TaxExclusiveAmount></BudgetAmount><RequiredCommodityClassification><ItemClassificationCode>{cpv}</ItemClassificationCode></RequiredCommodityClassification></ProcurementProject><TenderingProcess><TenderSubmissionDeadlinePeriod><EndDate>{deadline}</EndDate><EndTime>12:00:00</EndTime></TenderSubmissionDeadlinePeriod></TenderingProcess></ContractFolderStatus></entry>'''
def atom(entries,link=''):
 return ('<feed xmlns="http://www.w3.org/2005/Atom">'+(f'<link rel="next" href="{link}"/>' if link else '')+''.join(entries)+'</feed>').encode()
responses={base:atom([entry('A','ES213',future),entry('B','ES300',future),entry('C','ES120',future,'ADJ')],next_url),next_url:atom([entry('C','ES120',future,'PUB',older),entry('D','ES111',future),entry('E','ES220',past)])}
raw,items=ex.placsp(lambda url,accept:responses[url],max_pages=3);assert raw['pages']==2 and raw['scanned']==6 and raw['active']==2; assert {o['source_id'] for o in items if o['kind']=='Licitación'}=={'A','D'};assert next(o for o in items if o['source_id']=='A')['amount']==12345.50
raw,items=ex.placsp(lambda url,accept:responses[url],max_pages=1);assert raw['next']==next_url and raw['bounded']
raw,items=ex.placsp(lambda url,accept:responses[url],start=next_url);assert raw['pages']==1
assert not ex.active(past) and not ex.active(today) and ex.active(future)
# Direct Navarra detail, based on the portal's explicitly labelled offer period, not execution date.
nav_detail='https://hacienda.navarra.es/sicpportal/mtoAnunciosModalidad.aspx?Cod=TEST'
fmt=lambda v:dt.date.fromisoformat(v).strftime('%d/%m/%Y')
page=f'<html><p>Nuevo plazo presentación de solicitudes de participación u ofertas: Del {fmt(today)} a las 12:45 al {fmt(future)} a las 23:59</p><p>Órgano de contratación: Entidad de prueba</p><p>Tipo de contrato: Servicios</p><p>Precio licitación IVA excluido: 57.545,23 Euros</p><p>Código NUTS: ES220-Navarra</p></html>'.encode()
r,o=ex.nav_portal(lambda url,accept: (f'<a href="{nav_detail}">Asesoramiento y digitalización</a>'.encode() if url==ex.NAV_LIST else page));assert len(o)==1 and o[0]['kind']=='Licitación' and o[0]['deadline']==future and o[0]['amount']==57545.23
# RSS without an opening signal remains a reference, even if a future date is mentioned.
g='https://www.contratosdegalicia.gal/expediente-prueba';feed=f'<rss><channel><item><title>Consultoría tecnológica</title><link>{g}</link><guid>test</guid></item></channel></rss>'.encode()
r,o=ex.regional_rss(lambda url,accept:feed if url==ex.GAL_RECENT else f'<p>Fecha límite de presentación de ofertas: {fmt(future)} 12:00</p>'.encode(),ex.GAL_RECENT,'Galicia','Galicia prueba');assert len(o)==1 and o[0]['kind']=='Referencia'
# TED competition and exact NUTS, excluding other places.
row={'publication-number':'12345-2026','notice-title':{'spa':'Consultoría de sistemas'},'buyer-name':['Entidad de prueba'],'place-of-performance':['ES213'],'notice-type':'cn-standard','deadline-receipt-tender-date-lot':[future],'classification-cpv':['72200000']}
r,o=ex.ted(lambda body:{'notices':[row,dict(row,**{'publication-number':'12346-2026','place-of-performance':['ES300']})]});assert len(o)==1 and o[0]['kind']=='Licitación'
# Closed latest notice cannot be overwritten by older pages.
_,o=ex.placsp(lambda url,accept:responses[url],max_pages=1);closed=next(x for x in o if x['source_id']=='C');_,o=ex.placsp(lambda url,accept:responses[url],start=next_url);old=next(x for x in o if x['source_id']=='C');server.merge_notice(closed,old);assert closed['kind']=='Referencia'
with tempfile.TemporaryDirectory() as t:
 oldroot=server.ROOT;server.ROOT=pathlib.Path(t);(server.ROOT/'data').mkdir();(server.ROOT/'data/seed_v2.json').write_bytes((ROOT/'data/seed_v2.json').read_bytes());server.init()
 raw,items=ex.placsp(lambda url,accept:responses[url],max_pages=1);out=server.update_sources([('PLACSP ATOM · Norte',lambda:(raw,items))]);assert out['db']['tender_sources']['PLACSP ATOM · Norte']['next']==next_url
 raw,items=ex.placsp(lambda url,accept:responses[url],start=next_url);out=server.update_sources([('PLACSP ATOM · Norte',lambda:(raw,items))]);assert len([x for x in out['db']['opportunities'] if x['kind']=='Licitación'])==2
 server.ROOT=oldroot
assert not json.loads((ROOT/'data/seed_v2.json').read_text())['opportunities']
print('OK v2.5: paginación y reanudación, NUTS Norte, CPV, versiones y cierre, Navarra HTML, RSS conservador, TED, persistencia SQL y radar vacío. Sin conexión real.')
