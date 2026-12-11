from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db.models import Q
from django.db import transaction

from .models import ProgramacionProduccion, TurnoProduccion, RegistroProduccion

from .forms import ProgramacionProduccionForm
from pedidos_produccion.models import PedidoProduccion
from maquinas.models import Maquina
from clientes.models import Cliente
from aprovisionamiento_materiales.models import AprovisionamientoMateriales
import json

@login_required
def index(request):
    # Obtener filtros
    buscar_pedido = request.GET.get('buscar_pedido', '')
    maquina_id = request.GET.get('maquina', '')
    fecha_inicio = request.GET.get('fecha_inicio', '')
    fecha_termino = request.GET.get('fecha_termino', '')
    estado = request.GET.get('estado', '')
    
    # Las programaciones se ordenan por prioridad operativa:
    # 1) fecha requerida más próxima, 2) inicio más próximo,
    # 3) término y 4) id para desempatar.
    programaciones = ProgramacionProduccion.objects.select_related(
        'pedido', 'maquina', 'pedido__cliente', 'pedido__clave_pt', 'aprovisionamiento'
    ).filter(pedido__isnull=False).order_by(
        'fecha_requerido', 'fecha_inicio', 'fecha_termino', 'id'
    )
    
    # Aplicar filtros
    if buscar_pedido:
        programaciones = programaciones.filter(
            Q(pedido__pedido__icontains=buscar_pedido) |
            Q(pedido__odf__icontains=buscar_pedido)
        )
    
    if maquina_id:
        programaciones = programaciones.filter(maquina_id=maquina_id)
    
    if fecha_inicio:
        programaciones = programaciones.filter(fecha_inicio__gte=fecha_inicio)
    
    if fecha_termino:
        programaciones = programaciones.filter(fecha_termino__lte=fecha_termino)
    
    if estado:
        programaciones = programaciones.filter(estado=estado)
    
    # Obtener todas las máquinas para el filtro
    maquinas = Maquina.objects.all()
    
    # Obtener lista de máquinas para stats
    lista_maquinas = Maquina.objects.all()
    
    # Calcular estadísticas por máquina
    stats_maquina = []
    for maquina in lista_maquinas:
        progs = ProgramacionProduccion.objects.filter(maquina=maquina)
        programadas = progs.count()
        producidas = sum(p.cantidad_producida for p in progs)
        pendientes = sum(p.pendientes for p in progs)
        
        stats_maquina.append({
            'maquina': maquina,
            'programadas': programadas,
            'producidas': producidas,
            'pendientes': pendientes
        })
    
    # Numeración visible de prioridad. Se recalcula en cada consulta,
    # por lo que cambia automáticamente al modificar fechas.
    for numero, prog in enumerate(programaciones, start=1):
        prog.prioridad = numero

    form = ProgramacionProduccionForm()

    # Una ODF queda liberada para programación cuando su aprovisionamiento
    # está completo. Se excluyen las ODF que ya tienen programación.
    pedidos_programados = ProgramacionProduccion.objects.values_list('pedido_id', flat=True)
    aprovisionamientos_disponibles = (
        AprovisionamientoMateriales.objects
        .select_related('pedido', 'pedido__cliente', 'pedido__clave_pt')
        .filter(completo=True, estado='completo', pedido__isnull=False)
        .exclude(pedido_id__in=pedidos_programados)
        .order_by('pedido__fecha_requerida', 'pedido__odf', 'id')
    )

    # Se mantiene el listado histórico de pedidos para compatibilidad con
    # edición de registros ya existentes.
    pedidos_disponibles = PedidoProduccion.objects.filter(
        estado__in=['pendiente', 'en_proceso']
    ).select_related('cliente', 'clave_pt')
    clientes = Cliente.objects.all()
    
    context = {
        'operadores_catalogo': _operadores_catalogo(),
        'programaciones': programaciones,
        'maquinas': maquinas,
        'stats_maquina': stats_maquina,
        'form': form,
        'pedidos_disponibles': pedidos_disponibles,
        # IMPORTANTE: el selector "ODF liberada por Aprovisionamiento"
        # necesita recibir explícitamente este queryset en el contexto.
        # La consulta ya filtra únicamente aprovisionamientos completos y
        # ODF que todavía no tienen programación.
        'aprovisionamientos_disponibles': aprovisionamientos_disponibles,
        'clientes': clientes,
        'filtros': {
            'buscar_pedido': buscar_pedido,
            'maquina': maquina_id,
            'fecha_inicio': fecha_inicio,
            'fecha_termino': fecha_termino,
            'estado': estado,
        }
    }
    
    return render(request, 'programa_produccion/index.html', context)

