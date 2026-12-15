# Delatam v2.6.9 · R4 — Captación regional

**Novedades R4.** Navarra: búsqueda oficial de plazo abierto mediante Chromium; lectura de intervalos de presentación, modificaciones y fechas exactas; CKAN sin límite fijo de 20 bloques. Las referencias sin fecha límite permanecen pendientes, no se inventan vencimientos. Galicia: extracción del RSS y su descripción en gallego/castellano, alternativa del catálogo oficial de Xunta, cruce con PLACSP por identificador, sin saltarse robots.txt. PLACSP: sin límite global predeterminado de tiempo, páginas ni antigüedad; guardado por bloques y reanudación. TED: sin tope fijo de diez páginas; sigue sujeto a las respuestas y límites oficiales. Castilla y León mantiene su fuente histórica diferenciada. Euskadi y Radar conservan sus conectores.

**Control de duración:** por defecto `DELATAM_ATOM_SECONDS=0`, `DELATAM_ATOM_PAGES=0`, `DELATAM_LOOKBACK_DAYS=0` y `DELATAM_REGIONAL_SECONDS=0` (sin tope global); `DELATAM_ATOM_REQUEST_SECONDS=90` (por petición). La búsqueda puede durar mucho y recuperar históricos. Cancelar conserva los bloques guardados. Se conservan límites técnicos por petición, comprobaciones de seguridad, restricciones de acceso y reintentos controlados. Si el servidor devuelve un error persistente, usar Continuar búsqueda cuando exista cursor. No se garantiza cobertura completa de portales reales; los controles del buscador de Navarra necesitan validación en red real. El ZIP completo incluye SQLite limpio; el parche preserva datos.


Mantiene las mejoras de captación de R2 y del Radar de R3. Identificación del servidor: `/api/version` → `version: 2.6.9`, `build: captacion-r4`. Puerto 8766. El ZIP completo incluye una base de demostración limpia; el parche no incluye `data/`.

- Lectura de fechas de publicación visibles (por ejemplo, Datos.gob.es), metadatos, JSON-LD, RSS y fechas españolas; no se usa la fecha de actualización como sustituto. Se conserva `publication_basis` con la señal. Si falta evidencia, permanece como incidencia.
- Captación de enlaces reconocibles aunque el titular no contenga palabras clave; se priorizan los relacionados con consultoría. Clasificación por contexto: titular, descripción y primeros párrafos con evidencia pública y señal concreta. Nuevas expresiones de gobierno abierto, espacios de datos, gestión sanitaria y social. No convierte noticias en licitaciones ni elimina el filtro de relevancia.
- Paginación de enlaces públicos explícitos (incluidas etiquetas accesibles); si no se reconocen más páginas, se indica la limitación. Una fuente sin enlaces reconocibles queda parcial. Ante un corte de tiempo se conserva el artículo pendiente.
- Monitor y diagnóstico del radar con el mismo estilo de Licitaciones: estados, columnas compactas, desglose de descartes y errores, enlaces cortos a las incidencias, detalle plegable y continuación. Se mantienen los contadores únicos y los resultados activos.

Validación: pruebas locales con HTML y respuestas simulados. Las fechas visibles de dos ejemplos de Datos.gob.es se contrastaron en sus páginas públicas, pero no se certifica el scraping en directo de todas las fuentes. No se añaden ni inventan páginas históricas o fechas.

Para actualizar R2, detener el servidor, copiar los archivos del parche conservando la carpeta data, activar el entorno virtual y ejecutar `python build_v23.py` y `PORT=8766 python server.py`. Recargar el navegador. Si se usa el ZIP completo, descomprimirlo en una carpeta nueva.

---

# Delatam 2.6.9 · revisión de captación R2

Esta revisión mantiene el puerto 8766 y la estructura local back/front/data/sql/test. En `/api/version` aparece `version: 2.6.9` y `build: captacion-r2`. La base incluida es la instalación limpia de la versión precedente, sin búsquedas del usuario.

