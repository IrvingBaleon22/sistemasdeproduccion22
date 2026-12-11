from django.contrib import admin # pyright: ignore[reportMissingModuleSource]
from .models import Molde


@admin.register(Molde)
class MoldeAdmin(admin.ModelAdmin):
    list_display = ('clave', 'familia', 'descripcion', 'entradas', 'salidas', 'existencia', 'ubicacion', 'status')
    list_filter = ('familia', 'status', 'ubicacion')
    search_fields = ('clave', 'familia', 'descripcion', 'observaciones')
    ordering = ('familia', 'clave')
