from django.urls import path
from . import views

app_name = 'escrap'

urlpatterns = [
    path('', views.index, name='index'),
    path('crear/', views.crear_escrap, name='crear'),
    path('eliminar/<int:pk>/', views.eliminar_escrap, name='eliminar'),
    path('codigos/crear/', views.crear_codigo_scrap, name='crear_codigo'),
    path('codigos/eliminar/<int:pk>/', views.eliminar_codigo_scrap, name='eliminar_codigo'),
]

