from django.utils import timezone # pyright: ignore[reportMissingModuleSource]
from django.shortcuts import render, redirect, get_object_or_404 # pyright: ignore[reportMissingModuleSource]
from django.contrib.auth.decorators import login_required # pyright: ignore[reportMissingModuleSource]
from django.http import JsonResponse, HttpResponse # pyright: ignore[reportMissingModuleSource]
from django.contrib import messages # pyright: ignore[reportMissingModuleSource]
from django.core.exceptions import PermissionDenied
from django.db import transaction
from decimal import Decimal
from .models import PedidoProduccion, ODFHistorialCambio
from .forms import PedidoProduccionForm
from maquinas.models import Maquina
from reportlab.lib.pagesizes import letter # pyright: ignore[reportMissingModuleSource]
from reportlab.lib import colors # pyright: ignore[reportMissingModuleSource]
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle # pyright: ignore[reportMissingModuleSource]
from reportlab.lib.units import inch # pyright: ignore[reportMissingModuleSource]
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable # pyright: ignore[reportMissingModuleSource]
from reportlab.lib.enums import TA_CENTER, TA_LEFT # pyright: ignore[reportMissingModuleSource]
from io import BytesIO


# Campos estructurales de la ODF: solo el administrador puede cambiarlos.
CAMPOS_SOLO_ADMIN = ('tipo_documento', 'clave_pt', 'cliente')


def _ids_odf_bloqueadas(pedido_ids=None):
    """IDs de pedidos cuyos materiales ya fueron liberados/descontados."""
    from aprovisionamiento_materiales.models import AprovisionamientoMateriales, ConsumoLote
    liberados = AprovisionamientoMateriales.objects.filter(completo=True, pedido__isnull=False)
    consumidos = ConsumoLote.objects.filter(material__aprovisionamiento__pedido__isnull=False, revertido=False)
    if pedido_ids is not None:
        liberados = liberados.filter(pedido_id__in=pedido_ids)
        consumidos = consumidos.filter(material__aprovisionamiento__pedido_id__in=pedido_ids)
    ids = set(liberados.values_list('pedido_id', flat=True))
    ids |= set(consumidos.values_list('material__aprovisionamiento__pedido_id', flat=True))
    return ids


def _puede_administrar_odf(user):
    """Superusuario o usuario con permiso explícito de cambio de ODF."""
    return bool(
        user.is_authenticated and (
            user.is_superuser or user.is_staff or
            user.has_perm('pedidos_produccion.change_pedidoproduccion')
        )
    )


def _validar_edicion_odf(request, pedido):
    """Permite editar al creador o a editores autorizados.

    El creador o editor autorizado puede modificar la ODF liberada. Los cambios
    que afectan PT/cliente/cantidad disparan conciliación PEPS transaccional.
    """
    es_admin_odf = _puede_administrar_odf(request.user)
    es_creador = pedido.creado_por_id == request.user.id
    if not (es_admin_odf or es_creador):
        raise PermissionDenied(
            'No tienes permiso para modificar esta ODF. Solicita el permiso '
            '"Cambiar pedido de producción" al administrador.'
        )
    # Los creadores conservan su permiso de edición también después de liberar.
    # La conciliación PEPS se ejecuta dentro de la misma transacción del cambio.



