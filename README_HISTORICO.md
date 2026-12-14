# Delatam v2.3 Visual — Captación externa y planificación exploratoria

PoC académico, no oficial de Deloitte. Mantiene las cinco capas originales y el perímetro Galicia, Asturias, Cantabria, Euskadi, Navarra, La Rioja y Castilla y León. El talento sigue distribuido por España. **No se precarga ninguna licitación, necesidad ni problema.** No se incluye el ZIP de ETS ni su ficha revisada a mano, ni expedientes ficticios. El catálogo de productos y el histórico proceden de la versión anterior (referencias públicas y atributos internos simulados, identificados en la interfaz); la plantilla de 1.000 profesionales es sintética.

## Ejecutar (necesario para obtener datos reales)

Requisitos: Python 3.10+ y acceso a Internet desde tu ordenador. Descomprime en una carpeta nueva. Desde esa carpeta:

```bash
python -m pip install -r requirements.txt
python server.py
```

En macOS/Linux puedes necesitar `python3` en lugar de `python`. Abre http://127.0.0.1:8765. En Centro de datos, pulsa **Actualizar fuentes y documentos** para consultar las fuentes de contratación, noticias y rastrear hasta dos expedientes por lote. Pulsa **Actualizar noticias** para actualizar solo el radar. Para cada ficha, **Buscar documentación asociada**. Usa **Continuar rastreo pendiente** para otros lotes. La actualización puede tardar según la red y los límites de los sitios; no equivale a una conexión exitosa hasta que aparezcan los registros. Consulta incidencias en Centro de datos. No hay fallback con registros inventados. El HTML independiente sirve solo para navegar por las pantallas y consultar la plantilla y catálogo iniciales; no realiza scraping. Para actualizar, usa la versión con servidor.

## Política de procedencia

- Cada oportunidad tiene URL de fuente, método (`api_live` o `web_live`) y momento de captura. El servidor admite oportunidades externas generadas por conectores, no cargas manuales. Las ediciones desde la interfaz se limitan a talento, parámetros y decisiones. La base de datos y el almacenamiento local de navegador son nuevos para v2.3, separados de versiones previas.
- Descarga recursiva de subpáginas, PDF y ZIP enlazados. Se archivan URL, página, hash, versión y fragmentos; se evita el duplicado. La interfaz muestra únicamente evidencias recuperadas por el rastreador. No existe una excepción específica para ETS.
- Los valores explícitos encontrados por regex (plazo o cantidad literal de personas) se muestran como **candidatos por contrastar**, no como condiciones confirmadas. La interpretación contractual completa, resolución de aclaraciones y matching por requisitos siguen pendientes. No se computa score ni cobertura contractual cuando faltan requisitos estructurados. La nueva sección visual calcula únicamente escenarios de planificación, separados de los requisitos. No se incluye probabilidad de ganar.
- Las noticias tienen fecha de publicación, enlace, medio, indicio textual y región mencionada. No acreditan demanda ni financiación. Se requieren palabras de indicio de problema/plan en el titular/resumen, un actor público y una ubicación del Norte en el contenido disponible. La clasificación es heurística. No se incluyen artículos de más de 45 días ni sin fecha; no hay recuperación histórica ilimitada. Un máximo de seis artículos candidatos por sección en cada actualización; no es cobertura exhaustiva. Las oportunidades estratégicas son hipótesis exploratorias, no contratos.

## Nueva ficha visual (anterior a v2.4)

