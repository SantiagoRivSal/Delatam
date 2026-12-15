"""Pruebas reproducibles: paginación, límites y resultados únicos, sin red externa."""
import datetime as dt
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from back import news, server as s

ROOT_URL='https://www.navarra.es/es/sala-de-prensa'
PAGE2=ROOT_URL+'?page=2'
A='https://www.navarra.es/es/-/nota-prensa/prueba-a'
B='https://www.navarra.es/es/-/nota-prensa/prueba-b'
C='https://www.navarra.es/es/-/nota-prensa/prueba-c'
TITLE='El Gobierno de Navarra prepara un plan de gestión hospitalaria por las listas de espera'
SOURCE=('Gobierno de Navarra · Sala de prensa','Navarra',ROOT_URL,'html')
WINDOWS={'needs':730,'references':730}

def fixture(url,*args):
 if url==ROOT_URL:html=f'<link rel="next" href="{PAGE2}"><a href="{A}">{TITLE}</a><a href="{B}">{TITLE}</a>'
 elif url==PAGE2:html=f'<nav><a href="{ROOT_URL}?page=1">1</a></nav><a href="{A}">{TITLE}</a><a href="{C}">{TITLE}</a>'
 elif url in (A,B,C):html=f'<meta property="article:published_time" content="{dt.date.today().isoformat()}"><h1>{TITLE}</h1><p>El Gobierno de Navarra prepara un plan de gestión hospitalaria.</p>'
 else:raise ValueError('URL no prevista: '+url)
 return html.encode(),'text/html',{},url

