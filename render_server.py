import os
import base64
import hmac
import gzip
import json
import time
from http.server import ThreadingHTTPServer
from back.server import Handler, init, connect, load, LOCK

password = os.environ.get('DEMO_PASSWORD')
if not password:
    raise RuntimeError('Configura DEMO_PASSWORD en Render')
expected = b'Basic ' + base64.b64encode(f'demo:{password}'.encode('utf-8'))

class RenderHandler(Handler):
    def parse_request(self):
        if not super().parse_request():
            return False
        authorization = self.headers.get('Authorization', '').encode('utf-8')
        if not hmac.compare_digest(authorization, expected):
            self.send_response(401)
            self.send_header('WWW-Authenticate', 'Basic realm="Delatam Demo"')
            self.send_header('Content-Length', '0')
            self.end_headers()
            self.close_connection = True
            return False
        return True

    def reply(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        original_size = len(body)
        encodings = self.headers.get('Accept-Encoding', '').lower().split(',')
        compressed = original_size > 1024 and any(x.strip() == 'gzip' for x in encodings)
        if compressed:
            body = gzip.compress(body, compresslevel=3)
        try:
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Vary', 'Accept-Encoding')
            if compressed:
                self.send_header('Content-Encoding', 'gzip')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            self.log_message('JSON enviado: %s bytes (original %s)', len(body), original_size)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True
            self.log_message('Cliente desconectado durante la respuesta')

    def do_GET(self):
        if self.path == '/health':
            self.reply({'status': 'ok'})
        elif self.path == '/api/state':
            start = time.monotonic()
            self.log_message('Iniciando lectura de SQLite')
            try:
                with LOCK, connect() as c:
                    state = load(c)
                self.log_message('Datos preparados en %.2f segundos', time.monotonic() - start)
                self.reply(state)
            except Exception as exc:
                self.log_error('Error en /api/state: %r', exc)
                self.reply({'error': 'No se pudo cargar el estado'}, 500)
        else:
            super().do_GET()

def main():
    init()
    port = int(os.environ.get('PORT', '10000'))
    print(f'Delatam Render: 0.0.0.0:{port}', flush=True)
    ThreadingHTTPServer(('0.0.0.0', port), RenderHandler).serve_forever()

if __name__ == '__main__':
    main()