def _reconciliar_aprovisionamiento_peps(pedido, valores_anteriores, usuario):
    """Recalcula el BOM y vuelve a aplicar PEPS si la ODF ya estaba liberada.

    Todo se ejecuta dentro de la transacción de edición del pedido. Si el stock
    no alcanza, se revierte tanto la edición como la restitución/reconsumo.
    """
    claves_cambiadas = any([
        valores_anteriores.get('clave_pt_id') != pedido.clave_pt_id,
        valores_anteriores.get('cliente_id') != pedido.cliente_id,
        valores_anteriores.get('cantidad_requerida') != pedido.cantidad_requerida,
    ])
    if not claves_cambiadas:
        return None

    from aprovisionamiento_materiales.models import (
        AprovisionamientoMateriales, MaterialAprovisionado, MaterialLoteAsignado,
        RequerimientoMaterialPT, ConsumoLote, LogAprovisionamiento,
    )
    from aprovisionamiento_materiales.views import (
        _restituir_consumos, _consumir_material, _kilos_requeridos,
        _tolerancia_peso, _cantidad_requerida_material,
    )
    from articulos_microsip.models import ArticuloMicrosip
    from django.db.models import Sum

    completados = list(AprovisionamientoMateriales.objects.select_for_update()
        .filter(pedido=pedido, completo=True, estado='completo').order_by('-fecha_actualizacion', '-id'))
    if not completados:
        return {'estado': 'sin_liberar', 'mensaje': 'El pedido cambió; no había aprovisionamiento liberado que conciliar.'}

    # Un pedido puede tener borradores y liberaciones históricas. Se conserva
    # todo el historial, pero solo la liberación más reciente queda activa.
    activo = completados[0]
    todos_materiales = MaterialAprovisionado.objects.filter(aprovisionamiento__in=completados)
    consumos = ConsumoLote.objects.filter(material__in=todos_materiales)
    _restituir_consumos(consumos)

    anteriores = completados[1:]
    for apv_anterior in anteriores:
        apv_anterior.completo = False
        apv_anterior.estado = 'cancelado'
        apv_anterior.save(update_fields=['completo', 'estado', 'fecha_actualizacion'])
        LogAprovisionamiento.objects.create(
            aprovisionamiento=apv_anterior, accion='cancelar',
            descripcion=f'Liberación sustituida por conciliación automática de la ODF {pedido.odf or pedido.pedido}. Se conserva el documento histórico.',
            usuario=getattr(usuario, 'username', str(usuario)),
        )

    # Identifica los materiales que pertenecían al BOM anterior para retirar
    # únicamente los renglones obsoletos; los materiales manuales se conservan.
    old_pt = valores_anteriores.get('clave_pt_id')
    old_cliente = valores_anteriores.get('cliente_id')
    old_reqs = RequerimientoMaterialPT.objects.filter(clave_pt_id=old_pt, activo=True)
    old_exactos = old_reqs.filter(cliente_id=old_cliente)
    if old_exactos.exists():
        old_reqs = old_exactos
    old_material_ids = set(old_reqs.values_list('clave_material_id', flat=True))

    reqs = RequerimientoMaterialPT.objects.select_related('clave_material').filter(
        clave_pt_id=pedido.clave_pt_id, activo=True
    )
    exactos = reqs.filter(cliente_id=pedido.cliente_id)
    if exactos.exists():
        reqs = exactos
    reqs = list(reqs.order_by('material_tipo', 'id'))
    new_material_ids = {r.clave_material_id for r in reqs}

    # Especificación y peso de la nueva versión del pedido.
    esp = None
    try:
        from alta_productos_especificaciones.services import obtener_especificacion_pedido
        esp = obtener_especificacion_pedido(pedido)
    except Exception:
        esp = None
    peso_base = float((esp.peso if esp and esp.peso else 0) or pedido.clave_pt.peso_cantidad_pieza or pedido.peso or 0)
    kilos = _kilos_requeridos(pedido.cantidad_requerida, peso_base, _tolerancia_peso(esp))

    existentes = {m.articulo_id: m for m in activo.materiales.select_related('articulo').all()}
    # Elimina únicamente los renglones del BOM anterior que ya no forman parte
    # del BOM nuevo; no toca los materiales manuales añadidos por el usuario.
    for articulo_id in old_material_ids - new_material_ids:
        material = existentes.get(articulo_id)
        if material:
            material.cantidad_requerida = Decimal('0')
            material.cantidad_aprovisonada = Decimal('0')
            material.save(update_fields=['cantidad_requerida', 'cantidad_aprovisonada'])

    resumen = []
    for req in reqs:
        cantidad = Decimal(str(_cantidad_requerida_material(req, pedido.cantidad_requerida, kilos, esp) or 0))
        if cantidad <= 0:
            continue
        material = existentes.get(req.clave_material_id)
        if material is None:
            material = MaterialAprovisionado.objects.create(
                aprovisionamiento=activo, articulo=req.clave_material,
                porcentaje=Decimal('0'), cantidad_requerida=cantidad,
                cantidad_aprovisonada=cantidad,
            )
        else:
            material.cantidad_requerida = cantidad
            material.cantidad_aprovisonada = cantidad
            material.numero_lote = ''
            material.fecha_caducidad = None
            material.save(update_fields=['cantidad_requerida', 'cantidad_aprovisonada', 'numero_lote', 'fecha_caducidad'])
            MaterialLoteAsignado.objects.filter(material=material).delete()
        resumen.append({'clave': req.clave_material.clave, 'cantidad': str(cantidad)})

    # Reconsume los materiales manuales conservados y los nuevos requerimientos
    # del BOM por PEPS, en orden determinista. Cualquier faltante aborta todo.
    activo.cantidad_produccion = pedido.cantidad_requerida
    activo.kilos_requeridos = Decimal(str(kilos or 0))
    activo.save(update_fields=['cantidad_produccion', 'kilos_requeridos', 'fecha_actualizacion'])
    consumos_nuevos = []
    for material in activo.materiales.select_related('articulo').order_by('id'):
        cantidad = Decimal(material.cantidad_aprovisonada or 0)
        if cantidad <= 0:
            continue
        lotes = _consumir_material(material, cantidad, [])
        consumos_nuevos.append({'clave': material.articulo.clave, 'cantidad': str(cantidad), 'lotes': lotes})

    LogAprovisionamiento.objects.create(
        aprovisionamiento=activo, accion='actualizar',
        descripcion=(f'Conciliación automática PEPS por edición de ODF {pedido.odf or pedido.pedido}. '
                     f'PT: {pedido.clave_pt.clave}; cantidad: {pedido.cantidad_requerida}. '
                     f'Materiales recalculados: {len(resumen)}. Consumos re-aplicados por lote.'),
        usuario=getattr(usuario, 'username', str(usuario)),
    )
    return {'estado': 'conciliado', 'materiales': resumen, 'consumos': consumos_nuevos}


