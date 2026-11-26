# API REST UNCP — Práctica Grupal Semana 13

Proyecto Django REST Framework que implementa **los dos casos** de la práctica:

- **Caso 1 — Biblioteca Central UNCP:** catálogo de libros, autores y categorías, préstamos con reglas de negocio y perfiles de usuarios.
- **Caso 2 — TecnoMarket Perú:** catálogo de productos tecnológicos, carrito, checkout, órdenes y reseñas de compra verificada.

Todo se expone en una sola aplicación Django con documentación OpenAPI 3.0 unificada, autenticación por Token/Session/JWT, permisos por rol, filtrado, paginación, throttling con registro de eventos y CORS.

---

## 1. Requisitos

- Python 3.12 o superior (probado con Python 3.13.3)
- pip

```powershell
python -m pip install -r requirements.txt
```

`requirements.txt` incluye Django, DRF, django-filter, drf-spectacular, django-cors-headers, SimpleJWT y `python-docx` (para el informe).

---

## 2. Puesta en marcha

Desde la raíz del repositorio:

```powershell
# 1. Instalar dependencias
python -m pip install -r requirements.txt

# 2. Aplicar migraciones
python manage.py migrate

# 3. Generar datos de prueba (idempotente, semilla fija)
python scripts/populate_data.py

# 4. Ejecutar el servidor
python manage.py runserver 127.0.0.1:8080
```

> Si el puerto 8000 está ocupado en tu equipo, usa `8080` como en el ejemplo anterior y ajusta la variable `baseUrl` de la colección de Postman.

También se puede regenerar el esquema OpenAPI y el diagrama de arquitectura:

```powershell
python manage.py spectacular --file api_schema.yaml --validate
python scripts/generar_arquitectura.py
```

### Cuentas de prueba

| Usuario | Contraseña | Rol | Uso principal |
|---|---|---|---|
| `admin` | `admin123` | administrador | CRUD completo, listado de usuarios, borrado |
| `bibliotecario` | `Clave12345` | bibliotecario | Crear libros/préstamos, devolver, ver vencidos |
| `estudiante01` | `Clave12345` | estudiante | Consultar catálogo, ver sus préstamos y perfil |
| `cliente01` | `Clave12345` | cliente | Carrito, checkout, órdenes y reseñas |
| `vendedor1` | `Clave12345` | vendedor | Crear y actualizar sus productos |

El script genera **60 libros, 12 usuarios de biblioteca, 36 préstamos, 120 productos, 24 clientes, 55 órdenes y 110 reseñas**.

---

## 3. Arquitectura

![Diagrama de arquitectura](evidencias/arquitectura.png)

```text
Cliente (campus virtual / app móvil / Postman / admin)
        ↓
URLs + DefaultRouter · Token / Session / JWT · CORS · Throttling · Permisos
        ↓
ViewSets + @action · Serializers (nested/calculados) · Filtros · Paginación · OpenAPI
        ↓
apps: accounts (Usuario) · biblioteca · tecnomarket · common (transversal)
        ↓
SQLite + ORM de Django
```

### Estructura

| Ruta | Responsabilidad |
|---|---|
| `api_proyecto/` | `settings.py`, `urls.py`, WSGI/ASGI. Router único y documentación. |
| `accounts/` | Modelo `Usuario` personalizado con campo `tipo`, serializer de resumen y registro. |
| `biblioteca/` | Modelos, filtros, permisos, serializadores y ViewSets del Caso 1. |
| `tecnomarket/` | Modelos, filtros, permisos, servicios de negocio, serializadores y ViewSets del Caso 2. |
| `common/` | Permisos compartidos, paginaciones, throttles con logging, excepciones y autenticación CSRF-exempt. |
| `scripts/` | `populate_data.py`, `capturar_evidencias.py` y `generar_arquitectura.py`. |
| `evidencias/` | Capturas por fase, HTML de evidencias y diagrama. |
| `postman/` | Colección exportada (`UNCP_APIs.postman_collection.json`). |
| `informe/` | Informe técnico en Word. |

---

## 4. Autenticación

Se pueden usar tres mecanismos en cualquier endpoint protegido:

```powershell
# Token DRF
curl -X POST http://127.0.0.1:8080/api/auth/token/ `
  -H "Content-Type: application/json" `
  -d '{"username":"cliente01","password":"Clave12345"}'
# Respuesta: {"token":"..."}
curl http://127.0.0.1:8080/api/carrito/ -H "Authorization: Token <token>"

# JWT (SimpleJWT): access + refresh
curl -X POST http://127.0.0.1:8080/api/auth/jwt/ `
  -H "Content-Type: application/json" `
  -d '{"username":"cliente01","password":"Clave12345"}'
curl http://127.0.0.1:8080/api/ordenes/mis-ordenes/ -H "Authorization: Bearer <access>"

# Session (admin web): iniciar sesión en /admin/ y usar la cookie de sesión
```

