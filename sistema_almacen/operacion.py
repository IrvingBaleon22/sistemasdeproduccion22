# -*- coding: utf-8 -*-
"""Capa transversal de indicadores operativos de Everest.

Centraliza la relación Pedido/ODF -> Aprovisionamiento -> Producción ->
Máquina/Paro -> Scrap -> Inventario para que Dashboard, reportes y Asistente
IA consulten la misma definición de los indicadores.
"""
from datetime import timedelta
from django.db.models import Sum, Count, Q
from django.utils import timezone


def _aprovisionadores(pedido_ids):
    """Usuario que aprovisiona cada pedido/ODF (último movimiento de su bitácora).

    Devuelve {pedido_id: {'usuario', 'username', 'fecha', 'accion', 'estado',
    'aprovisionamiento_id'}} usando LogAprovisionamiento, donde se guarda el
    username que crea/actualiza/libera el aprovisionamiento.
    """
    pedido_ids = {pid for pid in pedido_ids if pid}
    if not pedido_ids:
        return {}
    from django.contrib.auth import get_user_model
    from aprovisionamiento_materiales.models import LogAprovisionamiento

    nombres = {
        u.username: (u.get_full_name() or u.username)
        for u in get_user_model().objects.all()
    }
    logs = (
        LogAprovisionamiento.objects
        .filter(aprovisionamiento__pedido_id__in=pedido_ids)
        .exclude(usuario='')
        .select_related('aprovisionamiento')
        .order_by('-fecha', '-id')
    )
    resultado = {}
    for log in logs:
        a = log.aprovisionamiento
        if a is None or a.pedido_id in resultado:
            continue
        resultado[a.pedido_id] = {
            'usuario': nombres.get(log.usuario, log.usuario),
            'username': log.usuario,
            'fecha': log.fecha,
            'accion': log.get_accion_display(),
            'estado': 'Completo' if a.completo else a.get_estado_display(),
            'aprovisionamiento_id': a.id,
        }
    return resultado


def _operador_actual(prog):
    """Operador que está en la máquina según la última captura de producción.

    Toma el registro más reciente de la programación que tenga operador
    capturado. Devuelve None si nadie lo ha capturado todavía.
    """
    asignado = (getattr(prog, 'operador_asignado', '') or '').strip()
    if asignado:
        return {'nombre': asignado, 'fecha': None, 'turno': 'Asignado en programación', 'hora_inicio': None}
    registros = [r for r in prog.registros_produccion.all() if (r.operador or '').strip()]
    if not registros:
        return None
    r = max(registros, key=lambda x: (x.fecha, x.hora_inicio or x.hora_termino or timezone.datetime.min.time(), x.id))
    return {
        'nombre': r.operador.strip(),
        'fecha': r.fecha,
        'turno': r.get_turno_display() if hasattr(r, 'get_turno_display') else r.turno,
        'hora_inicio': r.hora_inicio,
    }


