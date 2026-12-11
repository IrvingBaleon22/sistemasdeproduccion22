from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .models import ArticuloMicrosip
from clientes.models import Cliente

@login_required
def index(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'create':
            clave = request.POST.get('clave')
            descripcion = request.POST.get('descripcion')
            unidad_medida = request.POST.get('unidad_medida')
            grupo = request.POST.get('grupo')
            peso_cantidad_pieza = request.POST.get('peso_cantidad_pieza', 0)
            stock = request.POST.get('stock', 0)
            prioridad = request.POST.get('prioridad', 3)
            cliente_id = request.POST.get('cliente') or None
            
            ArticuloMicrosip.objects.create(
                clave=clave,
                descripcion=descripcion,
                unidad_medida=unidad_medida,
                grupo=grupo,
                peso_cantidad_pieza=peso_cantidad_pieza,
                stock=stock,
                prioridad=prioridad,
                cliente_id=cliente_id
            )
            messages.success(request, 'Artículo creado exitosamente.')
            return redirect('articulos_microsip:index')
            
        elif action == 'edit':
            articulo_id = request.POST.get('articulo_id')
            articulo = get_object_or_404(ArticuloMicrosip, id=articulo_id)
            
            articulo.clave = request.POST.get('clave')
            articulo.descripcion = request.POST.get('descripcion')
            articulo.unidad_medida = request.POST.get('unidad_medida')
            articulo.grupo = request.POST.get('grupo')
            articulo.peso_cantidad_pieza = request.POST.get('peso_cantidad_pieza', 0)
            articulo.stock = request.POST.get('stock', 0)
            articulo.prioridad = request.POST.get('prioridad', 3)
            articulo.cliente_id = request.POST.get('cliente') or None
            articulo.save()
            
            messages.success(request, 'Artículo actualizado exitosamente.')
            return redirect('articulos_microsip:index')
            
        elif action == 'delete':
            articulo_id = request.POST.get('articulo_id')
            articulo = get_object_or_404(ArticuloMicrosip, id=articulo_id)
            articulo.delete()
            messages.success(request, 'Artículo eliminado exitosamente.')
            return redirect('articulos_microsip:index')
    
    articulos = ArticuloMicrosip.objects.all().order_by('clave')
    
    # Get articulo for editing if edit parameter is provided
    edit_articulo = None
    if request.GET.get('edit'):
        edit_articulo = get_object_or_404(ArticuloMicrosip, id=request.GET.get('edit'))
    
    context = {
        'articulos': articulos,
        'edit_articulo': edit_articulo,
        'unidad_medida_choices': ArticuloMicrosip.UNIDAD_MEDIDA_CHOICES,
        'grupo_choices': ArticuloMicrosip.GRUPO_CHOICES,
        'prioridad_choices': ArticuloMicrosip.PRIORIDAD_CHOICES,
        'clientes': Cliente.objects.all().order_by('nombre'),
    }
    return render(request, 'articulos_microsip/index.html', context)
