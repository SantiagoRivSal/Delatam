# Delatam — modo local + GitHub Pages / Actions

Para instalar esta entrega completa en GitHub y solucionar el error de artefactos, consulta primero `INSTALAR_GITHUB.md`.

El código original local permanece intacto. Los procesos en GitHub reutilizan `back/server.py` y los conectores existentes. La web es una exportación de los datos visibles en SQLite; **no es una API HTTP en directo ni una base transaccional multiusuario**.

## Instalar en el repositorio existente

Usa preferentemente el ZIP `Delatam_GitHub_Actions_actualizacion.zip` si ya tienes el proyecto modular: contiene solo archivos nuevos o actualizados, sin `data/` ni el backend original. Copia su contenido a la raíz del repositorio, incluyendo **`.github/workflows/delatam.yml`** (la carpeta es oculta en algunos sistemas). Conserva tu SQLite actual. Si partes de cero, usa el ZIP completo. Haz una copia de seguridad antes de reemplazar archivos. Confirma los archivos en la rama predeterminada (normalmente `main`), no en una subcarpeta. Si ya hay otro workflow que publica Pages, desactívalo para evitar despliegues en conflicto.

1. En GitHub, abre **Settings → Pages → Build and deployment → Source → GitHub Actions**. No selecciones `Deploy from a branch /docs` para esta versión.
2. En **Settings → Actions → General**, confirma que GitHub Actions está habilitado y que la política permite las acciones oficiales de GitHub. El workflow pide `contents: write` solo para guardar SQLite; no necesitas crear un secreto para ello. La rama predeterminada debe permitir el commit automático de ese archivo. Si hay reglas de protección que lo impiden, el workflow fallará sin sobrescribir datos: revisa la política con el administrador (no desactives protecciones sin autorización).
3. En **Actions → Delatam - actualizar y publicar → Run workflow**, selecciona la rama predeterminada y `operation: publish`. Pulsa Run workflow. No hace scraping en la primera publicación. El workflow configura Pages, exporta la base y publica el artefacto con `deploy-pages`.
4. Abre la URL que muestra Settings → Pages cuando la ejecución sea correcta. El repositorio y la rama se insertan automáticamente en los archivos web en GitHub; no necesitas editar el nombre del repositorio.

**Privacidad:** Pages suele ser público incluso cuando el repositorio es privado, según el plan/configuración. Esta exportación contiene los perfiles simulados, productos, experiencia, oportunidades, decisiones iniciales y registros de diagnóstico disponibles en `/api/state`. Antes de publicar comprueba que puedes compartir todos estos datos (también los fragmentos de documentos, justificaciones y nombres de responsables). No subas claves ni datos internos reales a un repositorio público.

## Ejecutar y actualizar desde la web

En el Centro de datos y en las fichas individuales, pulsa los botones originales. Abren el Centro de actualización, indicando operación y parámetros. Hay dos modos:

