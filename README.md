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
├── users/          # Usuarios, autenticación y permisos
├── organization/   # Sucursales
├── product/        # Catálogo: categorías, unidades, impuestos y productos
├── inventory/      # Existencias y movimientos de inventario
├── customers/      # Clientes
├── sales/          # Ventas, detalles y pagos
├── purchases/      # Proveedores, compras y detalles
└── cash/           # Sesiones y movimientos de caja
core/
├── settings/
├── validators.py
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

## Dominio del POS

El proyecto está separado por responsabilidades para que el POS de una tienda
pequeña pueda crecer sin mezclar catálogo, inventario, ventas y caja.

### Organización

- `organization.Sucursal`: tienda o punto de venta. Un negocio puede empezar
  con una sola sucursal y agregar más sin cambiar el esquema.
- `users.Usuario.sucursal`: `ForeignKey` a `Sucursal` (opcional). Sustituye al
  antiguo campo de texto; la migración `users.0004` convierte los valores
  existentes en registros de `Sucursal`.

### Catálogo

- `product.Categoria`: jerárquica mediante `categoria_padre` (con validación
  para evitar ciclos).
- `product.UnidadMedida`: pieza, kilogramo, litro, etc.
- `product.Impuesto`: tasa y bandera `incluido_en_precio`.
- `product.Producto`: SKU y código de barras únicos, precios, costo, stock
  mínimo, control de inventario e imagen.

### Inventario

- `inventory.Existencia`: cantidad actual por producto y sucursal. La pareja
  producto/sucursal es única.
- `inventory.MovimientoInventario`: kardex inmutable. `cantidad` es firmada
  (positiva para entradas, negativa para salidas) y `registrar()` actualiza la
  existencia dentro de una transacción.

### Clientes y ventas

- `customers.Cliente`: datos de contacto y documento único opcional.
- `sales.Venta`: folio automático por sucursal, cliente opcional, vendedor y
  estado. Los totales se recalculan desde sus líneas.
- `sales.DetalleVenta`: guarda una copia de la descripción, el precio y la tasa
  de impuesto, de modo que editar el catálogo no altera tickets históricos.
  Soporta precios con impuesto incluido o agregado.
- `sales.Pago`: una venta admite varios pagos y métodos. `total_pagado` y
  `saldo_pendiente` se calculan en el modelo.

### Compras y caja

- `purchases.Proveedor`, `purchases.Compra` y `purchases.DetalleCompra`: compras
  a proveedores con folio y totales calculados.
- `cash.SesionCaja`: turno de caja por sucursal. Solo puede existir una sesión
  abierta por sucursal; `cerrar()` calcula el monto esperado y la diferencia.
- `cash.MovimientoCaja`: entradas y salidas de efectivo; `monto` es firmado y
  puede vincularse a una venta.

### Relaciones principales

```text
Sucursal 1─N Usuario, Existencia, MovimientoInventario, Venta, Compra, SesionCaja
Categoría / UnidadMedida / Impuesto 1─N Producto
Producto 1─N Existencia, MovimientoInventario, DetalleVenta, DetalleCompra
Cliente 1─N Venta
Venta 1─N DetalleVenta, Pago, MovimientoCaja
Compra 1─N DetalleCompra
SesionCaja 1─N MovimientoCaja
```

## Funcionalidad incluida

- Panel de control con ventas del día, estado de caja, stock bajo y accesos
  rápidos.
- Gestión de usuarios (alta, consulta, edición y baja lógica) con búsqueda,
  filtros y paginación.
- Perfil del usuario autenticado.
- Login/logout y cambio de contraseña.
- Recuperación de contraseña por correo.
- Cambio de contraseña forzado mediante `debe_cambiar_password`.
- Baja lógica de usuarios (sin borrado físico).
- Administración de usuarios en el admin de Django.
- CRUD de sucursales, productos, categorías, unidades de medida, impuestos,
  clientes y proveedores.
- Inventario con existencias por sucursal, filtro de stock bajo y kardex de
  movimientos manuales.
- Punto de venta: alta de venta con varias líneas, cobro parcial o total,
  confirmación con descuento de inventario y movimiento de caja automático, y
  cancelación con reversión de stock y efectivo.
- Compras: alta con varias líneas, recepción con incremento de inventario y
  cancelación con reversión.
- Caja: apertura por sucursal, movimientos de ingreso, retiro y gasto, cierre
  con diferencia entre el sistema y el efectivo contado.
- Folios automáticos de venta y compra.
- Cálculo de impuestos incluidos o agregados por línea.
- Kardex de inventario transaccional.
- Sesiones de caja con cierre y cálculo de diferencias.

## Rutas principales

| Módulo | Ruta |
| --- | --- |
| Panel | `/` |
| Usuarios | `/usuarios/` |
| Sucursales | `/sucursales/` |
| Catálogo | `/catalogo/` |
| Inventario | `/inventario/` |
| Clientes | `/clientes/` |
| Ventas | `/ventas/` |
| Compras | `/compras/` |
| Proveedores | `/compras/proveedores/` |
| Caja | `/caja/` |
| Admin de Django | `/admin/` |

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

## Notas y siguientes pasos

- El proyecto es monolingüe en español; los textos se mantienen directamente
  en español.
- La capa de datos está separada por apps y tanto el admin como la interfaz
  pública permiten operar el negocio de punta a punta.
- Las reglas transaccionales viven en servicios (`apps/sales/services.py` y
  `apps/purchases/services.py`) para no duplicar lógica entre vistas y admin:
  descuento de inventario al confirmar una venta, reversión al cancelarla,
  incremento de existencias al recibir una compra y movimiento de caja por
  ventas en efectivo.
- Próximas mejoras sugeridas:
  - lectura de código de barras y búsqueda rápida en la pantalla de venta;
  - reportes de ventas por período, producto y sucursal;
  - impresión térmica de tickets;
  - devoluciones parciales;
  - CI, servidor de aplicación, proxy y respaldos de base de datos para
    producción.
