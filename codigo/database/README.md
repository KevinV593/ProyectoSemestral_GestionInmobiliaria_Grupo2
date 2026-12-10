# Persistencia de Doma

PostgreSQL 17 se ejecuta como servicio `db` de Compose. Las migraciones de `backend/apps/*/migrations/` definen el esquema de la aplicación y se aplican al iniciar el servicio `web`.

[`schema.sql`](schema.sql) documenta el esquema generado por PostgreSQL 17. La exportación contiene definiciones de tablas, índices, restricciones y funciones de protección del cierre mensual, sin datos ni credenciales. Compose inicializa el esquema desde las migraciones.
