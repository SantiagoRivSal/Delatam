# Guía de despliegue y operación

## Subir a GitHub desde macOS

Crea primero un repositorio **vacío** llamado `Delatam` en tu cuenta. En Terminal, desde la raíz de la carpeta:

```bash
git init
git add .
git status --short
git commit -m "Delatam v2.6.7 cloud: arquitectura modular"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/Delatam.git
git push -u origin main
```

Sustituye `TU_USUARIO`. Si GitHub solicita credenciales, utiliza GitHub CLI (`gh auth login`) o el método de autenticación autorizado por tu organización, no una contraseña de cuenta en el código. Si el repositorio ya tiene archivos, clónalo y copia el proyecto dentro en vez de forzar el push. La carpeta `.github` debe estar presente (Finder la oculta). No existe conexión a tu cuenta en esta entrega; tú controlas la publicación.

## Configuración de despliegue

- GitHub Pages: Actions. Portada y demostración estática. Variables del repositorio: `DELATAM_APP_URL` (URL pública, opcional).
- Render (o alojamiento Docker equivalente): servicio web HTTPS con Dockerfile raíz y una instancia. Health check `/healthz`; puerto `PORT`. Variables secretas `DELATAM_USER`, `DELATAM_PASSWORD`, opcional `DATABASE_URL`. Configura `DELATAM_ORIGIN` para comprobar los POST desde el mismo origen; en Render se toma `RENDER_EXTERNAL_URL` por defecto. `DELATAM_HOST=0.0.0.0`. No autorizar GitHub Pages como origen de escritura. Render no ejecuta el workflow de Pages; enlaza el repositorio al crear el servicio.
- Para un prototipo local gratuito usa Docker Desktop o Python local. Para nube, el coste depende del plan y persistencia. No contar con una base SQLite efímera. Para producción real se requiere servidor WSGI/ASGI adaptado, SSO, permisos, auditoría por usuario, colas persistentes, rate limiting, firewall/egress policy, copia de seguridad y pruebas de carga/seguridad. El servidor `http.server` de Python actual es adecuado para una prueba de concepto protegida, no producción.

## Base de datos y migración

Para conservar datos antiguos detén la instancia anterior y crea una copia consistente de SQLite (por ejemplo, con `sqlite3 ... '.backup ...'`). No copies solo el archivo principal si el servidor sigue escribiendo o existe WAL sin checkpoint. En Python local, deja la copia en `data/delatam_v23.sqlite` antes del primer arranque. Mantén una copia externa. El seed se utiliza únicamente si no existen settings.

Para Compose (SQLite): una vez detenidos los dos servidores, crea un respaldo consistente con un nombre temporal `backup.sqlite` fuera del repositorio; luego, desde la raíz:

```bash
docker compose down
docker compose build
docker compose run --rm --no-deps -T app python -c 'import sys,pathlib; p=pathlib.Path("/var/lib/delatam/delatam_v23.sqlite"); assert not p.exists(), "Ya existe una base; crea copia antes de sustituir"; p.write_bytes(sys.stdin.buffer.read())' < /ruta/privada/backup.sqlite
docker compose up -d
```

El ejemplo no sobrescribe una base ya existente. Si ya hay datos en Docker, realiza un respaldo adicional y decide la migración antes de reemplazar. Para PostgreSQL `DATABASE_URL` activa el backend PostgreSQL; el esquema de `sql/schema.sql` es de referencia y el servidor crea las tablas si no existen. Cambiar de SQLite a PostgreSQL **no migra automáticamente** los registros anteriores: requiere una transferencia específica y validación. No expongas el puerto PostgreSQL en Internet.

## Páginas, código y seguridad

El HTML generado es autocontenido, con CSS/JS incluidos para no romper rutas y permitir la demostración estática. Edita `front/src`, no `front/index.html`. Ejecuta `python scripts/build_front.py` para regenerarlo. `python scripts/build_front.py --pages pages-build` genera la misma publicación que GitHub Actions. Nunca publiques `data/delatam_v23.sqlite`, secretos o exportaciones. El demo muestra cero licitaciones al arrancar porque no se inventan registros. El catálogo y talento sintético se distribuyen en la demostración.

Revisión de estado: visita `/healthz` (sin credenciales, solo `status`); API y frontend requieren autenticación si se configura. La API no permite CORS; las búsquedas se hacen en el servidor y siguen sujetas a las condiciones de uso y límites de portales. La aplicación no tiene autenticación individual ni control de permisos entre socios. Se recomienda compartir solo con evaluadores autorizados; no introducir datos personales reales. Cambios del código no despliegan el servidor automáticamente hasta que se conecte un proveedor. El sitio Pages puede ser público aunque el repositorio sea privado, según plan y configuración.

Fuentes oficiales:
- https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site
- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://render.com/docs/docker
- https://render.com/docs/disks
- https://render.com/docs/web-services