Registro de nuevos usuarios: `POST /api/auth/registro/`.

**Permisos principales**

- Catálogos públicos: `AllowAny` para lectura.
- Escritura de libros/autores: `EsBibliotecarioOAdmin`; borrado: `IsAdminUser`.
- Préstamos: `PuedeCrearPrestamo` al crear, `EsOwnerOAdmin` para consultar, bibliotecario/admin para devolver y ver vencidos.
- Perfiles: listado solo admin; detalle propio o admin; `/api/usuarios/perfil/` para el usuario autenticado.
- Productos: crear solo vendedor/admin; actualizar solo el vendedor propietario o admin; borrar solo admin.
- Carrito y órdenes: `IsAuthenticated` + `EsOwnerOAdmin`.
- Reseñas: `EsCompradorVerificado` para crear, `EsOwnerOrReadOnly` para modificar/eliminar.

---

## 5. Endpoints

Base: `http://127.0.0.1:8080`

### Caso 1 — Biblioteca

| Método | Endpoint | Descripción |
|---|---|---|
| GET/POST | `/api/libros/` | Listar (20 por página) / crear libro |
| GET/PUT/PATCH/DELETE | `/api/libros/{id}/` | Detalle / actualizar / eliminar |
| GET/POST | `/api/autores/` | Listar / crear autores |
| GET/POST | `/api/categorias/` | Listar / crear categorías |
| GET/POST | `/api/prestamos/` | Listar los propios / registrar préstamo |
| POST | `/api/prestamos/{id}/devolver/` | Devolver libro y restaurar stock |
| GET | `/api/prestamos/vencidos/` | Préstamos vencidos |
| GET | `/api/usuarios/` | Listar usuarios (solo admin) |
| GET | `/api/usuarios/{id}/` | Detalle de usuario |
| GET | `/api/usuarios/perfil/` | Perfil del usuario autenticado |

Ejemplos:

```text
GET /api/libros/?categoria=ingenieria&anio__gte=2020&disponible=true
GET /api/libros/?search=algoritmos&ordering=-anio

POST /api/prestamos/
{"libro_id": 7, "usuario_id": 13, "fecha_devolucion": "2026-12-20"}

POST /api/prestamos/42/devolver/
```

Reglas verificadas: máximo **5 préstamos activos** por usuario, stock disponible, `dias_restantes`, `multa` (S/ 2.00 por día vencido), `disponible` calculado, autor anidado y `url` HATEOAS.

### Caso 2 — TecnoMarket Perú

| Método | Endpoint | Descripción |
|---|---|---|
| GET/POST | `/api/productos/` | Listar (24 por página) / crear producto |
| GET/PUT/PATCH/DELETE | `/api/productos/{id}/` | Detalle / actualizar / eliminar |
| GET | `/api/productos/{id}/reseñas/` | Reseñas del producto |
| GET/POST | `/api/categorias-productos/` | Categorías del catálogo |
| GET/POST | `/api/vendedores/` | Vendedores del marketplace |
| GET | `/api/carrito/` | Carrito activo del usuario |
| POST | `/api/carrito/agregar/` | Agregar producto |
| POST | `/api/carrito/actualizar/` | Cambiar cantidad |
| POST | `/api/carrito/eliminar/` | Quitar producto |
| POST | `/api/carrito/vaciar/` | Vaciar carrito |
| POST | `/api/carrito/checkout/` | Convertir carrito en orden |
| GET/POST | `/api/ordenes/` | Listar propias / crear orden desde carrito |
| GET | `/api/ordenes/mis-ordenes/` | Órdenes del usuario autenticado |
| POST | `/api/ordenes/{id}/cancelar/` | Cancelar orden pendiente |
| PATCH | `/api/ordenes/{id}/` | Cambiar estado (admin/vendedor) |
| GET/POST | `/api/reseñas/` (alias `/api/resenas/`) | Listar / crear reseña |
| DELETE | `/api/reseñas/{id}/` | Eliminar reseña propia |

Ejemplos:

```text
GET /api/productos/?categoria=laptops&marca=dell&precio_min=500&precio_max=2000
GET /api/productos/?search=gaming%20laptop&ordering=-rating_promedio

POST /api/carrito/agregar/
{"producto_id": 15, "cantidad": 2}

POST /api/carrito/checkout/
{"direccion_envio": "Av. Universitaria 123, Huancayo", "metodo_pago": "culqi",
 "cupon_codigo": "BIENVENIDA10"}

POST /api/resenas/
{"producto_id": 15, "calificacion": 5, "titulo": "Excelente",
 "comentario": "Llegó antes de lo previsto y funciona perfectamente."}
```

El checkout guarda un **snapshot** de producto/precio en `ItemOrden`, valida stock, aplica cupones (`BIENVENIDA10`, `CYBER20`), calcula impuestos y genera `numero_seguimiento` al pasar a estado `enviada`. Las reseñas exigen compra previa no cancelada y calculan `es_compra_verificada`.

