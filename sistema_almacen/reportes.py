from datetime import datetime
from io import BytesIO
from django.contrib.auth.decorators import login_required, user_passes_test # pyright: ignore[reportMissingModuleSource]
from django.http import HttpResponse, JsonResponse # pyright: ignore[reportMissingModuleSource]
from django.shortcuts import render # pyright: ignore[reportMissingModuleSource]
from django.utils import timezone # pyright: ignore[reportMissingModuleSource]
from openpyxl import Workbook # pyright: ignore[reportMissingModuleSource]
from openpyxl.styles import Font, PatternFill, Alignment # pyright: ignore[reportMissingModuleSource]
from openpyxl.utils import get_column_letter # pyright: ignore[reportMissingModuleSource]
from openpyxl.chart import BarChart, PieChart, LineChart, Reference # pyright: ignore[reportMissingModuleSource]
from openpyxl.chart.label import DataLabelList # pyright: ignore[reportMissingModuleSource]
from collections import OrderedDict


def _admin(user):
    return user.is_authenticated and (user.is_superuser or user.is_staff)


def _rows_for(dataset):
    from pedidos_produccion.models import PedidoProduccion
    from aprovisionamiento_materiales.models import AprovisionamientoMateriales, MaterialAprovisionado, LoteExistencia, ConsumoLote
    from programa_produccion.models import ProgramacionProduccion, RegistroProduccion
    from paros_maquinaria.models import ParoMaquinaria
    from escrap.models import Escrap
    from alta_productos_especificaciones.models import EspecificacionPT
    from articulos_microsip.models import ArticuloMicrosip
    from clientes.models import Cliente
    from maquinas.models import Maquina
    from moldes.models import Molde

    configs = {
        'pedidos': ('Pedidos de Producción', PedidoProduccion.objects.select_related('cliente','clave_pt','maquina_asignada').all(), [
            ('ID', lambda x: x.id), ('Tipo', lambda x: x.get_tipo_documento_display()), ('Pedido', lambda x: x.pedido),
            ('ODF', lambda x: x.odf), ('Lote', lambda x: x.lote), ('Clave PT', lambda x: x.clave_pt.clave if x.clave_pt_id else ''),
            ('Descripción', lambda x: x.clave_pt.descripcion if x.clave_pt_id else ''), ('Cliente', lambda x: x.cliente.nombre if x.cliente_id else ''),
            ('Cantidad requerida', lambda x: x.cantidad_requerida), ('Cantidad producida', lambda x: x.cantidad_producida),
            ('Fecha requerida', lambda x: x.fecha_requerida), ('Máquina', lambda x: x.maquina_asignada.nombre if x.maquina_asignada_id else ''),
            ('Estado', lambda x: x.get_estado_display()), ('Fecha captura', lambda x: x.fecha_capturada),]),
        'aprovisionamientos': ('Aprovisionamientos', AprovisionamientoMateriales.objects.select_related('pedido','articulo').prefetch_related('materiales__articulo').all(), [
            ('ID', lambda x: x.id), ('ODF', lambda x: x.pedido.odf if x.pedido_id else ''), ('Pedido', lambda x: x.pedido.pedido if x.pedido_id else ''),
            ('Clave PT', lambda x: x.articulo.clave if x.articulo_id else ''), ('Descripción PT', lambda x: x.articulo.descripcion if x.articulo_id else ''),
            ('Cantidad producción', lambda x: x.cantidad_produccion), ('KG requeridos', lambda x: x.kilos_requeridos), ('Estado', lambda x: x.get_estado_display()),
            ('Completo', lambda x: 'Sí' if x.completo else 'No'), ('Creado', lambda x: x.fecha_creacion), ('Actualizado', lambda x: x.fecha_actualizacion),]),
        'materiales': ('Materiales de Aprovisionamiento', MaterialAprovisionado.objects.select_related('aprovisionamiento__pedido','articulo').all(), [
            ('Aprovisionamiento', lambda x: x.aprovisionamiento_id), ('ODF', lambda x: x.aprovisionamiento.pedido.odf if x.aprovisionamiento.pedido_id else ''),
            ('Clave material', lambda x: x.articulo.clave), ('Descripción', lambda x: x.articulo.descripcion), ('UM', lambda x: x.articulo.unidad_medida),
            ('Porcentaje', lambda x: x.porcentaje), ('Cantidad requerida', lambda x: x.cantidad_requerida), ('Cantidad aprovisionada', lambda x: x.cantidad_aprovisonada),
            ('Lote', lambda x: x.numero_lote), ('Caducidad', lambda x: x.fecha_caducidad),]),
        'programa': ('Programa de Producción', ProgramacionProduccion.objects.select_related('pedido','maquina','pedido__cliente','pedido__clave_pt','aprovisionamiento').all(), [
            ('ID', lambda x: x.id), ('Prioridad', lambda x: None), ('ODF', lambda x: x.pedido.odf), ('Pedido', lambda x: x.pedido.pedido),
            ('Clave PT', lambda x: x.pedido.clave_pt.clave), ('Descripción', lambda x: x.pedido.clave_pt.descripcion), ('Cliente', lambda x: x.pedido.cliente.nombre),
            ('Máquina', lambda x: x.maquina.nombre), ('Fecha requerida', lambda x: x.fecha_requerido), ('Inicio', lambda x: x.fecha_inicio), ('Término', lambda x: x.fecha_termino),
            ('Cantidad ordenada', lambda x: x.cantidad_ordenada), ('Cantidad producida', lambda x: x.cantidad_producida), ('Avance %', lambda x: x.avance), ('Estado', lambda x: x.get_estado_display()),]),
        'produccion_turnos': ('Registros de Producción', RegistroProduccion.objects.select_related('programacion__pedido','programacion__maquina').all(), [
            ('ID', lambda x: x.id), ('ODF', lambda x: x.programacion.pedido.odf), ('Fecha', lambda x: x.fecha), ('Turno', lambda x: x.get_turno_display()),
            ('Máquina', lambda x: x.programacion.maquina.nombre), ('Cantidad', lambda x: x.cantidad), ('Operador', lambda x: x.operador), ('Notas', lambda x: x.notas),]),
        'paros': ('Paros de Maquinaria', ParoMaquinaria.objects.select_related('maquina', 'motivo').all(), [
            ('ID', lambda x: x.id), ('Fecha', lambda x: x.fecha), ('Máquina', lambda x: x.maquina.nombre if x.maquina_id else ''),
            ('Código', lambda x: x.codigo), ('Motivo', lambda x: x.motivo.titulo if x.motivo_id else ''),
            ('Categoría', lambda x: x.categoria), ('Área', lambda x: x.area), ('Turno', lambda x: x.yturno), ('Total horas', lambda x: x.total),
            ('ODT', lambda x: getattr(x,'odt','')), ('Validado', lambda x: 'Sí' if x.odt_validada else 'No'),]),
        'escrap': ('Escrap', Escrap.objects.select_related('pedido_produccion').all(), [
            ('ID', lambda x: x.id), ('Fecha', lambda x: x.fecha), ('ODF', lambda x: x.pedido_produccion.odf if getattr(x,'pedido_produccion_id',None) else ''),
            ('Cantidad Scrap', lambda x: x.cantidad_scrap), ('Máquina', lambda x: x.maquina.nombre if x.maquina_id else ''), ('Categoría', lambda x: x.categoria), ('Notas', lambda x: x.notas),]),
        'especificaciones': ('Especificaciones PT', EspecificacionPT.objects.select_related('molde_catalogo').all(), [
            ('ID', lambda x: x.id), ('Clave PT', lambda x: x.clave), ('Descripción', lambda x: x.descripcion), ('Máquina', lambda x: x.maquina),
            ('Ciclo', lambda x: x.ciclo), ('Cavidades', lambda x: x.cavidades), ('Peso', lambda x: x.peso), ('Peso pieza', lambda x: x.peso_pieza),
            ('Materia prima', lambda x: x.materia_prima), ('Nombre MP', lambda x: x.nombre_mp), ('Color', lambda x: x.color), ('Molde', lambda x: x.molde), ('Estado', lambda x: x.estado),]),
        'articulos': ('Artículos Microsip', ArticuloMicrosip.objects.select_related('cliente').all(), [
            ('ID', lambda x: x.id), ('Clave', lambda x: x.clave), ('Descripción', lambda x: x.descripcion), ('UM', lambda x: x.unidad_medida),
            ('Cliente', lambda x: x.cliente.nombre if x.cliente_id else ''),]),
        'clientes': ('Clientes', Cliente.objects.all(), [('ID', lambda x: x.id), ('Nombre', lambda x: x.nombre), ('Clasificación', lambda x: getattr(x,'clasificacion',''))]),
        'maquinas': ('Máquinas', Maquina.objects.all(), [('ID', lambda x: x.id), ('Nombre', lambda x: x.nombre), ('Tecnología', lambda x: x.tecnologia), ('Tipo', lambda x: x.tipo), ('Operadores estándar', lambda x: x.operadores_std), ('Trabajo hasta', lambda x: x.trabajo_hasta)]),
        'moldes': ('Moldes', Molde.objects.all(), [('ID', lambda x: x.id), ('Clave', lambda x: x.clave), ('Familia', lambda x: x.familia), ('UM', lambda x: x.unidad_medida), ('Descripción', lambda x: x.descripcion), ('Entradas', lambda x: x.entradas), ('Salidas', lambda x: x.salidas), ('Existencia', lambda x: x.existencia), ('Ubicación', lambda x: x.ubicacion), ('Status', lambda x: x.status), ('Observaciones', lambda x: x.observaciones)]),
        'consumos': ('Consumos por Lote', ConsumoLote.objects.select_related('material__articulo','material__aprovisionamiento__pedido','lote').all(), [
            ('ID', lambda x: x.id), ('Fecha', lambda x: x.fecha), ('ODF', lambda x: x.material.aprovisionamiento.pedido.odf if x.material.aprovisionamiento.pedido_id else ''),
            ('Clave material', lambda x: x.material.articulo.clave), ('Descripción', lambda x: x.material.articulo.descripcion),
            ('Lote', lambda x: x.lote.numero_lote), ('Cantidad descontada', lambda x: x.cantidad), ('Almacén', lambda x: x.lote.almacen),
            ('Existencia restante del lote', lambda x: x.lote.existencia),]),
        'existencias': ('Existencias PEPS', LoteExistencia.objects.select_related('articulo').all(), [('ID', lambda x: x.id), ('Clave', lambda x: x.articulo.clave), ('Descripción', lambda x: x.articulo.descripcion), ('Lote', lambda x: x.numero_lote), ('Existencia', lambda x: x.existencia), ('Almacén', lambda x: x.almacen), ('Ingreso', lambda x: x.fecha_ingreso), ('Caducidad', lambda x: x.fecha_caducidad)]),
    }
    return configs.get(dataset)



