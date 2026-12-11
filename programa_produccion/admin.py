from django.contrib import admin # pyright: ignore[reportMissingModuleSource]
from .models import ProgramacionProduccion, RegistroProduccion

@admin.register(ProgramacionProduccion)
class ProgramacionProduccionAdmin(admin.ModelAdmin):
    list_display = ['pedido', 'maquina', 'odp_bb', 'cavidades', 'ciclo_segundos', 'cantidad_ordenada', 'cantidad_producida', 'progreso', 'estado', 'fecha_inicio']
    list_filter = ['estado', 'maquina', 'fecha_inicio']
    search_fields = ['pedido__pedido', 'odp_bb', 'maquina__nombre']
    readonly_fields = ['avance', 'pendientes', 'progreso', 'dias_totales', 'fecha_capturada', 'fecha_actualizada']
    fieldsets = (
        ('Identificación', {
            'fields': ('pedido', 'odp_bb', 'maquina')
        }),
        ('Producción', {
            'fields': ('cavidades', 'ciclo_segundos', 'cantidad_ordenada', 'cantidad_producida', 'avance')
        }),
        ('Fechas', {
            'fields': ('fecha_pedido_recibo', 'fecha_requerido', 'fecha_inicio', 'fecha_termino')
        }),
        ('Control', {
            'fields': ('estado', 'notas')
        }),
        ('Auto-calculados', {
            'fields': ('pendientes', 'progreso', 'dias_totales', 'fecha_capturada', 'fecha_actualizada'),
            'classes': ('collapse',)
        }),
    )



@admin.register(RegistroProduccion)
class RegistroProduccionAdmin(admin.ModelAdmin):
    list_display = ("programacion", "fecha", "turno", "cantidad", "operador")
    list_filter = ("turno", "fecha")
