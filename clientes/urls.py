from django.urls import path
from . import views

app_name = 'clientes'

urlpatterns = [
    path('', views.index, name='index'),
    path('api/', views.cliente_list, name='cliente_list'),
]
