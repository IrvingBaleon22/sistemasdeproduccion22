from django.urls import path # pyright: ignore[reportMissingModuleSource]
from . import views

app_name = 'maquinas'

urlpatterns = [
    path('', views.index, name='index'),
]