### Documentación y herramientas

| Recurso | URL |
|---|---|
| Esquema OpenAPI 3.0 | `http://127.0.0.1:8080/api/schema/` |
| Swagger UI | `http://127.0.0.1:8080/api/docs/` |
| ReDoc | `http://127.0.0.1:8080/api/redoc/` |
| Admin Django | `http://127.0.0.1:8080/admin/` |
| Colección Postman | `postman/UNCP_APIs.postman_collection.json` |

La colección define `baseUrl`, `adminToken`, `bibliotecarioToken` y `clienteToken` como variables; las peticiones de login guardan el token automáticamente mediante un script de test.

---

## 6. Configuración transversal

**Paginación**

- Biblioteca: `CatalogoPagination` → 20 elementos por página.
- Productos: `ProductosPagination` → 24 elementos por página.
- Órdenes: `LimitOffsetPagination` → 50 elementos (`?limit=50&offset=0`).

**Filtrado**

- `DjangoFilterBackend` (filtros exactos y rangos), `SearchFilter` y `OrderingFilter` en catálogos.
- Búsquedas: `?search=` sobre título/autor/ISBN/editorial (biblioteca) y nombre/descripción/marca/SKU (productos).

**Throttling**

| Scope | Límite | Uso |
|---|---|---|
| `anon` | 100/hora | Catálogo público biblioteca |
| `anon_ecommerce` | 60/hora | Catálogo público TecnoMarket |
| `user` | 1000/hora | Usuarios autenticados biblioteca |
| `user_ecommerce` | 2000/hora | Usuarios autenticados e-commerce |
| `burst` | 20/min | Anti-scraping |
| `checkout` | 10/hora | Anti-abuso de checkout |
| `search` | 100/hora | Búsquedas |

Al superar un límite se responde `429 Too Many Requests` con `Retry-After` y se registra el evento en `logs/seguridad.log`.

**CORS**

Orígenes permitidos: `https://campus.uncp.edu.pe`, `https://appmovil.uncp.edu.pe`, `https://tecnomarket.pe`, `https://app.tecnomarket.pe`, `https://admin.tecnomarket.pe`, con `CORS_ALLOW_CREDENTIALS = True`. El middleware `corsheaders` se declara antes de `CommonMiddleware`.

---

## 7. Decisiones de diseño

1. **Un solo proyecto Django, cuatro apps.** `accounts` centraliza el usuario personalizado con campo `tipo`, evitando duplicar modelos de autenticación en cada caso; `common` concentra la lógica compartida (permisos, paginación, throttles, excepciones).
2. **Documentación única.** Un solo esquema OpenAPI con tags por caso evita mantener dos Swagger y permite probar ambos escenarios desde `/api/docs/`.
3. **Lectores anidados + escritura por ID.** Los serializadores exponen `autor`/`categoria` anidados y campos `*_id` de solo escritura; así las respuestas son ricas y los POST siguen siendo simples.
4. **Cálculos en el modelo/servicio, no en la vista.** `precio_con_descuento`, `multa`, `dias_restantes`, totales y snapshots viven en propiedades o en `tecnomarket/services.py`, lo que permite reutilizarlos en serializadores y pruebas.
5. **Operaciones de negocio como `@action`.** Devolución, vencidos, carrito, checkout, cancelación y reseñas por producto son acciones REST explícitas, con permisos y throttling propios.
6. **Seguridad por capas.** Token para integraciones, JWT para móvil, sesión para admin; permisos personalizados por rol y propietario; throttles con clave por IP/usuario y auditoría en archivo.
7. **Datos reproducibles.** `populate_data.py` usa semilla fija y es idempotente, de modo que las evidencias y los tests se puedan repetir.

---

## 8. Pruebas y evidencias

```powershell
python manage.py test biblioteca tecnomarket --verbosity 1
# 19 tests OK
```

Las capturas organizadas por fase están en `evidencias/`:

`01_configuracion.png`, `02_serializadores.png`, `03_viewsets_routers.png`, `04_endpoints_biblioteca.png`, `05_endpoints_ecommerce.png`, `06_filtrado_paginacion.png`, `07_throttling.png` (429), `08_cors.png`, `09_autenticacion.png`, `10_swagger_ui.png` y `arquitectura.png`.

Las versiones HTML con solicitudes y respuestas reales se encuentran en `evidencias/html/` y pueden servirse con:

```powershell
python -m http.server 8081 --directory evidencias/html
```

---

## 9. Entregables

- Código completo de la API.
- `requirements.txt` y `.gitignore` (sin `db.sqlite3` ni `venv/`).
- `README.md` (este archivo).
- `postman/UNCP_APIs.postman_collection.json`.
- `informe/Informe_Tecnico.docx`.
- `scripts/populate_data.py` y evidencias por fase.