def _guardar_pedido_con_historial(form, pedido, usuario):
    """Guarda la ODF, audita diferencias y concilia PEPS si cambia su BOM."""
    campos = ('tipo_documento','pedido','odf','lote','fecha_solicitud','fecha_requerida','dias','cliente_id','clave_pt_id','cantidad_requerida','notas','ciclo','cavidad','peso','tiempo_soplado','tipo_maquina','maquina_asignada_id','especificacion_id')
    anterior = {}
    if pedido.pk:
        for campo in campos:
            valor = getattr(pedido, campo, None)
            anterior[campo] = valor.isoformat() if hasattr(valor, 'isoformat') else (str(valor) if valor is not None else None)
    valores_anteriores = {
        'clave_pt_id': pedido.clave_pt_id,
        'cliente_id': pedido.cliente_id,
        'cantidad_requerida': pedido.cantidad_requerida,
    }
    with transaction.atomic():
        obj = form.save()
        conciliacion = _reconciliar_aprovisionamiento_peps(obj, valores_anteriores, usuario)
        cambios = {}
        for campo in campos:
            valor = getattr(obj, campo, None)
            nuevo = valor.isoformat() if hasattr(valor, 'isoformat') else (str(valor) if valor is not None else None)
            if anterior.get(campo) != nuevo:
                cambios[campo] = {'anterior': anterior.get(campo), 'nuevo': nuevo}
        if conciliacion:
            cambios['conciliacion_peps'] = conciliacion
        if cambios:
            ODFHistorialCambio.objects.create(pedido=obj, usuario=usuario, cambios=cambios)
    return obj


def _form_edicion(request, pedido, data=None):
    """Formulario de edición; el usuario no admin no puede tocar campos estructurales."""
    form = PedidoProduccionForm(data, instance=pedido) if data is not None else PedidoProduccionForm(instance=pedido)
    if not _puede_administrar_odf(request.user):
        for nombre in CAMPOS_SOLO_ADMIN:
            if nombre in form.fields:
                form.fields[nombre].disabled = True
        # Folio ODF y lote son identificadores controlados por administración.
        for nombre in ('odf', 'lote'):
            if nombre in form.fields:
                form.fields[nombre].disabled = True
    else:
        # Los editores autorizados pueden corregir identificadores capturados mal.
        for nombre in ('odf', 'lote'):
            if nombre in form.fields:
                form.fields[nombre].widget.attrs.pop('readonly', None)
                form.fields[nombre].widget.attrs.pop('tabindex', None)
    return form


@login_required
def index(request):
    # Handle POST for creating or editing
    pedido_id = request.POST.get('pedido_id')
    if request.method == 'POST' and pedido_id:
        # Editing existing pedido
        pedido_obj = get_object_or_404(PedidoProduccion, id=pedido_id)
        _validar_edicion_odf(request, pedido_obj)
        form = _form_edicion(request, pedido_obj, request.POST)
        if form.is_valid():
            _guardar_pedido_con_historial(form, pedido_obj, request.user)
            messages.success(request, 'Pedido de producción actualizado exitosamente. Se registró el historial de cambios.')
            return redirect('pedidos_produccion:index')
        else:
            messages.error(request, 'No se pudo guardar la ODF: ' + '; '.join(
                f'{campo}: {", ".join(errores)}' for campo, errores in form.errors.items()
            ))
            return redirect('pedidos_produccion:index')
    elif request.method == 'POST':
        form = PedidoProduccionForm(request.POST)
        if form.is_valid():
            pedido_nuevo = form.save(commit=False)
            pedido_nuevo.creado_por = request.user
            pedido_nuevo.save()
            form.save_m2m()
            messages.success(request, 'Pedido de producción creado exitosamente.')
            return redirect('pedidos_produccion:index')
    else:
        form = PedidoProduccionForm()

    # Get search query
    search_query = request.GET.get('search', '')
    pedidos = PedidoProduccion.objects.all().order_by('-fecha_capturada')
    
    if search_query:
        # Search by ID or Pedido number
        if search_query.isdigit():
            pedidos = pedidos.filter(id=search_query)
        else:
            pedidos = pedidos.filter(pedido__icontains=search_query)

    # Permiso y motivo de bloqueo por fila (botón Editar)
    pedidos = list(pedidos)
    bloqueados = _ids_odf_bloqueadas([p.id for p in pedidos])
    for p in pedidos:
        es_admin_odf = _puede_administrar_odf(request.user)
        es_dueno = p.creado_por_id == request.user.id
        p.odf_bloqueada = p.id in bloqueados
        p.puede_editar = bool(es_admin_odf or es_dueno)
        if not (es_admin_odf or es_dueno):
            p.motivo_bloqueo = 'Solo el creador o un usuario con permiso de edición puede modificarla.'
        elif p.odf_bloqueada:
            p.motivo_bloqueo = 'ODF liberada: los cambios de PT/cliente/cantidad se concilian automáticamente contra inventario PEPS.'
        else:
            p.motivo_bloqueo = ''

    # Get all machines for the modal
    maquinas = Maquina.objects.all()
    from articulos_microsip.models import ArticuloMicrosip
    articulos_pt = ArticuloMicrosip.objects.filter(cliente__isnull=False).select_related('cliente').order_by('clave')

    return render(request, 'pedidos_produccion/index.html', {
        'form': form,
        'pedidos': pedidos,
        'maquinas': maquinas,
        'articulos_pt': articulos_pt,
        'search_query': search_query,
    })


