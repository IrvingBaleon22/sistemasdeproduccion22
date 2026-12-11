from django.urls import path # pyright: ignore[reportMissingModuleSource]
from . import views

app_name = 'aprovisionamiento_materiales'

urlpatterns = [
    path('', views.index, name='index'),
    path('buscar-articulos/', views.buscar_articulos, name='buscar_articulos'),
    path('articulo/<int:articulo_id>/', views.obtener_info_articulo, name='obtener_articulo'),
    path('pedido/<int:pedido_id>/', views.obtener_pedido, name='obtener_pedido'),
    path('materiales-pedido/<int:pedido_id>/', views.obtener_materiales_pedido, name='obtener_materiales_pedido'),
    path('elegir-especificacion/<int:pedido_id>/', views.elegir_especificacion_pedido, name='elegir_especificacion_pedido'),
    path('guardar/', views.guardar_aprovisonamiento, name='guardar'),
    path('liberar/<int:aprovisionamiento_id>/', views.liberar_aprovisionamiento, name='liberar'),
    path('devolver/<int:aprovisionamiento_id>/', views.devolver_materiales, name='devolver'),
    path('eliminar/<int:aprovisionamiento_id>/', views.eliminar_aprovisonamiento, name='eliminar'),
    path('logs/', views.ver_logs, name='logs'),
    path('imprimir/<int:aprovisionamiento_id>/', views.imprimir_aprovisionamiento, name='imprimir'),
    path('editar-odf/<int:aprovisionamiento_id>/', views.editar_datos_odf, name='editar_odf'),
    path('formato-control/<int:aprovisionamiento_id>/', views.formato_control_produccion, name='formato_control'),
    path('formato-arranque/<int:aprovisionamiento_id>/', views.formato_hoja_arranque, name='formato_arranque'),
    path('it-pr-05/', views.it_pr_05, name='it_pr_05'),
    path('detalle/<int:aprovisionamiento_id>/', views.obtener_aprovisionamiento, name='detalle'),
    path('documentos/<int:aprovisionamiento_id>/', views.documentos_completos, name='documentos_completos'),
    path('registro-consumo/', views.registro_consumo, name='registro_consumo'),
    path('registro-consumo-api/', views.registro_consumo_api, name='registro_consumo_api'),
    path('existencias/', views.existencias, name='existencias'),
    path('existencias-api/', views.existencias_api, name='existencias_api'),
    path('cargar-existencias/', views.cargar_existencias, name='cargar_existencias'),
    path('sincronizar-articulos/', views.sincronizar_articulos_lotes, name='sincronizar_articulos'),
    path('limpiar-lotes/', views.limpiar_lotes, name='limpiar_lotes'),
]

