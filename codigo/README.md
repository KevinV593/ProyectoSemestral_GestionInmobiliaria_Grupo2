# Sistema web de gestión inmobiliaria · Base de datos del incremento 1

Proyecto Django 5.2 con PostgreSQL 17. Contiene la base de datos (modelos, usuario propio con cédula y rol,
grupos por rol, migraciones con las reglas de integridad y pruebas) y la pantalla de acceso: iniciar sesión con
cédula y registro de Propietarios.

El diseño está en `../diseno/modelo_datos_incremento_1.html` (o `.md`) y el diagrama en
`../diseno/diagrama_er_incremento_1.pdf`.

## Estructura

| Carpeta | Contenido |
|---|---|
| `config/` | Configuración (PostgreSQL desde `.env`, zona horaria America/Guayaquil, español de Ecuador) |
| `usuarios/` | Usuario propio (inicia sesión con cédula), roles y grupos Administrador, Propietario y Contador |
| `propiedades/` | Propiedad (código CAS-001, DEP-001, LOC-001) y titularidad |
| `contratos/` | Inquilino, administrador externo, contrato y versión de contrato |
| `inventario/` | Inventario, zona, bien e incidencia |
| `finanzas/` | Período mensual, movimiento y liquidación de comisión |
| `comun/` | Expresiones de PostgreSQL y datos de apoyo para las pruebas |
| `templates/` | Plantillas HTML (Django las renderiza en el servidor) |
| `static/` | Bootstrap 5.3 instalado localmente (`static/vendor/bootstrap`), fuente DM Sans, `css/doma.css` con los colores e imágenes |

Las reglas que garantiza PostgreSQL están en las migraciones `*/migrations/0002_reglas_sql.py`
(triggers, secuencias y referencias compuestas) y en los `Meta.constraints` de cada modelo.

## Levantar el sistema con Docker

El sistema corre en dos contenedores: `db` (PostgreSQL 17) y `web` (Django 5.2). No hace falta instalar
Python: solo Git y Docker. Al levantarse, `web` espera a que la base esté lista, aplica las migraciones y
abre el sistema en http://localhost:8000.

### 1. Instalar Docker (una sola vez)

