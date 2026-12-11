from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import Cliente

@login_required
def index(request):
    # Get all clients ordered by name
    clientes = Cliente.objects.all().order_by('nombre')
    
    # Handle form submission for creating new client
    if request.method == 'POST':
        action = request.POST.get('action', 'create')
        
        if action == 'create':
            nombre = request.POST.get('nombre', '').strip()
            clasificacion = request.POST.get('clasificacion', 'C')
            
            if nombre:
                Cliente.objects.create(
                    nombre=nombre,
                    clasificacion=clasificacion
                )
                messages.success(request, f'Cliente "{nombre}" creado correctamente')
                return redirect('clientes:index')
            else:
                messages.error(request, 'El nombre del cliente es obligatorio')
        
        elif action == 'edit':
            cliente_id = request.POST.get('cliente_id')
            nombre = request.POST.get('nombre', '').strip()
            clasificacion = request.POST.get('clasificacion', 'C')
            
            if cliente_id and nombre:
                try:
                    cliente = Cliente.objects.get(id=cliente_id)
                    cliente.nombre = nombre
                    cliente.clasificacion = clasificacion
                    cliente.save()
                    messages.success(request, f'Cliente "{nombre}" actualizado correctamente')
                    return redirect('clientes:index')
                except Cliente.DoesNotExist:
                    messages.error(request, 'Cliente no encontrado')
            else:
                messages.error(request, 'El nombre del cliente es obligatorio')
        
        elif action == 'delete':
            cliente_id = request.POST.get('cliente_id')
            if cliente_id:
                try:
                    cliente = Cliente.objects.get(id=cliente_id)
                    nombre = cliente.nombre
                    cliente.delete()
                    messages.success(request, f'Cliente "{nombre}" eliminado correctamente')
                    return redirect('clientes:index')
                except Cliente.DoesNotExist:
                    messages.error(request, 'Cliente no encontrado')
    
    # Get client to edit if specified
    edit_cliente = None
    edit_id = request.GET.get('edit')
    if edit_id:
        edit_cliente = get_object_or_404(Cliente, id=edit_id)
    
    context = {
        'clientes': clientes,
        'edit_cliente': edit_cliente,
        'clasificacion_choices': Cliente.CLASIFICACION_CHOICES,
    }
    return render(request, 'clientes/index.html', context)

@csrf_exempt
@require_http_methods(["GET"])
@login_required
def cliente_list(request):
    """API endpoint to get all clients"""
    clientes = Cliente.objects.all().order_by('nombre')
    data = [{
        'id': c.id,
        'nombre': c.nombre,
        'clasificacion': c.clasificacion,
    } for c in clientes]
    return JsonResponse(data, safe=False)
