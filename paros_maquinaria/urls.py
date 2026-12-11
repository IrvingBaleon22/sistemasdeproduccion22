from django.urls import path # pyright: ignore[reportMissingModuleSource]
from . import views

app_name = 'paros_maquinaria'

urlpatterns = [
    path('', views.index, name='index'),
    path('validar-odt/', views.validar_odt, name='validar_odt'),
    path('activar/<int:paro_id>/', views.activar_maquina, name='activar_maquina'),
]
