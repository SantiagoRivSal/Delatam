"""Pruebas del orquestador cloud sin red y del enrutamiento de botones."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from back import cloud_jobs, server


class CloudJobsTest(unittest.TestCase):
    def setUp(self):
        if server.PG:
            self.skipTest('Desactiva DATABASE_URL')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old_root = server.ROOT
        self.addCleanup(setattr, server, 'ROOT', self.old_root)
        server.ROOT = Path(self.tmp.name)
        (server.ROOT / 'data').mkdir()
        shutil.copy2(ROOT / 'data' / 'seed_v2.json', server.ROOT / 'data')
        server.init()

    def test_publish(self):
        self.assertEqual(cloud_jobs.run('publish')['profiles'], 1000)

    def test_dispatch_tenders_and_more(self):
        idle = {'running': False, 'sources': {'fixture': {'status': 'done'}}}
        with patch.object(server, 'start_job') as start, patch.object(server, 'job_status', return_value=idle):
            cloud_jobs.run('tenders', source='fixture')
            start.assert_called_once_with(more=False, only='fixture')
            cloud_jobs.run('tenders-more')
            start.assert_called_with(more=True, only=None)

    def test_radar_and_crawl(self):
        idle = {'running': False, 'sources': {'fixture': {'status': 'error'}}}
        with patch.object(server, 'start_news_job') as start, patch.object(server, 'news_job_status', return_value=idle):
            self.assertEqual(cloud_jobs.run('news', needs='32', references='90')['source_errors'], 1)
            start.assert_called_once_with({'needs': 32, 'references': 90})
        with patch.object(server, 'crawl_op', return_value={'logs': []}) as crawl:
            cloud_jobs.run('crawl-one', opportunity='fixture')
            crawl.assert_called_once_with('fixture')
        with patch.object(server, 'crawl_batch', return_value={'logs': []}) as crawl:
            cloud_jobs.run('crawl-batch')
            crawl.assert_called_once_with(only_pending=True)

    def test_etl(self):
        result = cloud_jobs.run('etl')
        self.assertEqual(result['etl']['name'], 'ETL SQL')
        with server.connect() as c:
            self.assertTrue(any(x['name'] == 'ETL SQL' for x in server.load(c)['logs']))


class CloudUITest(unittest.TestCase):
    def test_web_buttons(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('Instala Playwright')
        with sync_playwright() as pw:
            executable = shutil.which('chromium') or shutil.which('google-chrome')
            browser = pw.chromium.launch(headless=True, **({'executable_path': executable} if executable else {}))
            try:
                page = browser.new_page()
                errors=[]
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.set_content((ROOT/'docs'/'index.html').read_text(encoding='utf-8'), wait_until='domcontentloaded')
                page.evaluate("window.open=(url)=>{window.lastCloudURL=url}")
                for section in ['dashboard','tenders','radar','people','products','history','compare','decisions','data','config']:
                    page.evaluate('(section)=>go(section)', section)
                    self.assertGreater(page.locator('#view h1').count(),0,section)
                for call, expected in [('refreshTenders()', 'tenders'),('refreshTenders(true)', 'tenders-more'),('refreshNews()', 'news'),('crawlPending()', 'crawl-batch'),('refreshSources()', 'all'),('runETL()', 'etl')]:
                    page.evaluate(call)
                    self.assertIn('operation='+expected, page.evaluate('window.lastCloudURL'))
                page.evaluate("selected='test-fixture';crawlSelected()")
                self.assertIn('opportunity=test-fixture',page.evaluate('window.lastCloudURL'))
                self.assertEqual(errors,[])
            finally:
                browser.close()

if __name__ == '__main__':
    unittest.main()
