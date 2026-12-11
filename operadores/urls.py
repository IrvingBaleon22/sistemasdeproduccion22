from django.urls import path # pyright: ignore[reportMissingModuleSource]
from . import views

app_name = 'operadores'

urlpatterns = [
    path('', views.index, name='index'),
]
