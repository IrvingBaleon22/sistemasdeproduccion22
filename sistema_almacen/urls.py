"""
URL configuration for sistema_almacen project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin # type: ignore
from django.urls import path, include # type: ignore
from django.shortcuts import render # type: ignore
from django.contrib.auth.decorators import login_required # type: ignore
from sistema_almacen.views import ProfileUpdateView, usuarios, usuario_editar, usuario_toggle
from sistema_almacen.reportes import index as reportes_index, export_excel, powerbi_data
from sistema_almacen.dashboard_direccion import dashboard_direccion, dashboard_direccion_data, dashboard_direccion_excel


@login_required
def home(request):
    from paros_maquinaria.models import ParoMaquinaria
    from sistema_almacen.operacion import dashboard_context

    ctx = dashboard_context()
    paros_maquinaria = ParoMaquinaria.objects.select_related(
        'pedido_produccion', 'pedido_produccion__clave_pt', 'maquina'
    ).all()[:5]
    ctx.update({
        'paros_maquinaria': paros_maquinaria,
        'maquinas': [x['maquina'] for x in ctx['maquinas_activas'][:5]],
        'maquinas_count': ctx['maquinas_activas_count'],
        'maquinas_inactivas_count': ctx['maquinas_inactivas_count'],
    })
    return render(request, 'sistema_almacen/home.html', ctx)



urlpatterns = [
    path('', home, name='home'),
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),
    path('api/clientes/', include('clientes.urls')),
    path('pedidos_produccion/', include('pedidos_produccion.urls')),
    path('aprovisionamiento_materiales/', include('aprovisionamiento_materiales.urls')),
    path('paros_maquinaria/', include('paros_maquinaria.urls')),
    path('programa_produccion/', include('programa_produccion.urls')),
    path('alta_productos_especificaciones/', include('alta_productos_especificaciones.urls')),
    path('maquinas/', include('maquinas.urls')),
    path('moldes/', include('moldes.urls')),
    path('articulos_microsip/', include('articulos_microsip.urls')),
    path('informes_powerbi/', include('informes_powerbi.urls')),
    path('escrap/', include('escrap.urls')),
    path('asistente/', include('asistente_ia.urls')),
    path('reportes/', reportes_index, name='reportes_index'),
    path('reportes/dashboard/', dashboard_direccion, name='dashboard_direccion'),
    path('reportes/dashboard/data/', dashboard_direccion_data, name='dashboard_direccion_data'),
    path('reportes/dashboard/excel/', dashboard_direccion_excel, name='dashboard_direccion_excel'),
    path('reportes/excel/<str:dataset>/', export_excel, name='export_excel'),
    path('api/powerbi/data/', powerbi_data, name='powerbi_data'),
    path('usuarios/', usuarios, name='usuarios'),
    path('usuarios/<int:user_id>/editar/', usuario_editar, name='usuario_editar'),
    path('usuarios/<int:user_id>/toggle/', usuario_toggle, name='usuario_toggle'),
    path('profile/edit/', ProfileUpdateView.as_view(), name='profile_edit'),
]