- **Windows:** instala Docker Desktop (https://docs.docker.com/desktop/setup/install/windows-install/) y
  ábrelo antes de usar `docker`.
- **Ubuntu 22.04:** guía oficial https://docs.docker.com/engine/install/ubuntu/
- **Fedora:**

  ```bash
  sudo dnf install -y git gh dnf-plugins-core
  sudo dnf config-manager addrepo --from-repofile=https://download.docker.com/linux/fedora/docker-ce.repo
  sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  sudo systemctl enable --now docker
  sudo usermod -aG docker $USER   # cierra sesión y vuelve a entrar para usar docker sin sudo
  ```

### 2. Clonar el repositorio

El repo es privado: `gh auth login` te pide iniciar sesión en GitHub.

```bash
gh auth login
gh repo clone KevinV593/ProyectoSemestral_GestionInmobiliaria_Grupo2
cd ProyectoSemestral_GestionInmobiliaria_Grupo2/codigo
```

### 3. Configurar (opcional, recomendado)

Copia `.env.example` como `.env` y cambia `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD`. Si no creas `.env`,
se usan valores de desarrollo (usuario, base y contraseña `doma`).

```bash
cp .env.example .env            # Windows: Copy-Item .env.example .env
```

Cambia la contraseña **antes** del primer `docker compose up`: PostgreSQL la fija al crear su volumen.
Si el puerto 5432 u 8000 ya está ocupado en tu equipo, cambia `POSTGRES_PORT` o `DJANGO_PORT` en `.env`.

### 4. Levantar

Dentro de `codigo` (igual en Linux y en PowerShell):

```bash
docker compose up -d --build
docker compose exec web python manage.py createsuperuser   # solo la primera vez
```

- Pantalla de acceso: http://localhost:8000/iniciar-sesion/
- Panel técnico de Django (solo superusuario): http://localhost:8000/admin/. Las cuentas de propietarios se
  activan desde el módulo «Propietarios» del sistema.

### Comandos útiles

| Para | Comando |
|---|---|
| Ver si los dos contenedores están arriba | `docker compose ps` |
| Ver los mensajes de Django | `docker compose logs -f web` |
| Correr las pruebas (deben terminar con `OK`) | `docker compose exec web python manage.py test` |
| Detener sin borrar datos | `docker compose down` |
| Después de un `git pull` | `docker compose up -d --build` (vuelve a aplicar las migraciones) |

Los cambios en el código se ven al guardar, sin reconstruir: la carpeta `codigo` está montada en el
contenedor. Solo hace falta `--build` si cambia `requirements.txt`.

Los datos viven en dos volúmenes de Docker: `doma_pgdata` (la base) y `doma_media` (PDF y fotos subidas).
`docker compose down -v` **borra los dos**; úsalo solo si quieres empezar de cero.

### Sin Docker para Django (opcional)

Si prefieres correr Django en tu equipo, levanta solo la base con `docker compose up -d db`, crea un
entorno virtual con Python 3.12, instala `requirements.txt` y usa `python manage.py migrate` y
`python manage.py runserver` como siempre (con `POSTGRES_HOST=localhost` en `.env`).

## Acceso y registro

- Se inicia sesión con cédula y contraseña.
- «Registrar» crea una cuenta con rol Propietario y **inactiva**. El Administrador la activa en el panel
  (Usuarios → marcar «Activo»). Mientras no esté activa, el login muestra «Tu cuenta todavía no está activa».
- Las cuentas de Administrador y Contador las crea el Administrador desde el panel.
- Para cambiar colores, edita las variables al inicio de `static/css/doma.css` (por ejemplo `--doma-morado`).
- La ilustración y el logo de `static/img/` se recortaron de tu diseño de referencia; puedes reemplazarlos
  por los archivos originales con el mismo nombre.

## Listado de propiedades (`/propiedades/`)

- Al iniciar sesión, el Administrador y el Propietario entran directo al listado. El Contador no tiene acceso todavía.
- **Administrador** («Propiedades»): todas las propiedades activas. Filtra por estado, tipo y propietario.
- **Propietario** («Mis propiedades»): solo las activas de las que es titular vigente (RF-09). No ve la columna
  ni el filtro de propietario.
- **Estado** = modalidad del contrato vigente hoy (Renta fija, Renta temporal, Anticresis) o «Libre» si no hay contrato vigente.
- La búsqueda no distingue mayúsculas ni tildes: código, dirección, identificador de unidad y nombre del titular.
- Vista de tabla o de tarjetas con `?vista=tabla` / `?vista=tarjetas`. «Ver detalle» abre la ficha de solo lectura (RF-10).
- «Nueva propiedad» y los módulos del menú (Contratos, Inventario…) se ven deshabilitados hasta construirlos.

## Revisar la base directamente

```powershell
docker compose exec db psql -U doma -d doma -c "\dt"
```

O conecta pgAdmin a `localhost`, puerto de `.env`, con el usuario y la contraseña de `.env`.

## Reglas principales y dónde están

| Regla | Dónde |
|---|---|
| Código CAS/DEP/LOC correlativo por tipo; código y tipo no cambian | trigger y secuencias en `propiedades/migrations/0002_reglas_sql.py` |
| Un solo titular vigente, sin solapes; el titular es Propietario | restricciones de `Titularidad` + trigger |
| Los registros de una titularidad anterior solo se consultan (RF-18) | función `proteger_titularidad_anterior()` usada en versiones, incidencias y movimientos |
| Un inventario por propiedad; zona del mismo inventario; borrar zona deja el bien sin zona | restricciones de `Inventario` y `Bien` + referencia compuesta |
| Contratos sin superposición; una contraparte según el tipo; porcentaje 20/25/30 solo con administrador externo | restricciones de `Contrato` |
| Versiones en orden; la renovación actualiza la fecha de fin | triggers en `contratos/migrations/0002_reglas_sql.py` |
| Incidencia: bien de la misma propiedad y versión según la fecha; bien con incidencias no se borra | trigger + `on_delete=PROTECT` |
| Movimiento en el período de su mes; fecha no anterior a la titularidad; reglas del cobro de alquiler | triggers en `finanzas/migrations/0002_reglas_sql.py` |
| Período cerrado: nada cambia ni se reabre; no se cierra con comisiones pendientes | triggers `finanzas_proteger_registro_mensual` y `finanzas_proteger_cierre` |
| Cambios en cobros o en el porcentaje dejan la liquidación pendiente de recálculo | triggers en finanzas |

Las reglas que dependen del usuario conectado (qué rol puede hacer qué, y que el Propietario solo vea sus
propiedades) se harán en la aplicación, junto con las pantallas.

## Datos de demostración

Con el sistema levantado y un Administrador creado:

```
docker compose exec web python manage.py cargar_demo
```

Crea 4 propietarios (más uno pendiente de activar), 2 administradores externos y 10 propiedades con distintos
escenarios: renta fija, renta temporal con comisiones liquidadas y meses cerrados, anticresis, contrato terminado
antes de tiempo, renovación con entrega de bienes, incidencias pagadas por el inquilino y por el propietario,
incidencia anulada, bien retirado, contrato programado, propiedad dada de baja y cambio de titular.
Al terminar muestra las cédulas y la contraseña de las cuentas de demostración. Si los datos ya existen, no hace
nada. Las fechas son de 2026; para empezar de cero, recrea la base de Docker (`docker compose down -v`, que también borra los PDF y fotos).