class RadarDepth(unittest.TestCase):
 def test_cursor_and_independent_limits(self):
  calls=[]
  def fetch(url,*args):calls.append(url);return fixture(url,*args)
  raw,items=news.collect(SOURCE,fetch,WINDOWS,limits={'articles':1,'pages':1})
  self.assertEqual(raw['checked'],1);self.assertEqual(raw['pending'],1);self.assertEqual(raw['next'],PAGE2)
  self.assertEqual(len(items),1)
  raw2,items2=news.collect(SOURCE,fetch,WINDOWS,limits={'articles':10,'pages':1},cursor=raw['cursor'])
  self.assertEqual(raw2['checked'],2);self.assertEqual(raw2['discovered'],1);self.assertEqual(len(items2),2)
  self.assertEqual(len({o['id'] for o in items+items2}),3)
  self.assertEqual(calls.count(A),1);self.assertEqual(calls.count(ROOT_URL),1)
  self.assertEqual(news.depth({'articles':100,'pages':5}),{'articles':100,'pages':5})
 def test_read_error_and_rejection_are_separate(self):
  def fetch(url,*args):
   if url==A:raise ValueError('incidencia de lectura')
   if url==B:return b'<h1>Noticia deportiva sin encaje</h1><meta property="article:published_time" content="2020-01-01"><p>Texto.</p>','text/html',{},url
   return fixture(url,*args)
  raw,items=news.collect(SOURCE,fetch,WINDOWS,limits={'articles':2,'pages':1})
  self.assertEqual(raw['checked'],2);self.assertEqual(raw['read_errors'],1);self.assertEqual(sum(raw['rejected'].values()),1);self.assertFalse(items)
 def test_job_dedup_continuation_and_restart(self):
  oldroot=s.ROOT;oldjob=s.NEWS_JOB
  with tempfile.TemporaryDirectory() as tmp:
   try:
    s.ROOT=Path(tmp);(s.ROOT/'data').mkdir();(s.ROOT/'data/seed_v2.json').write_bytes((ROOT/'data/seed_v2.json').read_bytes());s.NEWS_JOB=None;s.init()
    second=('Otra fuente','Navarra',ROOT_URL,'html')
    real=news.collect
    def collect(src,**kw):return real(src,fetch=fixture,**kw)
    def finish():
     deadline=time.monotonic()+15
     while time.monotonic()<deadline:
      j=s.news_job_status()
      if not j['running']:return j
      time.sleep(.025)
     self.fail('La búsqueda de prueba no terminó')
    with patch.object(news,'SOURCES',[SOURCE,second]),patch.object(news,'collect',collect):
     s.start_news_job({**WINDOWS,'articles':1,'pages':1});j=finish();self.assertEqual(len(j['accepted_ids']),1);self.assertEqual(sum(v['selected'] for v in j['sources'].values()),2)
     s.NEWS_JOB=None # simula reinicio, conserva cursor y selección en SQLite
     self.assertEqual(s.news_job_status()['accepted_ids'],j['accepted_ids'])
     s.start_news_job({**WINDOWS,'articles':10,'pages':1,'continue':'1'});j2=finish();self.assertEqual(j2['id'],j['id']);self.assertEqual(len(j2['accepted_ids']),3)
     self.assertEqual(sum(v['selected'] for v in j2['sources'].values()),6)
     with s.connect() as c:stored=s.load(c)['db']['opportunities']
     self.assertEqual(set(j2['accepted_ids']),{o['id'] for o in stored})
   finally:s.ROOT=oldroot;s.NEWS_JOB=oldjob

 def test_new_replaces_only_radar_and_archives(self):
  from test_tender_scope import sample
  oldroot,oldnews,oldtender=s.ROOT,s.NEWS_JOB,s.JOB
  gate=threading.Event()
  with tempfile.TemporaryDirectory() as tmp:
   try:
    s.ROOT=Path(tmp);(s.ROOT/'data').mkdir();(s.ROOT/'data/seed_v2.json').write_bytes((ROOT/'data/seed_v2.json').read_bytes());s.NEWS_JOB=None;s.JOB=None;s.init()
    raw,items=news.collect(SOURCE,fixture,WINDOWS,limits={'articles':1,'pages':1})
    previous=dict(items[0],id='OLD-NEWS',url='https://example.test/old-news',source_id='old-news')
    s.commit_source('Noticias · antigua',raw,[previous]);s.commit_source('Contratos',{},[sample('KEEP-TENDER')])
    def collect(src,**kw):
     gate.wait(5);return raw,items
    def finish(status):
     deadline=time.monotonic()+15
     while time.monotonic()<deadline:
      j=status()
      if not j['running']:return j
      time.sleep(.025)
     self.fail('La búsqueda no terminó')
    with patch.object(news,'SOURCES',[SOURCE]),patch.object(news,'collect',collect):
     j=s.start_news_job(WINDOWS);self.assertEqual(j['accepted_ids'],[])
     with s.connect() as c:
      db=s.load(c)['db'];self.assertEqual({o['id'] for o in db['opportunities']},{'KEEP-TENDER'});self.assertEqual(db['news_sources'],{});self.assertIn('Contratos',db['tender_sources'])
      archived=[v for v in s.rows(c,'raw','records') if v.get('type')=='search_archive'];self.assertEqual([o['id'] for o in archived[0]['opportunities']],['OLD-NEWS'])
     gate.set();j=finish(s.news_job_status);self.assertEqual(len(j['accepted_ids']),1)
    with s.connect() as c:self.assertEqual({o['id'] for o in s.load(c)['db']['opportunities']},{'KEEP-TENDER',*j['accepted_ids']})
    # Resetting tenders must leave the new radar result intact.
    with patch.object(s,'tender_sources',return_value=[('Empty',lambda:({'scanned':0},[]))]):
     s.start_job();finish(s.job_status)
    with s.connect() as c:
     db=s.load(c)['db'];self.assertEqual({o['id'] for o in db['opportunities']},set(j['accepted_ids']));self.assertEqual(len(db['people']),1000);self.assertEqual(len(db['products']),10)
    # All-source failure does not resurrect the previous search. The backup remains available.
    def fail(*args,**kw):raise RuntimeError('fallo simulado')
    with patch.object(news,'SOURCES',[SOURCE]),patch.object(news,'collect',fail):
     s.start_news_job(WINDOWS);j=finish(s.news_job_status);self.assertEqual(j['accepted_ids'],[]);self.assertEqual(next(iter(j['sources'].values()))['status'],'error')
    with s.connect() as c:
     self.assertEqual(s.load(c)['db']['opportunities'],[])
     self.assertEqual(len([v for v in s.rows(c,'raw','records') if v.get('type')=='search_archive']),3)
   finally:gate.set();s.ROOT=oldroot;s.NEWS_JOB=oldnews;s.JOB=oldtender

if __name__=='__main__':unittest.main()
