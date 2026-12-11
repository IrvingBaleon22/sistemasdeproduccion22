from django.contrib import admin # pyright: ignore[reportMissingModuleSource]

# Register your models here.


from .models import ODFHistorialCambio

@admin.register(ODFHistorialCambio)
class ODFHistorialCambioAdmin(admin.ModelAdmin):
    list_display = ("pedido", "usuario", "fecha", "motivo")
    list_filter = ("fecha",)
    search_fields = ("pedido__pedido", "pedido__odf", "usuario__username")
    readonly_fields = ("pedido", "usuario", "fecha", "cambios", "motivo")
