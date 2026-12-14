# SQL

- `schema.sql`: PostgreSQL, seis esquemas y once tablas (más vistas de consulta).
- `schema_sqlite.sql`: equivalente de referencia de las once tablas SQLite, con prefijos en vez de esquemas.

El backend (`back/server.py`, función `init`) crea las tablas de forma idempotente y carga el seed solo si no existe configuración. No es necesario ejecutar los scripts manualmente. El almacenamiento conserva el diseño híbrido de la v2.6.7 (ID y payload JSON serializado como texto); no se ha rediseñado el ETL ni se han migrado automáticamente datos de SQLite a PostgreSQL.