- **Recomendado, sin token:** abre GitHub Actions, con tu cuenta iniciada y permiso de escritura en el repositorio. Pulsa Run workflow, selecciona el código de operación mostrado, introduce los parámetros si procede y confirma. Se requieren permisos para iniciar procesos; los visitantes normales pueden ver los datos, pero no lanzar captaciones.
- **Directo, opcional:** solo si confías en el sitio que controlas, crea un [fine-grained personal access token](https://github.com/settings/personal-access-tokens/new) con vencimiento corto, limitado a ese repositorio y permiso `Actions: Read and write` (Metadata read se concede automáticamente). Introdúcelo en la pantalla separada y pulsa Ejecutar proceso. El código borra el campo y no almacena el token en localStorage, archivos ni URLs; lo envía por HTTPS a api.github.com. No utilices tokens clásicos ni compartas el token. Revócalo al terminar si no lo necesitas. Si las políticas de la organización impiden el uso de PAT, usa el modo recomendado. No se ha comprobado el acceso real a tu repositorio.

El workflow usa el `GITHUB_TOKEN` de su ejecución para guardar SQLite. Nunca se incorpora ese token al sitio estático. No se requieren claves de API para los conectores públicos actuales; cualquier credencial futura deberá guardarse en GitHub Secrets e inyectarse únicamente en el proceso que la necesite.

| Operación | Resultado |
|---|---|
| `publish` | Publica el SQLite existente sin captar datos |
| `tenders` | Actualiza licitaciones y APIs originales; `source` opcional |
| `tenders-more` | Continúa cursores ATOM guardados; `source` opcional |
| `news` | Ejecuta el radar; `needs` y `references` opcionales (1–730 días) |
| `crawl-batch` | Rastrear pendientes: hasta dos fichas por ejecución, límite original |
| `crawl-one` | Rastrear ficha concreta; `opportunity` es su ID |
| `all` | Licitaciones, radar y lote documental (hasta dos fichas) |
| `etl` | ETL SQL con deduplicación y registro de auditoría |

Sigue el progreso o cancela desde la pestaña **Actions** (el monitor local no muestra el progreso cloud). La aceptación de la solicitud no equivale a ejecución exitosa. Una vez publicado, recarga Delatam. El sitio anterior sigue disponible mientras se ejecuta el workflow. Las incidencias de fuentes se registran en los diagnósticos; una publicación correcta puede incluir resultados parciales. Los portales externos pueden bloquear el tráfico de GitHub o cambiar de formato.

## Base de datos compartida y sincronización

GitHub Actions descarga la última versión de la rama predeterminada, ejecuta Python, comprueba SQLite, guarda los cambios mediante commit y publica la web directamente en el mismo workflow. No depende de otro workflow activado por el commit del bot. Solo se publica la carpeta `docs/`, no el archivo SQLite completo. Las ejecuciones usan un grupo de concurrencia (una activa y, normalmente, una pendiente; GitHub puede sustituir solicitudes pendientes por otras más recientes). No se cancela automáticamente una ejecución activa.

Las oportunidades y los resultados documentales publicados son comunes para todos. Las decisiones y los cambios manuales de talento, pesos y configuración realizados desde Pages se guardan por navegador y revisión; no se sincronizan entre usuarios y pueden quedar en la revisión anterior tras una nueva publicación. Exporta decisiones antes de recargar una revisión nueva. Para escrituras compartidas interactivas sería necesario implementar otro mecanismo autenticado o un servicio de base de datos. Para trabajar localmente con los últimos datos cloud, detén el servidor y ejecuta `git pull` si tu copia no tiene modificaciones locales. Si modificaste SQLite localmente, respalda el archivo y coordina las actualizaciones: Git no fusiona bases binarias. No uses `git push --force` para resolver un conflicto.

El workflow falla antes de publicar si no puede guardar la base o si SQLite alcanza 95 MiB; el límite de archivo de GitHub requiere mantenimiento conforme crezca el historial raw. El código no limpia datos históricos automáticamente. El uso de Actions está sujeto a las cuotas y políticas del repositorio; consulta los límites de tu plan.

## Local (sin cambios)

Desde la raíz, con el entorno Python original instalado:

```bash
python3 server.py
```

Abre http://127.0.0.1:8765. Las instrucciones iniciales de instalación están en README.md. El HTML local sigue generándose con `python3 build_v23.py`. Si quieres regenerar manualmente el HTML para Pages, ejecuta `python3 build_pages.py`; eso no publica en GitHub ni modifica SQLite. Para publicar cambios de diseño o datos desde tu rama, ejecuta `publish` en Actions.

## Pruebas

```bash
python3 -m unittest discover -s test -p 'test*.py'
```

Se comprobó la igualdad byte a byte del HTML local y SQLite originales, la publicación local de 4.424 registros y 1.000 perfiles, la sintaxis de JavaScript y YAML, las pruebas existentes, los parámetros de ejecución cloud con funciones simuladas y los botones web en Chromium. No se ejecutó el workflow en GitHub real, ni se consultaron los portales externos, ni se verificó un token real. La prueba de publicación local no equivale a una publicación en GitHub.