def _machine_state():
    """Determina el estado operativo actual de cada máquina.

    Prioridad:
    1) Un paro abierto siempre deja la máquina inactiva y muestra su causa.
    2) Una programación vigente para hoy (o en_proceso / con producción)
       deja la máquina activa y conserva ODF + producto + avance.
    3) El resto queda inactiva por falta de producción activa.

    Así el Dashboard no depende exclusivamente de que ya exista una captura
    de producción: una máquina programada para hoy también aparece como
    operativa.
    """
    from maquinas.models import Maquina
    from programa_produccion.models import ProgramacionProduccion
    from paros_maquinaria.models import ParoMaquinaria

    hoy = timezone.localdate()
    maquinas = list(Maquina.objects.all())
    programaciones = list(
        ProgramacionProduccion.objects.select_related(
            'maquina', 'pedido', 'pedido__clave_pt', 'pedido__cliente'
        )
        .prefetch_related('registros_produccion')
        .exclude(estado__in=['completado', 'cancelado'])
        .order_by('-fecha_actualizada', '-id')
    )

    def prioridad(p):
        produccion = (
            p.cantidad_producida > 0
            or any((r.cantidad or 0) > 0 for r in p.registros_produccion.all())
        )
        vigente_hoy = (
            p.fecha_inicio <= hoy <= p.fecha_termino
            if p.fecha_inicio and p.fecha_termino else False
        )
        return (
            1 if produccion else 0,
            1 if p.estado == 'en_proceso' else 0,
            1 if vigente_hoy else 0,
            p.fecha_actualizada,
            p.id,
        )

    por_maquina = {}
    for p in sorted(programaciones, key=prioridad, reverse=True):
        por_maquina.setdefault(p.maquina_id, p)

    # Se consultan todos los paros para que la justificación siga visible en
    # la tarjeta aunque el paro se haya cerrado. Los abiertos tienen prioridad
    # para el estado/contador; si no hay abiertos, se muestra el último motivo
    # registrado como referencia de la inactividad.
    paros = list(
        ParoMaquinaria.objects.select_related(
            'maquina', 'pedido_produccion', 'pedido_produccion__clave_pt', 'programacion', 'motivo'
        ).order_by('-desde', '-fecha', '-id')
    )
    paro_por_maquina = {}
    ultimo_paro_por_maquina = {}
    for paro in paros:
        maquina_id = paro.maquina_id
        if not maquina_id and getattr(paro, 'pedido_produccion', None):
            maquina_id = paro.pedido_produccion.maquina_asignada_id
        if maquina_id:
            ultimo_paro_por_maquina.setdefault(maquina_id, paro)
            if paro.hasta is None:
                paro_por_maquina.setdefault(maquina_id, paro)

    ids_pedidos = {p.pedido_id for p in por_maquina.values()}
    ids_pedidos |= {p.pedido_produccion_id for p in paros}
    aprov = _aprovisionadores(ids_pedidos)

    activas, inactivas = [], []
    for m in maquinas:
        paro = paro_por_maquina.get(m.id)
        prog = por_maquina.get(m.id)

        if paro:
            inactivas.append({
                'maquina': m,
                'estado': 'PARADA',
                'motivo': paro.categoria or 'Paro de maquinaria',
                'pedido': paro.pedido_produccion,
                'producto': getattr(getattr(paro.pedido_produccion, 'clave_pt', None), 'descripcion', ''),
                'odf': getattr(paro.pedido_produccion, 'odf', '-') if paro.pedido_produccion else '-',
                'odt': (paro.odt or getattr(paro.pedido_produccion, 'odf', '') or '-') ,
                'desde': paro.desde,
                'segundos_paro': max(0, int((timezone.now() - paro.desde).total_seconds())) if paro.desde else 0,
                'justificacion': paro.justificacion_paro or paro.descripcion_de_paro or paro.observaciones or '',
                'paro': paro,
                'aprovisionado_por': aprov.get(paro.pedido_produccion_id),
            })
        elif prog and (
            prog.estado == 'en_proceso'
            or prog.cantidad_producida > 0
            or (
                prog.estado == 'programado'
                and prog.fecha_inicio <= hoy <= prog.fecha_termino
            )
        ):
            activas.append({
                'maquina': m,
                'estado': 'ACTIVA',
                'programacion': prog,
                'pedido': prog.pedido,
                'producto': getattr(getattr(prog.pedido, 'clave_pt', None), 'descripcion', ''),
                'odf': getattr(prog.pedido, 'odf', '-') or '-',
                'avance': prog.progreso,
                'cantidad_producida': prog.cantidad_producida,
                'cantidad_ordenada': prog.cantidad_ordenada,
                'aprovisionado_por': aprov.get(prog.pedido_id),
                'operador_actual': _operador_actual(prog),
            })
        else:
            ultimo_paro = ultimo_paro_por_maquina.get(m.id)
            motivo_anterior = ''
            justificacion_anterior = ''
            odt_anterior = '-'
            pedido_anterior = None
            producto_anterior = ''
            if ultimo_paro:
                motivo_anterior = (
                    getattr(ultimo_paro.motivo, 'titulo', '')
                    or ultimo_paro.categoria
                    or 'Paro registrado anteriormente'
                )
                justificacion_anterior = (
                    ultimo_paro.justificacion_paro
                    or ultimo_paro.descripcion_de_paro
                    or ultimo_paro.observaciones
                    or ultimo_paro.descripcion
                    or ''
                )
                odt_anterior = ultimo_paro.odt or getattr(ultimo_paro.pedido_produccion, 'odf', '') or '-'
                pedido_anterior = ultimo_paro.pedido_produccion
                producto_anterior = getattr(getattr(pedido_anterior, 'clave_pt', None), 'descripcion', '')
            inactivas.append({
                'maquina': m,
                'estado': 'INACTIVA',
                'motivo': 'Sin producción activa',
                'motivo_paro': motivo_anterior,
                'pedido': pedido_anterior,
                'producto': producto_anterior,
                'odf': getattr(pedido_anterior, 'odf', '-') if pedido_anterior else '-',
                'odt': odt_anterior,
                'justificacion': justificacion_anterior or 'Pendiente: registra por qué está inactiva esta máquina.',
                'desde': None,
                'segundos_paro': 0,
                'paro': None,
                'ultimo_paro': ultimo_paro,
                'aprovisionado_por': aprov.get(pedido_anterior.id) if pedido_anterior else None,
            })
    return activas, inactivas


