from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import Escrap, CodigoScrap
from maquinas.models import Maquina
from pedidos_produccion.models import PedidoProduccion

@login_required
def index(request):
    from django.db.models import Sum, Count
    from django.utils import timezone

    maquinas = Maquina.objects.all().order_by('nombre')
    odfs = PedidoProduccion.objects.select_related('clave_pt', 'cliente').exclude(odf='').order_by('-fecha_capturada', '-id')
    escraps = Escrap.objects.select_related('maquina', 'codigo_catalogo', 'pedido_produccion', 'pedido_produccion__clave_pt', 'programacion').all().order_by('-fecha', '-id')

    hoy = timezone.now().date()
    inicio_mes = hoy.replace(day=1)

    total_kg = escraps.aggregate(total=Sum('cantidad_scrap'))['total'] or 0
    total_kg_mes = escraps.filter(fecha__gte=inicio_mes).aggregate(total=Sum('cantidad_scrap'))['total'] or 0
    total_registros = escraps.count()

    categoria_top = (
        escraps.values('categoria')
        .annotate(total=Count('id'))
        .order_by('-total')
        .first()
    )

    codigos = list(CodigoScrap.objects.all().order_by('categoria', 'id'))
    codigos_json = [
        {'id': c.id, 'codigo': c.codigo, 'descripcion': c.descripcion, 'categoria': c.categoria}
        for c in codigos
    ]

    contexto = {
        'codigos': codigos,
        'codigos_json': codigos_json,
        'categorias_scrap': [c[0] for c in CodigoScrap.CATEGORIAS],
        'escraps': escraps,
        'maquinas': maquinas,
        'odfs': odfs,
        'total_kg': total_kg,
        'total_kg_mes': total_kg_mes,
        'total_registros': total_registros,
        'categoria_top': categoria_top['categoria'] if categoria_top else None,
    }
    return render(request, 'escrap/index.html', contexto)

@require_http_methods(["POST"])
@csrf_exempt
def crear_escrap(request):
    codigo_id = (request.POST.get('codigo_id') or '').strip()
    codigo_obj = CodigoScrap.objects.filter(pk=codigo_id).first() if codigo_id.isdigit() else None
    if codigo_obj is None:
        return JsonResponse({'error': 'Selecciona una categoría y un código de scrap del catálogo.'}, status=400)
    codigo = codigo_obj.codigo
    categoria = codigo_obj.categoria
    cantidad_scrap = request.POST.get('cantidad_scrap')
    maquina_id = request.POST.get('maquina_id') or None
    pedido_produccion_id = request.POST.get('pedido_produccion_id') or None
    fecha = request.POST.get('fecha') or None
    notas = request.POST.get('notas', '').strip()

    if not codigo or not categoria or not cantidad_scrap:
        return JsonResponse({'error': 'Código, categoría y cantidad son obligatorios.'}, status=400)
    try:
        cantidad = float(cantidad_scrap)
        if cantidad < 0:
            raise ValueError
    except (TypeError, ValueError):
        return JsonResponse({'error': 'La cantidad de scrap debe ser un número válido mayor o igual a 0.'}, status=400)

    if pedido_produccion_id:
        try:
            PedidoProduccion.objects.get(pk=pedido_produccion_id)
        except PedidoProduccion.DoesNotExist:
            return JsonResponse({'error': 'El ODF seleccionado no existe.'}, status=400)

    escrap = Escrap.objects.create(
        codigo=codigo,
        codigo_catalogo=codigo_obj,
        categoria=categoria,
        cantidad_scrap=cantidad,
        maquina_id=maquina_id,
        pedido_produccion_id=pedido_produccion_id,
        fecha=fecha or timezone.now().date(),
        notas=notas
    )
    return JsonResponse({'id': escrap.id, 'success': True})

@require_http_methods(["DELETE"])
@csrf_exempt
def eliminar_escrap(request, pk):
    try:
        escrap = Escrap.objects.get(pk=pk)
        escrap.delete()
        return JsonResponse({'success': True})
    except Escrap.DoesNotExist:
        return JsonResponse({'error': 'No encontrado'}, status=404)


@login_required
@require_http_methods(["POST"])
def crear_codigo_scrap(request):
    """Agrega un código al catálogo de scrap."""
    codigo = (request.POST.get('codigo') or '').strip().upper()
    descripcion = (request.POST.get('descripcion') or '').strip()
    categoria = (request.POST.get('categoria') or '').strip()

    if categoria not in dict(CodigoScrap.CATEGORIAS):
        return JsonResponse({'error': 'Categoría inválida.'}, status=400)
    if not codigo or not descripcion:
        return JsonResponse({'error': 'Código y descripción son obligatorios.'}, status=400)
    if len(codigo) > 20:
        return JsonResponse({'error': 'El código puede tener máximo 20 caracteres.'}, status=400)
    if CodigoScrap.objects.filter(categoria=categoria, codigo__iexact=codigo).exists():
        return JsonResponse({'error': f'El código {codigo} ya existe en la categoría {categoria}.'}, status=400)

    obj = CodigoScrap.objects.create(codigo=codigo, descripcion=descripcion, categoria=categoria)
    return JsonResponse({'success': True, 'id': obj.id})


@login_required
@require_http_methods(["POST"])
def eliminar_codigo_scrap(request, pk):
    """Quita un código del catálogo. Los registros de escrap ya capturados conservan su código y categoría."""
    obj = CodigoScrap.objects.filter(pk=pk).first()
    if obj is None:
        return JsonResponse({'error': 'No encontrado'}, status=404)
    obj.delete()
    return JsonResponse({'success': True})
