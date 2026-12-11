from django.urls import path
from . import views

app_name = 'informes_powerbi'

urlpatterns = [
    path('', views.index, name='index'),
    path('excel/<str:dataset>/', __import__('sistema_almacen.reportes', fromlist=['export_excel']).export_excel, name='export_excel'),
]