@login_required
def get_pedido_json(request, pedido_id):
    """AJAX endpoint to get pedido data as JSON"""
    pedido = get_object_or_404(PedidoProduccion, id=pedido_id)
    data = {
        'id': pedido.id,
        'tipo_documento': pedido.tipo_documento,
        'tipo_documento_display': pedido.get_tipo_documento_display(),
        'folio': pedido.folio,
        'pedido': pedido.pedido,
        'odf': pedido.odf,
        'lote': pedido.lote,
        'fecha_solicitud': pedido.fecha_solicitud.strftime('%Y-%m-%d'),
        'fecha_requerida': pedido.fecha_requerida.strftime('%Y-%m-%d'),
        'dias': pedido.dias,
        'cliente': pedido.cliente_id,
        'cliente_nombre': pedido.cliente.nombre if pedido.cliente else '',
        'clave_pt': pedido.clave_pt_id,
        'clave_pt_clave': pedido.clave_pt.clave if pedido.clave_pt else '',
        'descripcion_articulo': pedido.clave_pt.descripcion if pedido.clave_pt else '',
        'cantidad_requerida': pedido.cantidad_requerida,
        'notas': pedido.notas,
        'ciclo': pedido.ciclo,
        'cavidad': pedido.cavidad,
        'peso': pedido.peso,
        'tiempo_soplado': pedido.tiempo_soplado,
        'tipo_maquina': pedido.tipo_maquina,
        'maquina_asignada': pedido.maquina_asignada_id,
        'maquina_nombre': pedido.maquina_asignada.nombre if pedido.maquina_asignada else '',
        'especificacion': pedido.especificacion_id or '',
        'estado': pedido.estado,
    }
    return JsonResponse(data)


@login_required
def editar_pedido(request, pedido_id):
    """View to edit a pedido"""
    pedido = get_object_or_404(PedidoProduccion, id=pedido_id)
    _validar_edicion_odf(request, pedido)
    if request.method == 'POST':
        form = _form_edicion(request, pedido, request.POST)
        if form.is_valid():
            _guardar_pedido_con_historial(form, pedido, request.user)
            messages.success(request, 'Pedido de producción actualizado exitosamente. Se registró el historial de cambios.')
            return redirect('pedidos_produccion:index')
    else:
        form = _form_edicion(request, pedido)
    
    maquinas = Maquina.objects.all()
    from articulos_microsip.models import ArticuloMicrosip
    articulos_pt = ArticuloMicrosip.objects.filter(cliente__isnull=False).select_related('cliente').order_by('clave')
    return render(request, 'pedidos_produccion/index.html', {
        'form': form,
        'pedidos': PedidoProduccion.objects.all().order_by('-fecha_capturada'),
        'maquinas': maquinas,
        'articulos_pt': articulos_pt,
        'edit_mode': True,
        'edit_pedido_id': pedido_id,
    })

@login_required
def get_articulo_por_clave(request):
    """Devuelve la información del artículo a partir de la Clave PT escrita.

    La búsqueda es exacta e insensible a mayúsculas/minúsculas. Solo devuelve
    artículos del catálogo PT (con cliente asignado), que es el mismo catálogo
    aceptado por PedidoProduccionForm.
    """
    from articulos_microsip.models import ArticuloMicrosip

    clave = (request.GET.get('clave') or '').strip()
    if not clave:
        return JsonResponse({'found': False, 'error': 'Escriba una Clave PT.'}, status=400)

    articulo = (
        ArticuloMicrosip.objects
        .filter(cliente__isnull=False, clave__iexact=clave)
        .select_related('cliente')
        .first()
    )
    if articulo is None:
        return JsonResponse({
            'found': False,
            'clave': clave,
            'error': f'La Clave PT "{clave}" no existe en el catálogo PT.',
        })

    return JsonResponse({
        'found': True,
        'id': articulo.id,
        'clave': articulo.clave,
        'descripcion': articulo.descripcion,
        'cliente_id': articulo.cliente_id,
        'cliente_nombre': articulo.cliente.nombre if articulo.cliente else '',
        'unidad_medida': articulo.unidad_medida,
    })


@login_required
def get_articulo_info(request, articulo_id):
    """AJAX endpoint to get article information"""
    from articulos_microsip.models import ArticuloMicrosip
    try:
        articulo = ArticuloMicrosip.objects.get(id=articulo_id)
        return JsonResponse({
            'descripcion': articulo.descripcion,
            'clave': articulo.clave,
            'cliente_id': articulo.cliente_id,
            'cliente_nombre': articulo.cliente.nombre if articulo.cliente else '',
        })
    except ArticuloMicrosip.DoesNotExist:
        return JsonResponse({'error': 'Artículo no encontrado'}, status=404)