## Búsquedas y diagnósticos
- PLACSP y PLACSP agregada: las páginas ATOM se guardan por bloques de dos. No se abren fichas HTML durante estos bloques; una incidencia temporal conserva el cursor y los registros guardados. Tiempo por canal ATOM: 600 s por defecto, configurable mediante `DELATAM_ATOM_SECONDS` (o `DELATAM_SOURCE_SECONDS`); 25 páginas por lote, configurable mediante `DELATAM_ATOM_PAGES`. Los límites siguen siendo necesarios. Utiliza Continuar búsqueda para retomar.
- Euskadi REST: se siguen enlaces next explícitos del mismo endpoint, hasta 25 páginas por lote; si no existen, no se inventan parámetros y la cobertura sigue sin acreditarse. Los contratos históricos no son anuncios abiertos.
- Euskadi JSON/RSS: se prueban los enlaces de ficha disponibles, con lectura HTML y navegador; XML explícito como respaldo cuando no se recupera ningún importe. El botón Centro de datos → Licitaciones → Completar datos económicos Euskadi vuelve a consultar hasta 30 fichas abiertas admitidas o por revisar con importes incompletos. No elimina resultados activos. La base fiscal de cada importe se mantiene.
- Navarra: se conservan páginas CKAN anteriores a un fallo, se incorporan identificadores de expediente cuando existen y se distinguen aperturas sin plazo. Solo se unifican coincidencias fiables, no por parecido del título.
- Galicia: no se eluden restricciones robots.txt. Se conservan las referencias RSS y se cruzan con otras fuentes cuando existe un identificador de ficha coincidente. Si no hay correspondencia fiable, permanece como referencia pendiente.
- Castilla y León: se identifica la cobertura de la muestra histórica sin presentarla como búsqueda completa de licitaciones vigentes.
- Centro de datos: calidad de información, importes, plazos, aperturas por verificar y reconsulta económica. Se separan páginas de listado y consultas de ficha cuando el conector facilita ese desglose.

**Validación:** pruebas locales con respuestas simuladas. No se ha certificado el acceso real a los portales, ni los parámetros REST sin enlace next, ni la cobertura completa de Navarra o Galicia. No se han alterado las reglas estratégicas ni se han añadido presupuestos ficticios a los anuncios reales.

---

# Delatam | Public Sector Intelligence — v2.6.9

## Corrección v2.6.9: datos económicos de Euskadi, incluido RSS

La ruta RSS oficial no ejecutaba la lectura dinámica de Datos Económicos. Ahora RSS y JSON comparten extractor, y otras fuentes pueden enriquecer enlaces oficiales individuales de Euskadi. Se conservan presupuesto con IVA, sin IVA y valor estimado, sin confundirlos. Si falla la recuperación se muestra «No recuperado», no «No publicado». Desde la ficha, botón **Consultar datos económicos**: reintenta la lectura sin borrar resultados ni descargar los pliegos. El diagnóstico registra la URL y los errores; un fallo no demuestra ausencia de presupuesto. Se mantienen los límites de tiempo de las fuentes y las restricciones de acceso público.

Para actualizar v2.6.8: detener servidor, copiar los archivos del parche a la misma carpeta, ejecutar `python build_v23.py` y `PORT=8766 python server.py` desde el entorno virtual existente. Verificar `/api/version` = 2.6.9 y recargar. Para una instalación nueva se incluye una base limpia de demostración.

Pruebas: `python -m unittest discover -s test -p 'test_*.py'`. Seis pruebas específicas reproducen los datos aportados para AZPILUR21/2026 con HTML/RSS y respuesta dinámica simulados; no acreditan el acceso al portal real, que no está disponible en el entorno de desarrollo.


## Instalación limpia (Python 3.10+; recomendado 3.12)

