from django.urls import path
from . import views

app_name = 'alta_productos_especificaciones'

urlpatterns = [
    path('', views.index, name='index'),
]
