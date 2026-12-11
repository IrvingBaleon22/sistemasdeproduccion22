from django.urls import path
from . import views

app_name = 'programa_produccion'

urlpatterns = [
    path('', views.index, name='index'),
    path('crear/', views.crear_programacion, name='crear'),
    path('guardar/', views.guardar_programacion, name='guardar'),
    path('obtener-pedidos/', views.obtener_pedidos, name='obtener_pedidos'),
    path('actualizar/<int:programacion_id>/', views.actualizar_produccion, name='actualizar'),
    path('eliminar/<int:programacion_id>/', views.eliminar_programacion, name='eliminar'),
    path('actualizar-campo/', views.actualizar_campo, name='actualizar_campo'),
    path('editar/<int:pk>/', views.edit_programacion, name='editar'),
    path('actualizar-programacion/', views.actualizar_programacion, name='actualizar_programacion'),
    path('turnos/<int:pk>/', views.turnos_programacion, name='turnos'),
    path('actualizar-turno/', views.actualizar_turno, name='actualizar_turno'),
    path('registrar-produccion/', views.registrar_produccion, name='registrar_produccion'),
    path('registros-produccion/<int:pk>/', views.registros_produccion, name='registros_produccion'),
    path('eliminar-registro-produccion/<int:registro_id>/', views.eliminar_registro_produccion, name='eliminar_registro_produccion'),

    # Captura de producción + scrap + paros ligados a la programación/ODF
    path('captura/<int:pk>/', views.captura_produccion, name='captura'),
    path('captura/<int:pk>/guardar/', views.captura_guardar, name='captura_guardar'),
    path('captura/<int:pk>/especificacion/', views.captura_especificacion_guardar, name='captura_especificacion'),
    path('captura/<int:pk>/registros/', views.captura_registros, name='captura_registros'),
    path('captura/<int:pk>/eliminar/<int:registro_id>/', views.captura_eliminar, name='captura_eliminar'),
    path('captura/<int:pk>/scrap/', views.scrap_lista, name='scrap_lista'),
    path('captura/<int:pk>/scrap/guardar/', views.scrap_guardar, name='scrap_guardar'),
    path('captura/<int:pk>/scrap/eliminar/<int:scrap_id>/', views.scrap_eliminar, name='scrap_eliminar'),
    path('captura/<int:pk>/paros/', views.paros_lista, name='paros_lista'),
    path('captura/<int:pk>/paros/guardar/', views.paro_guardar, name='paro_guardar'),
    path('captura/<int:pk>/paros/eliminar/<int:paro_id>/', views.paro_eliminar, name='paro_eliminar'),
]