# ---------------------------------------------------------------------------
# Gráficos en Excel
# Cada especificación: (tipo, título, columna_categoría, [columnas_valor] | None, opciones)
#   tipo: 'bar' | 'pie' | 'line'      valor None => conteo de registros
#   opciones: top (N mayores), orden ('valor' | 'clave'), mes (agrupar fecha por mes)
# ---------------------------------------------------------------------------
CHARTS = {
    'pedidos': [
        ('pie', 'Pedidos por estado', 'Estado', None, {}),
        ('bar', 'Cantidad requerida por cliente (Top 10)', 'Cliente', ['Cantidad requerida'], {'top': 10}),
        ('bar', 'Pedidos por máquina', 'Máquina', None, {'top': 10}),
        ('bar', 'Requerida vs producida por estado', 'Estado', ['Cantidad requerida', 'Cantidad producida'], {}),
    ],
    'aprovisionamientos': [
        ('pie', 'Aprovisionamientos por estado', 'Estado', None, {}),
        ('bar', 'KG requeridos por Clave PT (Top 10)', 'Clave PT', ['KG requeridos'], {'top': 10}),
        ('line', 'Aprovisionamientos creados por mes', 'Creado', None, {'mes': True, 'orden': 'clave'}),
    ],
    'materiales': [
        ('bar', 'Cantidad aprovisionada por material (Top 10)', 'Clave material', ['Cantidad aprovisionada'], {'top': 10}),
        ('bar', 'Requerida vs aprovisionada (Top 10)', 'Clave material', ['Cantidad requerida', 'Cantidad aprovisionada'], {'top': 10}),
        ('bar', 'Cantidad aprovisionada por ODF (Top 10)', 'ODF', ['Cantidad aprovisionada'], {'top': 10}),
    ],
    'consumos': [
        ('bar', 'Cantidad descontada por material (Top 10)', 'Clave material', ['Cantidad descontada'], {'top': 10}),
        ('bar', 'Cantidad descontada por lote (Top 10)', 'Lote', ['Cantidad descontada'], {'top': 10}),
        ('line', 'Descuentos por mes', 'Fecha', ['Cantidad descontada'], {'mes': True, 'orden': 'clave'}),
    ],
    'programa': [
        ('pie', 'Programaciones por estado', 'Estado', None, {}),
        ('bar', 'Ordenada vs producida por máquina', 'Máquina', ['Cantidad ordenada', 'Cantidad producida'], {'top': 12}),
        ('bar', 'Cantidad ordenada por cliente (Top 10)', 'Cliente', ['Cantidad ordenada'], {'top': 10}),
    ],
    'produccion_turnos': [
        ('bar', 'Producción por turno', 'Turno', ['Cantidad'], {}),
        ('bar', 'Producción por máquina', 'Máquina', ['Cantidad'], {'top': 12}),
        ('line', 'Producción por mes', 'Fecha', ['Cantidad'], {'mes': True, 'orden': 'clave'}),
    ],
    'paros': [
        ('bar', 'Horas de paro por máquina', 'Máquina', ['Total horas'], {'top': 12}),
        ('pie', 'Paros por categoría', 'Categoría', None, {}),
        ('bar', 'Horas de paro por motivo (Top 10)', 'Motivo', ['Total horas'], {'top': 10}),
        ('line', 'Horas de paro por mes', 'Fecha', ['Total horas'], {'mes': True, 'orden': 'clave'}),
    ],
    'escrap': [
        ('bar', 'Scrap por categoría', 'Categoría', ['Cantidad Scrap'], {'top': 12}),
        ('bar', 'Scrap por máquina', 'Máquina', ['Cantidad Scrap'], {'top': 12}),
        ('line', 'Scrap por mes', 'Fecha', ['Cantidad Scrap'], {'mes': True, 'orden': 'clave'}),
    ],
    'especificaciones': [
        ('bar', 'Especificaciones por máquina', 'Máquina', None, {'top': 12}),
        ('pie', 'Especificaciones por estado', 'Estado', None, {}),
    ],
    'articulos': [('bar', 'Artículos por cliente (Top 10)', 'Cliente', None, {'top': 10})],
    'clientes': [('pie', 'Clientes por clasificación', 'Clasificación', None, {})],
    'maquinas': [('bar', 'Máquinas por tipo', 'Tipo', None, {}), ('pie', 'Máquinas por tecnología', 'Tecnología', None, {})],
    'moldes': [
        ('bar', 'Moldes por familia', 'Familia', None, {'top': 12}),
        ('pie', 'Moldes por status', 'Status', None, {}),
    ],
    'existencias': [
        ('bar', 'Existencia por material (Top 10)', 'Clave', ['Existencia'], {'top': 10}),
        ('bar', 'Existencia por almacén', 'Almacén', ['Existencia'], {'top': 10}),
        ('bar', 'Lotes con más existencia (Top 10)', 'Lote', ['Existencia'], {'top': 10}),
    ],
}


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _agregar(tabla, headers, cat_col, val_cols, opts):
    """Agrupa filas por categoría. Devuelve [(categoria, [v1, v2...])]."""
    if cat_col not in headers:
        return []
    ci = headers.index(cat_col)
    vis = [headers.index(c) for c in (val_cols or []) if c in headers]
    if val_cols and not vis:
        return []
    acum = OrderedDict()
    for fila in tabla:
        cat = fila[ci]
        if cat in (None, ''):
            cat = 'Sin dato'
        cat = str(cat)
        if opts.get('mes') and cat != 'Sin dato':
            cat = cat[:7]
        vals = acum.setdefault(cat, [0.0] * (len(vis) or 1))
        if vis:
            for k, vi in enumerate(vis):
                vals[k] += _num(fila[vi])
        else:
            vals[0] += 1
    items = list(acum.items())
    if opts.get('orden') == 'clave':
        items.sort(key=lambda x: x[0])
        if opts.get('top'):
            items = items[-opts['top']:]
    else:
        items.sort(key=lambda x: x[1][0], reverse=True)
        if opts.get('top'):
            items = items[:opts['top']]
    return items