Esta edición usa el puerto **8766**, para distinguirla de las anteriores (8765). Descomprime en una carpeta nueva llamada `Delatam_v2_6_9_R4`, no sobre la anterior. La base suministrada se inicializa a partir de la semilla: 1.000 profesionales ficticios, productos y experiencia de prueba, sin oportunidades captadas. La carpeta anterior no se modifica.

### macOS / Linux

Abre la carpeta nueva en VS Code y una terminal integrada. Comprueba con `pwd` que termina en `Delatam_v2_6_9_R4`. Ejecuta:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
unset DATABASE_URL
PORT=8766 python server.py
```

### Windows (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
$env:PORT = "8766"
.\.venv\Scripts\python.exe server.py
```

Abre http://127.0.0.1:8766 (no 8765). Comprueba http://127.0.0.1:8766/api/version: debe indicar `version: 2.6.9`, ruta del proyecto nuevo y PID. La terminal indica esos mismos datos y la interfaz muestra `PoC v2.6.9` en el pie lateral. Si el puerto está ocupado, el arranque falla explícitamente; no continúa usando el servidor anterior. Ctrl+C detiene el servidor de esa terminal. Para arrancar de nuevo, desde la carpeta nueva, activa el mismo entorno y ejecuta `PORT=8766 python server.py` (Mac/Linux) o `.\.venv\Scripts\python.exe server.py` (Windows, puerto predeterminado 8766). No repitas la instalación de dependencias. También están disponibles `sh iniciar_mac_linux.sh` e `INICIAR_WINDOWS.bat`.

No hace falta reconstruir el HTML: el ZIP ya contiene el resultado. Si editas el frontend posteriormente, ejecuta `python build_v23.py` y reinicia. Recarga el navegador. El servidor envía Cache-Control: no-store para HTML y JSON.

### Datos y presupuestos

- La instalación limpia no trae licitaciones ni señales captadas previamente. Inicia una nueva búsqueda en cada módulo para obtener datos reales. Si deseas recuperar tus datos anteriores, detén ambos servidores, conserva una copia de seguridad y copia el archivo SQLite anterior a `data/delatam_v23.sqlite` de la carpeta nueva. Esto es opcional; una búsqueda nueva reemplaza los resultados activos de su sección.
- Importe mostrado: presupuesto con IVA, después sin IVA, después valor estimado si es el único disponible. Se guardan los tres importes y su fuente cuando se pueden identificar. Para la estimación de ingresos se usa el presupuesto sin IVA cuando se conoce. Si únicamente hay importe bruto o valor estimado, introduce un ingreso hipotético sin IVA manualmente; no se presume un tipo impositivo ni se confunde el valor estimado con ingresos. Las fuentes genéricas sin base fiscal explícita conservan el tratamiento previo y requieren verificación.
- El conector de Euskadi, ante un JSON sin importe, consulta `friendlyUrl` y abre Datos Económicos si es necesario. Se mantienen los filtros de interés y los límites de tiempo. No se garantiza el acceso a todos los portales. La extracción se ha validado con datos simulados, no con el portal real.

SQLite no necesita Docker ni Node.js. El scraping requiere Internet; PyMuPDF y Chromium son necesarios para algunas funciones documentales. En Linux puede ser necesario `python -m playwright install --with-deps chromium`. OCR de PDF escaneados: Tesseract opcional.

## Pruebas

```sh
python -m unittest discover -s test -p 'test_*.py'
```

Pruebas locales y simuladas, algunas utilizan Chromium. El resto de este README conserva documentación histórica de las versiones anteriores; en caso de discrepancia, prevalece esta sección de v2.6.9.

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
│   ├── app.js              # Lógica de interfaz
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

## Nueva búsqueda: sustitución de resultados en ambas secciones

