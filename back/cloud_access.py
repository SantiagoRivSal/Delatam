"""Minimal shared access protection for the academic single-instance prototype.
TLS must be terminated by the hosting provider. Not enterprise IAM.
"""
import base64, binascii, hmac, os, urllib.parse

class AccessPolicy:
    def __init__(self, user='', password='', origin=''):
        if bool(user)!=bool(password):raise ValueError('Define DELATAM_USER y DELATAM_PASSWORD juntos')
        if user and (':' in user or len(password)<20):raise ValueError('Usuario sin dos puntos y contraseña de al menos 20 caracteres')
        self.enabled=bool(user)
        self.expected=f'{user}:{password}'.encode('utf-8')
        self.origin=origin.rstrip('/')
        if self.origin:
            u=urllib.parse.urlsplit(self.origin)
            if u.scheme not in ('http','https') or not u.hostname or u.path or u.query or u.fragment or u.username or u.password:
                raise ValueError('DELATAM_ORIGIN debe ser un origen, sin ruta ni credenciales')
    @classmethod
    def from_env(cls):
        return cls(os.getenv('DELATAM_USER',''),os.getenv('DELATAM_PASSWORD',''),os.getenv('DELATAM_ORIGIN') or os.getenv('RENDER_EXTERNAL_URL',''))
    def require_for_bind(self,host):
        if host not in ('127.0.0.1','::1','localhost') and not self.enabled:
            raise SystemExit('Acceso externo bloqueado: configura DELATAM_USER y DELATAM_PASSWORD antes de iniciar.')
    def authorized(self, header):
        if not self.enabled:return True
        try:
            scheme,encoded=header.split(' ',1)
            if scheme.lower()!='basic' or len(encoded)>4096:return False
            return hmac.compare_digest(base64.b64decode(encoded,validate=True),self.expected)
        except (ValueError,binascii.Error):return False
    def same_origin(self,headers):
        if headers.get('Sec-Fetch-Site','').lower() in ('cross-site','same-site'):return False
        origin=headers.get('Origin')
        if not origin:return True # non-browser authenticated requests, e.g. curl
        if self.origin:return origin==self.origin
        host=headers.get('Host','')
        return origin in ('http://'+host,'https://'+host)