def _agregar_graficos(wb, headers, tabla, dataset):
    specs = CHARTS.get(dataset)
    if not specs:
        return
    ws = wb.create_sheet('Gráficos')
    ws['A1'] = 'Gráficos del reporte'
    ws['A1'].font = Font(bold=True, size=14, color='1E40AF')
    ws['A2'] = f'Generado: {timezone.localtime().strftime("%Y-%m-%d %H:%M")} | Registros: {len(tabla)}'
    fila = 4
    graficos = 0
    for tipo, titulo, cat_col, val_cols, opts in specs:
        datos = _agregar(tabla, headers, cat_col, val_cols, opts)
        if not datos:
            continue
        nombres = val_cols or ['Registros']
        ws.cell(fila, 1, cat_col).font = Font(bold=True)
        for k, n in enumerate(nombres):
            ws.cell(fila, 2 + k, n).font = Font(bold=True)
        for i, (cat, vals) in enumerate(datos, 1):
            ws.cell(fila + i, 1, cat)
            for k, v in enumerate(vals):
                ws.cell(fila + i, 2 + k, round(v, 3))
        ultima = fila + len(datos)

        if tipo == 'pie':
            ch = PieChart()
            ch.dataLabels = DataLabelList()
            ch.dataLabels.showPercent = True
        elif tipo == 'line':
            ch = LineChart()
        else:
            ch = BarChart()
            ch.type = 'col'
        ch.title = titulo
        ch.height, ch.width = 8.5, 18
        ch.add_data(Reference(ws, min_col=2, max_col=1 + len(nombres), min_row=fila, max_row=ultima), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=fila + 1, max_row=ultima))
        if tipo != 'pie':
            ch.x_axis.delete = False
            ch.y_axis.delete = False
            ch.x_axis.title = cat_col
            ch.y_axis.title = 'Registros' if not val_cols else (nombres[0] if len(nombres) == 1 else 'Cantidad')
            if len(nombres) == 1:
                ch.legend = None
        ws.add_chart(ch, f'{get_column_letter(2 + len(nombres) + 1)}{fila}')
        graficos += 1
        fila += max(len(datos) + 3, 19)
    ws.column_dimensions['A'].width = 32
    for c in 'BCD':
        ws.column_dimensions[c].width = 20
    if not graficos:
        ws['A4'] = 'No hay datos suficientes para generar gráficos.'


