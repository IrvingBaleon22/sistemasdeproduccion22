from django.shortcuts import render, redirect # pyright: ignore[reportMissingModuleSource]
from django.http import JsonResponse # pyright: ignore[reportMissingModuleSource]
from django.db.models import Q # pyright: ignore[reportMissingModuleSource]
from django.contrib import messages # pyright: ignore[reportMissingModuleSource]
from django.contrib.auth.decorators import login_required # pyright: ignore[reportMissingModuleSource]
from django.utils import timezone
from django.utils.timezone import make_aware, is_naive # pyright: ignore[reportMissingModuleSource]
from datetime import datetime
import re
from .models import ParoMaquinaria, CatalogoParo
from pedidos_produccion.models import PedidoProduccion
from maquinas.models import Maquina

def _parse_datetime_local(valor):
    """Convierte datetime-local del navegador a datetime consciente de zona horaria."""
    if not valor:
        return None
    try:
        dt = datetime.fromisoformat(valor)
    except (TypeError, ValueError):
        return None
    if is_naive(dt):
        return make_aware(dt, timezone.get_current_timezone())
    return dt


def _turno_por_hora(inicio):
    """Turnos: 1=06:00-13:59, 2=14:00-21:59, 3=22:00-05:59."""
    if not inicio:
        return ''
    hora = timezone.localtime(inicio).hour
    if 6 <= hora < 14:
        return 'turno1'
    if 14 <= hora < 22:
        return 'turno2'
    return 'turno3'


def _normalizar_referencia_odt(valor):
    """Normaliza una referencia capturada por el usuario.

    En el sistema la orden de producción puede mostrarse como ODF (T-0001/26),
    pedido (BB00001/M00001) o lote. También se toleran espacios, guiones
    distintos y los prefijos ODT/ODF escritos por el usuario.
    """
    valor = (valor or '').strip()
    if not valor:
        return ''
    valor = re.sub(r'^[\\s]*(?:ODT|ODF)[\\s:#-]*', '', valor, flags=re.IGNORECASE)
    valor = re.sub(r'[\\s\\u2010\\u2011\\u2012\\u2013\\u2014]+', '', valor)
    return valor.upper()


def _buscar_odt(valor):
    """Busca una ODT/ODF, pedido o lote en las órdenes existentes.

    No existe un modelo ODT independiente. Por eso la validación acepta:
    - ODF: T-0001/26
    - Pedido: BB00001 o M00001
    - Lote completo
    - Folio numérico cuando identifica de forma inequívoca la serie
    """
    valor_original = (valor or '').strip()
    valor = _normalizar_referencia_odt(valor_original)
    if not valor:
        return None

    # Coincidencia exacta primero: es la referencia más segura.
    pedido = PedidoProduccion.objects.filter(
        Q(pedido__iexact=valor) |
        Q(odf__iexact=valor) |
        Q(lote__iexact=valor)
    ).select_related('clave_pt', 'maquina_asignada').first()
    if pedido:
        return pedido

    # Permitir referencias con separadores omitidos (p. ej. T0001/26).
    compacto = re.sub(r'[^A-Z0-9]', '', valor)
    if compacto:
        for campo in ('pedido', 'odf', 'lote'):
            candidatos = PedidoProduccion.objects.exclude(**{f'{campo}__isnull': True}).exclude(**{campo: ''})
            for candidato in candidatos.select_related('clave_pt', 'maquina_asignada').only(
                'id', 'pedido', 'odf', 'lote', 'clave_pt', 'maquina_asignada',
                'cantidad_requerida'
            ):
                referencia = getattr(candidato, campo, '') or ''
                if re.sub(r'[^A-Z0-9]', '', referencia.upper()) == compacto:
                    return candidato

    # Si se captura solo el número del folio, aceptar únicamente una
    # coincidencia inequívoca. Esto evita asociar un paro a otra serie.
    if valor.isdigit():
        numero = int(valor)
        candidatos = list(
            PedidoProduccion.objects.filter(folio=numero)
            .select_related('clave_pt', 'maquina_asignada')
        )
        if len(candidatos) == 1:
            return candidatos[0]

    return None