- La ficha de cualquier registro captado automáticamente contiene indicadores, gráfico de cobertura simulada, barras por perfil y oficina, listado de profesionales ficticios, referencias tecnológicas e históricas temáticas y desglose de ingresos y costes. Los datos documentales candidatos están separados y enlazados a su fuente; el equipo mínimo real y la elegibilidad no se acreditan con la simulación.
- El equipo de escenario se obtiene de las etiquetas temáticas del conector, con un perfil de coordinación añadido como hipótesis. Los candidatos se filtran por perfil, habilidades coincidentes y disponibilidad semanal futura ficticia. Se eligen preferentemente profesionales con experiencia en el sector, después por años y coste. No se verifica la disponibilidad durante todos los periodos del contrato.
- Hipótesis iniciales, editables en cada ficha: 12 semanas, 16 h/semana por puesto, 1 puesto por perfil, 80 horas de preparación, 40 h/semana de capacidad de preparación, 65 €/h de preparación y provisión de puestos faltantes, descuento del 10%, indirectos del 15% y otros costes de 0 € como importe inicial no informado. **No son datos recuperados de pliegos ni valores corporativos.** Los costes de ejecución se calculan con las tarifas sintéticas y los supuestos; otros costes deben completarse. Los escenarios no se guardan al recargar la página. El comparador usa esas hipótesis de sesión.
- El beneficio hipotético es el ingreso supuesto menos ejecución y preparación; el ingreso parte del importe publicado, si existe, y el descuento. No se presupone que el importe publicado esté sin IVA. Sin presupuesto no hay beneficio automático; puede introducirse un importe exclusivamente en el simulador, sin modificar la oportunidad captada. La duración contractual candidata nunca se usa como duración confirmada. Las coincidencias de productos y proyectos son temáticas, no porcentajes de cobertura ni pruebas de solvencia.
- Los riesgos y oportunidades se actualizan con los resultados de la simulación y el estado de la evidencia. La decisión continúa siendo humana. El score contractual y la probabilidad de adjudicación quedan N/D. Las hipótesis no pasan al ranking oficial ni se presentan como evidencia.
- Esta revisión visual no cambia el rastreador ni añade Playwright para descarga pública: sigue pendiente para v2.4. Las pruebas de interfaz en Chromium usan fixtures aisladas, no incorporadas a la base. `tests/test_visual.py` requiere Playwright Python y Chromium (ruta `/usr/bin/chromium` en el entorno de prueba); no se necesitan para ejecutar la aplicación.
- Si ya ejecutas v2.3, puedes conservar la base existente haciendo copia de seguridad y reemplazando solo `index.html` y `template.html` de tu carpeta anterior por los de este ZIP. Si abres esta versión en una carpeta nueva, empieza vacía y debe actualizar las fuentes. No se incluyen datos captados previamente ni archivos del caso ETS.

## Fuentes de contratación

- KontratazioA REST: https://opendata.euskadi.eus/webopd00-apicontract/es/?api=procurements (Companies, Contracting Authorities, Contracting Notices, Contracts; rutas configurables con EUSKADI_PROCUREMENTS_BASE y variables EUSKADI_*_URL, pendientes de verificar en vivo).
- Euskadi JSON 90 días, Navarra CKAN, Castilla y León API, Galicia RSS y PLACSP ATOM nacional filtrado por NUTS Norte. Ver `connectors_north.py` para las URLs y campos. Los registros de empresas no se interpretan como licitaciones. No se asume que un contrato cerrado vaya a renovarse.

## Fuentes de noticias

- elDiario.es: `/euskadi/`, `/navarra/`, `/cantabria/`, `/asturias/`, `/galicia/`, `/la-rioja/`, `/castilla-y-leon/`.
- https://www.deia.eus/ ; https://www.noticiasdenavarra.com/navarra/ ; https://www.lavozdegalicia.es/galicia/ ; https://www.rtpa.es/noticias-asturias ; https://www.irekia.euskadi.eus/es/news.rss .

Las páginas de origen están identificadas públicamente. No se garantiza acceso: se respeta robots.txt, dominios permitidos, límites de tiempo y tamaño, sin credenciales ni elusión de paywalls. No hay navegador JavaScript ni OCR. El rastreador consulta documentos relacionados en dominios permitidos. Si una página bloquea acceso, muestra error o requiere JS, no se inventan sus datos. Los portales de noticias pueden exigir condiciones de reutilización: revisar antes de uso no académico o redistribución.

## SQL

Modo predeterminado: SQLite (`data/delatam_v23.sqlite`). Para PostgreSQL (opcional, Docker):

```bash
docker compose up -d
# macOS/Linux
export DATABASE_URL='postgresql://delatam:delatam_local_demo@127.0.0.1:5432/delatam_v23'
python server.py
```

