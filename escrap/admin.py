from django.contrib import admin
from .models import Escrap, CodigoScrap

@admin.register(Escrap)
class EscrapAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'categoria', 'cantidad_scrap', 'pedido_produccion', 'maquina', 'fecha']
    list_filter = ['categoria', 'maquina', 'fecha']
    search_fields = ['codigo', 'categoria', 'pedido_produccion__odf', 'pedido_produccion__pedido']



@admin.register(CodigoScrap)
class CodigoScrapAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'descripcion', 'categoria']
    list_filter = ['categoria']
    search_fields = ['codigo', 'descripcion']
