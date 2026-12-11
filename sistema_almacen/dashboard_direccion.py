# -*- coding: utf-8 -*-
"""Dashboard de Alta Dirección.

Combina en una sola vista los reportes operativos del sistema:
Pedidos/ODF -> Aprovisionamiento -> Programa -> Producción -> Paros -> Scrap
-> Inventario, con indicadores cruzados por máquina y por ODF.

Definiciones (se muestran también en pantalla):
  * Disponibilidad = hrs trabajadas / (hrs trabajadas + hrs de paro)
  * Rendimiento    = piezas reales / piezas teóricas (3600 / ciclo x cavidades x hrs trabajadas), tope 100 %
  * Calidad        = kg buenos / (kg buenos + kg de scrap)
  * OEE estimado   = Disponibilidad x Rendimiento x Calidad
"""
from collections import defaultdict
from datetime import date, datetime, timedelta
from io import BytesIO

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------
def _f(v, nd=2):
    try:
        return round(float(v or 0), nd)
    except (TypeError, ValueError):
        return 0.0


def _pct(num, den, nd=1):
    return round(num * 100.0 / den, nd) if den else None


def _parse(v):
    try:
        return datetime.strptime(str(v), '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return None


def rango_periodo(request):
    """Lee ?periodo=&desde=&hasta= y devuelve (desde, hasta, etiqueta)."""
    hoy = timezone.localdate()
    periodo = request.GET.get('periodo') or '90d'
    desde, hasta = _parse(request.GET.get('desde')), _parse(request.GET.get('hasta'))
    if desde and hasta:
        periodo = 'custom'
    elif periodo == 'mes':
        desde, hasta = hoy.replace(day=1), hoy
    elif periodo == 'mes_ant':
        hasta = hoy.replace(day=1) - timedelta(days=1)
        desde = hasta.replace(day=1)
    elif periodo == '30d':
        desde, hasta = hoy - timedelta(days=29), hoy
    elif periodo == 'anio':
        desde, hasta = date(hoy.year, 1, 1), hoy
    elif periodo == 'todo':
        desde, hasta = date(2000, 1, 1), hoy
    else:
        periodo = '90d'
        desde, hasta = hoy - timedelta(days=89), hoy
    if desde > hasta:
        desde, hasta = hasta, desde
    return desde, hasta, periodo


def _bucket(d, dias):
    """Agrupa fechas según la longitud del periodo (día / semana / mes)."""
    if dias <= 45:
        return d.isoformat(), d.strftime('%d/%m')
    if dias <= 200:
        lunes = d - timedelta(days=d.weekday())
        return lunes.isoformat(), 'Sem ' + lunes.strftime('%d/%m')
    return d.strftime('%Y-%m'), d.strftime('%m/%Y')


# ----------------------------------------------------------------------------
# Cálculo principal
# ----------------------------------------------------------------------------
def construir_dashboard(desde, hasta):
    from pedidos_produccion.models import PedidoProduccion
    from programa_produccion.models import ProgramacionProduccion, RegistroProduccion
    from paros_maquinaria.models import ParoMaquinaria
    from escrap.models import Escrap
    from aprovisionamiento_materiales.models import AprovisionamientoMateriales, LoteExistencia
    from articulos_microsip.models import ArticuloMicrosip

    hoy = timezone.localdate()
    dias = (hasta - desde).days + 1

    registros = list(
        RegistroProduccion.objects.filter(fecha__gte=desde, fecha__lte=hasta)
        .select_related('programacion', 'programacion__maquina', 'programacion__pedido')
    )
    paros = list(
        ParoMaquinaria.objects.filter(fecha__gte=desde, fecha__lte=hasta)
        .select_related('maquina', 'motivo')
    )
    scraps = list(
        Escrap.objects.filter(fecha__gte=desde, fecha__lte=hasta)
        .select_related('maquina', 'pedido_produccion', 'programacion', 'programacion__pedido')
    )

    maq = defaultdict(lambda: {
        'piezas': 0, 'horas': 0.0, 'teorico': 0.0, 'kg_buenos': 0.0,
        'paro_h': 0.0, 'paros': 0, 'scrap_kg': 0.0,
    })
    tend = defaultdict(lambda: {'label': '', 'piezas': 0, 'paro_h': 0.0, 'scrap_kg': 0.0})
    turnos = defaultdict(int)

    # --- Producción ---
    for r in registros:
        prog = r.programacion
        nombre = prog.maquina.nombre if prog.maquina_id else 'Sin máquina'
        peso = _f(getattr(prog.pedido, 'peso', 0), 4)
        horas = _f(r.horas_trabajadas)
        m = maq[nombre]
        m['piezas'] += r.cantidad
        m['horas'] += horas
        m['kg_buenos'] += r.cantidad * peso / 1000.0
        ciclo, cav = _f(prog.ciclo_segundos), int(prog.cavidades or 0)
        if ciclo > 0 and cav > 0:
            m['teorico'] += horas * 3600.0 / ciclo * cav
        k, lab = _bucket(r.fecha, dias)
        tend[k]['label'] = lab
        tend[k]['piezas'] += r.cantidad
        turnos[r.get_turno_display()] += r.cantidad

    # --- Paros ---
    paros_motivo = defaultdict(float)
    paros_cat = defaultdict(float)
    paros_area = defaultdict(float)
    for p in paros:
        nombre = p.maquina.nombre if p.maquina_id else 'Sin máquina'
        h = _f(p.total)
        maq[nombre]['paro_h'] += h
        maq[nombre]['paros'] += 1
        paros_motivo[p.motivo.titulo if p.motivo_id else (p.categoria or 'Sin motivo')] += h
        paros_cat[p.categoria or 'Sin categoría'] += h
        paros_area[p.area or 'Sin área'] += h
        k, lab = _bucket(p.fecha, dias)
        tend[k]['label'] = lab
        tend[k]['paro_h'] += h

    # --- Scrap ---
    scrap_cat = defaultdict(float)
    for s in scraps:
        nombre = s.maquina.nombre if s.maquina_id else 'Sin máquina'
        kg = _f(s.cantidad_scrap)
        maq[nombre]['scrap_kg'] += kg
        scrap_cat[s.categoria or 'Sin categoría'] += kg
        k, lab = _bucket(s.fecha, dias)
        tend[k]['label'] = lab
        tend[k]['scrap_kg'] += kg

    # --- Scorecard por máquina ---
    maquinas = []
    for nombre, m in maq.items():
        disp = _pct(m['horas'], m['horas'] + m['paro_h'])
        rend = min(100.0, _pct(m['piezas'], m['teorico'])) if m['teorico'] else None
        cal = _pct(m['kg_buenos'], m['kg_buenos'] + m['scrap_kg']) if m['kg_buenos'] > 0 else None
        oee = None
        if disp is not None and rend is not None and cal is not None:
            oee = round(disp * rend * cal / 10000.0, 1)
        maquinas.append({
            'maquina': nombre, 'piezas': m['piezas'], 'horas': _f(m['horas']),
            'paro_h': _f(m['paro_h']), 'paros': m['paros'], 'scrap_kg': _f(m['scrap_kg']),
            'scrap_pct': _pct(m['scrap_kg'], m['kg_buenos'] + m['scrap_kg']) if m['kg_buenos'] > 0 else None,
            'disponibilidad': disp, 'rendimiento': rend, 'calidad': cal, 'oee': oee,
        })
    maquinas.sort(key=lambda x: -x['piezas'])

    # --- Totales / KPIs ---
    tot_piezas = sum(m['piezas'] for m in maquinas)
    tot_horas = sum(m['horas'] for m in maquinas)
    tot_paro = sum(m['paro_h'] for m in maquinas)
    tot_scrap = sum(m['scrap_kg'] for m in maquinas)
    tot_teorico = sum(v['teorico'] for v in maq.values())
    tot_kg_buenos = sum(v['kg_buenos'] for v in maq.values())
    disp_g = _pct(tot_horas, tot_horas + tot_paro)
    rend_g = min(100.0, _pct(tot_piezas, tot_teorico)) if tot_teorico else None
    cal_g = _pct(tot_kg_buenos, tot_kg_buenos + tot_scrap) if tot_kg_buenos > 0 else None
    oee_g = round(disp_g * rend_g * cal_g / 10000.0, 1) if None not in (disp_g, rend_g, cal_g) else None

    progs_activas = ProgramacionProduccion.objects.exclude(estado='cancelado')
    ordenada = sum(p.cantidad_ordenada for p in progs_activas)
    producida = sum(p.cantidad_producida for p in progs_activas)

    # --- ODF: trazabilidad completa y semáforo ---
    prog_qs = (progs_activas.select_related('pedido', 'pedido__cliente', 'pedido__clave_pt', 'maquina')
               .prefetch_related('paros', 'escraps'))
    odfs = []
    for p in prog_qs:
        ped = p.pedido
        req = p.fecha_requerido or getattr(ped, 'fecha_requerida', None)
        faltan = (req - hoy).days if req else None
        avance = _pct(p.cantidad_producida, p.cantidad_ordenada, 1) or 0
        if p.estado == 'completado' or avance >= 100:
            sem = 'ok'
        elif faltan is not None and faltan < 0:
            sem = 'rojo'
        elif faltan is not None and faltan <= 3:
            sem = 'amarillo'
        else:
            sem = 'verde'
        odfs.append({
            'odf': ped.odf or ped.pedido, 'pedido': ped.pedido,
            'cliente': ped.cliente.nombre if ped.cliente_id else '',
            'producto': ped.clave_pt.descripcion if ped.clave_pt_id else '',
            'maquina': p.maquina.nombre if p.maquina_id else '',
            'ordenada': p.cantidad_ordenada, 'producida': p.cantidad_producida,
            'saldo': p.cantidad_ordenada - p.cantidad_producida, 'avance': avance,
            'requerida': req.isoformat() if req else '', 'faltan': faltan,
            'paro_h': _f(sum(x.total for x in p.paros.all())),
            'scrap_kg': _f(sum(x.cantidad_scrap for x in p.escraps.all())),
            'estado': p.get_estado_display(), 'semaforo': sem,
        })
    orden_sem = {'rojo': 0, 'amarillo': 1, 'verde': 2, 'ok': 3}
    odfs.sort(key=lambda x: (orden_sem[x['semaforo']], x['faltan'] if x['faltan'] is not None else 9999))

    # --- Pipeline (trazabilidad) ---
    pedidos = PedidoProduccion.objects.all()
    pipeline = [
        {'etapa': 'Pedidos / ODF', 'valor': pedidos.count()},
        {'etapa': 'Aprovisionadas', 'valor': pedidos.filter(aprovisionamientos__isnull=False).distinct().count()},
        {'etapa': 'Programadas', 'valor': pedidos.filter(programaciones__isnull=False).distinct().count()},
        {'etapa': 'Con producción', 'valor': pedidos.filter(programaciones__registros_produccion__isnull=False).distinct().count()},
        {'etapa': 'Completadas', 'valor': pedidos.filter(estado='completado').count()},
    ]
    estados_pedido = dict(PedidoProduccion.ESTADOS)
    pedidos_estado = [{'estado': estados_pedido.get(e, e), 'valor': n} for e, n in
                      _contar(pedidos, 'estado')]

    # --- Aprovisionamiento e inventario ---
    aprov = AprovisionamientoMateriales.objects.all()
    aprov_pend = aprov.filter(completo=False).exclude(estado='cancelado').count()
    estados_aprov = dict(AprovisionamientoMateriales.ESTADO_CHOICES)
    aprov_estado = [{'estado': estados_aprov.get(e, e), 'valor': n} for e, n in _contar(aprov, 'estado')]

    lotes = LoteExistencia.objects.filter(existencia__gt=0)
    # Solo se suman lotes cuya unidad es Kgs: el resto (Pza) no es comparable en kilos.
    inv_total = _f(sum(l.existencia for l in lotes.filter(articulo__unidad_medida__iexact='Kgs')), 1)
    lotes_caducados = lotes.filter(fecha_caducidad__lt=hoy).count()
    lotes_por_caducar = lotes.filter(fecha_caducidad__gte=hoy, fecha_caducidad__lte=hoy + timedelta(days=30)).count()
    stock_critico = ArticuloMicrosip.objects.filter(prioridad=1, stock__lte=0).count()

    # --- Alertas automáticas ---
    alertas = []
    rojas = [o for o in odfs if o['semaforo'] == 'rojo']
    amar = [o for o in odfs if o['semaforo'] == 'amarillo']
    if rojas:
        alertas.append({'nivel': 'danger', 'texto': f"{len(rojas)} ODF vencidas sin completar: " + ', '.join(o['odf'] for o in rojas[:4]) + ('…' if len(rojas) > 4 else '')})
    if amar:
        alertas.append({'nivel': 'warning', 'texto': f"{len(amar)} ODF vencen en 3 días o menos: " + ', '.join(o['odf'] for o in amar[:4])})
    sin_duracion = sum(1 for p in paros if not p.total)
    if sin_duracion:
        alertas.append({'nivel': 'info', 'texto': f'{sin_duracion} paro(s) del periodo tienen duración 0 h; capturar horas y minutos para que cuenten en disponibilidad y OEE.'})
    abiertos = sum(1 for p in paros if p.hasta is None and p.desde is not None)
    if abiertos:
        alertas.append({'nivel': 'warning', 'texto': f'{abiertos} paro(s) abiertos en el periodo.'})
    if cal_g is not None and cal_g < 97:
        alertas.append({'nivel': 'danger' if cal_g < 94 else 'warning', 'texto': f'Calidad (kg buenos vs scrap) en {cal_g}%: revisar scrap por categoría.'})
    if disp_g is not None and disp_g < 85:
        alertas.append({'nivel': 'warning', 'texto': f'Disponibilidad en {disp_g}%: {_f(tot_paro,1)} h de paro vs {_f(tot_horas,1)} h trabajadas.'})
    if stock_critico:
        alertas.append({'nivel': 'danger', 'texto': f'{stock_critico} artículo(s) de prioridad 1 sin existencia.'})
    if lotes_caducados:
        alertas.append({'nivel': 'danger', 'texto': f'{lotes_caducados} lote(s) con existencia ya caducados.'})
    if lotes_por_caducar:
        alertas.append({'nivel': 'warning', 'texto': f'{lotes_por_caducar} lote(s) caducan en los próximos 30 días.'})
    if aprov_pend:
        alertas.append({'nivel': 'info', 'texto': f'{aprov_pend} aprovisionamiento(s) pendientes de completar.'})

    peor = max((m for m in maquinas if m['paro_h'] > 0), key=lambda x: x['paro_h'], default=None)
    top_motivo = max(paros_motivo.items(), key=lambda kv: kv[1], default=None)
    lectura = []
    if tot_piezas:
        lectura.append(f"En el periodo se produjeron {tot_piezas:,} piezas en {_f(tot_horas,1)} h trabajadas; el avance global del programa es {_pct(producida, ordenada) or 0}% ({producida:,} de {ordenada:,}).")
    else:
        lectura.append('No hay producción registrada en el periodo seleccionado.')
    if oee_g is not None:
        lectura.append(f"El OEE estimado es {oee_g}% (disponibilidad {disp_g}%, rendimiento {rend_g}%, calidad {cal_g}%).")
    if peor and top_motivo:
        lectura.append(f"La máquina con más paro es {peor['maquina']} ({peor['paro_h']} h); el motivo principal es «{top_motivo[0]}» con {_f(top_motivo[1],1)} h.")
    if tot_scrap:
        if tot_kg_buenos > 0:
            lectura.append(f"El scrap acumulado es {_f(tot_scrap,1)} kg ({_pct(tot_scrap, tot_kg_buenos + tot_scrap) or 0}% del material procesado).")
        else:
            lectura.append(f"Se registraron {_f(tot_scrap,1)} kg de scrap, pero sin producción capturada en el periodo para compararlo.")
    if rojas:
        lectura.append(f"Atención: {len(rojas)} ODF ya pasaron su fecha requerida sin completarse.")

    orden = sorted(tend.items())
    return {
        'periodo': {'desde': desde.isoformat(), 'hasta': hasta.isoformat(), 'dias': dias},
        'generado': timezone.localtime().strftime('%d/%m/%Y %H:%M'),
        'kpis': {
            'piezas': tot_piezas, 'horas': _f(tot_horas, 1), 'paro_h': _f(tot_paro, 1),
            'scrap_kg': _f(tot_scrap, 1), 'scrap_pct': _pct(tot_scrap, tot_kg_buenos + tot_scrap) if tot_kg_buenos > 0 else None,
            'disponibilidad': disp_g, 'rendimiento': rend_g, 'calidad': cal_g, 'oee': oee_g,
            'cumplimiento': _pct(producida, ordenada), 'ordenada': ordenada, 'producida': producida,
            'odf_vencidas': len(rojas), 'odf_riesgo': len(amar),
            'aprov_pendientes': aprov_pend, 'inventario_kg': inv_total,
            'stock_critico': stock_critico, 'lotes_por_caducar': lotes_por_caducar,
        },
        'tendencia': {
            'labels': [v['label'] for _, v in orden],
            'piezas': [v['piezas'] for _, v in orden],
            'paro_h': [_f(v['paro_h']) for _, v in orden],
            'scrap_kg': [_f(v['scrap_kg']) for _, v in orden],
        },
        'maquinas': maquinas,
        'odfs': odfs,
        'pipeline': pipeline, 'pedidos_estado': pedidos_estado, 'aprov_estado': aprov_estado,
        'turnos': [{'turno': k, 'valor': v} for k, v in turnos.items()],
        'paros_motivo': _top(paros_motivo, 8), 'paros_categoria': _top(paros_cat, 6), 'paros_area': _top(paros_area, 6),
        'scrap_categoria': _top(scrap_cat, 6),
        'alertas': alertas, 'lectura': lectura,
    }


def _contar(qs, campo):
    from django.db.models import Count
    return [(r[campo], r['n']) for r in qs.values(campo).annotate(n=Count('id')).order_by('-n')]


def _top(d, n):
    items = sorted(d.items(), key=lambda kv: -kv[1])[:n]
    return [{'nombre': k, 'valor': _f(v)} for k, v in items]


# ----------------------------------------------------------------------------
# Vistas
# ----------------------------------------------------------------------------
@login_required
def dashboard_direccion(request):
    desde, hasta, periodo = rango_periodo(request)
    return render(request, 'informes_powerbi/dashboard_direccion.html', {
        'desde': desde.isoformat(), 'hasta': hasta.isoformat(), 'periodo': periodo,
    })


@login_required
def dashboard_direccion_data(request):
    desde, hasta, _ = rango_periodo(request)
    return JsonResponse(construir_dashboard(desde, hasta))


@login_required
def dashboard_direccion_excel(request):
    """Excel consolidado: una hoja por cada vista combinada del dashboard."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    desde, hasta, _ = rango_periodo(request)
    d = construir_dashboard(desde, hasta)
    wb = Workbook()
    head_fill = PatternFill('solid', fgColor='001066')

    def hoja(titulo, headers, filas, primera=False):
        ws = wb.active if primera else wb.create_sheet()
        ws.title = titulo[:31]
        ws.append(headers)
        for c in ws[1]:
            c.font = Font(bold=True, color='FFFFFF')
            c.fill = head_fill
            c.alignment = Alignment(horizontal='center')
        for fila in filas:
            ws.append(fila)
        for i, h in enumerate(headers, 1):
            ancho = max([len(str(h))] + [len(str(f[i - 1])) for f in filas[:200]]) + 3
            ws.column_dimensions[get_column_letter(i)].width = min(ancho, 45)
        ws.freeze_panes = 'A2'

    k = d['kpis']
    filas = [
        ('Periodo', f"{desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')}"),
        ('Generado', d['generado']),
        ('Piezas producidas', k['piezas']), ('Horas trabajadas', k['horas']), ('Horas de paro', k['paro_h']),
        ('Scrap (kg)', k['scrap_kg']), ('Scrap (%)', k['scrap_pct']),
        ('Disponibilidad (%)', k['disponibilidad']), ('Rendimiento (%)', k['rendimiento']),
        ('Calidad (%)', k['calidad']), ('OEE estimado (%)', k['oee']),
        ('Cumplimiento del programa (%)', k['cumplimiento']),
        ('ODF vencidas', k['odf_vencidas']), ('ODF en riesgo (≤3 días)', k['odf_riesgo']),
        ('Aprovisionamientos pendientes', k['aprov_pendientes']), ('Inventario en lotes (kg)', k['inventario_kg']),
        ('Artículos prioridad 1 sin stock', k['stock_critico']),
    ]
    hoja('Resumen', ['Indicador', 'Valor'], filas, primera=True)
    hoja('Por máquina',
         ['Máquina', 'Piezas', 'Hrs trabajadas', 'Hrs paro', 'Paros', 'Scrap kg', 'Scrap %', 'Disponibilidad %', 'Rendimiento %', 'Calidad %', 'OEE %'],
         [[m['maquina'], m['piezas'], m['horas'], m['paro_h'], m['paros'], m['scrap_kg'], m['scrap_pct'],
           m['disponibilidad'], m['rendimiento'], m['calidad'], m['oee']] for m in d['maquinas']])
    hoja('ODF trazabilidad',
         ['ODF', 'Pedido', 'Cliente', 'Producto', 'Máquina', 'Ordenada', 'Producida', 'Saldo', 'Avance %',
          'Fecha requerida', 'Días restantes', 'Paro h', 'Scrap kg', 'Estado', 'Semáforo'],
         [[o['odf'], o['pedido'], o['cliente'], o['producto'], o['maquina'], o['ordenada'], o['producida'], o['saldo'],
           o['avance'], o['requerida'], o['faltan'], o['paro_h'], o['scrap_kg'], o['estado'], o['semaforo']] for o in d['odfs']])
    hoja('Paros por motivo', ['Motivo', 'Horas'], [[x['nombre'], x['valor']] for x in d['paros_motivo']])
    hoja('Scrap por categoría', ['Categoría', 'Kg'], [[x['nombre'], x['valor']] for x in d['scrap_categoria']])
    t = d['tendencia']
    hoja('Tendencia', ['Periodo', 'Piezas', 'Horas de paro', 'Scrap kg'],
         [[t['labels'][i], t['piezas'][i], t['paro_h'][i], t['scrap_kg'][i]] for i in range(len(t['labels']))])
    hoja('Alertas', ['Nivel', 'Alerta'], [[a['nivel'], a['texto']] for a in d['alertas']])

    out = BytesIO()
    wb.save(out)
    resp = HttpResponse(out.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = f'attachment; filename="Everest_Dashboard_Direccion_{timezone.localdate().isoformat()}.xlsx"'
    return resp
