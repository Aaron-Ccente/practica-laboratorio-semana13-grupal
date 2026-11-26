from django.contrib import admin

from .models import Autor, Categoria, Libro, Prestamo


@admin.register(Autor)
class AutorAdmin(admin.ModelAdmin):
    list_display = ("nombre", "nacionalidad")
    search_fields = ("nombre",)


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ("titulo", "autor", "categoria", "stock", "ubicacion")
    list_filter = ("categoria", "autor")
    search_fields = ("titulo", "isbn", "autor__nombre")


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "libro", "fecha_prestamo", "fecha_devolucion", "estado")
    list_filter = ("estado",)
    search_fields = ("usuario__username", "libro__titulo")
