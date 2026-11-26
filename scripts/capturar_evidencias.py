"""Genera páginas HTML con peticiones/respuestas reales de la API para capturas.

Requiere el servidor ejecutándose en http://127.0.0.1:8080 y la base poblada.
Uso: python scripts/capturar_evidencias.py
Las páginas se guardan en evidencias/html/ y se capturan con el navegador.
"""
import html
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "api_proyecto.settings")
import django  # noqa: E402

django.setup()
from accounts.models import Usuario  # noqa: E402
from biblioteca.models import Libro  # noqa: E402
from tecnomarket.models import ItemOrden  # noqa: E402

SALIDA = BASE_DIR / "evidencias" / "html"
SALIDA.mkdir(parents=True, exist_ok=True)
API = "http://127.0.0.1:8080"
SESION = requests.Session()

CSS = """
* { box-sizing: border-box; }
body { margin:0; background:#1e1e2e; color:#e0e0e0;
       font-family: 'Segoe UI', Consolas, monospace; font-size:13px; }
header { background:#181825; padding:14px 24px; border-bottom:2px solid #89b4fa; }
header h1 { margin:0; font-size:20px; color:#cdd6f4; }
header p { margin:4px 0 0; color:#a6adc8; font-size:12px; }
main { padding:18px 24px 40px; }
.card { background:#252536; border:1px solid #45475a; border-radius:8px;
        margin-bottom:18px; overflow:hidden; box-shadow:0 3px 12px #0004; }
.card h2 { margin:0; padding:10px 16px; background:#313244; font-size:14px; color:#cdd6f4; }
.req { display:flex; align-items:center; gap:10px; padding:10px 16px; background:#2a2a3c; }
.method { font-weight:bold; padding:3px 9px; border-radius:4px; color:#11111b; font-size:12px; }
.GET { background:#89b4fa; } .POST { background:#a6e3a1; }
.PATCH { background:#f9e2af; } .DELETE { background:#f38ba8; }
.url { color:#f5e0dc; word-break:break-all; }
.section-title { padding:6px 16px 2px; color:#9399b2; font-size:11px; text-transform:uppercase; }
pre { margin:0; padding:10px 16px 14px; overflow:auto; max-height:340px;
      white-space:pre-wrap; word-break:break-word; line-height:1.35; }
.headers { color:#bac2de; }
.status { font-weight:bold; padding:3px 9px; border-radius:4px; }
.ok { background:#a6e3a1; color:#11111b; }
.created { background:#89dceb; color:#11111b; }
.bad { background:#f38ba8; color:#11111b; }
.code { background:#181825; padding:12px 16px; margin:0; color:#cdd6f4;
        max-height:none; white-space:pre; overflow:auto; }
.filename { color:#89b4fa; }
.nota { color:#f9e2af; padding:0 16px 12px; }
""".strip()


def eso(texto):
    return html.escape(str(texto), quote=True)


def enmascarar(valor):
    if isinstance(valor, str) and len(valor) > 24:
        return valor[:18] + "…" + valor[-4:]
    return valor


