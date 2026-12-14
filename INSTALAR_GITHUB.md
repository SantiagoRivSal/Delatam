# Delatam — instalación completa y corrección de publicación

Este ZIP contiene todo el proyecto (incluidos `.github/`, `back/`, `front/`, `data/`, `sql/`, `test/` y `docs/`). Conserva el funcionamiento local. La base SQLite incluida es la de la entrega anterior; si tu repositorio tiene datos más recientes, conserva su `data/delatam_v23.sqlite`.

## Repositorio existente: SantiagoRivSal/Delatam

1. Haz una copia de seguridad de tus datos y cambios locales antes de reemplazar archivos. Si utilizas Git, trabaja sobre un clon actualizado y limpio (`git status`, `git pull --ff-only`).
2. En la pestaña Actions, desactiva los workflows antiguos `static.yml` y `jekyll-gh-pages.yml` (menú de tres puntos, Disable workflow). No deben volver a publicar. El ZIP no los contiene, pero copiar archivos sobre un repositorio existente no los elimina. Puedes conservarlos desactivados.
3. Descomprime el ZIP y copia el contenido de la carpeta `Delatam/` a la raíz del repositorio. No crees una subcarpeta Delatam dentro del repositorio. Incluye la carpeta oculta `.github` (en Finder, Cmd+Mayús+.). Conserva los cambios y la base de datos más recientes si los tienes. Con Git desde un clon, revisa `git status` y `git diff` antes de confirmar y subir. No uses `git push --force`.
4. Comprueba en GitHub que existe `.github/workflows/delatam.yml` en `main`. Si no aparece al subir los archivos desde el navegador, crea el archivo con Add file → Create new file y escribe `.github/workflows/delatam.yml` como nombre desde la raíz; pega el contenido del YAML incluido. Confirma los cambios. No generes otro workflow de ejemplo.
5. En Settings → Pages, selecciona Source: GitHub Actions. En Settings → Actions → General, permite las acciones oficiales necesarias. El workflow declara sus permisos específicos; no es necesario permitir escritura predeterminada a todos los workflows.
6. En Actions → Delatam - actualizar y publicar → Run workflow, selecciona `main` y `publish`. Deja los demás campos vacíos. Este proceso no capta datos externos.
7. Espera el resultado en Actions. Deben completarse `update` y `deploy`. Si ambos son correctos, abre la URL indicada en Settings → Pages (para el repositorio actual: https://santiagorivsal.github.io/Delatam/).

## Corrección de «No artifacts named github-pages»

El workflow incluido sube exclusivamente `docs/` con `actions/upload-pages-artifact@v4`, usando el nombre `github-pages`. La publicación se hace en un trabajo separado que depende de `update`, comprueba por la API de GitHub que existe exactamente un artefacto no caducado de esa ejecución (hasta seis intentos) y usa `actions/deploy-pages@v4`. No publica el backend ni el archivo SQLite directamente. Si falla por artefacto ausente o caducado, vuelve a ejecutar el workflow completo (Re-run all jobs), no solo el trabajo deploy. Si continúa fallando, revisa el log de Preparar publicación y Comprobar artefacto. El aviso de punycode no identifica por sí mismo la causa del fallo.

## Uso posterior

Desde la web, los botones de captación abren el centro de actualización. Usa la opción sin token (cuenta GitHub con permisos de escritura y confirmación de Run workflow) o la opción de token granular temporal descrita en README_PAGES.md. Los datos se publican tras finalizar la ejecución, no en directo. Las decisiones manuales de la web son locales al navegador, no compartidas en SQLite. El lote documental conserva el límite original de dos fichas.

Para ejecutar en local, instala las dependencias tal como indica README.md y usa `python3 server.py` desde la raíz. Abre http://127.0.0.1:8765.

Antes de publicar revisa que los datos exportados puedan hacerse públicos. Las pruebas locales no verifican que los portales externos acepten tráfico de GitHub ni los permisos o reglas de tu repositorio. No se ha ejecutado este workflow modificado en GitHub real.
