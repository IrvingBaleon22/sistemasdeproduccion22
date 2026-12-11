from django.urls import path # pyright: ignore[reportMissingModuleSource]
from . import views

app_name = 'moldes'

urlpatterns = [
    path('', views.index, name='index'),
    path('nuevo/', views.nuevo, name='nuevo'),
    path('<int:pk>/editar/', views.editar, name='editar'),
    path('<int:pk>/actualizar/', views.actualizar_rapido, name='actualizar'),
    path('<int:pk>/eliminar/', views.eliminar, name='eliminar'),
]