@login_required
def validar_odt(request):
    if request.method != 'GET':
        return JsonResponse({'ok': False, 'mensaje': 'Método no permitido'}, status=405)

    valor = request.GET.get('odt', '')
    pedido = _buscar_odt(valor)
    if not pedido:
        return JsonResponse({
            'ok': False,
            'encontrada': False,
            'mensaje': 'No existe una ODT/orden registrada con esa referencia.',
        })

    return JsonResponse({
        'ok': True,
        'encontrada': True,
        'mensaje': 'ODT validada correctamente.',
        'pedido_id': pedido.id,
        'pedido': pedido.pedido,
        'odf': pedido.odf,
        'lote': pedido.lote,
        'clave_pt': pedido.clave_pt.clave if pedido.clave_pt else '',
        'descripcion': pedido.clave_pt.descripcion if pedido.clave_pt else '',
        'maquina': pedido.maquina_asignada.nombre if pedido.maquina_asignada else '',
        'cantidad': pedido.cantidad_requerida,
    })



@login_required
def activar_maquina(request, paro_id):
    """Cierra un paro abierto para liberar la máquina en el estado operativo.

    La máquina no tiene un flag manual de activa/inactiva: el Dashboard calcula
    su estado cruzando paros, programación y producción. Por ello, activar una
    máquina significa cerrar el paro abierto. Si existe una programación vigente
    o en proceso, el Dashboard la mostrará nuevamente como ACTIVA.
    """
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'mensaje': 'Método no permitido'}, status=405)

    paro = ParoMaquinaria.objects.select_related('maquina', 'programacion').filter(
        pk=paro_id, hasta__isnull=True
    ).first()
    if not paro:
        messages.error(request, 'El paro ya está cerrado o no existe.')
        return redirect('paros_maquinaria:index')

    ahora = timezone.now()
    # Mantener desde si existe; si el registro histórico no lo tenía, usamos
    # ahora como referencia para no generar una duración negativa.
    if paro.desde and ahora >= paro.desde:
        paro.hasta = ahora
    else:
        paro.desde = ahora
        paro.hasta = ahora
    paro.save()

    maquina_nombre = paro.maquina.nombre if paro.maquina_id else 'la máquina'
    messages.success(
        request,
        f'La máquina {maquina_nombre} fue reactivada. El paro {paro.codigo} quedó cerrado a las {timezone.localtime(ahora):%H:%M:%S}. '
        'Si tiene programación vigente/en proceso, aparecerá como ACTIVA en el Dashboard.'
    )
    return redirect('home')


