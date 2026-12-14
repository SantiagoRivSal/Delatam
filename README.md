# Delatam | Public Sector Intelligence

PoC académica v2.6.7 — reorganización del ZIP `Delatam_v2_6_3`, sin cambios en el diseño, criterios de negocio o alcance territorial. La base SQLite suministrada se conserva byte por byte.

## Arranque local (Python 3.10+; recomendado 3.12)

Descomprime el ZIP en una carpeta nueva. Abre una terminal en `Delatam_local`.

### macOS / Linux

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python server.py
```

También puedes iniciar con `sh iniciar_mac_linux.sh` después de crear el entorno e instalar las dependencias.

### Windows (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe server.py
```

También puedes abrir `INICIAR_WINDOWS.bat` después de instalar las dependencias.

Abre **http://127.0.0.1:8765**. Para detener el servidor, pulsa Ctrl+C. La aplicación base con SQLite puede arrancar sin instalar paquetes externos (`python3 server.py` en macOS/Linux), pero PyMuPDF y Playwright/Chromium son necesarios para ciertas funciones documentales. No se requiere Docker ni Node.js para SQLite. La consulta de fuentes públicas necesita Internet. En Linux, Chromium puede requerir bibliotecas del sistema (`python -m playwright install --with-deps chromium`). Para OCR de documentos escaneados se mantiene Tesseract opcional con los idiomas spa+eng.

## Estructura

```text
Delatam_local/
├── back/                   # Backend Python (paquete)
│   ├── server.py           # HTTP/API, persistencia y coordinación
│   ├── connectors_north.py # Conectores territoriales
│   ├── expansion.py        # Fuentes y paginación
│   ├── crawler.py          # Rastreo documental
│   ├── browser_download.py # Descarga con navegador
│   ├── documentary.py      # Extracción de evidencias
│   ├── news.py             # Radar de noticias
│   ├── north.py            # Ámbito geográfico
│   └── *_policy.py         # Reglas de selección y clasificación
├── front/
│   ├── template.html       # Estructura de la interfaz
│   ├── styles.css          # Diseño original
│   ├── app.js              # Lógica de interfaz original
│   ├── build.py            # Generador HTML sin dependencias
│   └── index.html          # Resultado generado y listo para usar
├── data/
│   ├── delatam_v23.sqlite  # Base entregada, con datos existentes
│   └── seed_v2.json         # Datos iniciales, sin oportunidades precargadas
├── sql/
│   ├── schema_sqlite.sql   # Inicialización SQLite utilizada por el backend
│   └── schema.sql          # Esquema PostgreSQL original
├── test/
│   ├── test_v267.py        # Regresión original adaptada a rutas
│   ├── test_local.py       # Integración HTTP y persistencia SQLite
│   └── test_ui.py          # Navegación Chromium sin red (opcional)
├── server.py               # Lanzador compatible: python server.py
├── build_v23.py             # Lanzador compatible del generador
├── requirements.txt
├── docker-compose.yml
├── iniciar_mac_linux.sh
├── INICIAR_WINDOWS.bat
├── README_HISTORICO.md
└── HISTORIAL_VERSIONES.txt
```

## Desarrollo

Edita `front/template.html`, `front/styles.css` o `front/app.js` y ejecuta:

```sh
python build_v23.py
```

Después recarga el navegador. El archivo `front/index.html` se genera con HTML, CSS, JS y semilla incrustados, por lo que también conserva la vista autónoma al abrirlo directamente. Esa vista no realiza scraping ni utiliza SQLite; para ello usa el servidor. No edites `front/index.html` directamente, porque el generador lo sobrescribe. El generador conserva los valores de ventana del radar que tenía el HTML del ZIP original. Si cambias Python, reinicia el servidor. El servidor escucha únicamente en 127.0.0.1, y permite cambiar el puerto con la variable `PORT`.

## Datos y base de datos

El ZIP conserva `data/delatam_v23.sqlite`, incluidos 4.424 registros de oportunidades, 1.000 perfiles sintéticos, 10 productos y 40 proyectos históricos, además de registros ETL y decisiones existentes. No implica que todas las oportunidades estén abiertas o sean aptas; se mantienen los filtros de la aplicación. Detén el servidor antes de copiar o respaldar la base. Si quieres empezar de cero, renombra la base y reinicia; el backend la inicializa desde `data/seed_v2.json`. La plantilla de talento es ficticia, no un registro de empleados reales.

PostgreSQL sigue siendo opcional. Con Docker instalado, ejecuta `docker compose up -d`, define `DATABASE_URL=postgresql://delatam:delatam_local_demo@127.0.0.1:5432/delatam_v23` en el entorno de la terminal y arranca el servidor. El esquema original está en `sql/schema.sql`. Esto crea una base separada: no migra automáticamente los datos del SQLite original. PostgreSQL no se probó en esta reorganización.

## Pruebas

Desde la raíz, sin `DATABASE_URL`:

```sh
python test/test_v267.py
python -m unittest discover -s test -p 'test_local.py' -v
python test/test_ui.py
```

La prueba UI requiere Playwright y Chromium. Puedes indicar su ejecutable con `DELATAM_TEST_CHROMIUM`. Las pruebas de integración usan una base temporal, no la base entregada. No realizan scraping en vivo.

Validación realizada: regresión original, tres pruebas de integración HTTP/SQLite, sintaxis JS, reconstrucción byte a byte del HTML original, comparación de `/api/state` entre versiones con los datos suministrados y navegación de pantallas en Chromium mediante carga directa del HTML. La navegación del navegador al localhost estaba bloqueada en el entorno de prueba, aunque el servidor y las peticiones HTTP locales sí funcionaron. No se verificaron los portales externos, PostgreSQL, ni el arranque en Windows/macOS. El README histórico y las notas de versiones se conservan como referencia; sus rutas y nombres de pruebas de versiones anteriores pueden no corresponder a esta entrega.

No se incluye `.venv` del ZIP anterior, porque fue creado para otro ordenador y no es portable. Tampoco se incluyen cachés Python ni metadatos de macOS. El ZIP no cambia los datos originales ni añade datos de mercado ficticios.

## Publicación y scraping desde GitHub Pages

Este proyecto incluye ahora `back/cloud_jobs.py`, `.github/workflows/delatam.yml` y un generador de Pages. Para activar la web y la captación bajo demanda sin servidor propio, sigue **[README_PAGES.md](README_PAGES.md)**. El modo local sigue siendo independiente.
