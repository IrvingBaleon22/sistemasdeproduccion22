from django.urls import path
from . import views

app_name = 'actividades_fuera_maquina'

urlpatterns = [
    path('', views.index, name='index'),
]