@login_required
def index(request):
    paros = ParoMaquinaria.objects.select_related('pedido_produccion', 'maquina', 'motivo', 'programacion').all().order_by('-fecha', 'codigo')

    if request.method == 'POST':
        maquina_id = (request.POST.get('maquina') or '').strip()
        motivo_id = (request.POST.get('motivo') or '').strip()
        descripcion = request.POST.get('descripcion', '')
        fecha = request.POST.get('fecha')
        descripcion_de_paro = request.POST.get('descripcion_de_paro', '')
        desde_str = request.POST.get('desde')
        hasta_str = request.POST.get('hasta')
        yturno = request.POST.get('yturno', '')
        observaciones = request.POST.get('observaciones', '')
        odt = request.POST.get('odt', '').strip()
        justificacion_paro = request.POST.get('justificacion_paro', '').strip()

        desde = _parse_datetime_local(desde_str)
        hasta = _parse_datetime_local(hasta_str)
        if desde_str and desde is None:
            messages.error(request, 'La fecha/hora de Inicio no es válida.')
        elif hasta_str and hasta is None:
            messages.error(request, 'La fecha/hora Final no es válida.')
        elif desde and hasta and hasta < desde:
            messages.error(request, 'La fecha/hora Final no puede ser anterior a Inicio.')
            hasta = None
        # El turno se determina en el servidor usando la hora de Inicio; no depende
        # de que el usuario haya seleccionado manualmente el valor correcto.
        yturno = _turno_por_hora(desde) or yturno

        pedido = _buscar_odt(odt)

        maquina = Maquina.objects.filter(pk=maquina_id).first() if maquina_id.isdigit() else None

        motivo = CatalogoParo.objects.filter(pk=motivo_id, activo=True).first() if motivo_id.isdigit() else None

        fechas_validas = not (desde_str and desde is None) and not (hasta_str and hasta is None) and not (desde and hasta and hasta < desde)
        if maquina and motivo and fechas_validas:
            # La ODT es opcional: un paro puede existir por mantenimiento,
            # reparación, ajuste, etc. Si el usuario proporciona una ODT/ODF,
            # entonces sí debe existir una orden válida para marcarla como
            # validada y mantener la trazabilidad.
            if odt and not pedido:
                messages.error(
                    request,
                    'La ODT/ODF indicada no existe en las órdenes registradas. '
                    'Corrija la referencia o deje el campo vacío si el paro no tiene ODT.'
                )
            elif not justificacion_paro:
                messages.error(request, 'Capture la justificación del paro.')
            else:
                paro = ParoMaquinaria.objects.create(
                    codigo=str(motivo.codigo),
                    motivo=motivo,
                    maquina=maquina,
                    categoria=motivo.categoria,
                    area=motivo.area,
                    descripcion=descripcion,
                    fecha=fecha if fecha else timezone.now().date(),
                    descripcion_de_paro=descripcion_de_paro,
                    desde=desde,
                    hasta=hasta,
                    yturno=yturno,
                    observaciones=observaciones,
                    odt=odt,
                    odt_validada=bool(odt and pedido),
                    pedido_produccion=pedido if odt and pedido else None,
                    fecha_validacion=timezone.now() if odt and pedido else None,
                    justificacion_paro=justificacion_paro,
                )
                if odt and pedido:
                    messages.success(
                        request,
                        f'Paro {paro.codigo} - {motivo.titulo} en {maquina.nombre} '
                        f'registrado y ODT/ODF {odt} validada correctamente.'
                    )
                else:
                    messages.success(
                        request,
                        f'Paro {paro.codigo} - {motivo.titulo} en {maquina.nombre} '
                        'registrado. No se indicó una ODT/ODF de origen.'
                    )
                return redirect('paros_maquinaria:index')
        elif not fechas_validas:
            pass  # El mensaje de validación de fecha ya fue mostrado.
        elif not maquina:
            messages.error(request, 'Seleccione la máquina en la que ocurrió el paro.')
        else:
            messages.error(request, 'Seleccione el motivo del paro.')

    # Referencias existentes para el selector de ODT.
    ordenes = PedidoProduccion.objects.select_related('clave_pt', 'maquina_asignada').order_by('-fecha_capturada')
    odt_opciones = []
    for pedido in ordenes:
        for referencia in (pedido.pedido, pedido.odf, pedido.lote):
            if referencia and not any(x['valor'].lower() == referencia.lower() for x in odt_opciones):
                odt_opciones.append({
                    'valor': referencia,
                    'pedido': pedido.pedido,
                    'odf': pedido.odf,
                    'lote': pedido.lote,
                    'clave_pt': pedido.clave_pt.clave if pedido.clave_pt else '',
                })

    turnos = [
        ('turno1', 'Turno 1 - Matutino'),
        ('turno2', 'Turno 2 - Vespertino'),
        ('turno3', 'Turno 3 - Nocturno'),
    ]

    context = {
        'paros': paros,
        'maquinas': Maquina.objects.all().order_by('nombre'),
        'maquina_actual': request.POST.get('maquina', '') or request.GET.get('maquina', ''),
        'odt_opciones': odt_opciones,
        'motivos': CatalogoParo.objects.filter(activo=True).order_by('codigo'),
        'motivo_actual': request.POST.get('motivo', ''),
        'turnos': turnos,
        'turno_actual': request.POST.get('yturno', ''),
    }
    return render(request, 'paros_maquinaria/index.html', context)

