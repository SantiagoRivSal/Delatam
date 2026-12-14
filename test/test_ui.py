"""Prueba opcional de renderizado Chromium, sin red ni escritura de datos."""
import os
from pathlib import Path
import shutil
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

class UITest(unittest.TestCase):
    def test_navigation(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('Instala Playwright para la prueba de interfaz.')
        with sync_playwright() as pw:
            executable = os.getenv('DELATAM_TEST_CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
            kwargs = {'executable_path': executable} if executable else {}
            browser = pw.chromium.launch(headless=True, **kwargs)
            try:
                page = browser.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.set_content((ROOT / 'front' / 'index.html').read_text(encoding='utf-8'), wait_until='domcontentloaded')
                for section in ['dashboard','tenders','radar','people','products','history','compare','decisions','data','config']:
                    page.evaluate('(section)=>go(section)', section)
                    self.assertGreater(page.locator('#view h1').count(), 0, section)
                self.assertEqual(errors, [])
            finally:
                browser.close()

if __name__ == '__main__':
    unittest.main()
