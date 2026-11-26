"""Población automática de datos de prueba para ambos casos de la práctica.

Uso:  python scripts/populate_data.py
El script es idempotente: elimina los datos anteriores de las apps de la práctica
y los regenera con semilla fija para que las evidencias sean reproducibles.
"""
import os
import random
import sys
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "api_proyecto.settings")

import django  # noqa: E402

django.setup()

from accounts.models import Usuario  # noqa: E402
from biblioteca.models import Autor, Categoria, Libro, Prestamo  # noqa: E402
from tecnomarket.models import (  # noqa: E402
    CategoriaProducto, Cupon, ImagenProducto, ItemCarrito, ItemOrden, Orden,
    Producto, Resena, Vendedor,
)
from tecnomarket.services import aplicar_estado, checkout, obtener_carrito  # noqa: E402

ALEATORIO = random.Random(13)
CLAVE = "Clave12345"


def limpiar():
    Resena.objects.all().delete()
    ItemOrden.objects.all().delete()
    Orden.objects.all().delete()
    ItemCarrito.objects.all().delete()
    ImagenProducto.objects.all().delete()
    Producto.objects.all().delete()
    Vendedor.objects.all().delete()
    CategoriaProducto.objects.all().delete()
    Cupon.objects.all().delete()
    Prestamo.objects.all().delete()
    Libro.objects.all().delete()
    Autor.objects.all().delete()
    Categoria.objects.all().delete()
    Usuario.objects.all().delete()
    print("[i] Datos anteriores eliminados.")


def crear_usuario(username, nombre, apellido, tipo, **extra):
    usuario = Usuario(
        username=username, first_name=nombre, last_name=apellido, tipo=tipo,
        email=f"{username}@uncp.edu.pe", **extra,
    )
    usuario.set_password(CLAVE)
    usuario.save()
    return usuario


def crear_usuarios():
    admin = Usuario.objects.create_superuser(
        username="admin", password="admin123", email="admin@uncp.edu.pe",
        first_name="Ana", last_name="Administradora", tipo="administrador",
    )
    bibliotecario = crear_usuario("bibliotecario", "Betty", "Rojas", "bibliotecario")
    biblioteca = [
        crear_usuario(f"estudiante{i:02d}", "Estudiante", f"UNCP {i:02d}", "estudiante",
                      carrera=ALEATORIO.choice(["Ingeniería de Sistemas", "Derecho",
                                                 "Ingeniería Civil", "Economía"]),
                      carnet=f"LIB-{i:04d}", telefono=f"98765{i:04d}")
        for i in range(1, 9)
    ]
    biblioteca += [
        crear_usuario(f"docente{i:02d}", "Docente", f"Investigador {i}", "docente",
                      carrera="Ingeniería de Sistemas", carnet=f"DOC-{i:04d}")
        for i in range(1, 3)
    ]
    clientes = [
        crear_usuario(f"cliente{i:02d}", "Cliente", f"TecnoMarket {i:02d}", "cliente",
                      telefono=f"94400{i:04d}")
        for i in range(1, 25)
    ]
    vendedores = []
    for i, tienda in enumerate(["Dell Perú Store", "Gaming Shop", "Tecno Componentes"], 1):
        usuario = crear_usuario(f"vendedor{i}", "Vendedor", f"Tienda {i}", "vendedor")
        vendedores.append(Vendedor.objects.create(
            usuario=usuario, nombre_tienda=tienda, ruc=f"2050{i:08d}"
        ))
    print(f"[i] Usuarios: 1 admin, 1 bibliotecario, {len(biblioteca)} biblioteca, "
          f"{len(clientes)} clientes, {len(vendedores)} vendedores.")
    return admin, bibliotecario, biblioteca, clientes, vendedores


