"""Pruebas de integración locales, con copia temporal de la semilla."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from back import server

class LocalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if server.PG:
            raise unittest.SkipTest('Desactiva DATABASE_URL para probar SQLite aislado.')
        cls.tmp = tempfile.TemporaryDirectory()
        cls.old_root = server.ROOT
        server.ROOT = Path(cls.tmp.name)
        (server.ROOT / 'data').mkdir()
        (server.ROOT / 'front').mkdir()
        shutil.copy2(ROOT / 'data' / 'seed_v2.json', server.ROOT / 'data')
        shutil.copy2(ROOT / 'front' / 'index.html', server.ROOT / 'front')
        server.init()
        cls.http = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        cls.worker = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.worker.start()
        cls.base = f'http://127.0.0.1:{cls.http.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.worker.join()
        server.ROOT = cls.old_root
        cls.tmp.cleanup()

    def get(self, path):
        with urlopen(self.base + path, timeout=15) as response:
            return response.read()

    def test_frontend(self):
        expected = (ROOT / 'front' / 'index.html').read_bytes()
        self.assertEqual(self.get('/'), expected)
        self.assertEqual(self.get('/index.html'), expected)
        self.assertIn(b'Delatam', expected)

    def test_api_state_and_persistence(self):
        state = json.loads(self.get('/api/state'))
        self.assertEqual(state['engine'], 'SQLite')
        self.assertEqual(state['db']['version'], '2.6.9')
        self.assertEqual(len(state['db']['people']), 1000)
        self.assertEqual(state['db']['opportunities'], [])
        state['db']['staffing']['local_test_marker'] = True
        req = Request(self.base + '/api/state', data=json.dumps(state).encode(), headers={'Content-Type':'application/json'}, method='POST')
        with urlopen(req, timeout=15) as response:
            self.assertTrue(json.load(response)['ok'])
        self.assertTrue(json.loads(self.get('/api/state'))['db']['staffing']['local_test_marker'])

    def test_version(self):
        version=json.loads(self.get('/api/version'))
        self.assertEqual(version['version'],'2.6.9')
        self.assertEqual(version['project'],str(server.ROOT))
        self.assertIn(b'PoC v2.6.9',self.get('/'))

    def test_jobs_and_404(self):
        for path in ('/api/jobs/tenders','/api/jobs/news'):
            self.assertFalse(json.loads(self.get(path))['running'])
        with self.assertRaises(HTTPError) as err:
            self.get('/does-not-exist')
        self.assertEqual(err.exception.code, 404)

if __name__ == '__main__':
    unittest.main()
