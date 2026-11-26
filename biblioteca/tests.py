"""Pruebas automatizadas del Caso 1 (Biblioteca)."""
from datetime import date, timedelta
from unittest.mock import patch

from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Usuario
from common.test_utils import SinThrottlingMixin
from .models import Autor, Categoria, Libro, Prestamo


class BibliotecaApiTests(SinThrottlingMixin, APITestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_superuser(
            username="admin", password="Clave12345", email="admin@uncp.edu.pe",
            tipo="administrador",
        )
        self.bibliotecario = Usuario.objects.create_user(
            username="bibliotecario", password="Clave12345", tipo="bibliotecario"
        )
        self.estudiante = Usuario.objects.create_user(
            username="estudiante", password="Clave12345", tipo="estudiante",
            email="estudiante@uncp.edu.pe", carrera="Ingeniería de Sistemas",
        )
        self.autor = Autor.objects.create(nombre="Donald Knuth", nacionalidad="Estadounidense")
        self.categoria = Categoria.objects.create(nombre="Ingeniería", slug="ingenieria")
        self.libros = [
            Libro.objects.create(
                isbn=f"978{1000000000 + i:010d}", titulo=f"Algoritmos volumen {i}",
                autor=self.autor, editorial="Pearson", anio=2020 + i,
                categoria=self.categoria, stock=3, estante="A1", piso=1,
            )
            for i in range(3)
        ]

    def test_listado_publico_paginado_y_campos_avanzados(self):
        respuesta = self.client.get("/api/libros/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("results", respuesta.data)
        primero = respuesta.data["results"][0]
        for campo in ("url", "autor", "disponible", "ubicacion"):
            self.assertIn(campo, primero)
        self.assertEqual(primero["autor"]["nombre"], "Donald Knuth")
        self.assertTrue(primero["disponible"])

    def test_filtro_categoria_disponibilidad_busqueda_y_orden(self):
        respuesta = self.client.get(
            "/api/libros/?categoria=ingenieria&disponible=true"
            "&search=algoritmos&ordering=-anio"
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data["count"], 3)
        anios = [item["anio"] for item in respuesta.data["results"]]
        self.assertEqual(anios, sorted(anios, reverse=True))

    def test_filtro_rango_anio(self):
        respuesta = self.client.get("/api/libros/?anio__gte=2022")
        self.assertEqual(respuesta.data["count"], 1)

    def test_permisos_creacion_libro(self):
        datos = {
            "isbn": "9781234567897", "titulo": "Nuevo libro", "autor_id": self.autor.pk,
            "editorial": "Springer", "anio": 2026, "categoria_id": self.categoria.pk,
            "stock": 4, "estante": "B2", "piso": 2,
        }
        self.client.force_authenticate(self.estudiante)
        self.assertEqual(self.client.post("/api/libros/", datos).status_code, 403)
        self.client.force_authenticate(self.bibliotecario)
        self.assertEqual(self.client.post("/api/libros/", datos).status_code, 201)
        self.client.force_authenticate(self.admin)
        respuesta = self.client.delete("/api/libros/1/")
        self.assertEqual(respuesta.status_code, 204)

    def test_prestamo_descuenta_stock_y_devolucion_lo_restaura(self):
        self.client.force_authenticate(self.bibliotecario)
        libro = self.libros[0]
        respuesta = self.client.post("/api/prestamos/", {
            "usuario_id": self.estudiante.pk, "libro_id": libro.pk,
            "fecha_devolucion": (date.today() + timedelta(days=10)).isoformat(),
        })
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        libro.refresh_from_db()
        self.assertEqual(libro.stock, 2)
        self.assertIn("dias_restantes", respuesta.data)
        prestamo_id = respuesta.data["id"]
        respuesta = self.client.post(f"/api/prestamos/{prestamo_id}/devolver/")
        self.assertEqual(respuesta.status_code, 200)
        libro.refresh_from_db()
        self.assertEqual(libro.stock, 3)

    def test_limite_de_cinco_prestamos_activos(self):
        libro = self.libros[0]
        for _ in range(5):
            Prestamo.objects.create(
                usuario=self.estudiante, libro=libro,
                fecha_devolucion=date.today() + timedelta(days=10),
            )
        self.client.force_authenticate(self.bibliotecario)
        respuesta = self.client.post("/api/prestamos/", {
            "usuario_id": self.estudiante.pk, "libro_id": libro.pk,
            "fecha_devolucion": (date.today() + timedelta(days=10)).isoformat(),
        })
        self.assertIn(respuesta.status_code, (status.HTTP_400_BAD_REQUEST,
                                              status.HTTP_403_FORBIDDEN))

    def test_prestamo_sin_stock_es_rechazado(self):
        libro = self.libros[0]
        libro.stock = 0
        libro.save()
        self.client.force_authenticate(self.bibliotecario)
        respuesta = self.client.post("/api/prestamos/", {
            "usuario_id": self.estudiante.pk, "libro_id": libro.pk,
            "fecha_devolucion": (date.today() + timedelta(days=10)).isoformat(),
        })
        self.assertEqual(respuesta.status_code, 400)

    def test_perfil_privado_y_listado_solo_admin(self):
        self.assertEqual(self.client.get("/api/usuarios/perfil/").status_code, 403)
        self.client.force_authenticate(self.estudiante)
        perfil = self.client.get("/api/usuarios/perfil/")
        self.assertEqual(perfil.status_code, 200)
        self.assertIn("email", perfil.data)
        self.assertIn("prestamos_activos", perfil.data)
        self.assertEqual(self.client.get("/api/usuarios/").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/usuarios/").status_code, 200)

    def test_endpoint_vencidos_y_multa(self):
        vencido = Prestamo.objects.create(
            usuario=self.estudiante, libro=self.libros[0],
            fecha_devolucion=date.today() - timedelta(days=3),
        )
        vencido.estado = "vencido"
        vencido.save()
        self.client.force_authenticate(self.bibliotecario)
        respuesta = self.client.get("/api/prestamos/vencidos/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertGreaterEqual(respuesta.data["count"], 1)
        self.assertEqual(respuesta.data["results"][0]["multa"], "S/ 6.00")

    def test_cors_y_documentacion(self):
        respuesta = self.client.get("/api/libros/", HTTP_ORIGIN="https://campus.uncp.edu.pe")
        self.assertEqual(respuesta["Access-Control-Allow-Origin"], "https://campus.uncp.edu.pe")
        self.assertEqual(self.client.get("/api/schema/").status_code, 200)
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)

    def test_throttling_devuelve_429(self):
        cache.clear()
        with patch("common.throttles.ThrottleConRegistro.get_rate", return_value="2/min"):
            codigos = [self.client.get("/api/libros/").status_code for _ in range(3)]
        self.assertEqual(codigos[:2], [200, 200])
        self.assertEqual(codigos[2], status.HTTP_429_TOO_MANY_REQUESTS)