def bonito(cuerpo):
    try:
        return json.dumps(cuerpo, indent=2, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(cuerpo)


def texto_cuerpo(respuesta):
    try:
        return bonito(respuesta.json())
    except ValueError:
        return respuesta.text[:4000]


def peticion(metodo, ruta, datos=None, token=None, origen=None, xff=None):
    cabeceras = {}
    if token:
        cabeceras["Authorization"] = f"Token {token}"
    if origen:
        cabeceras["Origin"] = origen
    if xff:
        cabeceras["X-Forwarded-For"] = xff
    respuesta = SESION.request(metodo, API + ruta, json=datos, headers=cabeceras, timeout=20)
    return {
        "tipo": "http",
        "titulo": f"{metodo} {ruta}",
        "metodo": metodo,
        "url": API + ruta,
        "estado": respuesta.status_code,
        "peticion_headers": {k: enmascarar(v) for k, v in cabeceras.items()} or {"(sin cabeceras adicionales)": ""},
        "peticion_body": datos,
        "respuesta_headers": {
            k: v for k, v in respuesta.headers.items()
            if k.lower().startswith(("content-type", "access-control", "retry-after", "allow"))
        },
        "cuerpo": texto_cuerpo(respuesta),
    }


def bloque_codigo(ruta_relativa, inicio=1, fin=None):
    lineas = (BASE_DIR / ruta_relativa).read_text(encoding="utf-8").splitlines()
    seleccion = lineas[inicio - 1:fin] if fin else lineas
    return {
        "tipo": "code",
        "titulo": ruta_relativa,
        "contenido": "\n".join(f"{i + inicio:4d}  {linea}" for i, linea in enumerate(seleccion)),
    }


def guardar(nombre, titulo, subtitulo, bloques):
    partes = [
        "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'>",
        f"<title>{eso(titulo)}</title><style>{CSS}</style></head><body>",
        f"<header><h1>{eso(titulo)}</h1><p>{eso(subtitulo)}</p></header><main>",
    ]
    for bloque in bloques:
        partes.append("<div class='card'>")
        if bloque["tipo"] == "code":
            partes.append(f"<h2><span class='filename'>{eso(bloque['titulo'])}</span></h2>")
            partes.append(f"<pre class='code'>{eso(bloque['contenido'])}</pre>")
        else:
            clase = ("ok" if bloque["estado"] < 300 else
                     "created" if bloque["estado"] < 400 else "bad")
            partes.append(f"<h2>{eso(bloque['titulo'])}</h2>")
            partes.append(
                f"<div class='req'><span class='method {bloque['metodo']}'>"
                f"{bloque['metodo']}</span><span class='url'>{eso(bloque['url'])}</span>"
                f"<span class='status {clase}'>{bloque['estado']}</span></div>"
            )
            partes.append("<div class='section-title'>Request headers</div>")
            partes.append("<pre class='headers'>" + eso(bonito(bloque["peticion_headers"])) + "</pre>")
            if bloque["peticion_body"] is not None:
                partes.append("<div class='section-title'>Request body</div>")
                partes.append("<pre>" + eso(bonito(bloque["peticion_body"])) + "</pre>")
            partes.append("<div class='section-title'>Response headers (selección)</div>")
            partes.append("<pre class='headers'>" + eso(bonito(bloque["respuesta_headers"])) + "</pre>")
            partes.append("<div class='section-title'>Response body</div>")
            partes.append("<pre>" + eso(bloque["cuerpo"]) + "</pre>")
        partes.append("</div>")
    partes.append("</main></body></html>")
    archivo = SALIDA / f"{nombre}.html"
    archivo.write_text("\n".join(partes), encoding="utf-8")
    print(f"[i] {archivo.name}")


def token_usuario(usuario, clave):
    r = SESION.post(f"{API}/api/auth/token/",
                    json={"username": usuario, "password": clave}, timeout=10)
    r.raise_for_status()
    return r.json()["token"]


def main():
    token_bib = token_usuario("bibliotecario", "Clave12345")
    token_admin = token_usuario("admin", "admin123")
    token_cliente = token_usuario("cliente01", "Clave12345")

    # 1. Configuración inicial
    guardar("01_configuracion", "1. Configuración inicial del proyecto",
            "settings.py — apps instaladas, DRF, CORS, throttling y OpenAPI",
            [bloque_codigo("api_proyecto/settings.py", 1, 36),
             bloque_codigo("api_proyecto/settings.py", 88, 132)])

    # 2. Serializadores
    guardar("02_serializadores", "2. Serializadores implementados",
            "ModelSerializer, campos calculados, nested serialization e HATEOAS",
            [bloque_codigo("biblioteca/serializers.py", 28, 70),
             bloque_codigo("biblioteca/serializers.py", 71, 133),
             bloque_codigo("tecnomarket/serializers.py", 54, 112)])

    # 3. ViewSets y routers
    guardar("03_viewsets_routers", "3. ViewSets, acciones y routers",
            "Permisos por acción, @action personalizado y registro automático de rutas",
            [bloque_codigo("biblioteca/views.py", 26, 140),
             bloque_codigo("api_proyecto/urls.py", 1, 62)])

    # 4. Endpoints del Caso 1
    libro_id = Libro.objects.filter(stock__gt=2).values_list("id", flat=True).first()
    usuario_prestamo_id = Usuario.objects.filter(
        tipo="estudiante", prestamos__estado="devuelto"
    ).values_list("id", flat=True).first()
    fecha = (date.today() + timedelta(days=12)).isoformat()
    prestamo = peticion("POST", "/api/prestamos/", {
        "usuario_id": usuario_prestamo_id, "libro_id": libro_id,
        "fecha_devolucion": fecha,
    }, token=token_bib)
    prestamo_id = None
    try:
        prestamo_id = json.loads(prestamo["cuerpo"])["id"]
    except (ValueError, KeyError, TypeError):
        pass
    bloques_bib = [
        peticion("GET", "/api/libros/?page_size=2"),
        peticion("GET", f"/api/libros/{libro_id}/"),
        peticion("POST", "/api/auth/token/", {"username": "bibliotecario",
                                             "password": "Clave12345"}),
        prestamo,
    ]
    if prestamo_id:
        bloques_bib.append(peticion("POST", f"/api/prestamos/{prestamo_id}/devolver/",
                                    token=token_bib))
    bloques_bib += [
        peticion("GET", "/api/prestamos/vencidos/", token=token_bib),
        peticion("GET", "/api/usuarios/perfil/", token=token_cliente),
        peticion("GET", "/api/usuarios/", token=token_admin),
    ]
    guardar("04_endpoints_biblioteca", "4. Endpoints probados — Caso 1: Biblioteca UNCP",
            "Peticiones y respuestas reales (Token Auth, préstamos, devolución y perfil)",
            bloques_bib)

    # 5. Endpoints del Caso 2
    datos = {"direccion_envio": "Av. Universitaria 123, Huancayo", "metodo_pago": "culqi"}
    producto_id = ItemOrden.objects.filter(
        orden__usuario__username="cliente01", producto__stock__gt=2
    ).exclude(
        producto__resenas__usuario__username="cliente01"
    ).values_list("producto_id", flat=True).first()
    if producto_id is None:
        producto_id = ItemOrden.objects.filter(
            orden__usuario__username="cliente01"
        ).values_list("producto_id", flat=True).first()
    guardar("05_endpoints_ecommerce", "5. Endpoints probados — Caso 2: TecnoMarket Perú",
            "Catálogo, carrito, checkout, reseñas verificadas y cambio de estado",
            [
                peticion("GET", "/api/productos/?page_size=2"),
                peticion("GET", f"/api/productos/{producto_id}/"),
                peticion("POST", "/api/carrito/agregar/",
                         {"producto_id": producto_id, "cantidad": 2}, token=token_cliente),
                peticion("GET", "/api/carrito/", token=token_cliente),
                peticion("POST", "/api/carrito/checkout/", datos, token=token_cliente),
                peticion("POST", "/api/reseñas/", {
                    "producto_id": producto_id, "calificacion": 5,
                    "titulo": "Excelente equipo", "comentario": "Llegó a tiempo y funciona muy bien.",
                }, token=token_cliente),
                peticion("GET", f"/api/productos/{producto_id}/reseñas/"),
                peticion("GET", "/api/ordenes/mis-ordenes/", token=token_cliente),
            ])

    # 6. Filtrado y paginación
    guardar("06_filtrado_paginacion", "6. Filtrado, búsqueda, ordenamiento y paginación",
            "DjangoFilterBackend + SearchFilter + OrderingFilter + PageNumberPagination",
            [
                peticion("GET", "/api/libros/?categoria=ingenieria&disponible=true"
                                "&anio__gte=2020&search=algoritmos&ordering=-anio&page_size=5"),
                peticion("GET", "/api/productos/?categoria=laptops&marca=dell"
                                "&precio_min=500&precio_max=3000&disponible=true"
                                "&search=gaming&ordering=-precio&page_size=5"),
                peticion("GET", "/api/ordenes/?limit=5", token=token_admin),
            ])

    # 7. Throttling (429)
    estados = []
    ultima = None
    for _ in range(23):
        ultima = peticion("GET", "/api/libros/?page_size=1", xff="203.0.113.77")
        estados.append(ultima["estado"])
    ultima["titulo"] = f"Búrst 20/min — secuencia de estados: {estados}"
    guardar("07_throttling", "7. Throttling demostrado (HTTP 429)",
            "23 peticiones rápidas desde la misma IP: las primeras 20 pasan y luego se limita",
            [ultima])

    # 8. CORS
    guardar("08_cors", "8. CORS configurado (headers en la respuesta)",
            "Orígenes autorizados: campus.uncp.edu.pe, appmovil.uncp.edu.pe y tecnoMarket",
            [
                peticion("GET", "/api/libros/?page_size=1",
                         origen="https://campus.uncp.edu.pe"),
                peticion("GET", "/api/productos/?page_size=1",
                         origen="https://tecnomarket.pe"),
            ])

    # 9. Autenticación
    jwt = SESION.post(f"{API}/api/auth/jwt/",
                      json={"username": "admin", "password": "admin123"}, timeout=10)
    jwt_cuerpo = bonito({k: enmascarar(v) for k, v in jwt.json().items()}) if jwt.ok else jwt.text
    guardar("09_autenticacion", "9. Autenticación con tokens (DRF y JWT)",
            "TokenAuthentication para API móvil/web y SimpleJWT para aplicaciones nativas",
            [
                peticion("POST", "/api/auth/token/", {"username": "admin",
                                                     "password": "admin123"}),
                {
                    "tipo": "http", "titulo": "POST /api/auth/jwt/", "metodo": "POST",
                    "url": API + "/api/auth/jwt/", "estado": jwt.status_code,
                    "peticion_headers": {"Content-Type": "application/json"},
                    "peticion_body": {"username": "admin", "password": "admin123"},
                    "respuesta_headers": {"Content-Type": "application/json"},
                    "cuerpo": jwt_cuerpo,
                },
                peticion("GET", "/api/usuarios/perfil/", token=token_admin),
            ])

    print("[OK] Evidencias HTML generadas.")


if __name__ == "__main__":
    main()
