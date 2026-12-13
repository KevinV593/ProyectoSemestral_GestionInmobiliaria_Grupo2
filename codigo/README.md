# Doma

Monolito modular Django 5.2 con PostgreSQL 17 y plantillas HTML. Docker Compose ejecuta Apache2, Gunicorn y PostgreSQL. Apache publica el sitio de prueba en la interfaz local y sirve los estáticos que Django reúne con `collectstatic`.

## Montaje local

Desde la carpeta `codigo/`, con Docker Desktop o Docker Engine en ejecución, copia `.env.example` a `.env` si todavía no existe y define valores aleatorios y distintos para `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD`. Git ignora ese archivo. El puerto local predeterminado es 8080.

```powershell
docker compose config --quiet
docker compose up --build -d --wait
docker compose exec web python manage.py createsuperuser
```

- `config --quiet` valida la configuración sin imprimir las variables.
- `up --build -d --wait` construye la aplicación, levanta los servicios, aplica las migraciones y prepara los estáticos.
- `createsuperuser` pide el correo, la cédula y la contraseña de un administrador. Para pruebas, usa datos ficticios.

Abre [Doma](http://127.0.0.1:8080/acceso/) o el [administrador de Django](http://127.0.0.1:8080/admin/). Desde el administrador puedes crear usuarios con rol Propietario, dar de alta propiedades ficticias y registrar sus titularidades.

Los administradores con permisos de alta y edición también pueden registrar y editar los datos generales de los inmuebles desde [Propiedades en Doma](http://127.0.0.1:8080/propiedades/). Cada propietario puede consultar la ficha de sus inmuebles vigentes.

## Verificación

```powershell
docker compose exec web python manage.py check
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py test
```

Los comandos comprueban la configuración de Django, la correspondencia entre modelos y migraciones, y el flujo de acceso con datos ficticios en una base de prueba. El listado de «Mis propiedades» cubre RF-02 y muestra el estado requerido por RF-03. El control por rol y titularidad se aplica en el servidor (RNF-01).

El acceso y el listado se basan visualmente en el prototipo de Figma. La ilustración y el logotipo se sirven desde `frontend/static/imagenes/`.

## Operación del administrador

- **Propiedades** permite gestionar datos generales, estado y titularidades. La ficha conserva el historial de cambios.
- **Contratos** permite cargar contratos notarizados y versiones en PDF, consultar el historial y registrar la inspección y devolución de anticresis.
- **Inventario** permite vincular un inventario a un contrato, registrar zonas y bienes valorizados y adjuntar facturas a incidencias.
- **Movimientos** permite registrar ingresos y egresos y consultar por inmueble y mes. Los informes y reservas de administradores externos se capturan manualmente y se mantienen como respaldo separado de los movimientos para evitar duplicar importes.
- **Comisiones** aplica la tasa configurada a la suma de ingresos brutos facturados del inmueble en el mes. Los ingresos se registran con la fecha de la factura. Los informes externos se mantienen como respaldo y no se suman a la base.
- **Reportes** permite consultar la utilidad mensual, exportar CSV, PDF o Excel y cerrar el período. El cierre guarda quién lo realizó y congela los totales.

El portal exige permisos de Django para cada operación. Los PDF se guardan en el volumen privado y se descargan mediante vistas autenticadas.

## Operación del propietario

El propietario puede consultar sus inmuebles de titularidad vigente, contratos, inventario, movimientos, comisiones aplicadas y reportes. Las exportaciones y descargas usan los mismos límites de titularidad. Desde «Nueva propiedad» puede registrar el inmueble y adjuntar su contrato en un mismo flujo. El contrato es opcional y también se puede registrar después desde «Contratos» para un inmueble propio. El alta de la propiedad registra automáticamente su titularidad. Las demás operaciones de escritura y cierre mensual requieren los permisos correspondientes. La configuración y el cálculo de comisiones corresponden al administrador.

## Operación del contador

Al iniciar sesión, el contador entra al consolidado financiero del mes actual. Puede cambiar de período, consultar reportes por inmueble, revisar movimientos, comisiones e informes externos y descargar los comprobantes y respaldos financieros existentes. Su acceso es de solo lectura. Las altas, los cambios, los cierres y la exportación de reportes requieren otro rol autorizado.