def crear_biblioteca(usuarios_biblioteca):
    autores = [
        ("Donald Knuth", "Estadounidense", "Pionero del análisis de algoritmos."),
        ("Alan Turing", "Británico", "Fundador de la computación teórica."),
        ("Barbara Liskov", "Estadounidense", "Contribuciones a lenguajes y sistemas."),
        ("Gabriel García Márquez", "Colombiano", "Premio Nobel de Literatura."),
        ("Mario Vargas Llosa", "Peruano", "Premio Nobel de Literatura."),
        ("Jorge Luis Borges", "Argentino", "Escritor y filósofo."),
        ("Stephen Hawking", "Británico", "Físico teórico y cosmólogo."),
        ("Grace Hopper", "Estadounidense", "Desarrolladora del primer compilador."),
    ]
    autores = [Autor.objects.create(nombre=n, nacionalidad=nac, biografia=bio)
               for n, nac, bio in autores]
    categorias_datos = [
        ("Ingeniería", "ingenieria"), ("Ciencia de Datos", "ciencia-datos"),
        ("Matemáticas", "matematicas"), ("Física", "fisica"),
        ("Lenguas", "lenguas"), ("Historia", "historia"),
    ]
    categorias = [Categoria.objects.create(nombre=n, slug=s) for n, s in categorias_datos]
    titulos = [
        "El arte de programar computadoras", "Algoritmos y estructuras de datos",
        "Cálculo avanzado", "Introducción a la física moderna",
        "Cien años de soledad", "La ciudad y los perros",
        "Ficciones", "Breve historia del tiempo",
        "Sistemas operativos modernos", "Bases de datos relacionales",
        "Aprendizaje automático aplicado", "Diseño de APIs RESTful",
        "Redes de computadoras", "Ingeniería de software",
        "Estadística para ciencia de datos", "Álgebra lineal",
    ]
    editoriales = ["Pearson", "McGraw Hill", "Springer", "Addison Wesley", "Planeta", "Debate"]
    libros = []
    for i in range(60):
        categoria = categorias[i % len(categorias)]
        libros.append(Libro.objects.create(
            isbn=f"978{1000000000 + i:010d}",
            titulo=f"{titulos[i % len(titulos)]} - Vol. {i // len(titulos) + 1}",
            autor=autores[i % len(autores)],
            editorial=editoriales[i % len(editoriales)],
            anio=ALEATORIO.randint(1995, 2025),
            categoria=categoria,
            stock=0 if i % 11 == 0 else ALEATORIO.randint(1, 8),
            estante=f"{ALEATORIO.choice('ABCDEF')}{ALEATORIO.randint(1, 9):02d}",
            piso=ALEATORIO.randint(1, 4),
        ))

    prestamos = []
    hoy = date.today()
    for i in range(36):
        libro = ALEATORIO.choice([item for item in libros if item.stock > 0])
        usuario = usuarios_biblioteca[i % len(usuarios_biblioteca)]
        tipo = "devuelto" if i % 3 == 0 else ("vencido" if i % 5 == 0 else "activo")
        fecha_prestamo = hoy - timedelta(days=ALEATORIO.randint(5, 40))
        fecha_devolucion = fecha_prestamo + timedelta(days=15)
        prestamo = Prestamo.objects.create(
            usuario=usuario, libro=libro, fecha_prestamo=fecha_prestamo,
            fecha_devolucion=fecha_devolucion,
        )
        if tipo == "devuelto":
            prestamo.estado = "devuelto"
            prestamo.fecha_devolucion_real = fecha_devolucion
            prestamo.save()
        else:
            if tipo == "vencido":
                prestamo.estado = "vencido"
                prestamo.save()
            libro.stock -= 1
            libro.save(update_fields=["stock"])
        prestamos.append(prestamo)
    print(f"[i] Biblioteca: {len(autores)} autores, {len(categorias)} categorías, "
          f"{len(libros)} libros, {len(prestamos)} préstamos.")
    return libros