- **Horizonte**: 1–730 días, independiente para necesidades/iniciativas y soluciones/referencias.
- **Profundidad por fuente y lote**: hasta 500 artículos y 30 páginas (por defecto 100 y 5). Los límites de tiempo del servidor y el acceso de cada portal siguen vigentes.
- **Nueva búsqueda (Licitaciones o Radar)**: archiva automáticamente las oportunidades activas anteriores de esa sección y las retira de `core_opportunities` antes de iniciar la captura. El monitor y las tarjetas empiezan en cero; las fuentes van guardando los nuevos registros en SQLite. No toca la otra sección, el talento, los productos, los proyectos históricos ni las decisiones. Los identificadores de decisiones antiguas dejan de abrir una ficha si ya no está activa; el registro de la decisión se conserva. El detalle por fuente puede contar coincidencias varias veces.
- **Continuar licitaciones**: conserva y amplía el conjunto activo a partir de las páginas pendientes. Consultar una fuente individual también conserva el conjunto activo. El monitor de licitaciones distingue el volumen leído en el lote del total único activo. Los avances y los resultados se guardan por fuente/bloque.
- **Cancelación, errores o interrupción**: se mantienen únicamente los nuevos resultados parciales guardados, aunque sean cero; no se recupera automáticamente la búsqueda anterior. El respaldo permanece en SQLite. Los portales con error no prueban que no existan oportunidades.
- **Copias de seguridad**: las oportunidades anteriores, diagnósticos y datos de la última ejecución se archivan como `search_archive` en `raw_records`, dentro de SQLite. No se muestran en las pantallas activas. Con el servidor parado puedes exportarlos a JSON sin modificar la base con `python -m back.export_search_archives --output copias_busquedas.json` (usa un nombre nuevo si el fichero ya existe). La exportación es solo para consulta/recuperación manual, no restaura automáticamente las oportunidades. Las tablas de documentos, evidencias, auditoría y decisiones se conservan. El tamaño de la base puede crecer con las copias.
- **Continuar búsqueda**: conserva la selección acumulada y recupera las páginas/candidatos pendientes conocidos, sin volver a procesar los enlaces ya revisados en esa fuente. Mantén los mismos días; puedes modificar la profundidad. El cursor del último lote terminado se guarda en SQLite, incluso si reinicias el servidor. No garantiza recuperar un lote interrumpido por el cierre forzoso del proceso.
- **Aplicar a resultados guardados**: filtra las señales activas por horizonte sin lanzar scraping ni archivar datos. Monitor, tarjetas y listado usan el mismo conjunto activo y horizonte. El CSV respeta la selección y filtros del listado. Los filtros de tabla pueden reducir el listado respecto al total de las tarjetas. No hay un selector de histórico acumulado en las pantallas de captación.
- **Diagnóstico**: muestra motivos de descarte, errores de lectura, páginas consultadas y pendientes. El total de aceptaciones por fuente no equivale al número de registros únicos.

La paginación sigue enlaces públicos de la misma sección (rel=next y enlaces numéricos reconocibles). No evita robots.txt, autenticación ni bloqueos, no inventa enlaces históricos y no garantiza que un portal exponga todas sus noticias. Las incidencias de lectura se contabilizan aparte; una nueva búsqueda permite volver a intentar artículos con errores. Los límites de tiempo por fuente siguen siendo configurables con `DELATAM_SOURCE_SECONDS` (180 s de forma predeterminada). Las reglas heurísticas de admisión, el ámbito territorial y el catálogo de fuentes se mantienen.

Para validar sin red externa: `python -m unittest discover -s test -v` (Chromium instalado para la prueba UI). Se comprueba la sustitución independiente, el inicio a cero, los respaldos, la deduplicación, la continuación, el fallo de todas las fuentes, la persistencia tras reinicio y la navegación. No se ha probado captación real en portales externos.

### Actualizar una instalación existente

Detén el servidor con Ctrl+C. Haz una copia de `data/delatam_v23.sqlite`. Extrae el ZIP de actualización sobre la raíz de tu instalación actual (conserva `data/`). Si usas el ZIP completo en una carpeta nueva, copia allí tu propia carpeta `data/` con el servidor detenido. Arranca con `python3 server.py` y recarga el navegador. No se necesita migración ni dependencia adicional. Los datos existentes solo se sustituyen cuando pulses Nueva búsqueda de la sección correspondiente.


