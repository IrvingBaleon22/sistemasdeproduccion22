from django.urls import path # pyright: ignore[reportMissingModuleSource]
from . import views

app_name = 'pedidos_produccion'

urlpatterns = [
    path('', views.index, name='index'),
    path('ajax/articulo/<int:articulo_id>/', views.get_articulo_info, name='get_articulo_info'),
    path('ajax/articulo-clave/', views.get_articulo_por_clave, name='get_articulo_por_clave'),
    path('ajax/especificacion-maquina/', views.get_especificacion_maquina, name='get_especificacion_maquina'),
    path('pdf/<int:pedido_id>/', views.generar_pdf_pedido, name='generar_pdf'),
    path('editar/<int:pedido_id>/', views.editar_pedido, name='editar_pedido'),
    path('ajax/get_pedido/<int:pedido_id>/', views.get_pedido_json, name='get_pedido_json'),
    path('odf-registro-actividad/<int:pedido_id>/', views.imprimir_odf_registro_actividad, name='imprimir_odf_registro_actividad'),
]