En PowerShell: `$env:DATABASE_URL='postgresql://delatam:delatam_local_demo@127.0.0.1:5432/delatam_v23'`. Si tienes otra versión de Delatam usando el puerto 5432, detenla primero o cambia el puerto local y la URL de conexión. Se crean esquemas `delatam23_raw`, `delatam23_core`, `delatam23_reference`, `delatam23_analytics`, `delatam23_decisions`, `delatam23_audit`. No se reutiliza el SQL de la versión anterior. PostgreSQL no se probó en vivo en el entorno de generación.

## Pruebas y limitaciones

`python tests/test_v23.py` comprueba inicio vacío, noticias con evidencia temporal y territorial, deduplicación, exclusión de datos manuales y fuera del Norte, extracción documental HTML/PDF/ZIP y persistencia SQLite. Las pruebas utilizan fixtures aisladas y no datos reales precargados. La interfaz se comprobó en Chromium usando carga directa del contenido (el entorno bloquea navegación a archivos/localhost). La conexión DNS a los portales externos no está disponible en este entorno. Los conectores no se han validado con respuestas HTTP reales, ni se ha comprobado el funcionamiento en vivo del expediente ETS. La extracción semántica general, cobertura de todos los documentos y acreditación corporativa real no están resueltas. No se debe usar esta PoC para decidir la presentación de una oferta sin validación.

# Actualización v2.4 (prioritaria sobre notas de versiones anteriores)

## Instalación limpia y ejecución

Descomprime en una carpeta nueva. El radar parte vacío; no se incluye ninguna licitación ni pliego manual. No se incluyen bases SQLite de pruebas.

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
python server.py
```

Abre http://127.0.0.1:8765. En Linux puede ser necesario instalar dependencias de Chromium (`python -m playwright install --with-deps chromium`). Si ya tienes un Chromium compatible, puedes indicar su ruta mediante `DELATAM_CHROMIUM`. El HTML independiente no puede consultar fuentes web.

## Talento por socio y equipo

1000 profesionales sintéticos, distribuidos en dos equipos ficticios por oficina. Equipo inicial Bilbao · Equipo A. En Configuración → Equipo propio y movilidad interna puedes seleccionar cualquier equipo, modificar el recargo (20% por defecto) y la coordinación (500 € por cada equipo externo incluido). Las cifras son hipótesis, no tarifas reales ni política corporativa. Solo se sugieren candidatos que encajan con el perfil y las habilidades inferidas y tienen horas futuras suficientes. Se prioriza siempre equipo propio, después otros equipos de la misma oficina, después otras oficinas. La lista muestra hasta 24 alternativas por perfil y el recuento de todos los equipos. Seleccionar un externo lo incorpora al escenario como **condicionado**, no como asignación real; se puede retirar. La cobertura propia no aumenta por incluir externos. Los puestos no cubiertos mantienen una provisión de coste hipotética. El coste adicional directo = recargo por hora × horas × semanas + coordinación por equipo externo (una vez); los indirectos se calculan después. El escenario de beneficio contempla los costes. La elección de candidatos y otras hipótesis de la ficha son de sesión; el equipo propio y los parámetros de recargo se sincronizan con SQL, y el registro de decisión guarda una instantánea del escenario. Las negociaciones reales y disponibilidad por fase no están confirmadas.

## Descarga automática de documentos

El rastreador HTTP previo se mantiene. Si una página de contratación permitida expone un botón público de descarga reconocible, intenta activarlo con Chromium/Playwright y consultar pestañas documentales. No inicia sesión, no presenta ofertas ni pulsa otros controles. Acceso limitado a dominios públicos permitidos, robots.txt, tiempos, tamaño de lectura y número de consultas. La navegación de Chromium usa un contexto temporal. Los binarios se leen desde su carpeta temporal o en memoria, se descomprimen y procesan; no se guardan en `data/uploads` ni en Descargas. Se conservan textos, metadatos, huellas y evidencias en SQL. La red puede transferir un archivo mayor que el límite antes de que el adaptador lo rechace; el tamaño procesado sí está limitado. Las descargas directas tienen límite de lectura. Los archivos antiguos de versiones anteriores no se eliminan automáticamente. Si no se encuentra el botón, si cambia el portal, si bloquea la navegación o si se alcanzan límites, revisar las incidencias y continuar el rastreo. No se garantiza recuperar todos los documentos. Las noticias y los filtros territoriales del norte se conservan. Se mantiene la deduplicación y la revisión de nuevas versiones. No se precargan requisitos revisados a mano.

OCR opcional: instalar Tesseract y los idiomas spa/eng; establecer `DELATAM_OCR=1` antes de iniciar el servidor. Se intenta sobre hasta 15 páginas sin texto por extracción, con timeout por página. No se ejecutó una validación de OCR en esta entrega. El OCR no convierte las evidencias en requisitos confirmados. La interpretación contractual completa con LLM/RAG no está implementada; las expresiones literales y los fragmentos automáticos requieren revisión. Los equipos, costes y riesgos de planificación se calculan con hipótesis, no como requisitos acreditados. No se genera probabilidad de ganar ni score contractual sin evidencia validada.

## Pruebas

`python tests/test_v23.py` y `python tests/test_v24.py` (Chromium; configurar `DELATAM_CHROMIUM` si no existe `/usr/bin/chromium`). Se probaron fixtures sintéticas aisladas: navegación local, descarga generada mediante JavaScript y eliminación temporal, adaptador simulado en el ETL, prioridad del equipo propio, selección y retirada de externos, coste adicional y cálculo de margen, pantalla de configuración. No se verificó la ejecución de los conectores ni del botón real de Euskadi desde este entorno sin acceso HTTP externo; ejecutar en el ordenador del equipo. SQLite probado; PostgreSQL conserva su configuración previa y no se probó en vivo. El motor sigue basado en reglas, sin ML entrenado.

# v2.5 — Ampliación de fuentes oficiales del Norte

**No se ha incorporado ninguna licitación ni noticia a mano.** El seed continúa vacío en oportunidades. Se mantienen los 1.000 perfiles sintéticos, la prioridad de equipo propio, los costes simulados y el rastreo documental de v2.4. No se alteran las cinco capas.

## Cómo obtener más resultados sin inventar licitaciones

1. Instalar dependencias: `python -m pip install -r requirements.txt` y `python -m playwright install chromium`.
2. Ejecutar `python server.py` y abrir `http://127.0.0.1:8765`.
3. En **Licitaciones**, usar **Actualizar licitaciones**. Esta acción consulta los anuncios y no espera al rastreo de documentos ni a la prensa.
4. Si el diagnóstico indica que quedan páginas, pulsar **Continuar búsqueda**. Las páginas previas quedan registradas y las versiones antiguas de un anuncio de la misma fuente no deben sustituir las nuevas.
5. Consultar **Otras referencias** para los registros cerrados, históricos o sin estado/plazo suficiente. No cuentan como abiertos. Desde cada expediente se puede activar el rastreo de documentos de v2.4.
6. **Centro de datos** muestra el resultado del último lote, incidencias, páginas, registros y número de anuncios abiertos seleccionados; no representa un total nacional. Ningún fallo HTTP se convierte en registros de ejemplo.