## Dimensionamiento de equipos por alcance (actualización)

La ficha de oportunidad y el comparador utilizan `front/staffing_model.js`. El HTML autónomo se reconstruye con `python3 build_v23.py`. El motor es local, basado en reglas, sin servicios de IA externos ni dependencias nuevas.

- Evalúa los 12 perfiles de la plantilla sintética, con funciones transversales y especialidades según objeto y etiquetas. Prioriza el equipo propio, sector, habilidades y experiencia; comprueba la capacidad semanal individual. Las alternativas interequipo requieren selección manual.
- Usa la duración registrada o una mención documental inequívoca; si falta, estima por escala. La duración extraída no es un dato contractual confirmado. Las menciones de mínimos globales o por perfil se incorporan como mínimos candidatos si no presentan contradicciones. Los requisitos estructurados aportados también se consideran, sin acreditar cumplimiento. Se advierte de perfiles sin equivalencia. La detección literal no interpreta todas las cláusulas, tablas o fases.
- Dimensiona horas según presupuesto, duración, tarifas medianas ficticias y proporción editable destinada a personal (65% inicial sobre ingreso estimado). Sin importe, plantea un escenario de alcance (80 h/semana de referencia, 120 para proyectos tecnológicos). Los importes de noticias no se presuponen ingresos de contrato. No se garantiza viabilidad ni rentabilidad.
- Distingue puestos y equivalentes a jornada completa (40 horas semanales). Costes y provisiones usan horas por perfil. Si el presupuesto no cubre los mínimos candidatos o la hipótesis base, muestra la advertencia y no reduce automáticamente esos mínimos.
- En «Hipótesis del escenario», edita duración, dedicación máxima automática, proporción de personal y costes. En «Dimensionamiento por perfil», edita cantidad y dedicación de cualquiera de los 12 perfiles y pulsa «Aplicar equipo por perfil». Los mínimos candidatos por perfil no se reducen; un ajuste inferior al mínimo global se advierte. Los ajustes individuales se mantienen durante la sesión, como en la versión anterior; no reservan personal ni se guardan en SQLite.
- El comparador usa el mismo modelo. No se modifica la elegibilidad contractual. No se cambian datos, fuentes ni lógica del scraping.

Pruebas: `python -m unittest discover -s test -p 'test_*.py' -v` (Chromium local requerido para pruebas UI).

### Importes de Euskadi: presupuesto del contrato con IVA
Cuando falta el importe en el JSON del catálogo, el conector visita `friendlyUrl` (cadena o lista de enlaces oficiales) de las licitaciones abiertas admitidas o por revisar. Extrae **Presupuesto del contrato con IVA** de Datos Económicos, no Valor estimado ni Presupuesto sin IVA como sustitutos. Si el campo no está en el HTML inicial, intenta abrir la pestaña pública con Chromium (Playwright instalado previamente). Si falta `friendlyUrl`, puede utilizar la ficha HTML alternativa publicada. Los demás importes se conservan por separado y el importe visible mantiene sus céntimos. Para estimar ingresos y beneficio se utiliza el presupuesto sin IVA publicado, si existe; en caso contrario se solicita un ingreso sin IVA manual. El descuento comercial supuesto continúa siendo editable. Los importes existentes en el JSON y los filtros temáticos se conservan. Se mantiene el límite de tiempo por fuente (`DELATAM_SOURCE_SECONDS`, 180 s por defecto), con diagnóstico de fichas pendientes. No se inventan importes. Reiniciar el servidor y realizar una nueva búsqueda, o actualizar solo la fuente Euskadi JSON 90 días desde Centro de datos. No se modifica la base de datos. Pruebas: `python3 test/test_economic.py` (HTML simulado; portal real no verificado).