def _excel_response(title, rows, columns, filename, dataset=None):
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append([c[0] for c in columns])
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='1E40AF')
        cell.alignment = Alignment(horizontal='center', vertical='center')
    tabla = []
    for obj in rows:
        vals = []
        for _, getter in columns:
            try:
                value = getter(obj)
            except Exception:
                value = ''
            if isinstance(value, (datetime,)):
                value = value.replace(tzinfo=None)
            vals.append(value)
        ws.append(vals)
        tabla.append(vals)
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        max_len = min(max(len(str(c.value or '')) for c in col) + 2, 45)
        ws.column_dimensions[letter].width = max(10, max_len)
    if dataset:
        _agregar_graficos(wb, [c[0] for c in columns], tabla, dataset)
    out = BytesIO()
    wb.save(out)
    out.seek(0)
    response = HttpResponse(out.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{filename}.xlsx"'
    return response


@login_required
def index(request):
    from sistema_almacen.operacion import dashboard_context
    datasets = [
        ('pedidos','Pedidos de Producción'),('aprovisionamientos','Aprovisionamientos'),('materiales','Materiales de Aprovisionamiento'),
        ('programa','Programa de Producción'),('produccion_turnos','Registros de Producción'),('paros','Paros de Maquinaria'),
        ('consumos','Consumos por Lote (descuentos automáticos)'),('escrap','Escrap'),('especificaciones','Especificaciones PT'),('articulos','Artículos Microsip'),('clientes','Clientes'),
        ('maquinas','Máquinas'),('moldes','Moldes'),('existencias','Existencias PEPS')]
    from sistema_almacen.dashboard_direccion import rango_periodo
    desde, hasta, periodo = rango_periodo(request)
    return render(request, 'informes_powerbi/index.html', {
        'datasets': datasets, 'operacion': dashboard_context(),
        'desde': desde.isoformat(), 'hasta': hasta.isoformat(), 'periodo': periodo,
    })


@login_required
def export_excel(request, dataset):
    config = _rows_for(dataset)
    if not config:
        return JsonResponse({'error':'Reporte no disponible'}, status=404)
    title, rows, columns = config
    # Priority is recalculated at export time using the same operational ordering.
    if dataset == 'programa':
        rows = list(rows)
        for i, obj in enumerate(rows, 1):
            obj._export_priority = i
        columns = [(name, (lambda x: x._export_priority) if name == 'Prioridad' else getter) for name, getter in columns]
    return _excel_response(title, rows, columns, f"Everest_{dataset}_{timezone.localdate().isoformat()}", dataset)


def powerbi_data(request):
    expected = __import__('os').environ.get('POWERBI_API_TOKEN', '')
    supplied = request.GET.get('token', '')
    if expected and supplied != expected:
        return JsonResponse({'error':'Token Power BI inválido'}, status=403)
    if not expected and not request.user.is_staff:
        return JsonResponse({'error':'Configure POWERBI_API_TOKEN para acceso externo'}, status=403)
    result = {}
    for key in ['pedidos','aprovisionamientos','consumos','programa','produccion_turnos','paros','escrap','existencias']:
        title, rows, columns = _rows_for(key)
        data = []
        for obj in rows:
            row = {}
            for name, getter in columns:
                try: row[name] = getter(obj)
                except Exception: row[name] = ''
            for k,v in row.items():
                if hasattr(v, 'isoformat'):
                    row[k] = v.isoformat()
                elif hasattr(v, 'quantize'):
                    row[k] = float(v)
            data.append(row)
        result[key] = data
    return JsonResponse({'generated_at': timezone.now().isoformat(), 'system':'Sistema de Producción Everest', 'data':result})