### Nuevos y mejorados canales

- PLACSP: perfiles y agregadas, ambos siguen enlaces Atom `next` oficiales; límite por lote 25 páginas por canal, ajustable entre 1 y 100 con `DELATAM_ATOM_PAGES`. Horizonte inicial 120 días de actualizaciones (`DELATAM_LOOKBACK_DAYS`). Son actualizaciones, no inventario completo. Los registros de Norte se identifican con NUTS de ejecución; ubicaciones desconocidas o ambiguas no se incorporan. CPV y términos de consultoría, tecnología, asesoramiento, formación y servicios técnicos amplían el filtro original. Los lotes de ejecución en varias regiones se excluyen si la región única no puede determinarse.
- Navarra: CKAN con paginación y lectura de la fecha límite si está publicada. Portal oficial de últimos anuncios, siguiendo los enlaces reales a los detalles; obtiene los rangos de presentación explícitos. El listado directo inicial no navega todos los postbacks ASP.NET; complemento a CKAN, no sustituto de búsqueda exhaustiva.
- Euskadi: se mantiene API KontratazioA (rutas y esquema todavía por validar en vivo) y JSON de 90 días. Se incorpora RSS oficial de contratación y lectura de detalles con un estado abierto y plazo explícito.
- Galicia: RSS oficiales de Contratos Públicos de Galicia de últimas publicaciones y cierre próximo. Se intenta obtener del detalle estado/plazo; si falta, se conserva como referencia.
- TED: API pública de búsqueda con consulta geográfica por NUTS, tipo de anuncio de concurso y ámbito ACTIVE. Se limita a 10 páginas de 100, requiere fecha futura única en los lotes para clasificar como abierta; no se inventa el presupuesto. La respuesta real y el esquema requieren prueba externa. Un resultado TED no acredita elegibilidad ni sustituye el portal original. Pueden existir duplicados entre TED y PLACSP si no hay identificador común confirmado.
- Castilla y León: se conserva API de contratos formalizados para histórico. Asturias, Cantabria, La Rioja y Castilla y León se cubren principalmente por los feeds estatales paginados y TED, no por una API regional de anuncios abierta que hayamos podido confirmar en ejecución.

