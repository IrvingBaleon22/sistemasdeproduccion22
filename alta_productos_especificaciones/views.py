from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from decimal import Decimal, InvalidOperation

from .models import ProductoPT, EspecificacionPT
from articulos_microsip.models import ArticuloMicrosip
from moldes.models import Molde


def _unidad_pt(unidad):
    """Convierte la UM de Microsip al catálogo interno de PT."""
    return {
        'Pza': 'PZA',
        'Kgs': 'KGS',
        'Jgo': 'JGO',
    }.get(unidad, 'PZA')


def sincronizar_producto_pt(articulo):
    """Crea/actualiza el registro técnico PT a partir del artículo maestro.

    El artículo de Microsip es la fuente maestra de clave, descripción y UM.
    En este módulo nunca se capturan esos datos manualmente.
    """
    producto, _ = ProductoPT.objects.update_or_create(
        clave=articulo.clave,
        defaults={
            'descripcion': articulo.descripcion,
            'unidad_medida': _unidad_pt(articulo.unidad_medida),
        },
    )
    return producto


# Campos que se pueden modificar en bloque desde "Modificar seleccionadas".
# Un campo vacío significa "no cambiar"; solo se aplican los que se llenan.
CAMPOS_MASIVOS_TEXTO = [
    'maquina', 'color', 'materia_prima', 'nombre_mp', 'notas', 't_mezclado',
    'd_molino', 'accesorios', 'linea', 'grup',
]
CAMPOS_MASIVOS_DECIMAL = [
    'peso_tolerancia', 'pigmento_gr_x_kilo', 'ciclo', 'peso',
    'tiempo_mezclado', 'tiempo_soplado', 'peso_pieza',
]
CAMPOS_MASIVOS_ENTERO = ['piezas_empaque', 'cavidades']