@login_required
def get_especificacion_maquina(request):
    """Devuelve ciclo, cavidades y peso de la especificación PT para la máquina seleccionada."""
    from alta_productos_especificaciones.models import EspecificacionPT

    # El selector Clave PT es un ModelChoiceField de ArticuloMicrosip, por lo
    # que su value HTML es el ID del artículo, NO la clave alfanumérica.
    # Aceptamos articulo_id como parámetro principal y clave_pt como respaldo
    # para compatibilidad con llamadas anteriores.
    articulo_id = (request.GET.get('articulo_id') or '').strip()
    clave_pt = (request.GET.get('clave_pt') or '').strip()
    maquina_id = request.GET.get('maquina_id')

    if not maquina_id or (not articulo_id and not clave_pt):
        return JsonResponse({
            'found': False,
            'error': 'Se requiere Clave PT y máquina.'
        }, status=400)

    try:
        maquina = Maquina.objects.get(pk=maquina_id)
    except (Maquina.DoesNotExist, ValueError, TypeError):
        return JsonResponse({'found': False, 'error': 'Máquina no encontrada.'}, status=404)

    if articulo_id:
        try:
            from articulos_microsip.models import ArticuloMicrosip
            articulo = ArticuloMicrosip.objects.get(pk=articulo_id)
            clave_pt = (articulo.clave or '').strip()
        except (ArticuloMicrosip.DoesNotExist, ValueError, TypeError):
            return JsonResponse({'found': False, 'error': 'Artículo/PT no encontrado.'}, status=404)

    # Una misma PT puede tener varias especificaciones para la misma máquina
    # (molde, ciclo o peso distintos). Se devuelven todas y el usuario elige;
    # nunca se toma arbitrariamente la de otra máquina.
    from alta_productos_especificaciones.services import listar_especificaciones_pt
    specs = listar_especificaciones_pt(clave_pt, maquina)

    if not specs:
        return JsonResponse({
            'found': False,
            'clave_pt': clave_pt,
            'maquina': maquina.nombre,
            'message': f'No existe una especificación para {clave_pt} en la máquina {maquina.nombre}.',
        })

    def _fila(spec):
        partes = [spec.molde or 'Sin molde', f'Ciclo {float(spec.ciclo or 0):g}', f'{spec.cavidades or 0} cav.', f'{float(spec.peso or 0):g} g']
        if spec.color:
            partes.append(spec.color)
        return {
            'id': spec.id,
            'etiqueta': ' · '.join(partes),
            'clave_pt': spec.clave,
            'maquina': spec.maquina,
            'ciclo': float(spec.ciclo or 0),
            'cavidad': spec.cavidades or 0,
            'peso': float(spec.peso or 0),
            'peso_pieza': float(spec.peso_pieza or 0),
            'tiempo_soplado': float(spec.tiempo_soplado or 0),
            'tipo_mp': spec.tipo_mp or '',
            'color': spec.color or '',
            'molde': spec.molde or '',
            'linea': spec.linea or '',
            'grupo': spec.grup or '',
        }

    filas = [_fila(sp) for sp in specs]
    preferida = (request.GET.get('especificacion_id') or '').strip()
    seleccionada = next((f for f in filas if str(f['id']) == preferida), filas[0])

    respuesta = dict(seleccionada)   # compatibilidad: datos de la seleccionada al nivel raíz
    respuesta.update({
        'found': True,
        'seleccionada_id': seleccionada['id'],
        'especificaciones': filas,
    })
    return JsonResponse(respuesta)

@login_required
def generar_pdf_pedido(request, pedido_id):
    """Generate PDF for a specific order"""
    pedido = get_object_or_404(PedidoProduccion, id=pedido_id)
    
    # Create a file-like buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object, using the buffer as its "file"
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#34495e'),
        spaceAfter=12,
        fontName='Helvetica-Bold'
    )
    
    normal_style = styles["Normal"]
    normal_style.fontSize = 10
    normal_style.leading = 14
    
    # Title
    elements.append(Paragraph("ORDEN DE PRODUCCIÓN", title_style))
    elements.append(Spacer(1, 20))
    
    # Order Info Section
    elements.append(Paragraph("Información del Pedido", subtitle_style))
    
    # Create table for order info
    order_data = [
        ['Clave PT:', pedido.clave_pt.clave if pedido.clave_pt else 'N/A'],
        ['Descripción del Artículo:', pedido.clave_pt.descripcion if pedido.clave_pt else 'N/A'],

        ['Cantidad Requerida:', str(pedido.cantidad_requerida)],
        ['Notas:', pedido.notas or 'N/A'],
        ['', ''],
        ['Tipo:', pedido.get_tipo_documento_display()],
        ['Folio:', pedido.pedido],
        ['ODF / Molde:', pedido.odf or 'N/A'],
        ['Lote:', pedido.lote],
        ['Fecha Solicitud:', pedido.fecha_solicitud.strftime('%d/%m/%Y')],
        ['Fecha Requerida:', pedido.fecha_requerida.strftime('%d/%m/%Y')],
        ['Días:', str(pedido.dias) if pedido.dias else 'N/A'],
        ['Cliente:', pedido.cliente.nombre if pedido.cliente else 'N/A'],
    ]
    
    order_table = Table(order_data, colWidths=[2*inch, 4*inch])
    order_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2c3e50')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#2c3e50')),
    ]))
    
    elements.append(order_table)
    elements.append(Spacer(1, 20))
    
    # Production Details Section
    elements.append(Paragraph("Detalles de Producción", subtitle_style))
    
    production_data = [
        ['Tipo Máquina:', pedido.tipo_maquina or 'N/A'],
        ['Ciclo:', str(pedido.ciclo) if pedido.ciclo else 'N/A'],
        ['Cavidad:', str(pedido.cavidad) if pedido.cavidad else 'N/A'],
        ['Peso:', str(pedido.peso) if pedido.peso else 'N/A'],
        ['Máquina Asignada:', pedido.maquina_asignada.nombre if pedido.maquina_asignada else 'No asignada'],
    ]
    
    production_table = Table(production_data, colWidths=[2*inch, 4*inch])
    production_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2c3e50')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#2c3e50')),
    ]))
    
    elements.append(production_table)
    elements.append(Spacer(1, 30))
    
    # Status and dates
    status_data = [
        ['Estado:', pedido.get_estado_display()],
        ['Fecha Capturada:', pedido.fecha_capturada.strftime('%d/%m/%Y %H:%M')],
        ['Cantidad Producida:', str(pedido.cantidad_producida)],
    ]
    
    status_table = Table(status_data, colWidths=[2*inch, 4*inch])
    status_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#d5dbdb')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2c3e50')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#2c3e50')),
    ]))
    
    elements.append(status_table)
    
    # Build PDF
    doc.build(elements)
    
    # FileResponse sets the Content-Disposition header so that browsers
    # present the option to save the file.
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="pedido_{pedido.pedido}.pdf"'
    
    return response