Fuentes oficiales de documentación:
- https://www.hacienda.gob.es/es-ES/GobiernoAbierto/Datos%20Abiertos/Paginas/LicitacionesContratante.aspx
- https://www.hacienda.gob.es/es-ES/GobiernoAbierto/Datos%20Abiertos/Paginas/LicitacionesAgregacion.aspx
- https://opendata.euskadi.eus/catalogo/-/contrataciones-administrativas-de-los-ultimos-dias/
- https://datosabiertos.navarra.es/es/dataset/anuncios-licitaciones
- https://hacienda.navarra.es/sicpportal/mtoAnunciosLicitacion.aspx
- https://www.contratosdegalicia.gal/subscricionRSS.jsp?lang=es
- https://docs.ted.europa.eu/api/latest/search.html
- https://docs.ted.europa.eu/ODS/latest/reuse/search-api.html

### Pruebas y límites

`python tests/test_v25.py` comprueba paginación, reanudación, cierre y deduplicación, exclusión territorial, CPV, lectura de Navarra, RSS conservador, TED y SQLite con respuestas sintéticas aisladas. También se ejecutaron las pruebas v2.3, v2.4 y visuales. El entorno de desarrollo no resuelve DNS externa, así que los canales nuevos NO se han ejecutado contra los servidores reales. No se garantiza un número de licitaciones ni cobertura exhaustiva. La sindicación estatal publica actualizaciones y puede tener retrasos; verifica la vigencia en el portal oficial. PostgreSQL conserva la configuración previa, sin una nueva prueba en vivo. El HTML autónomo no hace scraping. No contiene registros de prueba.

Migración: detener servidor antiguo, respaldar `data/delatam_v23.sqlite` y copiarlo a `data/` de la nueva versión solo si se desea preservar los datos reales anteriores. Los nombres de tablas/esquemas no cambian. Para PostgreSQL conservar `DATABASE_URL` y realizar copia de seguridad antes de reutilizar la base. Si se prefiere empezar de cero, no copiar ninguna base. El portal usa hora peninsular para vigencia; los anuncios del día sin hora quedan como referencias conservadoras.


DELATAM 2.6 — Corrección de captación

La búsqueda de licitaciones ahora es un trabajo del servidor local, con consultas de progreso independientes. Los resultados se guardan por fuente y cada dos páginas de los canales ATOM. Las desconexiones del navegador no provocan una segunda respuesta HTTP. La cancelación es cooperativa. Los diagnósticos de noticias y contratación están separados. La relevancia temática deja de ser un filtro de exclusión. Se conserva el filtro territorial y de apertura/plazo confirmado.

INSTALACIÓN EN MAC (actualización sobre v2.5)
1. Detener server.py con Control+C.
2. Hacer una copia de seguridad de la carpeta Delatam_v2_5.
3. Descomprimir el ZIP de actualización y copiar los archivos que contiene a la carpeta Delatam_v2_5, reemplazando los archivos del mismo nombre. No sustituir la carpeta data ni .venv.
4. Desde Delatam_v2_5: source .venv/bin/activate; python3 server.py
5. Abrir http://127.0.0.1:8765 y recargar la página. Entrar en Licitaciones y pulsar Actualizar licitaciones una sola vez.

