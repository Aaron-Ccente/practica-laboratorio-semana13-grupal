"""Pruebas automatizadas del Caso 2 (TecnoMarket Perú)."""
from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Usuario
from common.test_utils import SinThrottlingMixin
from .models import (
    CategoriaProducto, ItemOrden, Orden, Producto, Resena, Vendedor,
)
from .services import checkout, obtener_carrito


class TecnoMarketApiTests(SinThrottlingMixin, APITestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_superuser(
            username="admin", password="Clave12345", tipo="administrador"
        )
        self.cliente = Usuario.objects.create_user(
            username="cliente", password="Clave12345", tipo="cliente"
        )
        self.otro = Usuario.objects.create_user(
            username="otro", password="Clave12345", tipo="cliente"
        )
        self.vendedor_usuario = Usuario.objects.create_user(
            username="vendedor", password="Clave12345", tipo="vendedor"
        )
        self.vendedor = Vendedor.objects.create(
            usuario=self.vendedor_usuario, nombre_tienda="Tienda Test", ruc="20501234567"
        )
        self.categoria = CategoriaProducto.objects.create(
            nombre="Laptops", slug="laptops", descripcion="Portátiles"
        )
        self.productos = [
            Producto.objects.create(
                sku=f"SKU-{i:03d}", nombre=f"Laptop Gaming {i}", marca="Dell",
                categoria=self.categoria, vendedor=self.vendedor,
                precio=Decimal("1000.00") + i * 100, descuento_porcentaje=10,
                stock=10, especificaciones_tecnicas={"ram": "16GB"},
            )
            for i in range(1, 4)
        ]

    def _crear_orden(self, usuario=None):
        carrito = obtener_carrito(usuario or self.cliente)
        from .models import ItemCarrito
        ItemCarrito.objects.create(carrito=carrito, producto=self.productos[0], cantidad=1)
        return checkout(carrito, "Av. Universitaria 123, Huancayo", "culqi")

    def test_listado_productos_campos_calculados_y_filtros(self):
        respuesta = self.client.get("/api/productos/")
        self.assertEqual(respuesta.status_code, 200)
        primero = respuesta.data["results"][0]
        for campo in ("precio_con_descuento", "rating_promedio", "disponible",
                      "categoria", "imagenes", "reseñas_url", "url"):
            self.assertIn(campo, primero)
        detalle = self.client.get(f"/api/productos/{self.productos[0].pk}/")
        self.assertEqual(Decimal(str(detalle.data["precio_con_descuento"])), Decimal("990.00"))
        filtrado = self.client.get("/api/productos/?categoria=laptops&precio_min=1100"
                                   "&precio_max=1200&disponible=true&ordering=-precio")
        self.assertEqual(filtrado.data["count"], 2)
        self.assertEqual(filtrado.data["results"][0]["precio"], "1200.00")
        busqueda = self.client.get("/api/productos/?search=gaming")
        self.assertEqual(busqueda.data["count"], 3)

    def test_permisos_productos(self):
        datos = {
            "sku": "SKU-NEW", "nombre": "Nuevo producto", "marca": "Dell",
            "categoria_id": self.categoria.pk, "precio": "500.00", "stock": 2,
        }
        self.assertEqual(self.client.post("/api/productos/", datos).status_code, 403)
        self.client.force_authenticate(self.cliente)
        self.assertEqual(self.client.post("/api/productos/", datos).status_code, 403)
        self.client.force_authenticate(self.vendedor_usuario)
        creado = self.client.post("/api/productos/", datos)
        self.assertEqual(creado.status_code, 201, creado.data)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(f"/api/productos/{creado.data['id']}/").status_code, 204)

    def test_carrito_agregar_actualizar_eliminar_y_vaciar(self):
        self.client.force_authenticate(self.cliente)
        agregado = self.client.post("/api/carrito/agregar/", {
            "producto_id": self.productos[0].pk, "cantidad": 2,
        })
        self.assertEqual(agregado.status_code, 201)
        self.assertEqual(agregado.data["cantidad_items"], 2)
        self.assertEqual(agregado.data["subtotal"], Decimal("1980.00"))
        actualizado = self.client.post("/api/carrito/actualizar/", {
            "producto_id": self.productos[0].pk, "cantidad": 1,
        })
        self.assertEqual(actualizado.data["cantidad_items"], 1)
        eliminado = self.client.post("/api/carrito/eliminar/", {
            "producto_id": self.productos[0].pk,
        })
        self.assertEqual(eliminado.data["cantidad_items"], 0)
        self.client.post("/api/carrito/agregar/", {
            "producto_id": self.productos[0].pk, "cantidad": 1,
        })
        vacio = self.client.post("/api/carrito/vaciar/")
        self.assertEqual(vacio.data["items"], [])

    def test_checkout_crea_orden_con_snapshot_y_cancela(self):
        self.client.force_authenticate(self.cliente)
        self.client.post("/api/carrito/agregar/", {
            "producto_id": self.productos[0].pk, "cantidad": 2,
        })
        respuesta = self.client.post("/api/carrito/checkout/", {
            "direccion_envio": "Av. Universitaria 123, Huancayo",
            "metodo_pago": "culqi", "cupon_codigo": "BIENVENIDA10",
        })
        self.assertEqual(respuesta.status_code, 400)  # el cupón se crea abajo
        from .models import Cupon
        Cupon.objects.create(codigo="BIENVENIDA10", porcentaje_descuento=10)
        respuesta = self.client.post("/api/carrito/checkout/", {
            "direccion_envio": "Av. Universitaria 123, Huancayo",
            "metodo_pago": "culqi", "cupon_codigo": "BIENVENIDA10",
        })
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(len(respuesta.data["items"]), 1)
        self.assertEqual(Decimal(str(respuesta.data["items"][0]["precio_unitario"])), Decimal("990.00"))
        self.assertEqual(Decimal(str(respuesta.data["items"][0]["subtotal"])), Decimal("1980.00"))
        orden = Orden.objects.get(pk=respuesta.data["id"])
        self.assertEqual(orden.total, Decimal("2102.76"))  # 1980 - 10% + IGV 18%
        self.assertEqual(self.client.get("/api/ordenes/mis-ordenes/").data["count"], 1)
        cancelada = self.client.post(f"/api/ordenes/{orden.pk}/cancelar/")
        self.assertEqual(cancelada.status_code, 200)
        self.productos[0].refresh_from_db()
        self.assertEqual(self.productos[0].stock, 10)

    def test_resena_solo_comprador_verificado(self):
        self.client.force_authenticate(self.otro)
        datos = {
            "producto_id": self.productos[0].pk, "calificacion": 5,
            "titulo": "Muy bueno", "comentario": "Excelente compra",
        }
        self.assertEqual(self.client.post("/api/reseñas/", datos).status_code, 403)
        self._crear_orden()
        self.client.force_authenticate(self.cliente)
        creada = self.client.post("/api/reseñas/", datos)
        self.assertEqual(creada.status_code, 201, creada.data)
        self.assertTrue(creada.data["es_compra_verificada"])
        duplicada = self.client.post("/api/reseñas/", datos)
        self.assertEqual(duplicada.status_code, 400)
        # compra del segundo producto para poder validar el rango de calificación
        from .models import ItemCarrito
        carrito = obtener_carrito(self.cliente)
        ItemCarrito.objects.create(carrito=carrito, producto=self.productos[1], cantidad=1)
        checkout(carrito, "Av. Universitaria 123, Huancayo", "culqi")
        datos["calificacion"] = 6
        datos["producto_id"] = self.productos[1].pk
        self.assertEqual(self.client.post("/api/reseñas/", datos).status_code, 400)

    def test_cambio_estado_genera_numero_de_seguimiento(self):
        orden = self._crear_orden()
        self.client.force_authenticate(self.admin)
        respuesta = self.client.patch(f"/api/ordenes/{orden.pk}/", {"estado": "enviada"})
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        orden.refresh_from_db()
        self.assertTrue(orden.numero_seguimiento.startswith("TM-"))
        self.client.force_authenticate(self.cliente)
        self.assertEqual(
            self.client.patch(f"/api/ordenes/{orden.pk}/", {"estado": "entregada"}).status_code,
            403,
        )

    def test_login_token_y_jwt(self):
        self.assertEqual(
            self.client.post("/api/auth/token/", {"username": "cliente",
                                                   "password": "Clave12345"}).status_code,
            200,
        )
        jwt = self.client.post("/api/auth/jwt/", {"username": "cliente",
                                                  "password": "Clave12345"})
        self.assertEqual(jwt.status_code, 200)
        self.assertIn("access", jwt.data)

    def test_cors_y_detalle_de_producto(self):
        producto = self.productos[0]
        Resena.objects.create(usuario=self.cliente, producto=producto, calificacion=4,
                              titulo="Buena", comentario="Recomendado")
        respuesta = self.client.get(f"/api/productos/{producto.pk}/",
                                    HTTP_ORIGIN="https://tecnomarket.pe")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Access-Control-Allow-Origin"], "https://tecnomarket.pe")
        self.assertEqual(respuesta.data["rating_promedio"], 4.0)
        reseñas = self.client.get(f"/api/productos/{producto.pk}/reseñas/")
        self.assertEqual(reseñas.status_code, 200)
        self.assertEqual(reseñas.data["count"], 1)
