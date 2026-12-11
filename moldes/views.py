from django.contrib import messages # pyright: ignore[reportMissingModuleSource]
from django.contrib.auth.decorators import login_required # pyright: ignore[reportMissingModuleSource]
from django.db.models import Sum, Q # pyright: ignore[reportMissingModuleSource]
from django.db import transaction # pyright: ignore[reportMissingModuleSource]
from django.shortcuts import get_object_or_404, redirect, render # pyright: ignore[reportMissingModuleSource]
from django.views.decorators.http import require_POST # pyright: ignore[reportMissingModuleSource]

from .forms import MoldeForm
from .models import Molde


def _propagar_cambio_clave(molde, clave_anterior):
    """Las especificaciones PT conservan la clave del molde como texto histórico;
    si se renombra la clave en el catálogo, se actualiza ese texto para que no
    quede desfasado respecto al molde enlazado."""
    from alta_productos_especificaciones.models import EspecificacionPT
    return EspecificacionPT.objects.filter(molde_catalogo=molde).update(molde=molde.clave)


def _entero_no_negativo(valor, campo):
    try:
        numero = int(str(valor).strip())
    except (TypeError, ValueError):
        raise ValueError(f'{campo} debe ser un número entero.')
    if numero < 0:
        raise ValueError(f'{campo} no puede ser negativo.')
    return numero


@login_required
def index(request):
    moldes = Molde.objects.all()
    q = request.GET.get('q', '').strip()
    familia = request.GET.get('familia', '').strip()
    status = request.GET.get('status', '').strip()
    ubicacion = request.GET.get('ubicacion', '').strip()

    if q:
        moldes = moldes.filter(
            Q(clave__icontains=q)
            | Q(familia__icontains=q)
            | Q(descripcion__icontains=q)
            | Q(observaciones__icontains=q)
        )
    if familia:
        moldes = moldes.filter(familia=familia)
    if status:
        moldes = moldes.filter(status=status)
    if ubicacion:
        moldes = moldes.filter(ubicacion=ubicacion)

    base = Molde.objects.all()
    sums = base.aggregate(total_entradas=Sum('entradas'), total_salidas=Sum('salidas'))
    saldo_entradas_salidas = (sums['total_entradas'] or 0) - (sums['total_salidas'] or 0)

    context = {
        'moldes': moldes,
        'familias': base.values_list('familia', flat=True).distinct().order_by('familia'),
        'statuses': base.exclude(status='').values_list('status', flat=True).distinct().order_by('status'),
        'ubicaciones': base.exclude(ubicacion='').values_list('ubicacion', flat=True).distinct().order_by('ubicacion'),
        'q': q,
        'familia_seleccionada': familia,
        'status_seleccionado': status,
        'ubicacion_seleccionada': ubicacion,
        'total_moldes': base.count(),
        'total_existencia': base.aggregate(total=Sum('existencia'))['total'] or 0,
        'con_existencia': base.filter(existencia__gt=0).count(),
        'en_uso_estimado': saldo_entradas_salidas,
    }
    return render(request, 'moldes/index.html', context)


@login_required
def editar(request, pk):
    molde = get_object_or_404(Molde, pk=pk)
    if request.method == 'POST':
        clave_anterior = molde.clave
        form = MoldeForm(request.POST, instance=molde)
        if form.is_valid():
            with transaction.atomic():
                molde = form.save()
                if clave_anterior != molde.clave:
                    _propagar_cambio_clave(molde, clave_anterior)
            messages.success(request, f'El molde {molde.clave} se actualizó correctamente.')
            return redirect('moldes:index')
    else:
        form = MoldeForm(instance=molde)
    return render(request, 'moldes/editar.html', {'form': form, 'molde': molde})


@login_required
def nuevo(request):
    if request.method == 'POST':
        form = MoldeForm(request.POST)
        if form.is_valid():
            molde = form.save()
            messages.success(request, f'El molde {molde.clave} se agregó al catálogo.')
            return redirect('moldes:index')
    else:
        form = MoldeForm()
    return render(request, 'moldes/editar.html', {'form': form, 'molde': None})


@login_required
@require_POST
def actualizar_rapido(request, pk):
    """Actualiza desde la lista los datos que cambian con más frecuencia
    (entradas, salidas, existencia, ubicación, status y observaciones)
    sin entrar a la pantalla completa de edición."""
    molde = get_object_or_404(Molde, pk=pk)
    try:
        molde.entradas = _entero_no_negativo(request.POST.get('entradas', molde.entradas), 'Entradas')
        molde.salidas = _entero_no_negativo(request.POST.get('salidas', molde.salidas), 'Salidas')
        molde.existencia = _entero_no_negativo(request.POST.get('existencia', molde.existencia), 'Existencia')
    except ValueError as exc:
        messages.error(request, f'No se actualizó el molde {molde.clave}: {exc}')
        return redirect(_destino(request))
    molde.ubicacion = (request.POST.get('ubicacion') or '').strip()[:200]
    molde.status = (request.POST.get('status') or '').strip()[:50]
    molde.observaciones = (request.POST.get('observaciones') or '').strip()
    molde.save()
    messages.success(request, f'El molde {molde.clave} se actualizó correctamente.')
    return redirect(_destino(request))


@login_required
@require_POST
def eliminar(request, pk):
    """Elimina un molde del catálogo. Las especificaciones que lo usaban no se
    borran: pierden el enlace al catálogo pero conservan la clave como texto."""
    molde = get_object_or_404(Molde, pk=pk)
    clave = molde.clave
    vinculadas = molde.especificaciones.count()
    with transaction.atomic():
        if vinculadas:
            molde.especificaciones.update(molde=clave)  # asegura el texto histórico
        molde.delete()
    if vinculadas:
        messages.success(
            request,
            f'El molde {clave} se eliminó. {vinculadas} especificación(es) conservan la clave como texto, sin enlace al catálogo.',
        )
    else:
        messages.success(request, f'El molde {clave} se eliminó del catálogo.')
    return redirect(_destino(request))


def _destino(request):
    """Regresa a la lista conservando los filtros activos (campo oculto 'next')."""
    from django.urls import reverse # pyright: ignore[reportMissingModuleSource]
    destino = reverse('moldes:index')
    consulta = (request.POST.get('next_qs') or '').strip()
    if consulta and consulta.startswith('?') and '\n' not in consulta and '\r' not in consulta:
        return destino + consulta
    return destino