def crear_tecnomarket(clientes, vendedores):
    nombres_categorias = [
        ("Laptops", "laptops"), ("Smartphones", "smartphones"),
        ("Componentes", "componentes"), ("Accesorios", "accesorios"),
        ("Monitores", "monitores"), ("Audio", "audio"),
        ("Redes", "redes"), ("Almacenamiento", "almacenamiento"),
    ]
    categorias = [CategoriaProducto.objects.create(
        nombre=n, slug=s, descripcion=f"Productos de {n.lower()}",
        imagen=f"https://cdn.tecnomarket.pe/categorias/{s}.jpg",
    ) for n, s in nombres_categorias]
    modelos = [
        ("Laptop", "Inspiron 15 i7"), ("Smartphone", "Galaxy S24"),
        ("Tarjeta gráfica", "RTX 4060"), ("Teclado mecánico", "Redragon Kumara"),
        ("Monitor", "LG UltraGear 27"), ("Audífonos", "Sony WH-1000XM5"),
        ("Router", "TP-Link AX3000"), ("SSD", "Kingston NV2 1TB"),
    ]
    marcas = ["Dell", "Samsung", "ASUS", "Logitech", "LG", "Sony", "TP-Link", "Kingston"]
    productos = []
    for i in range(120):
        indice = i % len(modelos)
        categoria = categorias[indice]
        productos.append(Producto.objects.create(
            sku=f"TM-{categoria.slug[:3].upper()}-{i + 1:04d}",
            nombre=f"{modelos[indice][0]} {modelos[indice][1]} - Edición {i // 8 + 1}",
            descripcion=f"{modelos[indice][0]} de alto rendimiento con garantía oficial.",
            marca=marcas[indice], categoria=categoria,
            vendedor=vendedores[i % len(vendedores)],
            precio=ALEATORIO.randint(49, 5999) + 0.99,
            descuento_porcentaje=ALEATORIO.choice([0, 0, 5, 10, 15]),
            stock=0 if i % 17 == 0 else ALEATORIO.randint(8, 40),
            especificaciones_tecnicas={
                "garantia": "12 meses", "origen": "Perú",
                "peso_kg": round(ALEATORIO.uniform(0.3, 3.5), 2),
            },
        ))
        ImagenProducto.objects.create(
            producto=productos[-1],
            imagen=f"https://cdn.tecnomarket.pe/productos/{i + 1:04d}-1.jpg",
            texto_alternativo=productos[-1].nombre,
        )
    Cupon.objects.create(codigo="BIENVENIDA10", porcentaje_descuento=10, activo=True)
    Cupon.objects.create(codigo="CYBER20", porcentaje_descuento=20, activo=True)

    comprados = []
    estados = ["pendiente", "pagada", "enviada", "entregada"]
    for i in range(55):
        cliente = clientes[i % len(clientes)]
        carrito = obtener_carrito(cliente)
        elegidos = ALEATORIO.sample(
            [p for p in productos if p.stock > 3], ALEATORIO.randint(2, 3)
        )
        for producto in elegidos:
            ItemCarrito.objects.create(
                carrito=carrito, producto=producto,
                cantidad=ALEATORIO.randint(1, 2),
            )
            producto.refresh_from_db()
        orden = checkout(
            carrito,
            direccion_envio=f"Av. Universitaria {100 + i}, Huancayo",
            metodo_pago=ALEATORIO.choice(["culqi", "mercadopago", "niubiz"]),
            codigo_cupon="BIENVENIDA10" if i % 7 == 0 else None,
        )
        if i % 4 != 0:
            aplicar_estado(orden, ALEATORIO.choice(estados[1:]))
        comprados.extend((cliente, item.producto) for item in orden.items.all())

    ALEATORIO.shuffle(comprados)
    titulos = ["Excelente producto", "Muy buena calidad", "Cumplió mis expectativas",
               "Recomendado", "Buena relación precio/calidad"]
    comentarios = [
        "Llegó antes de lo previsto y funciona perfectamente.",
        "Muy buen rendimiento, coincide con la descripción.",
        "El embalaje fue seguro y el producto es original.",
        "Buena atención del vendedor, volvería a comprar.",
    ]
    reseñas_creadas = 0
    pares_usados = set()
    for cliente, producto in comprados:
        if reseñas_creadas >= 110:
            break
        clave = (cliente.pk, producto.pk)
        if clave in pares_usados:
            continue
        pares_usados.add(clave)
        Resena.objects.create(
            usuario=cliente, producto=producto,
            calificacion=ALEATORIO.randint(3, 5),
            titulo=ALEATORIO.choice(titulos),
            comentario=ALEATORIO.choice(comentarios),
        )
        reseñas_creadas += 1
    print(f"[i] TecnoMarket: {len(categorias)} categorías, {len(productos)} productos, "
          f"{len(clientes)} clientes, {Orden.objects.count()} órdenes, "
          f"{Resena.objects.count()} reseñas.")


def main():
    limpiar()
    admin, bibliotecario, biblioteca, clientes, vendedores = crear_usuarios()
    crear_biblioteca(biblioteca)
    crear_tecnomarket(clientes, vendedores)
    print("\n[OK] Poblacion completada.")
    print("    Cuentas de prueba (contraseña de clientes/estudiantes: Clave12345):")
    print("      admin / admin123  (administrador)")
    print("      bibliotecario / Clave12345")
    print("      estudiante01 / Clave12345")
    print("      cliente01 / Clave12345")
    print("      vendedor1 / Clave12345")


if __name__ == "__main__":
    main()