@login_required
def imprimir_odf_registro_actividad(request, pedido_id):
    """Generate ODF Registro de Actividad PDF — a printable production order 
    sheet with activity log table for the factory floor."""
    pedido = get_object_or_404(PedidoProduccion, id=pedido_id)
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=50, leftMargin=50,
                            topMargin=40, bottomMargin=30)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # === COLORS ===
    PRIMARY = colors.HexColor('#1a237e')       # Dark blue
    SECONDARY = colors.HexColor('#0d47a1')     # Medium blue  
    ACCENT = colors.HexColor('#1565c0')        # Light blue
    LIGHT_BG = colors.HexColor('#e8eaf6')      # Very light blue
    HEADER_BG = colors.HexColor('#1a237e')     # Dark blue header
    WHITE = colors.white
    BLACK = colors.HexColor('#212121')
    GRAY = colors.HexColor('#757575')
    LIGHT_GRAY = colors.HexColor('#f5f5f5')
    
    # === STYLES ===
    company_style = ParagraphStyle(
        'Company', fontSize=16, fontName='Helvetica-Bold',
        textColor=PRIMARY, alignment=TA_CENTER, spaceAfter=2,
    )
    subtitle_company = ParagraphStyle(
        'SubCompany', fontSize=8, fontName='Helvetica',
        textColor=GRAY, alignment=TA_CENTER, spaceAfter=10,
    )
    title_style = ParagraphStyle(
        'MainTitle', fontSize=14, fontName='Helvetica-Bold',
        textColor=WHITE, alignment=TA_CENTER, spaceAfter=0,
        backColor=HEADER_BG, borderPadding=8,
    )
    section_style = ParagraphStyle(
        'Section', fontSize=10, fontName='Helvetica-Bold',
        textColor=PRIMARY, spaceAfter=4, spaceBefore=10,
    )
    label_style = ParagraphStyle(
        'Label', fontSize=9, fontName='Helvetica-Bold',
        textColor=BLACK, alignment=TA_LEFT,
    )
    value_style = ParagraphStyle(
        'Value', fontSize=9, fontName='Helvetica',
        textColor=BLACK, alignment=TA_LEFT,
    )
    small_style = ParagraphStyle(
        'Small', fontSize=7, fontName='Helvetica',
        textColor=GRAY, alignment=TA_CENTER,
    )
    footer_style = ParagraphStyle(
        'Footer', fontSize=7, fontName='Helvetica',
        textColor=GRAY, alignment=TA_CENTER,
    )
    
    # === HELPER: Create labeled info table ===
    def make_info_row(label, value, bold=True):
        label = label.replace('_', ' ').title()
        value_str = str(value) if value is not None else '—'
        return [Paragraph(f'<b>{label}</b>', label_style),
                Paragraph(value_str, value_style)]
    
    # === 1. HEADER / COMPANY ===
    elements.append(Paragraph("EVEREST", company_style))
    elements.append(Paragraph("SISTEMA DE PRODUCCIÓN — ORDEN DE FABRICACIÓN", subtitle_company))
    elements.append(Spacer(1, 2))
    
    # === 2. TITLE BAR ===
    elements.append(Paragraph("ORDEN DE PRODUCCIÓN / REGISTRO DE ACTIVIDAD", title_style))
    elements.append(Spacer(1, 8))
    
    # === 3. ORDER INFO SECTION ===
    elements.append(Paragraph("▸ DATOS GENERALES", section_style))
    
    # Gather order info
    info_data = [
        [Paragraph('<b>Tipo:</b>', label_style), Paragraph(pedido.get_tipo_documento_display() or '—', value_style),
         Paragraph('<b>Folio:</b>', label_style), Paragraph(pedido.pedido or '—', value_style)],
        [Paragraph('<b>ODF / Molde:</b>', label_style), Paragraph(pedido.odf or '—', value_style),
         Paragraph('<b>Lote:</b>', label_style), Paragraph(pedido.lote or '—', value_style)],
        [Paragraph('<b>Fecha Solicitud:</b>', label_style), Paragraph(pedido.fecha_solicitud.strftime('%d/%m/%Y') if pedido.fecha_solicitud else '—', value_style),
         Paragraph('<b>Fecha Requerida:</b>', label_style), Paragraph(pedido.fecha_requerida.strftime('%d/%m/%Y') if pedido.fecha_requerida else '—', value_style)],
        [Paragraph('<b>Cliente:</b>', label_style), Paragraph(pedido.cliente.nombre if pedido.cliente else '—', value_style),
         Paragraph('<b>Clave PT:</b>', label_style), Paragraph(pedido.clave_pt.clave if pedido.clave_pt else '—', value_style)],
        [Paragraph('<b>Días:</b>', label_style), Paragraph(str(pedido.dias) if pedido.dias is not None else '—', value_style),
         Paragraph('', label_style), Paragraph('', value_style)],
    ]
    
    info_table = Table(info_data, colWidths=[1*inch, 2.2*inch, 1*inch, 2.2*inch])
    info_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#bdbdbd')),
        ('BOX', (0, 0), (-1, -1), 1.5, PRIMARY),
        ('BACKGROUND', (0, 0), (-1, -1), WHITE),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [WHITE, LIGHT_GRAY]),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 6))
    
    # === 4. ARTICLE & PRODUCTION SPECS ===
    elements.append(Paragraph("▸ ARTÍCULO / ESPECIFICACIONES TÉCNICAS", section_style))
    
    article_data = [
        [Paragraph('<b>Descripción del Artículo:</b>', label_style),
         Paragraph(pedido.clave_pt.descripcion if pedido.clave_pt else '—', value_style)],
        [Paragraph('<b>Cantidad Requerida:</b>', label_style),
         Paragraph(f'<b>{pedido.cantidad_requerida}</b> piezas' if pedido.cantidad_requerida else '—', value_style)],
        [Paragraph('<b>Notas / Observaciones:</b>', label_style),
         Paragraph(pedido.notas or '—', value_style)],
    ]
    
    article_table = Table(article_data, colWidths=[1.8*inch, 4.6*inch])
    article_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#bdbdbd')),
        ('BOX', (0, 0), (-1, -1), 1.5, PRIMARY),
        ('BACKGROUND', (0, 0), (-1, -1), WHITE),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [WHITE, LIGHT_GRAY]),
    ]))
    elements.append(article_table)
    elements.append(Spacer(1, 4))
    
    # === 5. PRODUCTION SPECS TABLE ===
    prod_spec_data = [
        [Paragraph('<b>Tipo Máquina:</b>', label_style), Paragraph(pedido.tipo_maquina or '—', value_style),
         Paragraph('<b>Máquina Asignada:</b>', label_style), Paragraph(pedido.maquina_asignada.nombre if pedido.maquina_asignada else 'No asignada', value_style)],
        [Paragraph('<b>Ciclo (seg):</b>', label_style), Paragraph(str(pedido.ciclo) if pedido.ciclo else '—', value_style),
         Paragraph('<b>Cavidad:</b>', label_style), Paragraph(str(pedido.cavidad) if pedido.cavidad else '—', value_style)],
        [Paragraph('<b>Peso (gr):</b>', label_style), Paragraph(str(pedido.peso) if pedido.peso else '—', value_style),
         Paragraph('<b>Estado:</b>', label_style), Paragraph(pedido.get_estado_display() if pedido.estado else '—', value_style)],
    ]
    
    prod_spec_table = Table(prod_spec_data, colWidths=[1.1*inch, 1.5*inch, 1.2*inch, 1.6*inch])
    prod_spec_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#bdbdbd')),
        ('BOX', (0, 0), (-1, -1), 1.5, PRIMARY),
        ('BACKGROUND', (0, 0), (-1, -1), WHITE),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [WHITE, LIGHT_GRAY]),
    ]))
    elements.append(prod_spec_table)
    elements.append(Spacer(1, 10))
    
    # === 6. ACTIVITY LOG TABLE ===
    elements.append(Paragraph("▸ REGISTRO DE ACTIVIDAD / PRODUCCIÓN", section_style))
    
    # Empty rows for manual filling during production
    activity_header = [
        Paragraph('<b>No.</b>', ParagraphStyle('th', parent=label_style, alignment=TA_CENTER, fontSize=8, textColor=WHITE)),
        Paragraph('<b>Turno</b>', ParagraphStyle('th', parent=label_style, alignment=TA_CENTER, fontSize=8, textColor=WHITE)),
        Paragraph('<b>Hora Inicio</b>', ParagraphStyle('th', parent=label_style, alignment=TA_CENTER, fontSize=8, textColor=WHITE)),
        Paragraph('<b>Hora Fin</b>', ParagraphStyle('th', parent=label_style, alignment=TA_CENTER, fontSize=8, textColor=WHITE)),
        Paragraph('<b>Cantidad</b>', ParagraphStyle('th', parent=label_style, alignment=TA_CENTER, fontSize=8, textColor=WHITE)),
        Paragraph('<b>Incidencias / Observaciones</b>', ParagraphStyle('th', parent=label_style, alignment=TA_CENTER, fontSize=8, textColor=WHITE)),
        Paragraph('<b>Firma</b>', ParagraphStyle('th', parent=label_style, alignment=TA_CENTER, fontSize=8, textColor=WHITE)),
    ]
    
    activity_rows = [activity_header]
    # Add 12 empty rows for manual writing
    for i in range(12):
        row_num = i + 1
        activity_rows.append([
            Paragraph(str(row_num), ParagraphStyle('td', parent=value_style, alignment=TA_CENTER)),
            Paragraph('', ParagraphStyle('td', parent=value_style, fontSize=8)),
            Paragraph('', ParagraphStyle('td', parent=value_style, fontSize=8)),
            Paragraph('', ParagraphStyle('td', parent=value_style, fontSize=8)),
            Paragraph('', ParagraphStyle('td', parent=value_style, fontSize=8)),
            Paragraph('', ParagraphStyle('td', parent=value_style, fontSize=8)),
            Paragraph('', ParagraphStyle('td', parent=value_style, fontSize=8)),
        ])
    
    activity_table = Table(activity_rows, colWidths=[0.35*inch, 0.7*inch, 0.75*inch, 0.75*inch, 0.65*inch, 2.0*inch, 0.7*inch])
    activity_table.setStyle(TableStyle([
        # Header style
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        # Body style
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),  # Tall rows for writing
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#90a4ae')),
        ('BOX', (0, 0), (-1, -1), 1.5, PRIMARY),
        # Alternating row colors for body rows
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_GRAY]),
    ]))
    elements.append(activity_table)
    elements.append(Spacer(1, 12))
    
    # === 7. SUMMARY / TOTALS ===
    elements.append(Paragraph("▸ RESUMEN DE PRODUCCIÓN", section_style))
    
    summary_data = [
        [Paragraph('<b>Total Programado:</b>', label_style),
         Paragraph(f'{pedido.cantidad_requerida} piezas' if pedido.cantidad_requerida else '0 piezas', value_style),
         Paragraph('<b>Total Producido:</b>', label_style),
         Paragraph(f'{pedido.cantidad_producida} piezas', ParagraphStyle('val', parent=value_style, textColor=ACCENT, fontName='Helvetica-Bold'))],
    ]
    # Add empty totals row for manual filling
    empty_summary = Paragraph('_______________', ParagraphStyle('fill', parent=value_style, alignment=TA_CENTER))
    summary_data.append([
        Paragraph('<b>Total Turno 1:</b>', label_style), empty_summary,
        Paragraph('<b>Total Turno 2:</b>', label_style), empty_summary,
    ])
    summary_data.append([
        Paragraph('<b>Total Turno 3:</b>', label_style), empty_summary,
        Paragraph('<b>Scrap (kg):</b>', label_style), empty_summary,
    ])
    
    summary_table = Table(summary_data, colWidths=[1.2*inch, 1.3*inch, 1.2*inch, 1.7*inch])
    summary_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#bdbdbd')),
        ('BOX', (0, 0), (-1, -1), 1.5, PRIMARY),
        ('BACKGROUND', (0, 0), (-1, -1), WHITE),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [WHITE, LIGHT_GRAY]),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 16))
    
    # === 8. SIGNATURES ===
    sig_data = [
        ['', '', '', ''],
        ['', '', '', ''],
    ]
    sig_text_l = Paragraph(
        '____________________________<br/>'
        '<b>Elaboró / Supervisor</b><br/>'
        '<font size=7>Nombre y Firma</font>',
        ParagraphStyle('sig', parent=value_style, alignment=TA_CENTER, fontSize=8)
    )
    sig_text_r = Paragraph(
        '____________________________<br/>'
        '<b>Recibió / Operador</b><br/>'
        '<font size=7>Nombre y Firma</font>',
        ParagraphStyle('sig', parent=value_style, alignment=TA_CENTER, fontSize=8)
    )
    sig_table_data = [
        [sig_text_l, '', sig_text_r, ''],
        ['', '', '', ''],
    ]
    
    sig_table = Table(sig_table_data, colWidths=[2.5*inch, 0.5*inch, 2.5*inch, 0.9*inch])
    sig_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LINEABOVE', (0, 0), (2, 0), 0.5, colors.grey),
        ('LINEBELOW', (0, 1), (2, 1), 0.5, colors.grey),
    ]))
    elements.append(sig_table)
    elements.append(Spacer(1, 12))
    
    # === 9. FOOTER ===
    footer_text = (
        f'EVEREST — Sistema de Producción  |  '
        f'Documento generado el {timezone.now().strftime("%d/%m/%Y %H:%M")}  |  '
        f'Usuario: {request.user.get_full_name() or request.user.username}'
    )
    elements.append(HRFlowable(width="100%", thickness=1, color=PRIMARY))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(footer_text, footer_style))
    
    # Build PDF
    doc.build(elements)
    
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="ODF_REGISTRO_ACTIVIDAD_{pedido.pedido}.pdf"'
    
    return response
