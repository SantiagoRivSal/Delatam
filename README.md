# Delatam v2.6.7 — distribución Cloud

Public Sector Intelligence · PoC académico no oficial de Deloitte. Esta distribución reorganiza la versión 2.6.7, mantiene sus reglas de negocio, extracción, ETL, SQLite/PostgreSQL, talento sintético, prioridad y comparador. No hay licitaciones ni noticias precargadas. No es una aplicación empresarial multiusuario.

## Estructura

```
back/                     Python, API, scraping, ETL, acceso cloud, requirements.txt
front/src/                plantilla HTML, estilos CSS, app JavaScript, portada Pages
front/index.html           frontend generado, servido por Python
data/                     seed_v2.json (sintético y catálogo); SQLite local ignorado por Git
sql/                       esquema PostgreSQL
tests/                    pruebas funcionales y de navegador con fixtures aisladas
scripts/                   build_front.py, run_tests.py
.github/workflows/         Pages y CI (pruebas + imagen Docker)
Dockerfile                 imagen completa Python 3.12 + Playwright/Chromium
compose.yaml               arranque local con volumen persistente
.env.example               variables de ejemplo, sin contraseña
docs/                     historial de versiones y guía
```

## A. Probar en Mac sin Docker

Abre Terminal en la carpeta raíz (la que contiene `back` y `front`).

```bash
(
set -e
brew list --versions python@3.12 >/dev/null 2>&1 || brew install python@3.12
"$(brew --prefix python@3.12)/bin/python3.12" -m venv .venv
source .venv/bin/activate
python -m pip install -r back/requirements.txt
python -m playwright install chromium
python scripts/build_front.py
python back/server.py
)
```

Abre http://127.0.0.1:8765. `Control+C` detiene el servidor. Arranques posteriores: `source .venv/bin/activate && python back/server.py`.

## B. Probar con Docker Desktop en Mac

Instala y abre Docker Desktop. Desde la raíz del proyecto (detén el servidor antiguo para liberar el puerto):

```bash
# Solo la primera vez. Si .env ya existe, no sobrescribirlo.
[ -f .env ] || printf 'DELATAM_USER=delatam\nDELATAM_PASSWORD=%s\n' "$(openssl rand -hex 24)" > .env
docker compose up --build -d
```

Abre http://127.0.0.1:8765; usuario `delatam`, contraseña de tu `.env` (`cat .env` solo en tu terminal privada). El volumen nombrado `delatam_data` conserva SQLite al recrear contenedores. `docker compose logs -f app` muestra actividad; `docker compose down` detiene sin borrar datos. **No uses `down -v`** salvo que quieras eliminar deliberadamente la base.

Para migrar la base de una instalación antigua, detén los servidores y copia `data/delatam_v23.sqlite` antes del arranque local. Para Docker usa una copia SQLite consistente y el volumen; consulta `docs/DESPLIEGUE.md`. No subas la base a GitHub.

## C. GitHub Pages y nube

GitHub Pages no ejecuta Python. El flujo `.github/workflows/pages.yml` publica una portada y una copia navegable del frontend en modo estático; solo contiene el seed sintético, sin oportunidades capturadas, API ni credenciales. Para la aplicación operativa despliega Docker en Render u otro proveedor HTTPS. El frontend completo se sirve desde el mismo origen que la API para mantener las llamadas `/api/...` y evitar exponer un endpoint de escritura desde Pages.

1. Crea un repositorio GitHub vacío y sube esta carpeta completa, incluidos los archivos ocultos. No subas `.env`, `.venv`, SQLite ni exportaciones. `git status --short --ignored` permite comprobar exclusiones.
2. En GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**. Ejecuta el workflow de Pages en Actions si no se inicia automáticamente. Con un repositorio privado la disponibilidad de Pages depende del plan; revisa la visibilidad del sitio antes de publicar.
3. En Render: **New → Web Service → repositorio → Language Docker**. Root directory vacío (raíz), Dockerfile `./Dockerfile`, health check `/healthz`. Mantén **una instancia**, no varios workers. Configura variables en el panel, no en el repo: `DELATAM_USER` (p. ej. `delatam`), `DELATAM_PASSWORD` (aleatoria 20+ caracteres), `DELATAM_HOST=0.0.0.0`. El puerto usa `PORT` del proveedor. Configura `DELATAM_ORIGIN` como URL HTTPS de la app (sin barra/ruta), o deja que Render proporcione `RENDER_EXTERNAL_URL`. No definas `DATABASE_URL` para SQLite. TLS debe terminar en el proveedor. No uses HTTP público.
4. Persistencia: selecciona un servicio compatible con disco persistente y monta `/var/lib/delatam`; el Dockerfile usa `DELATAM_DB_PATH=/var/lib/delatam/delatam_v23.sqlite`. Comprueba que UID 10001 puede escribir en el disco. Alternativamente conecta PostgreSQL mediante `DATABASE_URL` (URL privada/secret, cifrado según el proveedor); la base se inicializa automáticamente y no necesitas disco para SQLite. Un servicio con filesystem efímero pierde SQLite al redeplegar; no sirve para conservar resultados. Recomendación de partida: 1–2 GB RAM o superior si Chromium/varias búsquedas lo requieren; verificar coste y límites en el panel del proveedor. No se garantiza funcionamiento de proveedores externos ni disponibilidad gratuita.
5. Una vez que el backend tenga URL HTTPS, entra en GitHub: **Settings → Secrets and variables → Actions → Variables → New repository variable**, nombre `DELATAM_APP_URL`, valor URL HTTPS de la app. Vuelve a ejecutar el workflow de Pages. La portada mostrará el acceso a la app protegida. **No es un secreto**: no incluyas usuario, contraseña ni token. No se transmite la contraseña desde Pages; el navegador la pide en el servidor HTTPS de la app.
6. Abre Pages y pulsa “Abrir aplicación funcional”. Inicia sesión con las credenciales del servidor y prueba una búsqueda. Las peticiones se realizan directamente al backend, no a GitHub.

## D. Pruebas y seguridad

```bash
python scripts/build_front.py
python scripts/run_tests.py
```

Las pruebas ejecutan scripts aislados (no usan tus datos). Puedes indicar `DELATAM_TEST_CHROMIUM=/ruta/chromium` para un navegador instalado; por defecto se usa el gestionado por Playwright. La prueba opcional `DELATAM_HTTP_BROWSER_TEST=1` abre el servidor local con Chromium y autenticación (requiere navegación loopback permitida). GitHub Actions ejecuta las pruebas e intenta construir y arrancar la imagen Docker. El flujo no despliega el backend por sí solo.

El servidor exige usuario y contraseña al escuchar fuera de loopback, protege todas las rutas de interfaz/API excepto `/healthz`, rechaza escrituras cross-origin, no habilita CORS y no guarda el estado SQL completo en el navegador. El control es una protección básica compartida para PoC, no SSO, RBAC ni autorización individual; no usar con datos reales de RR. HH. ni exponer a clientes. La sesión de scraping está en memoria, así que los reinicios interrumpen trabajos; los resultados ya guardados se conservan. Se conserva el modelo de un único servidor, con hilos internos. El OCR es opcional: Tesseract no se instala en la imagen por defecto. Los documentos se procesan temporalmente, no se incorporan al repo.

Consulta `docs/DESPLIEGUE.md` para comandos Git, migración y opciones de base de datos. `docs/HISTORIAL.md` contiene instrucciones históricas de versiones anteriores; sus rutas antiguas ya no aplican.
