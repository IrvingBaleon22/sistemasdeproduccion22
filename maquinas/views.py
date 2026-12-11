from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils.dateparse import parse_date

from .models import Maquina


def _nombre_duplicado(nombre, excluir_id=None):
    qs = Maquina.objects.filter(nombre__iexact=nombre)
    if excluir_id:
        qs = qs.exclude(pk=excluir_id)
    return qs.exists()


def _renombrar_en_especificaciones(nombre_anterior, nombre_nuevo):
    """Las especificaciones PT guardan la máquina como texto; se actualizan al renombrar
    para que el pedido siga encontrando sus especificaciones por máquina."""
    from alta_productos_especificaciones.models import EspecificacionPT
    return EspecificacionPT.objects.filter(maquina__iexact=nombre_anterior).update(maquina=nombre_nuevo)


@login_required
def index(request):
    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'delete' and request.POST.get('maquina_id'):
            maquina_id = request.POST.get('maquina_id')
            try:
                maquina = Maquina.objects.get(id=maquina_id)
                maquina.delete()
                messages.success(request, 'Máquina eliminada correctamente')
            except Maquina.DoesNotExist:
                messages.error(request, 'Máquina no encontrada')
            return redirect('maquinas:index')

        # ---- Editar una máquina ----
        if action == 'edit':
            maquina = Maquina.objects.filter(pk=request.POST.get('maquina_id') or 0).first()
            if maquina is None:
                messages.error(request, 'Máquina no encontrada')
                return redirect('maquinas:index')

            nombre = (request.POST.get('nombre') or '').strip()
            tecnologia = (request.POST.get('tecnologia') or '').strip()
            tipo = (request.POST.get('tipo') or '').strip()
            if not nombre or not tecnologia or not tipo:
                messages.error(request, 'Nombre, tecnología y tipo son obligatorios.')
                return redirect('maquinas:index')
            if _nombre_duplicado(nombre, excluir_id=maquina.pk):
                messages.error(request, f'Ya existe otra máquina llamada {nombre}.')
                return redirect('maquinas:index')
            try:
                operadores = int(request.POST.get('operadores_std') or 1)
                if operadores < 1:
                    raise ValueError
            except ValueError:
                messages.error(request, 'Operadores STD debe ser un número entero mayor o igual a 1.')
                return redirect('maquinas:index')
            trabajo_txt = (request.POST.get('trabajo_hasta') or '').strip()
            trabajo_hasta = parse_date(trabajo_txt) if trabajo_txt else None
            if trabajo_txt and trabajo_hasta is None:
                messages.error(request, 'La fecha de "Trabajo hasta" no es válida.')
                return redirect('maquinas:index')

            with transaction.atomic():
                nombre_anterior = maquina.nombre
                maquina.nombre = nombre
                maquina.tecnologia = tecnologia
                maquina.tipo = tipo
                maquina.operadores_std = operadores
                maquina.trabajo_hasta = trabajo_hasta
                maquina.save()
                actualizadas = 0
                if nombre_anterior != nombre:
                    actualizadas = _renombrar_en_especificaciones(nombre_anterior, nombre)
            texto = f'Máquina {nombre} actualizada correctamente.'
            if actualizadas:
                texto += f' Se actualizó el nombre en {actualizadas} especificación(es) PT.'
            messages.success(request, texto)
            return redirect('maquinas:index')

        # ---- Modificar varias máquinas a la vez ----
        if action == 'bulk_edit':
            ids = [i for i in request.POST.getlist('ids') if i.isdigit()]
            if not ids:
                messages.warning(request, 'Selecciona al menos una máquina para modificar.')
                return redirect('maquinas:index')

            cambios = {}
            tecnologia = (request.POST.get('bulk_tecnologia') or '').strip()
            tipo = (request.POST.get('bulk_tipo') or '').strip()
            if tecnologia:
                cambios['tecnologia'] = tecnologia
            if tipo:
                cambios['tipo'] = tipo
            operadores_txt = (request.POST.get('bulk_operadores_std') or '').strip()
            if operadores_txt:
                try:
                    operadores = int(operadores_txt)
                    if operadores < 1:
                        raise ValueError
                except ValueError:
                    messages.error(request, 'Operadores STD debe ser un número entero mayor o igual a 1. No se modificó nada.')
                    return redirect('maquinas:index')
                cambios['operadores_std'] = operadores
            trabajo_txt = (request.POST.get('bulk_trabajo_hasta') or '').strip()
            if request.POST.get('bulk_borrar_trabajo_hasta'):
                cambios['trabajo_hasta'] = None
            elif trabajo_txt:
                fecha = parse_date(trabajo_txt)
                if fecha is None:
                    messages.error(request, 'La fecha de "Trabajo hasta" no es válida. No se modificó nada.')
                    return redirect('maquinas:index')
                cambios['trabajo_hasta'] = fecha

            if not cambios:
                messages.warning(request, 'No llenaste ningún campo: no hay nada que modificar.')
                return redirect('maquinas:index')

            with transaction.atomic():
                total = Maquina.objects.filter(id__in=ids).update(**cambios)
            messages.success(request, f'{total} máquina(s) modificada(s): {len(cambios)} campo(s) actualizado(s).')
            return redirect('maquinas:index')

        # ---- Crear nueva ----
        nombre = (request.POST.get('nombre') or '').strip()
        tecnologia = (request.POST.get('tecnologia') or '').strip()
        tipo = (request.POST.get('tipo') or '').strip()
        operadores_std = request.POST.get('operadores_std', 1)
        trabajo_hasta = request.POST.get('trabajo_hasta')

        if nombre and tecnologia and tipo:
            if _nombre_duplicado(nombre):
                messages.error(request, f'Ya existe una máquina llamada {nombre}.')
            else:
                Maquina.objects.create(
                    nombre=nombre,
                    tecnologia=tecnologia,
                    tipo=tipo,
                    operadores_std=int(operadores_std) if operadores_std else 1,
                    trabajo_hasta=trabajo_hasta if trabajo_hasta else None
                )
                messages.success(request, 'Máquina agregada correctamente')
                return redirect('maquinas:index')
        else:
            messages.error(request, 'Complete campos obligatorios')

    maquinas = Maquina.objects.all().order_by('nombre')
    context = {
        'maquinas': maquinas,
        'tipos': sorted({m.tipo for m in maquinas if m.tipo}),
        'tecnologias': sorted({m.tecnologia for m in maquinas if m.tecnologia}),
    }
    return render(request, 'maquinas/index.html', context)
