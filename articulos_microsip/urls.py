from django.urls import path
from . import views

app_name = 'articulos_microsip'

urlpatterns = [
    path('', views.index, name='index'),
]