@login_required
def index(request):
    # ------------------------------------------------------------------
    # IMPORTANTE: los productos PT NO se dan de alta desde este módulo.
    # El catálogo maestro vive en ArticuloMicrosip. Aquí solamente se
    # selecciona un artículo existente y se captura su especificación.
    # ------------------------------------------------------------------
    if request.method == 'POST':
        action = request.POST.get('action')

        if action in {'create_producto', 'edit_producto', 'delete_producto'}:
            messages.warning(
                request,
                'Los productos PT provienen del catálogo de Artículos Microsip. '
                'En este módulo solo se agregan o editan especificaciones.'
            )
            return redirect('alta_productos_especificaciones:index')

        if action == 'create_especificacion':
            articulo_id = (request.POST.get('articulo_id') or '').strip()
            producto_id = (request.POST.get('producto_id') or '').strip()
            if not articulo_id.isdigit() and not producto_id.isdigit():
                messages.error(request, 'Selecciona un artículo existente.')
                return redirect('alta_productos_especificaciones:index')

            try:
                with transaction.atomic():
                    if articulo_id.isdigit():
                        articulo = get_object_or_404(ArticuloMicrosip, id=articulo_id)
                        producto_pt = sincronizar_producto_pt(articulo)
                        clave_pt, descripcion_pt, um_pt = articulo.clave, articulo.descripcion, articulo.unidad_medida
                    else:
                        # PT importado del CSV que todavía no existe en Artículos Microsip.
                        producto_pt = get_object_or_404(ProductoPT, id=producto_id)
                        clave_pt, descripcion_pt = producto_pt.clave, producto_pt.descripcion
                        um_pt = {'PZA': 'Pza', 'KGS': 'Kgs', 'JGO': 'Jgo'}.get(producto_pt.unidad_medida, 'Pza')

                    EspecificacionPT.objects.create(
                        producto_pt=producto_pt,
                        clave=clave_pt,
                        descripcion=descripcion_pt,
                        um=um_pt,
                        maquina=request.POST.get('maquina', '').strip(),
                        color=request.POST.get('color', '').strip(),
                        peso_tolerancia=request.POST.get('peso_tolerancia', 0) or 0,
                        materia_prima=request.POST.get('materia_prima', '').strip(),
                        notas=request.POST.get('notas', '').strip(),
                        nombre_mp=request.POST.get('nombre_mp', '').strip(),
                        piezas_empaque=request.POST.get('piezas_empaque', 0) or 0,
                        ciclo=request.POST.get('ciclo', 0) or 0,
                        tipo_mp=request.POST.get('tipo_mp', 'PP'),
                        cavidades=request.POST.get('cavidades', 0) or 0,
                        pigmento_gr_x_kilo=request.POST.get('pigmento_gr_x_kilo', 0) or 0,
                        peso=request.POST.get('peso', 0) or 0,
                        tiempo_mezclado=request.POST.get('tiempo_mezclado', 0) or 0,
                        tiempo_soplado=request.POST.get('tiempo_soplado', 0) or 0,
                        peso_pieza=request.POST.get('peso_pieza', 0) or 0,
                        t_mezclado=request.POST.get('t_mezclado', '').strip(),
                        molde_catalogo=Molde.objects.filter(id=request.POST.get('molde_catalogo')).first() if request.POST.get('molde_catalogo') else None,
                        molde=request.POST.get('molde', '').strip(),
                        d_molino=request.POST.get('d_molino', '').strip(),
                        accesorios=request.POST.get('accesorios', '').strip(),
                        linea=request.POST.get('linea', '').strip(),
                        grup=request.POST.get('grup', '').strip(),
                        estado=request.POST.get('estado', 'Activo').strip() or 'Activo',
                    )

                messages.success(
                    request,
                    f'Especificación agregada a {clave_pt} - {descripcion_pt}.'
                )
            except Exception as e:
                messages.error(request, f'Error al crear especificación: {str(e)}')
            return redirect('alta_productos_especificaciones:index')

        if action == 'edit_especificacion':
            especificacion_id = request.POST.get('especificacion_id')
            if especificacion_id:
                try:
                    especificacion = get_object_or_404(
                        EspecificacionPT.objects.select_related('producto_pt'),
                        id=especificacion_id,
                    )

                    # La identidad del PT se recupera del artículo maestro cuando existe;
                    # los PT importados del CSV sin maestro conservan su identidad actual.
                    articulo = ArticuloMicrosip.objects.filter(
                        clave=especificacion.producto_pt.clave,
                    ).first()
                    if articulo is not None:
                        producto_pt = sincronizar_producto_pt(articulo)
                        especificacion.producto_pt = producto_pt
                        especificacion.clave = articulo.clave
                        especificacion.descripcion = articulo.descripcion
                        especificacion.um = articulo.unidad_medida

                    especificacion.maquina = request.POST.get('maquina', '').strip()
                    especificacion.color = request.POST.get('color', '').strip()
                    especificacion.peso_tolerancia = request.POST.get('peso_tolerancia', 0) or 0
                    especificacion.materia_prima = request.POST.get('materia_prima', '').strip()
                    especificacion.notas = request.POST.get('notas', '').strip()
                    especificacion.nombre_mp = request.POST.get('nombre_mp', '').strip()
                    especificacion.piezas_empaque = request.POST.get('piezas_empaque', 0) or 0
                    especificacion.ciclo = request.POST.get('ciclo', 0) or 0
                    especificacion.tipo_mp = request.POST.get('tipo_mp', 'PP')
                    especificacion.cavidades = request.POST.get('cavidades', 0) or 0
                    especificacion.pigmento_gr_x_kilo = request.POST.get('pigmento_gr_x_kilo', 0) or 0
                    especificacion.peso = request.POST.get('peso', 0) or 0
                    especificacion.tiempo_mezclado = request.POST.get('tiempo_mezclado', 0) or 0
                    especificacion.tiempo_soplado = request.POST.get('tiempo_soplado', 0) or 0
                    especificacion.peso_pieza = request.POST.get('peso_pieza', 0) or 0
                    especificacion.t_mezclado = request.POST.get('t_mezclado', '').strip()
                    especificacion.molde_catalogo = Molde.objects.filter(id=request.POST.get('molde_catalogo')).first() if request.POST.get('molde_catalogo') else None
                    especificacion.molde = request.POST.get('molde', '').strip()
                    especificacion.d_molino = request.POST.get('d_molino', '').strip()
                    especificacion.accesorios = request.POST.get('accesorios', '').strip()
                    especificacion.linea = request.POST.get('linea', '').strip()
                    especificacion.grup = request.POST.get('grup', '').strip()
                    especificacion.estado = request.POST.get('estado', 'Activo').strip() or 'Activo'
                    especificacion.save()

                    messages.success(request, 'Especificación actualizada exitosamente.')
                except Exception as e:
                    messages.error(request, f'Error al actualizar especificación: {str(e)}')
            return redirect('alta_productos_especificaciones:index')

        if action == 'bulk_edit_especificaciones':
            ids = [i for i in request.POST.getlist('ids') if i.isdigit()]
            if not ids:
                messages.warning(request, 'Selecciona al menos una especificación para modificar.')
                return redirect('alta_productos_especificaciones:index')

            cambios = {}
            try:
                for campo in CAMPOS_MASIVOS_TEXTO:
                    valor = (request.POST.get(f'bulk_{campo}') or '').strip()
                    if valor:
                        cambios[campo] = valor
                for campo in CAMPOS_MASIVOS_DECIMAL:
                    valor = (request.POST.get(f'bulk_{campo}') or '').strip()
                    if valor:
                        cambios[campo] = Decimal(valor)
                for campo in CAMPOS_MASIVOS_ENTERO:
                    valor = (request.POST.get(f'bulk_{campo}') or '').strip()
                    if valor:
                        cambios[campo] = int(valor)
            except (InvalidOperation, ValueError):
                messages.error(request, 'Hay un valor numérico inválido. No se modificó ninguna especificación.')
                return redirect('alta_productos_especificaciones:index')

            estado = (request.POST.get('bulk_estado') or '').strip()
            if estado in ('Activo', 'Inactivo'):
                cambios['estado'] = estado
            tipo_mp = (request.POST.get('bulk_tipo_mp') or '').strip()
            if tipo_mp in dict(EspecificacionPT.TIPO_MP_CHOICES):
                cambios['tipo_mp'] = tipo_mp
            molde_id = (request.POST.get('bulk_molde_catalogo') or '').strip()
            if molde_id.isdigit():
                molde = Molde.objects.filter(id=molde_id).first()
                if molde is not None:
                    cambios['molde_catalogo'] = molde
                    cambios['molde'] = molde.clave

            if not cambios:
                messages.warning(request, 'No llenaste ningún campo: no hay nada que modificar.')
                return redirect('alta_productos_especificaciones:index')

            try:
                with transaction.atomic():
                    total = 0
                    for especificacion in EspecificacionPT.objects.filter(id__in=ids):
                        for campo, valor in cambios.items():
                            setattr(especificacion, campo, valor)
                        especificacion.save()
                        total += 1
                messages.success(
                    request,
                    f'{total} especificación(es) modificada(s): {len(cambios)} campo(s) actualizado(s).'
                )
            except Exception as e:
                messages.error(request, f'Error al modificar especificaciones: {str(e)}')
            return redirect('alta_productos_especificaciones:index')

        if action == 'delete_especificacion':
            especificacion_id = request.POST.get('especificacion_id')
            if especificacion_id:
                try:
                    especificacion = get_object_or_404(EspecificacionPT, id=especificacion_id)
                    especificacion.delete()
                    messages.success(request, 'Especificación eliminada exitosamente.')
                except Exception as e:
                    messages.error(request, f'Error al eliminar especificación: {str(e)}')
            return redirect('alta_productos_especificaciones:index')

    # IMPORTANTE: esta vista GET debe ser SOLO de lectura.
    # Antes se ejecutaba update_or_create() para cada artículo al abrir el
    # módulo. Con SQLite eso convierte una simple consulta en una operación
    # de escritura y puede provocar "database is locked" cuando el servidor
    # está atendiendo otra petición.
    #
    # Tomamos los ProductoPT y sus especificaciones que ya existen y, si un
    # artículo todavía no tiene ProductoPT, usamos un objeto EN MEMORIA.
    # La creación persistente se realiza únicamente al guardar una
    # especificación (POST).
    # INDEPENDENCIA DE CATÁLOGOS:
    # Alta de Productos PT NO muestra todos los artículos de ArticuloMicrosip.
    # Solo muestra artículos que ya fueron registrados explícitamente como
    # ProductoPT. De esta forma, cargar lotes/existencias no los incorpora
    # automáticamente a este módulo.
    productos = {
        producto.clave: producto
        for producto in ProductoPT.objects.all().order_by('clave')
    }
    claves = list(productos.keys())

    articulos_por_clave = {
        articulo.clave: articulo
        for articulo in ArticuloMicrosip.objects.filter(clave__in=claves)
    }

    especificaciones = (
        EspecificacionPT.objects
        .filter(producto_pt__clave__in=claves)
        .select_related('producto_pt')
        .order_by('clave', 'id')
    )
    especificaciones_por_clave = {}
    for especificacion in especificaciones:
        especificaciones_por_clave.setdefault(especificacion.producto_pt.clave, []).append(especificacion)

    articulos = []
    for clave in claves:
        articulo = articulos_por_clave.get(clave)
        producto = productos[clave]
        if articulo is None:
            # Conservamos ProductoPT aunque todavía no exista en Articulos Microsip.
            articulo = ArticuloMicrosip(
                clave=producto.clave,
                descripcion=producto.descripcion,
                unidad_medida={
                    'PZA': 'Pza', 'KGS': 'Kgs', 'JGO': 'Jgo'
                }.get(producto.unidad_medida, 'Pza'),
            )
        articulo.producto_pt = producto
        articulo.producto_pt.especificaciones_count = len(
            especificaciones_por_clave.get(clave, [])
        )
        articulo.producto_pt.especificaciones_list = especificaciones_por_clave.get(
            clave, []
        )
        articulos.append(articulo)

    producto_para_especificacion = None
    edit_especificacion = None
    edit_hermanas = []

    add_articulo_id = (request.GET.get('add_especificacion') or '').strip()
    add_producto_id = (request.GET.get('add_producto') or '').strip()
    edit_especificacion_id = request.GET.get('edit_especificacion')

    if add_articulo_id.isdigit():
        articulo = get_object_or_404(ArticuloMicrosip, id=add_articulo_id)
        producto_para_especificacion = productos.get(articulo.clave)
        if producto_para_especificacion is None:
            messages.warning(
                request,
                'Este artículo pertenece al catálogo de Artículos Microsip, pero no está registrado como Producto PT. '
                'La carga de Existencias/Lotes no lo registra automáticamente en Alta de Productos PT.'
            )
            return redirect('alta_productos_especificaciones:index')
        producto_para_especificacion.articulo_maestro = articulo
    elif add_producto_id.isdigit():
        # PT sin artículo maestro Microsip (por ejemplo, importado del CSV de especificaciones).
        producto_para_especificacion = get_object_or_404(ProductoPT, id=add_producto_id)
        articulo = ArticuloMicrosip.objects.filter(clave=producto_para_especificacion.clave).first()
        if articulo is None:
            articulo = ArticuloMicrosip(
                clave=producto_para_especificacion.clave,
                descripcion=producto_para_especificacion.descripcion,
                unidad_medida={'PZA': 'Pza', 'KGS': 'Kgs', 'JGO': 'Jgo'}.get(
                    producto_para_especificacion.unidad_medida, 'Pza'
                ),
            )
        producto_para_especificacion.articulo_maestro = articulo
    elif add_articulo_id or add_producto_id:
        # Enlaces viejos o con valor inválido (por ejemplo "None"): se ignoran.
        return redirect('alta_productos_especificaciones:index')

    if edit_especificacion_id:
        edit_especificacion = get_object_or_404(
            EspecificacionPT.objects.select_related('producto_pt'),
            id=edit_especificacion_id,
        )
        edit_especificacion.articulo_maestro = ArticuloMicrosip.objects.filter(
            clave=edit_especificacion.producto_pt.clave
        ).first()
        edit_hermanas = list(
            EspecificacionPT.objects.filter(producto_pt=edit_especificacion.producto_pt).order_by('id')
        )

    moldes = Molde.objects.all().order_by('familia', 'clave')

    # Especificaciones importadas cuyo PT todavía no existe como artículo maestro
    # Microsip. Se muestran para no perder información del archivo fuente.
    productos_importados = (
        ProductoPT.objects
        .exclude(clave__in=claves)
        .filter(especificaciones__isnull=False)
        .prefetch_related('especificaciones')
        .distinct()
        .order_by('clave')
    )

    context = {
        'articulos': articulos,
        'producto_para_especificacion': producto_para_especificacion,
        'edit_especificacion': edit_especificacion,
        'edit_hermanas': edit_hermanas,
        'tipo_mp_choices': EspecificacionPT.TIPO_MP_CHOICES,
        'moldes': moldes,
        'productos_importados': productos_importados,
    }
    return render(request, 'alta_productos_especificaciones/index.html', context)
