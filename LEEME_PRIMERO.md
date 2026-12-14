# Delatam v2.6.7 — aplicación completa, acceso web

Esta distribución reúne la versión Cloud funcional y la entrada de GitHub Pages con redirección al servidor. **No es la edición Solo GitHub Pages** y no sustituye las búsquedas interactivas por lotes programados. Se conservan los conectores, Playwright, ETL, base de datos, monitores y comparador. El modo estático de Pages es únicamente una demostración opcional, sin servidor ni búsqueda real.

## Límite técnico

GitHub Pages no ejecuta Python, Playwright, Chromium ni SQL como servidor. Para tener paridad con la versión local, hace falta un servicio HTTPS que ejecute `back/server.py`. Se puede ejecutar en un contenedor en la nube sin instalar Docker en el Mac. Si se exige exclusivamente Pages, no hay paridad funcional.

## Publicación

1. Conserva una copia de tu repositorio y de la base local. Sube el contenido de esta carpeta a la raíz del repositorio, incluidos `.github` y `.gitignore`. No publiques bases, exportaciones, datos personales ni credenciales. Retira el workflow de scraping y el index de raíz de la edición Solo Pages si los hubieras subido: usa el workflow `pages.yml` de este paquete.
2. En GitHub Settings > Pages, selecciona GitHub Actions. El workflow de Pages genera un sitio estático, separado del backend.
3. En un proveedor compatible con Docker (p. ej. Render), crea un Web Service desde el repositorio. Usa el Dockerfile de raíz, una instancia, `/healthz`, y las variables de entorno indicadas en README.md, sección C. Se requiere autenticación y HTTPS. Para conservar SQLite, configura disco persistente y permisos de escritura del usuario del contenedor, o configura PostgreSQL externo. Revisa antes el coste y la capacidad del servicio. No hace falta Docker Desktop en tu ordenador.
4. Copia la URL HTTPS del servicio a la variable de repositorio `DELATAM_APP_URL` (GitHub Settings > Secrets and variables > Actions > Variables). Ejecuta de nuevo `Publicar demostración en GitHub Pages`.
5. Al entrar en https://santiagorivsal.github.io/Delatam/ se redirige al servidor funcional. La URL del navegador cambia al dominio del servicio. Inicia sesión y usa las búsquedas desde la interfaz, como en local. Sin configurar el servidor, Pages solo muestra la portada y la demostración opcional.

## Pruebas y estado

En esta integración se verificó igualdad byte a byte de los diez módulos de conectores, scraping, extracción documental y políticas respecto al ZIP original 2.6.7. Se ejecutaron `python tests/test_cloud.py` y `python tests/test_v267.py` satisfactoriamente en local. No se validó un despliegue real, la construcción Docker ni conexiones a portales en vivo. No se han precargado oportunidades ni contratado servicios. Consulta README.md y docs/DESPLIEGUE.md para más detalles.
