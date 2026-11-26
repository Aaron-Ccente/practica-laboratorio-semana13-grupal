"""Genera la colección de Postman de la práctica.

Uso: python scripts/generar_postman.py
Salida: postman/UNCP_APIs.postman_collection.json
"""
import json
import uuid
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SALIDA = BASE / "postman" / "UNCP_APIs.postman_collection.json"

SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"


def uid():
    return str(uuid.uuid4())


def url(raw):
    """Construye la estructura de URL admitida por Postman desde {{baseUrl}}/..."""
    from urllib.parse import parse_qsl, urlsplit

    partes_url = urlsplit(raw)
    ruta = partes_url.path.lstrip("/")
    base, resto = ruta.split("/", 1) if "/" in ruta else (ruta, "")
    resultado = {
        "raw": raw,
        "host": [base],
        "path": [p for p in resto.split("/") if p],
    }
    if partes_url.query:
        resultado["query"] = [
            {"key": clave, "value": valor} for clave, valor in parse_qsl(partes_url.query)
        ]
    return resultado


def token_script(nombre_variable):
    return [
        "pm.test('Respuesta 200 con token', function () {",
        "    pm.response.to.have.status(200);",
        "});",
        "const datos = pm.response.json();",
        f"if (datos.token) {{ pm.collectionVariables.set('{nombre_variable}', datos.token); }}",
        "console.log('Token guardado en la variable " + nombre_variable + "');",
    ]


def id_script(nombre_variable):
    return [
        "if (pm.response.code >= 200 && pm.response.code < 300) {",
        "    const datos = pm.response.json();",
        f"    if (datos.id) pm.collectionVariables.set('{nombre_variable}', datos.id);",
        "}",
    ]


def primer_id_script(nombre_variable):
    return [
        "if (pm.response.code === 200) {",
        "    const datos = pm.response.json();",
        "    const items = datos.results || datos;",
        f"    if (items.length) pm.collectionVariables.set('{nombre_variable}', items[0].id);",
        "}",
    ]


def peticion(nombre, metodo, ruta, *, auth=None, cuerpo=None, descripcion="", test=None,
             query=None):
    raw = "{{baseUrl}}" + ruta
    if query:
        raw += "?" + query
    cabeceras = [{"key": "Accept", "value": "application/json"}]
    if cuerpo is not None:
        cabeceras.append({"key": "Content-Type", "value": "application/json"})
    item = {
        "id": uid(),
        "name": nombre,
        "request": {
            "method": metodo,
            "header": cabeceras,
            "url": url(raw),
            "description": descripcion,
        },
        "response": [],
    }
    if auth:
        item["request"]["auth"] = {
            "type": "bearer",
            "bearer": [
                {"key": "token", "value": "{{" + auth + "}}", "type": "string"},
                {"key": "addTokenTo", "value": "header", "type": "string"},
            ],
        }
    if cuerpo is not None:
        item["request"]["body"] = {
            "mode": "raw",
            "raw": json.dumps(cuerpo, ensure_ascii=False, indent=2),
            "options": {"raw": {"language": "json"}},
        }
    if test:
        item["event"] = [{"listen": "test", "script": {"type": "text/javascript", "exec": test}}]
    return item


def carpeta(nombre, items, descripcion=""):
    return {
        "id": uid(),
        "name": nombre,
        "description": descripcion,
        "item": items,
    }


