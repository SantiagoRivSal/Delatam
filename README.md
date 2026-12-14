# Delatam v2.6.7 — GitHub Pages

Public Sector Intelligence · prototipo académico no oficial de Deloitte. **No requiere Docker, Render ni servidor externo.**

## Abrir la interfaz inmediatamente

Sube `index.html` a la raíz del repositorio (no a una subcarpeta). En Settings → Pages, elige Deploy from a branch → main → /(root) → Save. La interfaz se abrirá directamente en `https://santiagorivsal.github.io/Delatam/`. Este archivo inicial no contiene licitaciones ni noticias de ejemplo. Es navegable, pero no recupera datos por sí solo.

## Actualización automática utilizando solo GitHub

1. Sube el contenido completo del ZIP a la raíz del repositorio, **incluyendo `.github/workflows/pages.yml`**. No subas SQLite, archivos `.env`, ni datos reales de RR. HH. El `index.html` inicial está listo para Pages.
2. En Settings → Pages, selecciona **GitHub Actions** como origen.
3. En Actions → **Delatam - actualizar y publicar** → Run workflow, selecciona `main` y define los días de captación (1–730; predeterminados 90 y 365).
4. Comprueba los logs del paso «Captar y procesar datos públicos (ETL)». Una vez completado Deploy, abre el mismo enlace de Pages y recarga.
5. El workflow se ejecuta también al hacer push a `main` y está programado una vez al día (06:17 UTC; GitHub puede retrasar o suspender ejecuciones programadas). Los botones Actualizar en GitHub llevan al workflow, que solo pueden iniciar usuarios con permisos. No es necesario mantener el ordenador encendido.

La tarea usa los conectores de la v2.6.7 y SQLite **temporal**, transforma y deduplica los datos y publica solo metadatos de licitaciones abiertas con encaje y señales estratégicas, con fuente y fecha de captación. El resultado se incorpora al HTML generado. El último lote reemplaza el anterior; no hay histórico centralizado ni reanudación entre ejecuciones. Si no se completa ninguna fuente, se interrumpe el despliegue. Un lote parcial puede contener menos resultados que el anterior. Los portales pueden bloquear la consulta y las páginas recorridas son limitadas. No se garantiza cobertura exhaustiva ni actualización instantánea. El horizonte local filtra lo captado; ampliar la búsqueda requiere configurar Run workflow.

## Carpetas

- `front/src/`: interfaz original adaptada a Pages; `index.html` en raíz es el archivo inicial generado.
- `back/`: conectores, reglas, ETL y código Python heredado. Se ejecuta en Actions durante la captación, no en Pages.
- `data/`: seed con 1000 perfiles sintéticos, catálogo y referencias; cero oportunidades precargadas.
- `sql/`: esquemas de referencia; la SQLite de cada ejecución no se publica.
- `scripts/collect_pages.py`: captación, carga y exportación pública.
- `scripts/build_pages.py`: generación del HTML estático.
- `tests/`: pruebas del prototipo y prueba específica de Pages.
- `.github/workflows/pages.yml`: ejecución y publicación en GitHub.

## Limitaciones importantes

No hay backend permanente, monitor en tiempo real dentro de la web, descarga automática de pliegos bajo demanda, SQL compartido, reanudación entre ejecuciones ni autenticación. Las decisiones y configuraciones se guardan en localStorage de cada navegador, no se sincronizan entre usuarios. El comparador, prioridad, escenarios y matching funcionan sobre los datos publicados y el talento sintético. Se puede acceder al anuncio original para verificar sus pliegos. No se publica texto íntegro de noticias, base SQL, respuestas crudas ni decisiones. El sitio es público: no introducir información confidencial. El índice de prioridad es exploratorio, no probabilidad de adjudicación. No se han validado las fuentes externas desde un runner real.

## Pruebas

En un entorno Python con las dependencias de `back/requirements.txt` y Chromium, ejecuta `python tests/test_pages_only.py` y `python tests/test_v267.py`. El workflow ejecuta la regresión de conectores antes de consultar Internet. Las otras pruebas son regresiones históricas de la versión con servidor; algunas requieren el antiguo frontend construido con `scripts/build_front.py` y no se usan como validación de Pages.

No se necesita instalar nada en Mac para navegar por el sitio publicado.
