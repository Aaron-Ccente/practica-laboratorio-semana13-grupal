from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "nombre_completo", "tipo", "carrera", "is_staff")
    list_filter = ("tipo", "is_staff", "is_superuser")
    fieldsets = UserAdmin.fieldsets + (
        ("Datos de la práctica", {"fields": ("tipo", "carrera", "telefono", "carnet")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Datos de la práctica", {"fields": ("tipo", "carrera", "telefono", "carnet")}),
    )
