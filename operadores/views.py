from django.shortcuts import render, redirect, get_object_or_404 # pyright: ignore[reportMissingModuleSource]
from django.contrib.auth.decorators import login_required # pyright: ignore[reportMissingModuleSource]
from django.contrib import messages # pyright: ignore[reportMissingModuleSource]
from django.db.models import Count # pyright: ignore[reportMissingModuleSource]
from .models import Operador

@login_required
def index(request):
    # Get filter parameter
    cuadrilla_filter = request.GET.get('cuadrilla', '')
    
    # Base queryset
    operadores = Operador.objects.all()
    
    # Apply filter if provided
    if cuadrilla_filter and cuadrilla_filter.isdigit():
        operadores = operadores.filter(cuadrilla=int(cuadrilla_filter))
    
    # Order by nomina
    operadores = operadores.order_by('nomina')
    
    # Calculate dashboard stats - total operadores por cuadrilla
    cuadrilla_stats = Operador.objects.values('cuadrilla').annotate(
        total=Count('id')
    ).order_by('cuadrilla')
    
    # Format stats for template
    stats = {}
    for stat in cuadrilla_stats:
        cuadrilla_num = stat['cuadrilla']
        stats[f'cuadrilla_{cuadrilla_num}'] = stat['total']
    
    # Total general
    total_operadores = Operador.objects.count()
    
    # Handle form actions
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'create':
            # Create new operador
            nomina = request.POST.get('nomina', '').strip()
            nombre_completo = request.POST.get('nombre_completo', '').strip()
            estado = request.POST.get('estado', 'descanso')
            cuadrilla = request.POST.get('cuadrilla', 1)
            
            if nomina and nombre_completo:
                try:
                    Operador.objects.create(
                        nomina=nomina,
                        nombre_completo=nombre_completo,
                        estado=estado,
                        cuadrilla=cuadrilla
                    )
                    messages.success(request, f'Operador {nomina} creado exitosamente.')
                    return redirect('operadores:index')
                except Exception as e:
                    messages.error(request, f'Error al crear operador: {str(e)}')
            else:
                messages.error(request, 'Nómina y Nombre Completo son requeridos.')
                
        elif action == 'edit':
            # Edit existing operador
            operador_id = request.POST.get('operador_id')
            nomina = request.POST.get('nomina', '').strip()
            nombre_completo = request.POST.get('nombre_completo', '').strip()
            estado = request.POST.get('estado', 'descanso')
            cuadrilla = request.POST.get('cuadrilla', 1)
            
            if operador_id and nomina and nombre_completo:
                try:
                    operador = get_object_or_404(Operador, id=operador_id)
                    operador.nomina = nomina
                    operador.nombre_completo = nombre_completo
                    operador.estado = estado
                    operador.cuadrilla = cuadrilla
                    operador.save()
                    messages.success(request, f'Operador {nomina} actualizado exitosamente.')
                    return redirect('operadores:index')
                except Exception as e:
                    messages.error(request, f'Error al actualizar operador: {str(e)}')
            else:
                messages.error(request, 'Todos los campos son requeridos.')
                
        elif action == 'delete':
            # Delete operador
            operador_id = request.POST.get('operador_id')
            if operador_id:
                try:
                    operador = get_object_or_404(Operador, id=operador_id)
                    nomina = operador.nomina
                    operador.delete()
                    messages.success(request, f'Operador {nomina} eliminado exitosamente.')
                    return redirect('operadores:index')
                except Exception as e:
                    messages.error(request, f'Error al eliminar operador: {str(e)}')
    
    # Check if we're in edit mode
    edit_mode = False
    operador_edit = None
    edit_id = request.GET.get('edit')
    if edit_id:
        try:
            operador_edit = Operador.objects.get(id=edit_id)
            edit_mode = True
        except Operador.DoesNotExist:
            pass
    
    context = {
        'operadores': operadores,
        'stats': stats,
        'total_operadores': total_operadores,
        'cuadrilla_filter': cuadrilla_filter,
        'edit_mode': edit_mode,
        'operador_edit': operador_edit,
        'estado_choices': Operador.ESTADO_CHOICES,
        'cuadrilla_choices': Operador.CUADRILLA_CHOICES,
    }
    
    return render(request, 'operadores/index.html', context)