def main():
    auth = [
        peticion("Token DRF — admin", "POST", "/api/auth/token/",
                 cuerpo={"username": "admin", "password": "admin123"},
                 descripcion="Guarda el token en {{adminToken}}.",
                 test=token_script("adminToken")),
        peticion("Token DRF — bibliotecario", "POST", "/api/auth/token/",
                 cuerpo={"username": "bibliotecario", "password": "Clave12345"},
                 descripcion="Guarda el token en {{bibliotecarioToken}}.",
                 test=token_script("bibliotecarioToken")),
        peticion("Token DRF — estudiante01", "POST", "/api/auth/token/",
                 cuerpo={"username": "estudiante01", "password": "Clave12345"},
                 descripcion="Guarda el token en {{estudianteToken}}.",
                 test=token_script("estudianteToken")),
        peticion("Token DRF — cliente01", "POST", "/api/auth/token/",
                 cuerpo={"username": "cliente01", "password": "Clave12345"},
                 descripcion="Guarda el token en {{clienteToken}}.",
                 test=token_script("clienteToken")),
        peticion("Token DRF — vendedor1", "POST", "/api/auth/token/",
                 cuerpo={"username": "vendedor1", "password": "Clave12345"},
                 descripcion="Guarda el token en {{vendedorToken}}.",
                 test=token_script("vendedorToken")),
        peticion("JWT — cliente (access + refresh)", "POST", "/api/auth/jwt/",
                 cuerpo={"username": "cliente01", "password": "Clave12345"},
                 descripcion="Guarda el access token en {{jwtAccess}}.",
                 test=[
                     "pm.test('JWT 200', function () { pm.response.to.have.status(200); });",
                     "const datos = pm.response.json();",
                     "if (datos.access) pm.collectionVariables.set('jwtAccess', datos.access);",
                     "if (datos.refresh) pm.collectionVariables.set('jwtRefresh', datos.refresh);",
                 ]),
        peticion("JWT — refresh", "POST", "/api/auth/jwt/refresh/",
                 cuerpo={"refresh": "{{jwtRefresh}}"},
                 descripcion="Obtiene un nuevo access token con el refresh guardado.",
                 test=[
                     "const datos = pm.response.json();",
                     "if (datos.access) pm.collectionVariables.set('jwtAccess', datos.access);",
                 ]),
        peticion("Registro de usuario", "POST", "/api/auth/registro/",
                 cuerpo={"username": "nuevo_cliente", "password": "Clave12345",
                         "email": "nuevo@ejemplo.pe", "first_name": "Nuevo",
                         "last_name": "Cliente", "tipo": "cliente"},
                 descripcion="Crea un usuario con el modelo personalizado de accounts."),
    ]

    biblioteca = [
        peticion("1. Listar libros (público)", "GET", "/api/libros/",
                 descripcion="Paginación de 20 elementos. Guarda el primer id en {{libroId}}.",
                 test=primer_id_script("libroId")),
        peticion("2. Filtrar libros", "GET", "/api/libros/",
                 query="categoria=ingenieria&anio__gte=2020&disponible=true",
                 descripcion="Filtros exactos, rango de año y disponibilidad."),
        peticion("3. Buscar y ordenar libros", "GET", "/api/libros/",
                 query="search=algoritmos&ordering=-anio",
                 descripcion="SearchFilter + OrderingFilter."),
        peticion("4. Crear libro (bibliotecario)", "POST", "/api/libros/",
                 auth="bibliotecarioToken",
                 cuerpo={"isbn": "9786123456789", "titulo": "Diseño de APIs REST",
                         "autor_id": 1, "categoria_id": 1, "editorial": "UNCP",
                         "anio": 2026, "stock": 5, "estante": "A12", "piso": 2},
                 descripcion="Guarda el id creado en {{libroId}}.",
                 test=id_script("libroId")),
        peticion("5. Detalle de libro + HATEOAS", "GET", "/api/libros/{{libroId}}/",
                 descripcion="Incluye autor anidado, disponible y url."),
        peticion("6. Listar autores", "GET", "/api/autores/"),
        peticion("7. Listar categorías", "GET", "/api/categorias/"),
        peticion("8. Registrar préstamo (bibliotecario)", "POST", "/api/prestamos/",
                 auth="bibliotecarioToken",
                 cuerpo={"libro_id": "{{libroId}}", "usuario_id": 3,
                         "fecha_devolucion": "2026-12-20"},
                 descripcion="Valida stock y máximo 5 préstamos activos. Guarda {{prestamoId}}.",
                 test=id_script("prestamoId")),
        peticion("9. Mis préstamos (estudiante)", "GET", "/api/prestamos/",
                 auth="estudianteToken",
                 descripcion="El queryset_devuelve solo los préstamos del usuario autenticado."),
        peticion("10. Devolver préstamo", "POST",
                 "/api/prestamos/{{prestamoId}}/devolver/",
                 auth="bibliotecarioToken",
                 descripcion="Cambia el estado a devuelto y suma una unidad al stock.",
                 test=id_script("prestamoId")),
        peticion("11. Préstamos vencidos", "GET", "/api/prestamos/vencidos/",
                 auth="bibliotecarioToken",
                 descripcion="@action que filtra fecha_devolucion < hoy."),
        peticion("12. Perfil autenticado", "GET", "/api/usuarios/perfil/",
                 auth="estudianteToken",
                 descripcion="Datos privados, contador e historial de préstamos."),
        peticion("13. Listar usuarios (admin)", "GET", "/api/usuarios/",
                 auth="adminToken", descripcion="Solo administradores."),
    ]

    ecommerce = [
        peticion("1. Listar productos (público)", "GET", "/api/productos/",
                 descripcion="Paginación de 24 elementos. Guarda el primer id en {{productoId}}.",
                 test=primer_id_script("productoId")),
        peticion("2. Filtrar productos", "GET", "/api/productos/",
                 query="categoria=laptops&marca=dell&precio_min=500&precio_max=2000",
                 descripcion="Filtros por slug de categoría, marca y rango de precio."),
        peticion("3. Buscar y ordenar productos", "GET", "/api/productos/",
                 query="search=gaming%20laptop&ordering=-rating_promedio",
                 descripcion="Búsqueda full-text con límite por scope 'search'."),
        peticion("4. Crear producto (vendedor)", "POST", "/api/productos/",
                 auth="vendedorToken",
                 cuerpo={"sku": "TMP-NUE-9999", "nombre": "Laptop gaming nueva",
                         "descripcion": "Equipo de alto rendimiento", "marca": "Dell",
                         "categoria_id": 1, "precio": 2499.99, "descuento_porcentaje": 10,
                         "stock": 12,
                         "especificaciones_tecnicas": {"garantia": "12 meses"},
                         "imagenes_data": ["https://cdn.tecnomarket.pe/nuevo.jpg"]},
                 descripcion="Guarda el id creado en {{productoId}}.",
                 test=id_script("productoId")),
        peticion("5. Detalle de producto", "GET", "/api/productos/{{productoId}}/",
                 descripcion="Categoría anidada, vendedor, calculados y enlaces HATEOAS."),
        peticion("6. Reseñas de un producto", "GET",
                 "/api/productos/{{productoId}}/reseñas/",
                 descripcion="@action de ProductoViewSet."),
        peticion("7. Ver carrito", "GET", "/api/carrito/",
                 auth="clienteToken", descripcion="Carrito activo del usuario."),
        peticion("8. Agregar producto al carrito", "POST", "/api/carrito/agregar/",
                 auth="clienteToken",
                 cuerpo={"producto_id": "{{productoId}}", "cantidad": 2},
                 descripcion="Valida que la cantidad no supere el stock."),
        peticion("9. Actualizar cantidad", "POST", "/api/carrito/actualizar/",
                 auth="clienteToken",
                 cuerpo={"producto_id": "{{productoId}}", "cantidad": 1},
                 descripcion="Cantidad 0 elimina el item."),
        peticion("10. Eliminar producto del carrito", "POST", "/api/carrito/eliminar/",
                 auth="clienteToken", cuerpo={"producto_id": "{{productoId}}"}),
        peticion("11. Vaciar carrito", "POST", "/api/carrito/vaciar/",
                 auth="clienteToken"),
        peticion("12. Checkout", "POST", "/api/carrito/checkout/",
                 auth="clienteToken",
                 cuerpo={"direccion_envio": "Av. Universitaria 123, Huancayo",
                         "metodo_pago": "culqi", "cupon_codigo": "BIENVENIDA10"},
                 descripcion="Crea la orden con snapshot de precios. Guarda {{ordenId}}.",
                 test=id_script("ordenId")),
        peticion("13. Mis órdenes", "GET", "/api/ordenes/mis-ordenes/",
                 auth="clienteToken", descripcion="LimitOffsetPagination (50)."),
        peticion("14. Cancelar orden", "POST", "/api/ordenes/{{ordenId}}/cancelar/",
                 auth="clienteToken", descripcion="Solo si está pendiente."),
        peticion("15. Cambiar estado de orden (admin)", "PATCH",
                 "/api/ordenes/{{ordenId}}/", auth="adminToken",
                 cuerpo={"estado": "enviada"},
                 descripcion="Genera número de seguimiento al pasar a 'enviada'."),
        peticion("16. Listar reseñas (público)", "GET", "/api/reseñas/"),
        peticion("17. Crear reseña (compra verificada)", "POST", "/api/reseñas/",
                 auth="clienteToken",
                 cuerpo={"producto_id": "{{productoId}}", "calificacion": 5,
                         "titulo": "Excelente producto",
                         "comentario": "Llegó antes de lo previsto y funciona perfectamente."},
                 descripcion="Requiere haber comprado el producto y no haberlo cancelado."),
        peticion("18. Alias ASCII de reseñas", "GET", "/api/resenas/",
                 descripcion="Equivalente a /api/reseñas/ para clientes que no codifican ñ."),
        peticion("19. Listar vendedores", "GET", "/api/vendedores/"),
        peticion("20. Listar categorías de productos", "GET", "/api/categorias-productos/"),
    ]

    documentacion = [
        peticion("Esquema OpenAPI", "GET", "/api/schema/"),
        peticion("Swagger UI", "GET", "/api/docs/"),
        peticion("ReDoc", "GET", "/api/redoc/"),
    ]

    coleccion = {
        "info": {
            "_postman_id": uid(),
            "name": "UNCP - APIs REST (Biblioteca + TecnoMarket) - Semana 13",
            "description": (
                "Colección de la Práctica Grupal Semana 13. Ejecuta primero las peticiones de "
                "Autenticación: cada login guarda su token en una variable de colección. "
                "Después ejecuta los casos 1 y 2 en el orden mostrado. "
                "Ejemplo: GET /api/libros/ guarda {{libroId}} y GET /api/productos/ guarda {{productoId}}."
            ),
            "schema": SCHEMA,
        },
        "variable": [
            {"key": "baseUrl", "value": "http://127.0.0.1:8080", "type": "string"},
            {"key": "adminToken", "value": "", "type": "string"},
            {"key": "bibliotecarioToken", "value": "", "type": "string"},
            {"key": "estudianteToken", "value": "", "type": "string"},
            {"key": "clienteToken", "value": "", "type": "string"},
            {"key": "vendedorToken", "value": "", "type": "string"},
            {"key": "jwtAccess", "value": "", "type": "string"},
            {"key": "jwtRefresh", "value": "", "type": "string"},
            {"key": "libroId", "value": "1", "type": "string"},
            {"key": "prestamoId", "value": "1", "type": "string"},
            {"key": "productoId", "value": "1", "type": "string"},
            {"key": "ordenId", "value": "1", "type": "string"},
        ],
        "item": [
            carpeta("00 · Autenticación", auth,
                    "Obtén los tokens antes de ejecutar el resto de peticiones."),
            carpeta("01 · Caso 1 — Biblioteca UNCP", biblioteca,
                    "RF1 a RF6 del sistema de gestión bibliotecaria."),
            carpeta("02 · Caso 2 — TecnoMarket Perú", ecommerce,
                    "RF1 a RF7 de la plataforma de e-commerce."),
            carpeta("03 · Documentación", documentacion,
                    "Esquema, Swagger UI y ReDoc."),
        ],
    }

    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps(coleccion, ensure_ascii=False, indent=2), encoding="utf-8")
    total = sum(len(c["item"]) for c in coleccion["item"])
    print(f"[OK] Colección generada: {SALIDA} ({total} peticiones)")


if __name__ == "__main__":
    main()
