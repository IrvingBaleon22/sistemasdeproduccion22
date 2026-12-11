from django.contrib import admin
from .models import ProductoPT, EspecificacionPT

@admin.register(ProductoPT)
class ProductoPTAdmin(admin.ModelAdmin):
    list_display = ("clave", "descripcion", "unidad_medida")
    search_fields = ("clave", "descripcion")

@admin.register(EspecificacionPT)
class EspecificacionPTAdmin(admin.ModelAdmin):
    list_display = ("clave", "descripcion", "maquina", "color", "peso", "peso_pieza", "estado")
    list_filter = ("estado", "tipo_mp", "maquina", "linea")
    search_fields = ("clave", "descripcion", "maquina", "color", "nombre_mp")