El ZIP completo incluye un directorio Delatam_v2_6 para instalaciones nuevas.
No se han añadido licitaciones reales manualmente ni ficticias. Las pruebas utilizan respuestas aisladas y bases temporales. No se han verificado las API en vivo. No todos los conectores tienen paginación validada.

## v2.6.1 — Radar estratégico sector público
Véase `ACTUALIZACION_RADAR_V261.txt`. Se exige una señal explícita, un tema de consultoría/transformación y evidencia de organismo público y territorio del Norte. Las noticias anteriores se conservan en SQL y se ocultan del radar activo hasta recaptarse y superar la nueva política. No cambia la búsqueda de licitaciones. Pruebas sintéticas aisladas; sin prueba de conexión en vivo.

## v2.6.2 — Filtro estratégico de licitaciones

Los conectores conservan la captación oficial y el perímetro Norte. `tender_policy.py` aplica una clasificación temática conservadora a todos los registros, también a los anteriores al actualizar el servidor. No se eliminan por falta de encaje. Solo las licitaciones con objeto admitido, apertura confirmada y plazo vigente aparecen en Abiertas; las referencias históricas con encaje tienen una pestaña independiente. El comparador, la exportación de la vista, el panel general y el rastreo por lotes se limitan a oportunidades estratégicas. En el Centro de datos pueden auditarse los motivos de exclusión y los casos ambiguos (muestra de hasta 30 de cada tipo). CPV, cuando está disponible, aporta contexto; un código aislado no autoriza la inclusión. Se conserva el radar 2.6.1. La clasificación es por reglas, no una evaluación de solvencia, ni una garantía de que Deloitte ofrezca un servicio. Las pruebas utilizan casos sintéticos aislados; no se ha verificado la captación en vivo. No hay registros precargados.

## v2.6.3 — Sector destinatario y benchmarking
- La visión general cuenta exclusivamente `ranking()` (apertura acreditada, plazo vigente, Norte, encaje estratégico), no referencias ni noticias. Distribución sectorial única y porcentaje del total de abiertas; línea de consultoría independiente. `sector_policy.py` usa objeto, descripción y organismo especializado; no hay categoría digital por defecto. Los casos ambiguos quedan en Multisectorial o Sector por determinar. Los contratos anteriores se reclasifican al cargar SQL.
- Radar: ámbito de observación España, mercado objetivo Norte; nuevas secciones de PAe y datos.gob.es, cinco ediciones regionales adicionales de elDiario.es. Se distingue necesidad, iniciativa, solución implantada según fuente y referencia tecnológica. Ventana de 45 o 180 días, respectivamente. Filtros de procedencia y tipo, ficha de benchmarking, coincidencias de necesidades por sector y línea. No se demuestra ausencia de soluciones ni de licitaciones; las licencias y derechos deben verificarse antes de reutilizar. Las señales anteriores 2.6.1 conservan su ventana y se enriquecen al recapturarlas.
- Pruebas aisladas `tests/test_v263.py` y `tests/test_v263_ui.py`: reclasificación, filtro de abiertas, persistencia, colector simulado y coincidencias. Sin verificación de conectividad en vivo ni cobertura exhaustiva. No se añaden datos de mercado ficticios.

## v2.6.4 · Monitor de radar, horizonte configurable, sector y prioridad
- Radar: búsqueda local independiente, monitor por fuente y contadores por artículo; se guardan las señales cuando termina cada fuente. Cancelación cooperativa y diagnósticos separados. `GET /api/jobs/news`, `POST /api/jobs/news/start?needs=120&references=365`, `POST /api/jobs/news/cancel`. Ajustes persistentes con `POST /api/radar/windows?needs=120&references=365`.
- Horizonte de necesidades/iniciativas y de referencias/soluciones configurable entre 1 y 730 días, por defecto 45 y 180. La ventana se aplica también a las señales guardadas. Se revisan enlaces disponibles en las secciones públicas, con un límite inicial por fuente que aumenta con el horizonte (no es un archivo exhaustivo; algunas fuentes limitan o bloquean el acceso).
- Monitor de licitaciones: el detalle de fuentes se puede minimizar; preferencia del navegador. La visión general conserva solo recuentos en el gráfico de sectores.
- Clasificación sectorial: objeto, descripción, organismo especializado (alias ampliados) y CPV sectorial; si un objeto estratégico no permite acreditar un ámbito especializado, agrupación funcional provisional «Gestión pública transversal». No es ML entrenado ni una inferencia validada; la evidencia y el motivo se muestran en la ficha.
- Prioridad exploratoria 0–100: encaje estratégico 25, cobertura propia simulada 35, tecnología temática 10, experiencia pública temática 10, plazo 15, disponibilidad documental 5. La prioridad es independiente del score contractual, que permanece N/D. No es una probabilidad ni acredita elegibilidad o rentabilidad. Se exporta en CSV y se registra al decidir. No se asigna automáticamente personal de otros socios.
- No se añaden registros de contratación ni noticias a la semilla. Pruebas locales con datos aislados; conectividad real no validada desde el entorno de desarrollo.
- Actualización: detener servidor, copiar archivos del ZIP de actualización sobre la carpeta existente conservando `data`, `.venv` y copias de seguridad; reiniciar. No hay nuevas dependencias.

