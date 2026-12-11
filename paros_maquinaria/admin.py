from django.contrib import admin # pyright: ignore[reportMissingModuleSource]
from .models import CatalogoParo, ParoMaquinaria


@admin.register(CatalogoParo)
class CatalogoParoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'titulo', 'categoria', 'area', 'activo')
    list_filter = ('categoria', 'area', 'activo')
    search_fields = ('titulo',)


@admin.register(ParoMaquinaria)
class ParoMaquinariaAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'motivo', 'maquina', 'fecha', 'categoria', 'area', 'total')
    list_filter = ('categoria', 'area', 'maquina')
    date_hierarchy = 'fecha'
