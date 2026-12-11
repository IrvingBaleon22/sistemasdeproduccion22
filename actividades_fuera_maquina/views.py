from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import ActividadFueraMaquina

@login_required
def index(request):
    # Handle CRUD operations
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'create':
            try:
                fecha = request.POST.get('fecha')
                hasta = request.POST.get('hasta') or None
                descripcion_actividad = request.POST.get('descripcion_actividad')
                cuadrilla = int(request.POST.get('cuadrilla', 1))
                horas = int(request.POST.get('horas', 0))
                minutos = int(request.POST.get('minutos', 0))
                notas = request.POST.get('notas', '')
                
                ActividadFueraMaquina.objects.create(
                    fecha=fecha,
                    hasta=hasta,
                    descripcion_actividad=descripcion_actividad,
                    cuadrilla=cuadrilla,
                    horas=horas,
                    minutos=minutos,
                    notas=notas
                )
                messages.success(request, 'Actividad registrada exitosamente.')
            except Exception as e:
                messages.error(request, f'Error al registrar actividad: {str(e)}')
            return redirect('actividades_fuera_maquina:index')
        
        elif action == 'edit':
            actividad_id = request.POST.get('actividad_id')
            if actividad_id:
                try:
                    actividad = get_object_or_404(ActividadFueraMaquina, id=actividad_id)
                    actividad.fecha = request.POST.get('fecha')
                    actividad.hasta = request.POST.get('hasta') or None
                    actividad.descripcion_actividad = request.POST.get('descripcion_actividad')
                    actividad.cuadrilla = int(request.POST.get('cuadrilla', 1))
                    actividad.horas = int(request.POST.get('horas', 0))
                    actividad.minutos = int(request.POST.get('minutos', 0))
                    actividad.notas = request.POST.get('notas', '')
                    actividad.save()
                    messages.success(request, 'Actividad actualizada exitosamente.')
                except Exception as e:
                    messages.error(request, f'Error al actualizar actividad: {str(e)}')
            return redirect('actividades_fuera_maquina:index')
        
        elif action == 'delete':
            actividad_id = request.POST.get('actividad_id')
            if actividad_id:
                try:
                    actividad = get_object_or_404(ActividadFueraMaquina, id=actividad_id)
                    actividad.delete()
                    messages.success(request, 'Actividad eliminada exitosamente.')
                except Exception as e:
                    messages.error(request, f'Error al eliminar actividad: {str(e)}')
            return redirect('actividades_fuera_maquina:index')
    
    # Get all activities
    actividades = ActividadFueraMaquina.objects.all()
    
    # Check edit mode
    edit_actividad = None
    edit_id = request.GET.get('edit')
    if edit_id:
        edit_actividad = get_object_or_404(ActividadFueraMaquina, id=edit_id)
    
    context = {
        'actividades': actividades,
        'edit_actividad': edit_actividad,
        'actividad_choices': ActividadFueraMaquina.ACTIVIDAD_CHOICES,
        'cuadrilla_choices': ActividadFueraMaquina.CUADRILLA_CHOICES,
    }
    
    return render(request, 'actividades_fuera_maquina/index.html', context)
