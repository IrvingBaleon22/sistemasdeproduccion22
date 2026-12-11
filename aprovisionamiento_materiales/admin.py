from django.contrib import admin # pyright: ignore[reportMissingModuleSource]
from .models import AprovisionamientoMateriales, MaterialAprovisionado, LogAprovisionamiento, LoteExistencia, ConsumoLote, RequerimientoMaterialPT, MaterialLoteAsignado


@admin.register(AprovisionamientoMateriales)
class AprovisionamientoMaterialesAdmin(admin.ModelAdmin):
    list_display = ('id', 'pedido', 'articulo', 'cantidad_produccion', 'kilos_requeridos', 'estado', 'completo', 'fecha_creacion')
    list_filter = ('estado', 'completo', 'año')
    search_fields = ('pedido__pedido', 'articulo__clave', 'articulo__descripcion')
    date_hierarchy = 'fecha_creacion'


@admin.register(MaterialAprovisionado)
class MaterialAprovisionadoAdmin(admin.ModelAdmin):
    list_display = ('id', 'aprovisionamiento', 'articulo', 'porcentaje', 'cantidad_requerida', 'cantidad_aprovisonada')
    search_fields = ('articulo__clave', 'articulo__descripcion')


@admin.register(LogAprovisionamiento)
class LogAprovisionamientoAdmin(admin.ModelAdmin):
    list_display = ('id', 'accion', 'descripcion', 'usuario', 'fecha')
    list_filter = ('accion', 'fecha')
    date_hierarchy = 'fecha'



@admin.register(LoteExistencia)
class LoteExistenciaAdmin(admin.ModelAdmin):
    list_display = ('articulo', 'numero_lote', 'existencia', 'fecha_caducidad', 'almacen', 'fecha_ingreso')
    list_filter = ('almacen',)
    search_fields = ('articulo__clave', 'articulo__descripcion', 'numero_lote')
    ordering = ('fecha_ingreso', 'id')


@admin.register(ConsumoLote)
class ConsumoLoteAdmin(admin.ModelAdmin):
    list_display = ('material', 'lote', 'cantidad', 'fecha')
    search_fields = ('lote__numero_lote', 'lote__articulo__clave')
    ordering = ('-fecha',)


@admin.register(RequerimientoMaterialPT)
class RequerimientoMaterialPTAdmin(admin.ModelAdmin):
    list_display = ('id', 'clave_pt', 'cliente', 'material_tipo', 'clave_material', 'opcion', 'activo')
    list_filter = ('material_tipo', 'activo', 'cliente')
    search_fields = ('clave_pt__clave', 'clave_pt__descripcion', 'cliente__nombre', 'clave_material__clave', 'clave_material__descripcion', 'descripcion_material')
    list_select_related = ('clave_pt', 'cliente', 'clave_material')


@admin.register(MaterialLoteAsignado)
class MaterialLoteAsignadoAdmin(admin.ModelAdmin):
    list_display = ('material', 'numero_lote', 'cantidad')
    search_fields = ('numero_lote', 'material__articulo__clave')