def dashboard_context():
    from pedidos_produccion.models import PedidoProduccion
    from programa_produccion.models import ProgramacionProduccion, RegistroProduccion
    from paros_maquinaria.models import ParoMaquinaria
    from escrap.models import Escrap
    from aprovisionamiento_materiales.models import AprovisionamientoMateriales, LoteExistencia
    from articulos_microsip.models import ArticuloMicrosip

    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)
    activas, inactivas = _machine_state()

    pedidos = PedidoProduccion.objects.all()
    produccion_mes = RegistroProduccion.objects.filter(fecha__gte=inicio_mes, fecha__lte=hoy)
    programaciones = ProgramacionProduccion.objects.exclude(estado='cancelado')
    ordenado = programaciones.aggregate(v=Sum('cantidad_ordenada'))['v'] or 0
    producido = programaciones.aggregate(v=Sum('cantidad_producida'))['v'] or 0
    cumplimiento = round((float(producido) / float(ordenado) * 100), 1) if ordenado else 0

    paros_mes = ParoMaquinaria.objects.filter(fecha__gte=inicio_mes, fecha__lte=hoy)
    scrap_mes = Escrap.objects.filter(fecha__gte=inicio_mes, fecha__lte=hoy)
    aprovisionamientos = AprovisionamientoMateriales.objects.all()
    inventario_kg = LoteExistencia.objects.aggregate(v=Sum('existencia'))['v'] or 0
    stock_bajo = ArticuloMicrosip.objects.filter(prioridad=1, stock__lte=0).count()

    odfs_con_aprov = pedidos.filter(aprovisionamientos__isnull=False).distinct().count()
    odfs_con_programacion = pedidos.filter(programaciones__isnull=False).distinct().count()
    odfs_con_produccion = pedidos.filter(programaciones__registros_produccion__isnull=False).distinct().count()
    odfs_con_scrap = pedidos.filter(escraps__isnull=False).distinct().count()
    paros_abiertos = paros_mes.filter(hasta__isnull=True).count()

    return {
        'hoy': hoy, 'inicio_mes': inicio_mes,
        'pedidos_total': pedidos.count(),
        'pedidos_pendientes': pedidos.filter(estado='pendiente').count(),
        'pedidos_progreso': pedidos.filter(estado='en_progreso').count(),
        'pedidos_completados': pedidos.filter(estado='completado').count(),
        'odf_total': pedidos.filter(tipo_documento='odf').count(),
        'muestras_total': pedidos.filter(tipo_documento='muestras').count(),
        'produccion_mes': produccion_mes.aggregate(v=Sum('cantidad'))['v'] or 0,
        'registros_produccion_mes': produccion_mes.count(),
        'cantidad_ordenada': ordenado, 'cantidad_producida': producido, 'cumplimiento': cumplimiento,
        'paros_mes': paros_mes.count(), 'horas_paro_mes': round(float(paros_mes.aggregate(v=Sum('total'))['v'] or 0), 2),
        'paros_abiertos': paros_abiertos,
        'scrap_mes_kg': round(float(scrap_mes.aggregate(v=Sum('cantidad_scrap'))['v'] or 0), 2),
        'aprovisionamientos_total': aprovisionamientos.count(),
        'aprovisionamientos_pendientes': aprovisionamientos.filter(completo=False).exclude(estado='cancelado').count(),
        'inventario_total': round(float(inventario_kg), 3), 'articulos_stock_critico': stock_bajo,
        'maquinas_activas': activas, 'maquinas_inactivas': inactivas,
        'maquinas_activas_count': len(activas), 'maquinas_inactivas_count': len(inactivas),
        'trazabilidad': {
            'odfs_con_aprovisionamiento': odfs_con_aprov,
            'odfs_con_programacion': odfs_con_programacion,
            'odfs_con_produccion': odfs_con_produccion,
            'odfs_con_scrap': odfs_con_scrap,
        },
    }


def resumen_ia():
    c = dashboard_context()
    return {
        'fecha': str(c['hoy']),
        'pedidos': {k: c[k] for k in ('pedidos_total','pedidos_pendientes','pedidos_progreso','pedidos_completados','odf_total','muestras_total')},
        'produccion': {k: c[k] for k in ('produccion_mes','registros_produccion_mes','cantidad_ordenada','cantidad_producida','cumplimiento')},
        'maquinas': {'activas': c['maquinas_activas_count'], 'inactivas': c['maquinas_inactivas_count'], 'detalle_activas': [
            {'maquina': x['maquina'].nombre, 'odf': x['odf'], 'producto': x['producto'], 'avance': x['avance'], 'producido': x['cantidad_producida'], 'ordenado': x['cantidad_ordenada']} for x in c['maquinas_activas']]},
        'paros': {'registros_mes': c['paros_mes'], 'horas_mes': c['horas_paro_mes'], 'abiertos': c['paros_abiertos']},
        'scrap': {'kg_mes': c['scrap_mes_kg']},
        'aprovisionamiento': {'total': c['aprovisionamientos_total'], 'pendientes': c['aprovisionamientos_pendientes']},
        'inventario': {'total_lotes_kg': c['inventario_total'], 'articulos_stock_critico': c['articulos_stock_critico']},
        'trazabilidad': c['trazabilidad'],
    }
