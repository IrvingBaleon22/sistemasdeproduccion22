from django.urls import path

from . import views

app_name = 'asistente_ia'

urlpatterns = [
    path('consultar/', views.consultar, name='consultar'),
    path('analisis-aprovisionamiento/<int:aprovisionamiento_id>/', views.analisis_aprovisionamiento, name='analisis_aprovisionamiento'),
]
