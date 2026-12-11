# POS

Sistema de punto de venta construido con Django 6.1, Bootstrap 5 y un modelo de
usuario personalizado basado en correo electrónico.

## Requisitos

- Python 3.15+
- SQLite para desarrollo (PostgreSQL para producción)
- Un entorno virtual (`uv`, `venv` o similar)

## Instalación

Con `uv` (recomendado, es el gestor usado por el proyecto):

```bash
uv sync --extra dev
cp .env.example .env
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Con `pip` y un entorno virtual (instalando las dependencias declaradas en
`pyproject.toml` directamente, ya que el proyecto no se distribuye como paquete):

```bash
python -m venv .venv
source .venv/bin/activate
pip install "django>=6.1.4" "django-bootstrap5>=26.4" "django-environ>=0.14.0" "pillow>=13.0.0"
pip install pytest pytest-django ruff coverage
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

La aplicación queda disponible en <http://127.0.0.1:8000/>. El panel de
administración está en <http://127.0.0.1:8000/admin/>.

## Configuración

La configuración está separada por entorno:

- `core/settings/base.py`: valores comunes.
- `core/settings/dev.py`: desarrollo (`DEBUG=True`, SQLite, correo en consola).
- `core/settings/prd.py`: producción (configuración estricta y segura).
- `core/settings/test.py`: suite de tests (SQLite en memoria).

`manage.py` usa `core.settings.dev` por defecto, y `core.settings.test` cuando
se ejecuta `manage.py test`. `wsgi.py` y `asgi.py` usan
`core.settings.prd`.

### Variables de entorno

Las variables se leen con `django-environ` desde `.env`. En producción,
`core/settings/prd.py` exige explícitamente:

- `SECRET_KEY` fuerte (50+ caracteres, sin prefijo `django-insecure-`).
- `ALLOWED_HOSTS` con al menos un host.
- `DATABASE_URL`.
- `EMAIL_BACKEND` con un backend real (no el de consola).

El correo se configura con `MAILERS` (el reemplazo actual de
`EMAIL_BACKEND` en Django 6.1). La variable `EMAIL_BACKEND` del `.env`
selecciona el backend del mailer `default`; en producción se leen además
`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`,
`EMAIL_USE_TLS`, `EMAIL_USE_SSL` y `EMAIL_TIMEOUT`.

Consulta `.env.example` para el resto de variables.

## Estructura

```text
apps/
├── users/
│   ├── templates/users/       # Templates con namespace de la app
│   │   └── partials/
│   ├── tests/
│   ├── admin.py
│   ├── forms.py
│   ├── middleware.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
└── product/
core/
├── settings/
└── urls.py
templates/
├── base.html
└── components/                # Componentes reutilizables globales
```

Los templates propios de una app viven en `apps/<app>/templates/<app>/` para
evitar colisiones de nombres. Los componentes compartidos por todo el sitio
viven en `templates/components/`.

## Modelo de usuario

- PK `UUIDv7`, ordenable por tiempo y adecuada para índices.
- Autenticación por `correo` (normalizado a minúsculas).
- Roles: administrador, gerente, supervisor, cajero, vendedor, almacenista.
- Estados: activo, inactivo, suspendido, bloqueado.
- `is_active` se deriva de `estado == "activo"`.
- La baja de usuarios es lógica: se conserva el historial y se registra
  `fecha_baja` y `motivo_baja`.

## Funcionalidad incluida

- Gestión de usuarios (alta, consulta, edición y baja lógica) con búsqueda,
  filtros y paginación.
- Perfil del usuario autenticado.
- Login/logout y cambio de contraseña.
- Recuperación de contraseña por correo.
- Cambio de contraseña forzado mediante `debe_cambiar_password`.
- Baja lógica de usuarios (sin borrado físico).
- Administración de usuarios en el admin de Django.

## Tests

```bash
python manage.py test
```

También se puede usar `pytest` si están instaladas las dependencias de
desarrollo:

```bash
pytest
```

## Calidad de código

```bash
ruff check .
ruff format .
```

## Producción

Para desplegar se recomienda:

- PostgreSQL (`DATABASE_URL`).
- Gunicorn o Uvicorn.
- Nginx como proxy inverso y para servir `static/` y `media/`, o WhiteNoise
  para estáticos.
- `python manage.py collectstatic --noinput`.
- HTTPS con `SECURE_SSL_REDIRECT=True` y `USE_X_FORWARDED_PROTO=True` si hay un
  proxy de confianza.
- Un backend de correo real para recuperación de contraseña.

## Notas

- El proyecto es monolingüe en español; los textos se mantienen directamente
  en español.
- `sucursal` es un campo de texto por ahora. Cuando el POS sea multi-sucursal,
  conviene reemplazarlo por un modelo `Sucursal` con `ForeignKey`.