## v2.6.5 — Centro de datos simplificado

Vista inicial compacta: cuatro indicadores (licitaciones abiertas de interés, señales activas del radar, fichas rastreadas, fuentes con error), estado del servidor y acciones de actualización/ETL. Cinco apartados desplegables conservan los monitores y diagnósticos de contratación/radar, el rastreo documental, el historial ETL y el inventario de fuentes, arquitectura y exportación. Los enlaces de diagnóstico abren directamente el apartado correspondiente. Las preferencias de apertura se conservan durante la sesión de interfaz, incluso al repintar la vista. No se modifican los conectores, criterios estratégicos, cálculo de prioridad ni datos de mercado; no hay nuevas dependencias. Prueba local: `python tests/test_v265_ui.py` (Chromium del entorno de pruebas).

## v2.6.6 — Comparador de oportunidades

Dos columnas de igual ancho (50/50), selección de licitaciones abiertas estratégicas, botones para quitar A/B, intercambiar y limpiar la comparación. La limpieza solo modifica las selecciones de sesión: no elimina expedientes, decisiones, configuración ni escenarios. Al añadir una tercera licitación desde una ficha, se solicita liberar una posición o cambiar la selección en lugar de reemplazarla automáticamente.

Cada cabecera muestra prioridad exploratoria, cobertura propia y beneficio hipotético; la lectura rápida resume la diferencia de prioridad y el solapamiento de profesionales. Los indicadores enfrentados comparan cobertura, dependencia de otros socios, ingresos, costes, beneficio/margen, plazo, tecnología, experiencia y documentos. Las barras tienen la misma escala dentro de cada indicador; las ventajas relativas se muestran solo si ambos valores son comparables y distintos. Los importes negativos se distinguen en rojo; los desconocidos permanecen N/D. Los detalles de perfiles, desglose de prioridad y riesgos/acciones son plegables. La simulación de conflicto de recursos muestra ambas prioridades posibles. Desde cada cabecera se accede a la ficha para decidir y ajustar las hipótesis.

El comparador no modifica el índice de prioridad de v2.6.4 ni el motor de planificación, no predice la adjudicación ni acredita elegibilidad o rentabilidad. Se conserva el modelo de plantilla sintética y decisiones humanas. La comparación y los escenarios son de sesión. Sin cambios en conectores, dependencias, esquema SQL ni registros de mercado. Pruebas UI: `python tests/test_v266_ui.py` (Chromium; permite `DELATAM_TEST_CHROMIUM`). Se adaptó la prueba histórica `test_tender_ui.py` para abrir el panel de contratación plegado desde v2.6.5.

## v2.6.7 — Resiliencia de captación

Consulta `ACTUALIZACION_V267.txt` para instalación, cambios y alcance de validación. El JSON de Euskadi admite los campos españoles detectados en el diagnóstico; se preservan nulos y referencias sin apertura comprobada. Los canales ATOM realizan reintentos limitados de errores transitorios y conservan el cursor de la página pendiente. El radar sustituye las dos fuentes que devolvían WAF 406 por fuentes institucionales de Bizkaia y Navarra, sin eludir restricciones. Validación con fixtures; conexión real pendiente. No cambia la base de datos ni las dependencias.