@csrf_exempt
@login_required
def guardar_programacion(request):
    """Enhanced para new form fields"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            pedido_id = data.get('pedido')
            aprovisionamiento_id = data.get('aprovisionamiento_id')
            maquina_id = data.get('maquina')
            odp_bb = data.get('odp_bb', '')
            operador_asignado = str(data.get('operador_asignado') or '').strip()[:100]
            cavidades = int(data.get('cavidades', 1))
            ciclo_segundos = float(data.get('ciclo_segundos', 0))
            fecha_requerido = data.get('fecha_requerido')
            fecha_pedido_recibo = data.get('fecha_pedido_recibo')
            fecha_inicio = data.get('fecha_inicio')
            fecha_termino = data.get('fecha_termino')
            cantidad_producida = int(data.get('cantidad_producida', 0))
            cantidad_ordenada = int(data.get('cantidad_ordenada'))
            estado = data.get('estado', 'programado')
            notas = data.get('notas', '')
            
            pedido = get_object_or_404(PedidoProduccion, id=pedido_id)
            maquina = get_object_or_404(Maquina, id=maquina_id)

            # La ODF puede llegar por el selector de aprovisionamiento o por el
            # selector de pedido. Si el usuario eligió la ODF/pedido pero no se
            # envió el ID del aprovisionamiento, lo resolvemos automáticamente.
            # Esto evita que una ODF ya aprovisionada vuelva a ser rechazada.
            if aprovisionamiento_id:
                aprovisionamiento = get_object_or_404(
                    AprovisionamientoMateriales.objects.select_related('pedido'),
                    id=aprovisionamiento_id,
                    completo=True,
                    estado='completo',
                )
            else:
                aprovisionamiento = (
                    AprovisionamientoMateriales.objects
                    .select_related('pedido')
                    .filter(pedido_id=pedido.id, completo=True, estado='completo')
                    .order_by('-id')
                    .first()
                )
                if aprovisionamiento is None:
                    raise ValueError(
                        f'La ODF {pedido.odf or pedido.pedido} no tiene un aprovisionamiento completo. '
                        'Primero completa el aprovisionamiento de materiales; después la ODF aparecerá disponible para programar.'
                    )

            if aprovisionamiento.pedido_id != pedido.id:
                raise ValueError('El aprovisionamiento seleccionado no corresponde a la ODF elegida.')
            if ProgramacionProduccion.objects.filter(pedido=pedido).exists():
                raise ValueError('Esta ODF ya tiene una programación de producción.')

            if fecha_inicio and fecha_termino and fecha_termino < fecha_inicio:
                raise ValueError('La fecha de término no puede ser anterior a la fecha de inicio.')

            # Crear nueva programación
            programacion = ProgramacionProduccion.objects.create(
                pedido=pedido,
                maquina=maquina,
                aprovisionamiento=aprovisionamiento,
                odp_bb=odp_bb,
                operador_asignado=operador_asignado,
                cavidades=cavidades,
                ciclo_segundos=ciclo_segundos,
                fecha_pedido_recibo=fecha_pedido_recibo,
                fecha_inicio=fecha_inicio,
                fecha_termino=fecha_termino,
                cantidad_producida=cantidad_producida,
                cantidad_ordenada=cantidad_ordenada,
                estado=estado,
                notas=notas,
                fecha_requerido=fecha_requerido
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Nuevo registro creado correctamente',
                'programacion_id': programacion.id
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'}, status=405)


@login_required
def crear_programacion(request):
    """View para form POST (backup non-AJAX)"""
    if request.method == 'POST':
        form = ProgramacionProduccionForm(request.POST)
        if form.is_valid():
            programacion = form.save()
            messages.success(request, 'Nuevo registro creado correctamente')
            return redirect('programa_produccion:index')
        else:
            messages.error(request, 'Errores en el formulario')
    else:
        form = ProgramacionProduccionForm()
    
    # Re-render with form errors if POST fails
    # ... (reuse index context)
    return render(request, 'programa_produccion/index.html', {'form': form})

@login_required
def obtener_pedidos(request):
    """API para obtener pedidos que no están completamente producidos"""
    pedidos = PedidoProduccion.objects.filter(
        estado__in=['pendiente', 'en_proceso']
    ).select_related('cliente', 'clave_pt').values(
        'id', 'pedido', 'odf', 'cantidad_requerida', 'cantidad_producida', 
        'fecha_requerida', 'clave_pt__descripcion', 'maquina_asignada__nombre', 'cliente__nombre'
    )
    
    return JsonResponse(list(pedidos), safe=False)

@login_required
def actualizar_produccion(request, programacion_id):
    """Actualizar la cantidad producida de una programación"""
    if request.method == 'POST':
        try:
            cantidad = int(request.POST.get('cantidad_producida', 0))
            programacion = get_object_or_404(ProgramacionProduccion, id=programacion_id)
            programacion.cantidad_producida = cantidad
            programacion.save()
            
            messages.success(request, 'Cantidad actualizada correctamente')
        except Exception as e:
            messages.error(request, f'Error al actualizar: {str(e)}')
    
    return redirect('programa_produccion:index')

@login_required
def eliminar_programacion(request, programacion_id):
    """Eliminar una programación"""
    programacion = get_object_or_404(ProgramacionProduccion, id=programacion_id)
    programacion.delete()
    messages.success(request, 'Programación eliminada correctamente')
    return redirect('programa_produccion:index')

@csrf_exempt
@login_required
def actualizar_campo(request):
    """API para actualizar un campo específico de una programación"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            programacion_id = data.get('programacion_id')
            campo = data.get('campo')
            valor = data.get('valor')
            
            programacion = get_object_or_404(ProgramacionProduccion, id=programacion_id)
            
            # Actualizar el campo correspondiente
            if campo == 'maquina_id':
                maquina = get_object_or_404(Maquina, id=valor)
                programacion.maquina = maquina
            elif campo == 'fecha_inicio':
                if programacion.fecha_termino and valor and valor > str(programacion.fecha_termino):
                    return JsonResponse({'success': False, 'message': 'La fecha de inicio no puede ser posterior al término.'}, status=400)
                programacion.fecha_inicio = valor
            elif campo == 'fecha_termino':
                if programacion.fecha_inicio and valor and valor < str(programacion.fecha_inicio):
                    return JsonResponse({'success': False, 'message': 'La fecha de término no puede ser anterior al inicio.'}, status=400)
                programacion.fecha_termino = valor
            elif campo == 'cantidad_producida':
                programacion.cantidad_producida = int(valor)
            elif campo == 'odp_bb':
                programacion.odp_bb = valor
            elif campo == 'cavidades':
                programacion.cavidades = int(valor)
            elif campo == 'ciclo_segundos':
                programacion.ciclo_segundos = float(valor)
            elif campo == 'estado':
                programacion.estado = valor
            elif campo == 'notas':
                programacion.notas = valor
            else:
                return JsonResponse({'success': False, 'message': f'Campo no reconocido: {campo}'}, status=400)
            
            programacion.save()
            
            # La prioridad se recalcula consultando el mismo orden que usa
            # la pantalla. El frontend recarga la tabla cuando cambia una fecha.
            prioridad = list(
                ProgramacionProduccion.objects.order_by(
                    'fecha_requerido', 'fecha_inicio', 'fecha_termino', 'id'
                ).values_list('id', flat=True)
            ).index(programacion.id) + 1

            return JsonResponse({
                'success': True,
                'message': 'Campo actualizado correctamente',
                'pendientes': programacion.pendientes,
                'prioridad': prioridad,
                'reordenar': campo in ('fecha_inicio', 'fecha_termino'),
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'}, status=405)

@csrf_exempt
@login_required
def actualizar_programacion(request):
    """AJAX full form update for edit modal"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            programacion_id = data.get('programacion_id')
            programacion = get_object_or_404(ProgramacionProduccion, id=programacion_id)
            
            # Update all fields from form data
            aprovisionamiento_id = data.get('aprovisionamiento_id')
            programacion.pedido_id = data.get('pedido')
            programacion.maquina_id = data.get('maquina')
            if aprovisionamiento_id:
                aprovisionamiento = get_object_or_404(
                    AprovisionamientoMateriales,
                    id=aprovisionamiento_id,
                    completo=True,
                    estado='completo',
                )
                if aprovisionamiento.pedido_id != programacion.pedido_id:
                    raise ValueError('El aprovisionamiento no corresponde a la ODF.')
                programacion.aprovisionamiento = aprovisionamiento
            programacion.odp_bb = data.get('odp_bb', '')
            if 'operador_asignado' in data:
                programacion.operador_asignado = str(data.get('operador_asignado') or '').strip()[:100]
            programacion.cavidades = int(data.get('cavidades', 1))
            programacion.ciclo_segundos = float(data.get('ciclo_segundos', 0))
            programacion.fecha_pedido_recibo = data.get('fecha_pedido_recibo')
            programacion.fecha_inicio = data.get('fecha_inicio')
            programacion.fecha_termino = data.get('fecha_termino')
            programacion.fecha_requerido = data.get('fecha_requerido')
            if programacion.fecha_inicio and programacion.fecha_termino and programacion.fecha_termino < programacion.fecha_inicio:
                raise ValueError('La fecha de término no puede ser anterior al inicio.')
            programacion.cantidad_producida = int(data.get('cantidad_producida', 0))
            programacion.cantidad_ordenada = int(data.get('cantidad_ordenada'))
            programacion.estado = data.get('estado', 'programado')
            programacion.notas = data.get('notas', '')
            
            programacion.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Programación actualizada correctamente',
                'programacion_id': programacion.id
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'}, status=405)

@csrf_exempt
@login_required
def turnos_programacion(request, pk):
    """Modal/data for turnos per programacion"""
    programacion = get_object_or_404(ProgramacionProduccion, pk=pk)
    turnos = programacion.turnoproduccion_set.all()
    
    if request.method == 'POST':
        # AJAX add turno
        turno = request.POST.get('turno')
        cantidad = int(request.POST.get('cantidad', 0))
        operador = request.POST.get('operador', '')
        
        TurnoProduccion.objects.update_or_create(
            programacion=programacion,
            turno=turno,
            defaults={'cantidad': cantidad, 'operador': operador}
        )
        
        # Recalc total
        programacion._updating_turnos = True
        programacion.save()
        programacion._sync_turnos = False
        
        return JsonResponse({'success': True, 'total': programacion.cantidad_producida})
    
    context = {
        'programacion': programacion,
        'turnos': turnos,
    }
    return render(request, 'programa_produccion/turnos_modal.html', context)

@csrf_exempt
@login_required
def actualizar_turno(request):
    """Quick AJAX turno update from table"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            programacion_id = data.get('programacion_id')
            turno = data.get('turno')
            cantidad = int(data.get('cantidad', 0))
            
            programacion = get_object_or_404(ProgramacionProduccion, id=programacion_id)
            
            turno_obj, created = TurnoProduccion.objects.update_or_create(
                programacion=programacion,
                turno=turno,
                defaults={'cantidad': cantidad}
            )
            
            # Update total
            programacion._sync_turnos = True
            programacion.save()
            
            return JsonResponse({
                'success': True,
                'total': programacion.cantidad_producida,
                'turno_cantidad': turno_obj.cantidad
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
    
    return JsonResponse({'success': False})

@login_required
def edit_programacion(request, pk):
    """Full page edit"""
    programacion = get_object_or_404(ProgramacionProduccion, pk=pk)
    form = ProgramacionProduccionForm(instance=programacion)
    
    if request.method == 'POST':
        form = ProgramacionProduccionForm(request.POST, instance=programacion)
        if form.is_valid():
            form.save()
            messages.success(request, f'Programación actualizada correctamente: P{programacion.pedido.pedido}')
            return redirect('programa_produccion:index')
    
    context = {
        'form': form,
        'programacion': programacion,
        'maquinas': Maquina.objects.all(),
        'operadores_catalogo': _operadores_catalogo(),
    }
    return render(request, 'programa_produccion/edit.html', context)


@csrf_exempt
@login_required
def registrar_produccion(request):
    """
    Registra o actualiza la producción REAL de un turno para una fecha.

    Regla operativa: una programación puede tener un registro por turno y por día.
    Si el supervisor vuelve a capturar el mismo turno del mismo día, se actualiza
    el registro en lugar de crear duplicados. Esto permite cerrar cada turno y
    corregir la cantidad posteriormente.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Método no permitido'}, status=405)

    try:
        if request.content_type and 'application/json' in request.content_type:
            data = json.loads(request.body or '{}')
        else:
            data = request.POST

        programacion_id = data.get('programacion_id')
        turno = str(data.get('turno', '')).strip()
        cantidad_raw = data.get('cantidad', 0)
        fecha = str(data.get('fecha') or timezone.localdate().isoformat()).strip()
        operador = str(data.get('operador') or '').strip()
        notas = str(data.get('notas') or '').strip()

        if not programacion_id:
            raise ValueError('No se recibió la programación de producción.')
        if turno not in dict(TurnoProduccion.TURNO_CHOICES):
            raise ValueError('Selecciona un turno válido (Turno 1, 2 o 3).')

        try:
            cantidad = int(cantidad_raw)
        except (TypeError, ValueError):
            raise ValueError('La cantidad producida debe ser un número entero.')

        if cantidad < 0:
            raise ValueError('La cantidad producida no puede ser negativa.')

        # Valida formato de fecha y normaliza el valor.
        try:
            fecha_obj = timezone.datetime.strptime(fecha, '%Y-%m-%d').date()
        except ValueError:
            raise ValueError('La fecha de producción no es válida.')

        programacion = get_object_or_404(ProgramacionProduccion, id=programacion_id)

        # Un registro por programación + fecha + turno. Si ya existe, se edita.
        registro, creado = RegistroProduccion.objects.update_or_create(
            programacion=programacion,
            fecha=fecha_obj,
            turno=turno,
            defaults={
                'cantidad': cantidad,
                'operador': operador,
                'notas': notas,
            }
        )

        # Recalcular SIEMPRE desde los registros reales.
        programacion.cantidad_producida = sum(
            r.cantidad for r in programacion.registros_produccion.all()
        )
        if programacion.cantidad_ordenada > 0:
            programacion.avance = min(100, int((programacion.cantidad_producida / programacion.cantidad_ordenada) * 100))
            if programacion.avance >= 100:
                programacion.estado = 'completado'
            elif programacion.cantidad_producida > 0 and programacion.estado != 'cancelado':
                programacion.estado = 'en_proceso'
        programacion.save(update_fields=['cantidad_producida', 'avance', 'estado', 'fecha_actualizada'])

        turnos = {}
        for r in programacion.registros_produccion.filter(fecha=fecha_obj):
            turnos[r.turno] = r.cantidad

        return JsonResponse({
            'success': True,
            'created': creado,
            'message': 'Producción del turno registrada correctamente.' if creado else 'Producción del turno actualizada correctamente.',
            'registro_id': registro.id,
            'fecha': fecha_obj.isoformat(),
            'turno': turno,
            'turno_cantidad': registro.cantidad,
            'total_producida': programacion.cantidad_producida,
            'pendientes': max(0, programacion.pendientes),
            'avance': programacion.progreso,
            'estado': programacion.get_estado_display(),
            'turnos': turnos,
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=400)


@login_required
def registros_produccion(request, pk):
    """Devuelve el historial de producción de una programación."""
    programacion = get_object_or_404(ProgramacionProduccion, id=pk)
    registros = programacion.registros_produccion.all()
    return JsonResponse({
        'success': True,
        'programacion_id': pk,
        'total_producida': programacion.cantidad_producida,
        'pendientes': programacion.pendientes,
        'avance': programacion.progreso,
        'registros': [{
            'id': r.id, 'fecha': r.fecha.strftime('%Y-%m-%d'),
            'turno': r.get_turno_display(), 'turno_codigo': r.turno, 'cantidad': r.cantidad,
            'operador': r.operador, 'notas': r.notas,
        } for r in registros]
    })

@csrf_exempt
@login_required
def eliminar_registro_produccion(request, registro_id):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Método no permitido'}, status=405)
    registro = get_object_or_404(RegistroProduccion, id=registro_id)
    programacion = registro.programacion
    registro.delete()
    return JsonResponse({'success': True, 'total_producida': programacion.cantidad_producida, 'pendientes': programacion.pendientes, 'avance': programacion.progreso})


# ---------------------------------------------------------------------------
# CAPTURA DE PRODUCCIÓN + SCRAP + PAROS (pantalla ligada a la programación/ODF)
# ---------------------------------------------------------------------------
from decimal import Decimal, InvalidOperation
from datetime import datetime, time as dtime, timedelta
from django.views.decorators.http import require_http_methods


def _turno_por_hora(hora):
    """Turno 1: 06-14, Turno 2: 14-22, Turno 3: 22-06."""
    if hora is None:
        return 'turno1'
    if 6 <= hora.hour < 14:
        return 'turno1'
    if 14 <= hora.hour < 22:
        return 'turno2'
    return 'turno3'


def _json_body(request):
    if request.content_type and 'application/json' in request.content_type:
        return json.loads(request.body or '{}')
    return request.POST


def _parse_fecha(valor):
    try:
        return datetime.strptime(str(valor or '').strip(), '%Y-%m-%d').date()
    except ValueError:
        raise ValueError('La fecha no es válida.')


def _recalcular_programacion(programacion):
    """Recalcula acumulado, avance y estado desde los registros reales."""
    programacion.cantidad_producida = sum(r.cantidad for r in programacion.registros_produccion.all())
    if programacion.cantidad_ordenada > 0:
        programacion.avance = min(100, int(programacion.cantidad_producida * 100 / programacion.cantidad_ordenada))
        if programacion.avance >= 100:
            programacion.estado = 'completado'
        elif programacion.cantidad_producida > 0 and programacion.estado != 'cancelado':
            programacion.estado = 'en_proceso'
        elif programacion.cantidad_producida == 0 and programacion.estado in ('en_proceso', 'completado'):
            programacion.estado = 'programado'
    programacion.save(update_fields=['cantidad_producida', 'avance', 'estado', 'fecha_actualizada'])


def _resumen_programacion(programacion):
    return {
        'ordenada': programacion.cantidad_ordenada,
        'acumulada': programacion.cantidad_producida,
        'saldo': programacion.cantidad_ordenada - programacion.cantidad_producida,
        'porcentaje': programacion.progreso,
        'estado': programacion.get_estado_display(),
    }


def _especificacion_programacion(programacion):
    """ID, ciclo, cavidades y peso (g) de la ODF.

    Ciclo y cavidades son editables desde la captura y se guardan en la
    programación; si la programación aún no tiene valores (0) se toman de la
    especificación del catálogo y, al final, del pedido.
    """
    pedido = programacion.pedido
    esp = None
    try:
        from alta_productos_especificaciones.services import obtener_especificacion_pedido
        esp = obtener_especificacion_pedido(pedido)
    except Exception:
        esp = None

    ciclo_prog = float(programacion.ciclo_segundos or 0)
    cav_prog = int(programacion.cavidades or 0)
    if esp:
        peso = float(esp.peso or 0) or float(pedido.peso or 0)
        ciclo = ciclo_prog or float(esp.ciclo or 0)
        cavidades = cav_prog or int(esp.cavidades or 0)
        esp_id = esp.id
    else:
        peso = float(pedido.peso or 0)
        ciclo = ciclo_prog or float(pedido.ciclo or 0)
        cavidades = cav_prog or int(pedido.cavidad or 0)
        esp_id = ''
    return {'id': esp_id, 'ciclo': ciclo, 'cavidades': cavidades, 'peso': peso}


def _operadores_catalogo():
    """Nombres de operadores del catálogo (para sugerir al capturar). Si falla, lista vacía."""
    try:
        from operadores.models import Operador
        return list(Operador.objects.values_list('nombre_completo', flat=True))
    except Exception:
        return []


@login_required
def captura_produccion(request, pk):
    """Pantalla 'Captura Producción' + 'Registro Paros y Scrap' de una programación."""
    from escrap.models import CodigoScrap
    from paros_maquinaria.models import CatalogoParo

    programacion = get_object_or_404(
        ProgramacionProduccion.objects.select_related('pedido', 'pedido__clave_pt', 'maquina'), pk=pk
    )
    pedido = programacion.pedido
    meta = programacion.cantidad_ordenada
    context = {
        'prog': programacion,
        'pedido': pedido,
        'clave': pedido.clave_pt.clave if pedido.clave_pt_id else '',
        'descripcion': pedido.clave_pt.descripcion if pedido.clave_pt_id else '',
        'spec': _especificacion_programacion(programacion),
        'operadores_catalogo': _operadores_catalogo(),
        'resumen': _resumen_programacion(programacion),
        'meta': meta,
        'hoy': timezone.localdate().isoformat(),
        'codigos_scrap': CodigoScrap.objects.all().order_by('categoria', 'id'),
        'catalogo_paros': CatalogoParo.objects.filter(activo=True).order_by('codigo'),
        'turnos': TurnoProduccion.TURNO_CHOICES,
    }
    return render(request, 'programa_produccion/captura.html', context)


@login_required
@require_http_methods(['POST'])
def captura_especificacion_guardar(request, pk):
    """Actualiza Ciclo (seg) y Cavidades de la programación desde la captura."""
    programacion = get_object_or_404(ProgramacionProduccion, pk=pk)
    try:
        data = _json_body(request)
        try:
            ciclo = Decimal(str(data.get('ciclo')).strip())
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError('El ciclo debe ser un número.')
        try:
            cavidades = int(str(data.get('cavidades')).strip())
        except (TypeError, ValueError):
            raise ValueError('Las cavidades deben ser un número entero.')
        if ciclo <= 0 or ciclo > 9999:
            raise ValueError('El ciclo debe ser mayor a 0 y menor a 10,000 segundos.')
        if cavidades < 1 or cavidades > 999:
            raise ValueError('Las cavidades deben estar entre 1 y 999.')

        programacion.ciclo_segundos = ciclo.quantize(Decimal('0.01'))
        programacion.cavidades = cavidades
        programacion.save(update_fields=['ciclo_segundos', 'cavidades', 'fecha_actualizada'])
        spec = _especificacion_programacion(programacion)
        return JsonResponse({'success': True, 'spec': spec})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=400)


@login_required
@require_http_methods(['POST'])
def captura_guardar(request, pk):
    """Guarda un registro de captura. Se permiten varios por día (inicia/continúa/termina)."""
    programacion = get_object_or_404(ProgramacionProduccion, pk=pk)
    try:
        data = _json_body(request)
        fecha = _parse_fecha(data.get('fecha'))
        try:
            cantidad = int(data.get('cantidad'))
        except (TypeError, ValueError):
            raise ValueError('La cantidad producida debe ser un número entero.')
        if cantidad < 0:
            raise ValueError('La cantidad producida no puede ser negativa.')

        try:
            hi, mi = int(data.get('inicio_hrs')), int(data.get('inicio_min'))
            ht, mt = int(data.get('termino_hrs')), int(data.get('termino_min'))
            inicio, termino = dtime(hi, mi), dtime(ht, mt)
        except (TypeError, ValueError):
            raise ValueError('Captura la hora de inicio y de término.')

        try:
            horas_trab = Decimal(str(data.get('horas_trabajadas') or '0'))
        except InvalidOperation:
            raise ValueError('El tiempo trabajado no es válido.')
        if horas_trab < 0:
            raise ValueError('El tiempo trabajado no puede ser negativo.')
        if horas_trab == 0:
            # Si no se capturó, se calcula (cruzando medianoche si aplica).
            minutos = (ht * 60 + mt) - (hi * 60 + mi)
            if minutos <= 0:
                minutos += 24 * 60
            horas_trab = (Decimal(minutos) / Decimal(60)).quantize(Decimal('0.01'))

        with transaction.atomic():
            registro = RegistroProduccion.objects.create(
                programacion=programacion,
                fecha=fecha,
                turno=_turno_por_hora(inicio),
                cantidad=cantidad,
                notas=str(data.get('notas') or '').strip(),
                operador=str(data.get('operador') or '').strip()[:100],
                hora_inicio=inicio,
                hora_termino=termino,
                horas_trabajadas=horas_trab,
            )
            programacion.refresh_from_db()
            _recalcular_programacion(programacion)
        return JsonResponse({'success': True, 'registro_id': registro.id,
                             'resumen': _resumen_programacion(programacion)})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=400)


@login_required
def captura_registros(request, pk):
    programacion = get_object_or_404(ProgramacionProduccion, pk=pk)
    registros = programacion.registros_produccion.order_by('fecha', 'id')
    return JsonResponse({
        'success': True,
        'resumen': _resumen_programacion(programacion),
        'registros': [{
            'id': r.id,
            'fecha': r.fecha.strftime('%Y-%m-%d'),
            'cantidad': r.cantidad,
            'horas': float(r.horas_trabajadas),
            'notas': r.notas,
            'operador': r.operador,
        } for r in registros],
    })


@login_required
@require_http_methods(['POST'])
def captura_eliminar(request, pk, registro_id):
    programacion = get_object_or_404(ProgramacionProduccion, pk=pk)
    registro = get_object_or_404(RegistroProduccion, pk=registro_id, programacion=programacion)
    with transaction.atomic():
        registro.delete()
        programacion.refresh_from_db()
        _recalcular_programacion(programacion)
    return JsonResponse({'success': True, 'resumen': _resumen_programacion(programacion)})


# ----- Scrap ligado a la programación -----

@login_required
def scrap_lista(request, pk):
    from escrap.models import Escrap
    programacion = get_object_or_404(ProgramacionProduccion.objects.select_related('maquina', 'pedido'), pk=pk)
    peso = _especificacion_programacion(programacion)['peso']
    items = Escrap.objects.filter(programacion=programacion).select_related('maquina').order_by('fecha', 'id')
    out = []
    for e in items:
        kg = float(e.cantidad_scrap)
        out.append({
            'id': e.id,
            'fecha': e.fecha.strftime('%Y-%m-%d'),
            'scrap': (e.codigo_catalogo.descripcion if e.codigo_catalogo_id else e.codigo),
            'maquina': e.maquina.nombre if e.maquina_id else '',
            'kgs': kg,
            'pzs': round(kg * 1000 / peso, 2) if peso else 0,
            'merma': e.categoria,
            'notas': e.notas,
            'turno': (e.turno or '').replace('turno', ''),
        })
    return JsonResponse({'success': True, 'items': out})


@login_required
@require_http_methods(['POST'])
def scrap_guardar(request, pk):
    from escrap.models import Escrap, CodigoScrap
    programacion = get_object_or_404(ProgramacionProduccion, pk=pk)
    try:
        data = _json_body(request)
        codigo = CodigoScrap.objects.filter(pk=data.get('codigo_id')).first()
        if codigo is None:
            raise ValueError('Selecciona el código de scrap.')
        turno = str(data.get('turno') or '')
        if turno not in dict(TurnoProduccion.TURNO_CHOICES):
            raise ValueError('Selecciona el turno.')
        try:
            kgs = Decimal(str(data.get('kgs')))
        except (InvalidOperation, TypeError):
            raise ValueError('Captura la cantidad en kilogramos.')
        if kgs <= 0:
            raise ValueError('La cantidad en kilogramos debe ser mayor a 0.')
        escrap = Escrap.objects.create(
            codigo=codigo.codigo, codigo_catalogo=codigo, categoria=codigo.categoria,
            cantidad_scrap=kgs, maquina=programacion.maquina, pedido_produccion=programacion.pedido,
            programacion=programacion, turno=turno, fecha=_parse_fecha(data.get('fecha')),
            notas=str(data.get('notas') or '').strip(),
        )
        return JsonResponse({'success': True, 'id': escrap.id})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=400)


@login_required
@require_http_methods(['POST'])
def scrap_eliminar(request, pk, scrap_id):
    from escrap.models import Escrap
    get_object_or_404(Escrap, pk=scrap_id, programacion_id=pk).delete()
    return JsonResponse({'success': True})


# ----- Paros ligados a la programación -----

@login_required
def paros_lista(request, pk):
    from paros_maquinaria.models import ParoMaquinaria
    programacion = get_object_or_404(ProgramacionProduccion, pk=pk)
    items = ParoMaquinaria.objects.filter(programacion=programacion).select_related('motivo', 'maquina').order_by('fecha', 'id')
    return JsonResponse({'success': True, 'items': [{
        'id': p.id,
        'fecha': p.fecha.strftime('%Y-%m-%d'),
        'paro': p.motivo.titulo if p.motivo_id else p.categoria,
        'maquina': p.maquina.nombre if p.maquina_id else '',
        'categoria': p.categoria,
        'area': p.area,
        'tiempo': float(p.total),
        'notas': p.observaciones,
        'turno': (p.yturno or '').replace('turno', ''),
        'horas': p.horas,
        'minutos': p.minutos,
    } for p in items]})


@login_required
@require_http_methods(['POST'])
def paro_guardar(request, pk):
    from paros_maquinaria.models import ParoMaquinaria, CatalogoParo
    programacion = get_object_or_404(ProgramacionProduccion.objects.select_related('pedido'), pk=pk)
    try:
        data = _json_body(request)
        motivo = CatalogoParo.objects.filter(pk=data.get('motivo_id'), activo=True).first()
        if motivo is None:
            raise ValueError('Selecciona el motivo del paro.')
        turno = str(data.get('turno') or '')
        if turno not in dict(TurnoProduccion.TURNO_CHOICES):
            raise ValueError('Selecciona el turno.')
        try:
            horas, minutos = int(data.get('horas') or 0), int(data.get('minutos') or 0)
        except (TypeError, ValueError):
            raise ValueError('Horas y minutos deben ser números enteros.')
        if horas < 0 or minutos < 0 or minutos > 59 or (horas == 0 and minutos == 0):
            raise ValueError('Captura la duración del paro (horas y minutos).')
        pedido = programacion.pedido
        paro = ParoMaquinaria.objects.create(
            motivo=motivo, codigo=str(motivo.codigo), maquina=programacion.maquina,
            categoria=motivo.categoria, area=motivo.area,
            fecha=_parse_fecha(data.get('fecha')), horas=horas, minutos=minutos,
            yturno=turno, observaciones=str(data.get('notas') or '').strip(),
            odt=pedido.odf or pedido.pedido, odt_validada=True, pedido_produccion=pedido,
            fecha_validacion=timezone.now(), programacion=programacion,
            justificacion_paro=f'Paro capturado desde Programa de Producción ({pedido.pedido}).',
        )
        return JsonResponse({'success': True, 'id': paro.id})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=400)


@login_required
@require_http_methods(['POST'])
def paro_eliminar(request, pk, paro_id):
    from paros_maquinaria.models import ParoMaquinaria
    get_object_or_404(ParoMaquinaria, pk=paro_id, programacion_id=pk).delete()
    return JsonResponse({'success': True})
