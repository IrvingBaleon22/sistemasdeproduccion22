from django.shortcuts import render, redirect, get_object_or_404 # pyright: ignore[reportMissingModuleSource]
from django.contrib.auth.decorators import login_required # pyright: ignore[reportMissingModuleSource]
from django.core.exceptions import PermissionDenied # pyright: ignore[reportMissingModuleSource]
from sistema_almacen.access_control import user_can_write_module # pyright: ignore[reportMissingModuleSource]
from django.http import JsonResponse, HttpResponse # pyright: ignore[reportMissingModuleSource]
from django.contrib import messages # pyright: ignore[reportMissingModuleSource]
from django.views.decorators.csrf import csrf_exempt # pyright: ignore[reportMissingModuleSource]
from django.utils import timezone # pyright: ignore[reportMissingModuleSource]
from django.db.models import Q # pyright: ignore[reportMissingModuleSource]
from django.db import transaction, models # pyright: ignore[reportMissingModuleSource]
from decimal import Decimal
from datetime import datetime
import json
import math
import re

from .models import AprovisionamientoMateriales, MaterialAprovisionado, LogAprovisionamiento, LoteExistencia, ConsumoLote, RequerimientoMaterialPT, MaterialLoteAsignado
from .reportes_consumo import consumo_historico_materiales
from pedidos_produccion.models import PedidoProduccion
from articulos_microsip.models import ArticuloMicrosip



def _es_admin(request):
    return bool(request.user.is_authenticated and request.user.is_superuser)


def _puede_editar_aprovisionamiento(request, aprovisionamiento):
    return _es_admin(request) or bool(aprovisionamiento.pedido_id and aprovisionamiento.pedido.creado_por_id == request.user.id)


def _require_write_access(request):
    """Aprovisionamiento es de solo lectura para perfiles sin permiso de escritura.

    El superusuario conserva escritura completa. Esta comprobación existe además
    del middleware para proteger las operaciones AJAX directamente en la vista.
    """
    if not user_can_write_module(request.user, 'aprovisionamiento_materiales'):
        raise PermissionDenied(
            f"El usuario '{request.user.username}' tiene acceso de solo lectura al módulo de Aprovisionamiento de Materiales."
        )


# ---------------------------------------------------------------------------
# Cálculos técnicos compartidos (encabezado y materiales del aprovisionamiento)
# ---------------------------------------------------------------------------
def _decimal_cantidad(valor, unidad='Kgs'):
    """Convierte cantidades con formato ES/US a Decimal sin perder precisión.

    Para unidades de pieza/unidad se eliminan separadores de miles. Para
    unidades fraccionables (Kgs, Lts, etc.) un único separador seguido de
    hasta tres dígitos se considera decimal; con ambos separadores, el último
    es el decimal. Se rechazan formatos ambiguos o inválidos.
    """
    if isinstance(valor, Decimal):
        return valor
    # Un número JSON (int/float) ya es inequívoco: 1.827 es uno punto ochocientos
    # veintisiete, NO "1827". Antes se convertía a texto y, para unidades Pza,
    # el punto se tomaba como separador de miles (1.827 -> 1827), lo que provocaba
    # "Existencia total insuficiente" con artículos en piezas con requerimiento
    # fraccionario (p. ej. bolsas 2020039).
    if isinstance(valor, bool):
        return Decimal(int(valor))
    if isinstance(valor, int):
        return Decimal(valor)
    if isinstance(valor, float):
        if not math.isfinite(valor):
            raise ValueError(f'Cantidad inválida: {valor}')
        return Decimal(repr(valor))
    if valor is None or str(valor).strip() == '':
        return Decimal('0')
    texto = str(valor).strip().replace(' ', '').replace('\u00a0', '')
    if texto.startswith('-'):
        signo, texto = '-', texto[1:]
    else:
        signo = ''
    if not re.fullmatch(r'\d[\d.,]*', texto):
        raise ValueError(f'Cantidad inválida: {valor}')
    unidad_norm = (unidad or '').strip().lower()
    es_entera = any(x in unidad_norm for x in ('pza', 'pieza', 'unidad', 'pzas', 'unid'))
    if ',' in texto and '.' in texto:
        decimal_sep = ',' if texto.rfind(',') > texto.rfind('.') else '.'
        miles_sep = '.' if decimal_sep == ',' else ','
        texto = texto.replace(miles_sep, '').replace(decimal_sep, '.')
    elif ',' in texto or '.' in texto:
        sep = ',' if ',' in texto else '.'
        partes = texto.split(sep)
        if len(partes) > 2:
            # Repetición del mismo separador: miles, salvo que no sea agrupación válida.
            if all(len(x) == 3 for x in partes[1:]):
                texto = ''.join(partes)
            else:
                raise ValueError(f'Formato numérico ambiguo: {valor}')
        else:
            entero, fraccion = partes
            if sep == ',' and es_entera and len(fraccion) == 3 and 1 <= len(entero) <= 3:
                # "1,827" piezas: la coma agrupa miles.
                texto = entero + fraccion
            elif len(fraccion) in (1, 2, 3):
                # El punto es siempre decimal (así lo muestra el sistema: 29.000,
                # 22625.544), también en piezas.
                texto = entero + '.' + fraccion
            else:
                raise ValueError(f'Formato numérico ambiguo: {valor}')
    try:
        return Decimal(signo + texto)
    except Exception:
        raise ValueError(f'Cantidad inválida: {valor}')

def _minutos_mezclado(esp):
    """Tiempo de mezclado en minutos.

    El CSV de especificaciones guarda el dato como texto en T. Mezclado
    ("3 minutos") y deja Tiempo Mezclado en 0; se toma el numérico si existe y,
    si no, el primer número del texto.
    """
    if not esp:
        return 0.0
    valor = float(esp.tiempo_mezclado or 0)
    if valor > 0:
        return valor
    m = re.search(r'\d+(?:[.,]\d+)?', esp.t_mezclado or '')
    return float(m.group().replace(',', '.')) if m else 0.0


def _tolerancia_peso(esp):
    """Tolerancia (±) del peso de pieza.

    En Especificaciones.csv la tolerancia viene en la columna Peso_pieza
    (p. ej. 0.5) y el peso real en Peso (30.5). La importación dejó Peso ± en 0,
    por eso se usa Peso_pieza como respaldo cuando Peso ± está vacío.
    """
    if not esp:
        return 0.0
    tolerancia = float(esp.peso_tolerancia or 0)
    return tolerancia if tolerancia > 0 else float(esp.peso_pieza or 0)


def _kilos_requeridos(cantidad, peso, tolerancia):
    """Kilos de material = piezas x (peso + tolerancia) / 1000."""
    try:
        return round(float(cantidad or 0) * (float(peso or 0) + float(tolerancia or 0)) / 1000, 3)
    except (TypeError, ValueError):
        return 0.0


def _cantidad_requerida_material(req, cantidad, kilos, esp):
    """Cantidad requerida por tipo de material de la lista EEP."""
    tipo = (req.material_tipo or '').strip().lower()
    factor = (req.factor or '').strip().upper()
    piezas_por_bolsa = float((esp.piezas_empaque if esp and esp.piezas_empaque else req.piezas_bolsa) or 0)

    if tipo.startswith('clave resina'):
        if req.porcentaje_resina is None:
            return 0.0
        pct = float(req.porcentaje_resina)
        pct = pct / 100 if pct > 1 else pct
        return round(kilos * pct, 3)
    if tipo.startswith('master') or tipo.startswith('pigmento'):
        gramos_kilo = float(esp.pigmento_gr_x_kilo or 0) if esp else 0
        return round(kilos * gramos_kilo / 1000, 3)
    if factor == 'REC':
        # Bolsa/caja recuperada: es una alternativa a la nueva; no se suma.
        return 0.0
    if tipo.startswith('bolsa') and piezas_por_bolsa and req.peso_bolsa_kg:
        return round(math.ceil(float(cantidad or 0) / piezas_por_bolsa) * float(req.peso_bolsa_kg), 3)
    if tipo.startswith('corrugado') and piezas_por_bolsa:
        return float(math.ceil(float(cantidad or 0) / piezas_por_bolsa) * float(req.peso_bolsa_kg or 1))
    return 0.0


@login_required
def index(request):
    """
    Vista principal del módulo de Aprovisionamiento de Materiales
    Muestra la interfaz de explosión de materiales y aprovisionamiento
    """
    # Obtener pedidos de producción para el panel lateral.
    # Se muestran TODOS los pendientes/en progreso (el panel ya tiene scroll).
    # Antes se cortaba a 10 ordenando por fecha_solicitud, por lo que un pedido
    # nuevo con fecha de solicitud anterior a la de otros 10 pedidos quedaba
    # fuera del panel para todos los usuarios. Ahora los capturados más
    # recientemente salen primero, sin importar la fecha de solicitud.
    pedidos = PedidoProduccion.objects.filter(
        estado__in=['pendiente', 'en_progreso']
    ).order_by('-fecha_capturada', '-id')
    
    # Obtener artículos Microsip para el dropdown
    articulos = ArticuloMicrosip.objects.all().order_by('clave')[:50]
    
    # Obtener aprovisionamientos recientes
    aprovisionamientos = AprovisionamientoMateriales.objects.all()[:5]
    # Existencias por lote para consulta PEPS
    lotes_existencias = LoteExistencia.objects.select_related('articulo').filter(existencia__gt=0).order_by('fecha_ingreso', 'fecha_caducidad', 'id')[:100]
    
    # Calcular total de piezas de los pedidos
    total_piezas = sum(p.cantidad_requerida for p in pedidos)
    
    # Año actual
    año_actual = timezone.now().year
    
    context = {
        'pedidos': pedidos,
        'articulos': articulos,
        'aprovisionamientos': aprovisionamientos,
        'lotes_existencias': lotes_existencias,
        'total_piezas': total_piezas,
        'año_actual': año_actual,
        # Permite abrir el módulo directamente sobre un registro existente:
        #   ?editar=<id>   -> carga el registro para modificarlo
        #   ?ver=<id>      -> lo carga solo para consulta
        'editar_id': request.GET.get('editar', ''),
        'solo_consulta': request.GET.get('ver', ''),
        'es_admin': request.user.is_superuser,
    }
    
    return render(request, 'aprovisionamiento_materiales/index.html', context)


@login_required
def buscar_articulos(request):
    """
    Búsqueda de artículos Microsip mediante AJAX
    """
    query = request.GET.get('q', '')
    
    if len(query) >= 2:
        articulos = ArticuloMicrosip.objects.filter(
            clave__icontains=query
        ) | ArticuloMicrosip.objects.filter(
            descripcion__icontains=query
        )
        articulos = articulos.annotate(
            _rango=models.Case(
                models.When(clave__iexact=query, then=0),
                models.When(clave__istartswith=query, then=1),
                default=2,
                output_field=models.IntegerField(),
            )
        ).order_by('_rango', 'clave').distinct()[:20]
        
        results = []
        for articulo in articulos:
            peso = float(articulo.peso_cantidad_pieza)
            tolerancia = 0.0
            piezas_empaque = 0

            # Si existe una Especificación de Producto Terminado con la misma
            # clave, usamos su peso/piezas por empaque (suele estar más
            # completa que el catálogo de Artículos Microsip).
            try:
                from alta_productos_especificaciones.models import EspecificacionPT
                esp = EspecificacionPT.objects.filter(Q(clave=articulo.clave) | Q(producto_pt__clave=articulo.clave)).first()
                if esp:
                    if esp.peso:
                        peso = float(esp.peso)
                    tolerancia = _tolerancia_peso(esp)
                    piezas_empaque = esp.piezas_empaque or 0
            except Exception:
                pass

            results.append({
                'id': articulo.id,
                'clave': articulo.clave,
                'descripcion': articulo.descripcion,
                'unidad_medida': articulo.unidad_medida,
                'stock': float(articulo.stock),
                'peso_cantidad_pieza': peso,
                'peso_tolerancia': tolerancia,
                'peso_maximo': peso + tolerancia,
                'piezas_empaque': piezas_empaque,
            })
        
        return JsonResponse({'articulos': results})
    
    return JsonResponse({'articulos': []})


@login_required
def obtener_info_articulo(request, articulo_id):
    """
    Obtiene información de un artículo específico
    """
    try:
        articulo = ArticuloMicrosip.objects.get(id=articulo_id)

        peso = float(articulo.peso_cantidad_pieza)
        tolerancia = 0.0
        piezas_empaque = 0
        try:
            from alta_productos_especificaciones.models import EspecificacionPT
            esp = EspecificacionPT.objects.filter(Q(clave=articulo.clave) | Q(producto_pt__clave=articulo.clave)).first()
            if esp:
                if esp.peso:
                    peso = float(esp.peso)
                tolerancia = _tolerancia_peso(esp)
                piezas_empaque = esp.piezas_empaque or 0
        except Exception:
            pass

        return JsonResponse({
            'id': articulo.id,
            'clave': articulo.clave,
            'descripcion': articulo.descripcion,
            'unidad_medida': articulo.unidad_medida,
            'stock': float(articulo.stock),
            'peso_cantidad_pieza': peso,
            'peso_tolerancia': tolerancia,
            'peso_maximo': peso + tolerancia,
            'piezas_empaque': piezas_empaque,
            'grupo': articulo.grupo,
        })
    except ArticuloMicrosip.DoesNotExist:
        return JsonResponse({'error': 'Artículo no encontrado'}, status=404)


@login_required
def obtener_pedido(request, pedido_id):
    """
    Obtiene información de un pedido de producción
    """
    try:
        pedido = PedidoProduccion.objects.get(id=pedido_id)
        
        # Obtener especificaciones del artículo. La Especificación PT es la
        # fuente técnica principal, pero si todavía no tiene peso capturado
        # usamos el peso del catálogo Microsip para que el aprovisionamiento
        # siga funcionando y no produzca NaN en pantalla.
        especificaciones = {}
        if pedido.clave_pt:
            try:
                from alta_productos_especificaciones.services import obtener_especificacion_pedido
                esp = obtener_especificacion_pedido(pedido)
                peso_articulo = float(pedido.clave_pt.peso_cantidad_pieza or 0)
                if esp:
                    peso_especificacion = float(esp.peso or 0)
                    peso_efectivo = peso_especificacion if peso_especificacion > 0 else peso_articulo
                    tolerancia = _tolerancia_peso(esp)
                    especificaciones = {
                        'tiempo_mezclado': _minutos_mezclado(esp),
                        't_mezclado': esp.t_mezclado or '',
                        'peso_tolerancia': tolerancia,
                        'kilos_requeridos': _kilos_requeridos(pedido.cantidad_requerida, peso_efectivo, tolerancia),
                        'pigmento_gr_x_kilo': float(esp.pigmento_gr_x_kilo or 0),
                        'peso': peso_efectivo,
                        'peso_en_especificacion': peso_especificacion,
                        'peso_en_microsip': peso_articulo,
                        'ciclo': float(esp.ciclo or 0),
                        'cavidades': esp.cavidades or 0,
                        'piezas_empaque': esp.piezas_empaque or 0,
                        'tiempo_soplado': float(esp.tiempo_soplado or 0),
                    }
                else:
                    especificaciones = {
                        'tiempo_mezclado': 0,
                        'pigmento_gr_x_kilo': 0,
                        'peso': peso_articulo,
                        'peso_en_especificacion': 0,
                        'peso_en_microsip': peso_articulo,
                        'ciclo': 0,
                        'cavidades': 0,
                        'piezas_empaque': 0,
                        'tiempo_soplado': 0,
                    }
            except Exception:
                # Nunca bloquear la selección del pedido por un dato técnico
                # incompleto.
                especificaciones = {
                    'tiempo_mezclado': 0, 'pigmento_gr_x_kilo': 0, 'peso': 0,
                    'peso_en_especificacion': 0, 'peso_en_microsip': 0,
                    'ciclo': 0, 'cavidades': 0, 'piezas_empaque': 0, 'tiempo_soplado': 0,
                }
        
        # Especificaciones que tiene la máquina del pedido para esta PT. Si hay
        # varias, el usuario debe elegir cuál aplica (no se decide en silencio).
        disponibles = []
        try:
            from alta_productos_especificaciones.services import (
                listar_especificaciones_pt, etiqueta_especificacion,
            )
            if pedido.clave_pt_id:
                disponibles = [
                    {'id': sp.id, 'etiqueta': etiqueta_especificacion(sp)}
                    for sp in listar_especificaciones_pt(pedido.clave_pt.clave, pedido.maquina_asignada)
                ]
        except Exception:
            disponibles = []
        esp_usada = None
        try:
            from alta_productos_especificaciones.services import obtener_especificacion_pedido
            esp_usada = obtener_especificacion_pedido(pedido)
        except Exception:
            esp_usada = None

        return JsonResponse({
            'id': pedido.id,
            'especificaciones_disponibles': disponibles,
            'especificacion_id': esp_usada.id if esp_usada else None,
            'especificacion_elegida': bool(pedido.especificacion_id),
            'pedido': pedido.pedido,
            'odf': pedido.odf,
            'lote': pedido.lote,
            'cantidad_requerida': pedido.cantidad_requerida,
            'cantidad_producida': pedido.cantidad_producida,
            'articulo_id': pedido.clave_pt_id,
            'articulo_clave': pedido.clave_pt.clave if pedido.clave_pt else '',
            'articulo_descripcion': pedido.clave_pt.descripcion if pedido.clave_pt else '',
            'peso': float(pedido.peso) if pedido.peso else 0,
            'ciclo': float(pedido.ciclo) if pedido.ciclo else 0,
            'cavidad': pedido.cavidad,
            'estado': pedido.estado,
            'especificaciones': especificaciones,
        })
    except PedidoProduccion.DoesNotExist:
        return JsonResponse({'error': 'Pedido no encontrado'}, status=404)


def _normalizar_lotes(lotes_data, unidad="Kgs"):
    """Limpia la lista de lotes enviada por el formulario.

    Descarta renglones vacíos, valida cantidades y junta renglones repetidos
    del mismo lote. Devuelve [{'numero_lote': str, 'cantidad': Decimal}].
    """
    resultado = {}
    for item in (lotes_data or []):
        numero = str((item or {}).get('numero_lote') or '').strip()
        lote_id = int((item or {}).get('lote_id') or 0) or None
        cantidad = _decimal_cantidad((item or {}).get('cantidad') or 0, unidad)
        if not numero and cantidad <= 0:
            continue
        if not numero:
            raise ValueError('Hay una cantidad capturada sin número de lote.')
        if cantidad <= 0:
            raise ValueError(f'El lote {numero} debe tener una cantidad mayor a cero.')
        clave = ('id', lote_id) if lote_id else ('numero', numero)
        if clave not in resultado:
            resultado[clave] = {'numero_lote': numero, 'lote_id': lote_id, 'cantidad': Decimal('0')}
        resultado[clave]['cantidad'] += cantidad
    return list(resultado.values())


def _consumir_material(material, cantidad, asignaciones):
    """Descuenta inventario para un MaterialAprovisionado.

    - Con `asignaciones` (lotes elegidos por el usuario): descuenta de cada
      lote indicado la cantidad indicada.
    - Sin asignaciones: aplica PEPS automático (comportamiento anterior).

    Devuelve la lista de lotes usados y deja ConsumoLote / numero_lote /
    ArticuloMicrosip.stock actualizados. Debe llamarse dentro de una transacción.
    """
    articulo = material.articulo
    unidad = (articulo.unidad_medida or '').strip().upper()
    unidad_texto = 'KG' if unidad in ('KG', 'KGS', 'KILOGRAMO', 'KILOGRAMOS') else (articulo.unidad_medida or 'Pza')
    orden = ('fecha_ingreso', 'fecha_caducidad', 'id')
    lotes_usados = []

    def _salida_de(lotes, pendiente):
        for lote in lotes:
            if pendiente <= 0:
                break
            salida = min(Decimal(lote.existencia), pendiente)
            lote.existencia = Decimal(lote.existencia) - salida
            lote.save(update_fields=['existencia'])
            ConsumoLote.objects.create(material=material, lote=lote, cantidad=salida)
            lotes_usados.append({
                'lote': lote.numero_lote,
                'cantidad': float(salida),
                'caducidad': lote.fecha_caducidad.isoformat() if lote.fecha_caducidad else '',
                'almacen': lote.almacen,
            })
            pendiente -= salida

    # Los lotes seleccionados tienen prioridad, pero no deben bloquear la
    # liberación cuando uno de ellos no alcanza y existe inventario del mismo
    # artículo en otros lotes. Se consume primero lo seleccionado y el faltante
    # se completa por PEPS. Si el inventario total no alcanza, la transacción
    # completa se revierte y no se libera la ODF.
    if asignaciones:
        total_asignado = sum((Decimal(a['cantidad'] or 0) for a in asignaciones), Decimal('0'))
        cantidad_total = Decimal(cantidad or 0)
        if total_asignado != cantidad_total:
            raise ValueError('La suma de cantidades por lote no coincide con el total aprovisionado para {}.'.format(articulo.clave))

        faltante = Decimal('0')
        ids_prioritarios = set()
        for asig in asignaciones:
            filtro_lote = {'id': asig['lote_id']} if asig.get('lote_id') else {'numero_lote': asig['numero_lote']}
            candidatos = list(LoteExistencia.objects.select_for_update().filter(
                articulo=articulo, **filtro_lote
            ).order_by(*orden))
            if not candidatos:
                raise ValueError('El lote {} no existe para el material {}.'.format(asig['numero_lote'], articulo.clave))
            if any(x.articulo_id != articulo.id for x in candidatos) or (
                asig.get('lote_id') and candidatos[0].numero_lote != asig['numero_lote']
            ):
                raise ValueError('El lote seleccionado no corresponde al material {}.'.format(articulo.clave))
            for lote in candidatos:
                ids_prioritarios.add(lote.id)
            solicitado_lote = Decimal(asig['cantidad'] or 0)
            disponible_lote = sum((Decimal(x.existencia or 0) for x in candidatos), Decimal('0'))
            tomado = min(solicitado_lote, disponible_lote)
            if tomado > 0:
                _salida_de(candidatos, tomado)
            faltante += solicitado_lote - tomado

        if faltante > 0:
            lotes_complemento = list(LoteExistencia.objects.select_for_update().filter(
                articulo=articulo, existencia__gt=0
            ).exclude(id__in=ids_prioritarios).order_by(*orden))
            disponible_complementaria = sum((Decimal(x.existencia or 0) for x in lotes_complemento), Decimal('0'))
            if disponible_complementaria < faltante:
                disponible_total = cantidad_total - faltante + disponible_complementaria
                raise ValueError(
                    'Existencia total insuficiente para {}. Lote(s) seleccionado(s) no cubren todo el requerimiento. '
                    'Disponible total: {}; solicitado: {}; faltante: {}.'.format(
                        articulo.clave, disponible_total, cantidad_total, faltante - disponible_complementaria
                    )
                )
            _salida_de(lotes_complemento, faltante)
    else:
        lotes = list(LoteExistencia.objects.select_for_update().filter(
            articulo=articulo, existencia__gt=0
        ).order_by(*orden))

        # Compatibilidad con inventarios anteriores a PEPS.
        if not lotes and Decimal(articulo.stock or 0) > 0:
            lotes = [LoteExistencia.objects.create(
                articulo=articulo,
                numero_lote='SIN-LOTE-MICROSIP',
                existencia=Decimal(articulo.stock or 0),
                almacen='Microsip',
                fecha_ingreso=timezone.now(),
            )]

        disponible_total = sum((Decimal(x.existencia or 0) for x in lotes), Decimal('0'))
        if disponible_total < Decimal(cantidad or 0):
            raise ValueError('Existencia insuficiente para {}. Disponible total: {}; solicitado: {}.'.format(articulo.clave, disponible_total, cantidad))
        _salida_de(lotes, cantidad)

    if lotes_usados and not asignaciones:
        nombres = list(dict.fromkeys(x['lote'] for x in lotes_usados))
        material.numero_lote = ', '.join(nombres)[:255]
        material.fecha_caducidad = next((x['caducidad'] and datetime.strptime(x['caducidad'], '%Y-%m-%d').date()
                                         for x in lotes_usados if x['caducidad']), None)
        material.save(update_fields=['numero_lote', 'fecha_caducidad'])

    # Solo se recalcula el stock si el artículo maneja lotes; así un material
    # sin lotes registrados no se pone en cero por aprovisionarlo.
    stock_total = LoteExistencia.objects.filter(articulo=articulo).aggregate(
        total=models.Sum('existencia')
    )['total']
    if stock_total is not None:
        articulo.stock = stock_total
        articulo.save(update_fields=['stock'])
    return lotes_usados


def _restituir_consumos(consumos_qs):
    """Devuelve inventario y marca los consumos originales como revertidos.

    Conserva los movimientos para auditoría. Recalcula ArticuloMicrosip.stock
    de los artículos afectados. Debe llamarse dentro de una transacción.
    """
    articulos = set()
    consumos_activos = consumos_qs.filter(revertido=False)
    for consumo in consumos_activos.select_for_update().select_related('lote', 'material'):
        lote = consumo.lote
        lote.existencia = Decimal(lote.existencia or 0) + Decimal(consumo.cantidad or 0)
        lote.save(update_fields=['existencia'])
        articulos.add(lote.articulo_id)
        if consumo.material_id and consumo.material.articulo_id:
            articulos.add(consumo.material.articulo_id)
    # Conserva el movimiento original para auditoría: solo se marca como
    # revertido después de devolver físicamente la cantidad al lote.
    consumos_activos.update(revertido=True)
    for articulo_id in articulos:
        total = LoteExistencia.objects.filter(articulo_id=articulo_id).aggregate(
            total=models.Sum('existencia'))['total']
        if total is not None:
            ArticuloMicrosip.objects.filter(id=articulo_id).update(stock=total)


@login_required
def guardar_aprovisonamiento(request):
    _require_write_access(request)
    """Guarda el aprovisionamiento y descuenta automáticamente por PEPS."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)

    try:
        data = json.loads(request.body)
        with transaction.atomic():
            aprovisionamiento_id = data.get('id')
            aprovisionamiento = (
                AprovisionamientoMateriales.objects.select_for_update().select_related('pedido').get(id=aprovisionamiento_id)
                if aprovisionamiento_id else AprovisionamientoMateriales()
            )
            if aprovisionamiento_id and not _puede_editar_aprovisionamiento(request, aprovisionamiento):
                raise PermissionDenied('Solo el creador de la ODF o el administrador pueden editar este aprovisionamiento.')
            if aprovisionamiento_id and aprovisionamiento.completo and not _es_admin(request):
                raise PermissionDenied('Una ODF ya liberada solo puede modificarse por el administrador.')

            # Al editar: primero devolvemos al inventario todo lo que este
            # mismo aprovisionamiento había consumido. Así no se descuenta dos veces.
            if aprovisionamiento_id:
                _restituir_consumos(ConsumoLote.objects.filter(
                    material__aprovisionamiento=aprovisionamiento))

            # El documento de requerimiento depende del Pedido de Producción
            # para mostrar ODP, ODF, fecha solicitada, fecha requerida y cantidad.
            # Por trazabilidad, un aprovisionamiento ya no puede guardarse sin
            # quedar ligado a un pedido. Esto evita generar documentos con
            # encabezados vacíos aunque el material sí haya sido capturado.
            pedido_id = data.get('pedido_id')
            if not pedido_id:
                raise ValueError(
                    'Debes seleccionar un Pedido de Producción (ODP) antes de guardar el aprovisionamiento. '
                    'El pedido es necesario para llenar ODP, SOLICITADA, REQUERIDA, CANTIDAD y ODF en el documento.'
                )
            aprovisionamiento.pedido = PedidoProduccion.objects.select_for_update().get(id=pedido_id)
            if not _puede_editar_aprovisionamiento(request, aprovisionamiento):
                raise PermissionDenied('Solo el creador de la ODF o el administrador pueden aprovisionar esta orden.')

            articulo_id = data.get('articulo_id')
            if articulo_id:
                aprovisionamiento.articulo = ArticuloMicrosip.objects.get(id=articulo_id)

            _cp = data.get('cantidad_produccion', 0)
            # Piezas a producir: siempre entero. Si llega texto, se descartan comas/puntos/espacios.
            aprovisionamiento.cantidad_produccion = int(_cp) if isinstance(_cp, (int, float)) and not isinstance(_cp, bool) \
                else int(re.sub(r'\D', '', str(_cp or '')) or 0)
            aprovisionamiento.kilos_requeridos = _decimal_cantidad(data.get('kilos_requeridos', 0), 'Kgs')
            aprovisionamiento.porcentaje_material_1 = data.get('porcentaje_material_1', 0)
            aprovisionamiento.porcentaje_material_2 = data.get('porcentaje_material_2', 0)
            aprovisionamiento.tiempo_mezclado = _decimal_cantidad(data.get('tiempo_mezclado', 0), 'Kgs')
            solicitar_liberacion = bool(data.get('completo', False))
            if solicitar_liberacion and not _es_admin(request):
                raise PermissionDenied('Solo el administrador puede liberar una ODF y sus materiales.')
            aprovisionamiento.completo = solicitar_liberacion
            aprovisionamiento.estado = 'completo' if aprovisionamiento.completo else 'borrador'
            aprovisionamiento.observaciones_molino = data.get('observaciones_molino', '')
            aprovisionamiento.observaciones_pedido = data.get('observaciones_pedido', '')
            aprovisionamiento.año = data.get('año', timezone.now().year)
            aprovisionamiento.save()

            MaterialAprovisionado.objects.filter(aprovisionamiento=aprovisionamiento).delete()
            materiales_data = data.get('materiales', [])
            asignaciones = []
            # El inventario solo se descuenta cuando el administrador libera
            # la ODF. Guardar un borrador conserva la asignación de lotes sin
            # alterar las existencias.
            aplicar_peps = bool(aprovisionamiento.completo and _es_admin(request))

            for mat_data in materiales_data:
                material_articulo = ArticuloMicrosip.objects.get(id=mat_data.get('articulo_id'))
                unidad = material_articulo.unidad_medida or 'Kgs'
                requerida = _decimal_cantidad(mat_data.get('cantidad_requerida', 0), unidad)

                # Un mismo material puede surtirse con varios lotes distintos.
                # Si se capturan lotes, la cantidad aprovisionada es la suma.
                asignaciones_lotes = _normalizar_lotes(mat_data.get('lotes'), unidad)
                if asignaciones_lotes:
                    cantidad = sum((a['cantidad'] for a in asignaciones_lotes), Decimal('0'))
                else:
                    cantidad = _decimal_cantidad(mat_data.get('cantidad_aprovisonada', 0), unidad)
                if cantidad < 0:
                    raise ValueError(f'La cantidad a aprovisionar no puede ser negativa: {material_articulo.clave}')

                material = MaterialAprovisionado.objects.create(
                    aprovisionamiento=aprovisionamiento,
                    articulo=material_articulo,
                    porcentaje=_decimal_cantidad(mat_data.get('porcentaje', 0), '%'),
                    cantidad_requerida=requerida,
                    cantidad_aprovisonada=cantidad,
                    numero_lote=(
                        ', '.join(a['numero_lote'] for a in asignaciones_lotes)
                        if asignaciones_lotes else (mat_data.get('numero_lote') or '').strip()
                    )[:255],
                )
                for a in asignaciones_lotes:
                    MaterialLoteAsignado.objects.create(
                        material=material, numero_lote=a['numero_lote'], lote_id=a.get('lote_id'), cantidad=a['cantidad']
                    )

                if cantidad > 0 and aplicar_peps:
                    lotes_usados = _consumir_material(material, cantidad, asignaciones_lotes)
                    if lotes_usados:
                        asignaciones.append({
                            'clave': material_articulo.clave,
                            'cantidad': float(cantidad),
                            'lotes': lotes_usados,
                        })

            # Un aprovisionamiento completo libera su ODF para el módulo
            # Programa de Producción. La programación NO se crea a ciegas:
            # aparece automáticamente en el selector de ODF disponibles y
            # el usuario decide la máquina y las fechas de producción.
            resultado_programa = {
                'disponible': bool(aprovisionamiento.completo),
                'pedido_id': aprovisionamiento.pedido_id,
                'odf': aprovisionamiento.pedido.odf if aprovisionamiento.pedido else '',
            }

            descripcion_log = f"Aprovisionamiento guardado: {aprovisionamiento.id}."
            if asignaciones:
                descripcion_log += ' Consumo por lote/PEPS aplicado durante la liberación administrativa.'
            if resultado_programa['disponible']:
                descripcion_log += (
                    " ODF liberada para selección en Programa de Producción."
                )

            LogAprovisionamiento.objects.create(
                aprovisionamiento=aprovisionamiento,
# sourcery skip: swap-if-expression
                accion='crear' if not aprovisionamiento_id else 'actualizar',
                descripcion=descripcion_log,
                usuario=request.user.username,
            )

        respuesta = {
            'success': True,
            'id': aprovisionamiento.id,
            'message': (
                'Aprovisionamiento guardado. Los lotes quedan reservados en el documento; el inventario se descontará al liberar el administrador.'
            ),
            'asignaciones_peps': asignaciones,
        }
        if resultado_programa:
            respuesta['programa_produccion'] = resultado_programa
            if resultado_programa['disponible']:
                respuesta['message'] += ' La ODF quedó liberada para seleccionarse automáticamente en Programa de Producción.'

        return JsonResponse(respuesta)
    except PermissionDenied:
        raise
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
def liberar_aprovisionamiento(request, aprovisionamiento_id):
    if not _es_admin(request):
        raise PermissionDenied('La liberación de materiales y ODF está reservada exclusivamente al administrador.')
    """Libera explícitamente una ODF después de que su aprovisionamiento quedó capturado.

    La liberación aplica el consumo PEPS sobre las cantidades capturadas en
    MaterialAprovisionado, cambia el estado a Completo y deja la ODF disponible
    en Programa de Producción. Si falta existencia, toda la operación se revierte.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)

    try:
        with transaction.atomic():
            apv = (
                AprovisionamientoMateriales.objects
                .select_for_update()
                .select_related('pedido')
                .get(id=aprovisionamiento_id)
            )

            if not apv.pedido:
                raise ValueError('El aprovisionamiento no tiene una ODF/Pedido asociado.')

            if apv.completo and apv.estado == 'completo':
                return JsonResponse({
                    'success': True,
                    'id': apv.id,
                    'odf': apv.pedido.odf or apv.pedido.pedido,
                    'message': 'La ODF ya estaba liberada para Programa de Producción.',
                    'ya_liberada': True,
                })

            materiales = list(
                apv.materiales.select_related('articulo').all().order_by('id')
            )
            if not materiales:
                raise ValueError('No hay materiales capturados para esta ODF. Captura primero los materiales del aprovisionamiento.')

            asignaciones = []
            for material in materiales:
                cantidad = Decimal(material.cantidad_aprovisonada or 0)
                if cantidad <= 0:
                    continue

                articulo = material.articulo

                # Si ya existe un consumo previo del mismo aprovisionamiento,
                # no se vuelve a descontar; si difiere, se restituye y recalcula.
                ya_consumido = ConsumoLote.objects.filter(material=material, revertido=False).aggregate(
                    t=models.Sum('cantidad'))['t'] or Decimal('0')
                if ya_consumido == cantidad:
                    asignaciones.append({
                        'clave': articulo.clave,
                        'cantidad': float(cantidad),
                        'lotes': list(dict.fromkeys(
                            ConsumoLote.objects.filter(material=material, revertido=False)
                            .values_list('lote__numero_lote', flat=True))),
                    })
                    continue
                _restituir_consumos(ConsumoLote.objects.filter(material=material))

                # Si el usuario eligió lotes específicos se respetan; si no, PEPS.
                asignaciones_lotes = [
                    {'numero_lote': la.numero_lote, 'lote_id': la.lote_id, 'cantidad': Decimal(la.cantidad or 0)}
                    for la in material.lotes_asignados.all()
                ]
                lotes_usados = _consumir_material(material, cantidad, asignaciones_lotes)

                asignaciones.append({
                    'clave': articulo.clave,
                    'cantidad': float(cantidad),
                    'lotes': [x['lote'] for x in lotes_usados],
                })

            apv.completo = True
            apv.estado = 'completo'
            apv.save(update_fields=['completo', 'estado', 'fecha_actualizacion'])

            odf = apv.pedido.odf or apv.pedido.pedido
            LogAprovisionamiento.objects.create(
                aprovisionamiento=apv,
                accion='liberar',
                descripcion=(
                    f'ODF {odf} liberada para Programa de Producción. '
                    f'Se aplicó consumo (lotes elegidos o PEPS) a los materiales capturados.'
                ),
                usuario=request.user.username,
            )

        return JsonResponse({
            'success': True,
            'id': apv.id,
            'odf': odf,
            'message': f'ODF {odf} liberada correctamente para Programa de Producción.',
            'asignaciones_peps': asignaciones,
            'programa_produccion': {
                'disponible': True,
                'pedido_id': apv.pedido_id,
                'odf': odf,
            },
        })
    except AprovisionamientoMateriales.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Aprovisionamiento no encontrado.'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
def devolver_materiales(request, aprovisionamiento_id):
    """Solo administrador: devuelve al inventario todos los materiales de una ODF.

    Restituye cada ConsumoLote a su lote, regresa el aprovisionamiento a
    borrador (la ODF sale de Programa de Producción) y registra el motivo.
    Después el creador de la ODF puede corregirla y volver a aprovisionar.
    """
    if not _es_admin(request):
        raise PermissionDenied('Solo el administrador puede devolver (liberar) los materiales de una ODF.')
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)

    try:
        try:
            body = json.loads(request.body or '{}')
        except ValueError:
            body = {}
        motivo = str(body.get('motivo') or '').strip()
        if len(motivo) < 5:
            return JsonResponse({'success': False, 'error': 'Indica el motivo de la devolución (mínimo 5 caracteres).'}, status=400)

        with transaction.atomic():
            apv = (AprovisionamientoMateriales.objects.select_for_update()
                   .select_related('pedido').get(id=aprovisionamiento_id))

            # No se devuelven materiales si la producción ya arrancó.
            from programa_produccion.models import ProgramacionProduccion
            if apv.pedido_id and ProgramacionProduccion.objects.filter(pedido_id=apv.pedido_id).exclude(
                    estado='programado').exists():
                raise ValueError('La ODF ya tiene producción en proceso o terminada; no se pueden devolver sus materiales.')

            consumos = ConsumoLote.objects.filter(material__aprovisionamiento=apv)
            n_consumos = consumos.count()
            total = consumos.aggregate(t=models.Sum('cantidad'))['t'] or Decimal('0')
            _restituir_consumos(consumos)

            apv.completo = False
            apv.estado = 'borrador'
            apv.save(update_fields=['completo', 'estado', 'fecha_actualizacion'])

            odf = (apv.pedido.odf or apv.pedido.pedido) if apv.pedido else f'#{apv.id}'
            LogAprovisionamiento.objects.create(
                aprovisionamiento=apv,
                accion='devolver',
                descripcion=(f'Materiales de la ODF {odf} devueltos al inventario por el administrador '
                             f'({n_consumos} consumo(s), {total} total). Motivo: {motivo}'),
                usuario=request.user.username,
            )

        return JsonResponse({
            'success': True,
            'id': apv.id,
            'message': f'Materiales de la ODF {odf} devueltos al inventario. El creador ya puede corregir la ODF.',
            'consumos_devueltos': n_consumos,
        })
    except AprovisionamientoMateriales.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Aprovisionamiento no encontrado.'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
def eliminar_aprovisonamiento(request, aprovisionamiento_id):
    _require_write_access(request)
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)

    registro = get_object_or_404(
        AprovisionamientoMateriales.objects.select_related('pedido'), id=aprovisionamiento_id
    )
    if not _puede_editar_aprovisionamiento(request, registro):
        raise PermissionDenied('Solo el creador de la ODF o el administrador pueden eliminar este aprovisionamiento.')

    try:
        with transaction.atomic():
            aprovisionamiento = AprovisionamientoMateriales.objects.select_for_update().get(id=aprovisionamiento_id)
            _restituir_consumos(ConsumoLote.objects.filter(material__aprovisionamiento=aprovisionamiento))
            LogAprovisionamiento.objects.create(
                accion='cancelar',
                descripcion=f"Aprovisionamiento eliminado: {aprovisionamiento.id}. Inventario restituido.",
                usuario=request.user.username,
            )
            aprovisionamiento.delete()
        return JsonResponse({'success': True, 'message': 'Aprovisionamiento eliminado'})
    except AprovisionamientoMateriales.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Aprovisionamiento no encontrado'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
def ver_logs(request):
    """
    Muestra los logs del módulo con información detallada de materiales
    """
    # Obtener parámetros de filtro
    lote_filter = request.GET.get('lote', '')
    odf_filter = request.GET.get('odf', '')
    sku_filter = request.GET.get('sku', '')
    maquina_filter = request.GET.get('maquina', '')
    clave_material_filter = request.GET.get('clave_material', '')
    fecha_desde = request.GET.get('fecha_desde', '')
    fecha_hasta = request.GET.get('fecha_hasta', '')
    
    # Obtener todos los logs con información relacionada
    logs_query = LogAprovisionamiento.objects.select_related(
        'aprovisionamiento',
        'aprovisionamiento__pedido',
        'aprovisionamiento__pedido__maquina_asignada',
        'aprovisionamiento__pedido__clave_pt',
        'aprovisionamiento__articulo'
    ).prefetch_related(
        'aprovisionamiento__materiales',
        'aprovisionamiento__materiales__articulo'
    )
    
    # Aplicar filtros
    if lote_filter:
        logs_query = logs_query.filter(
            Q(aprovisionamiento__pedido__lote__icontains=lote_filter) |
            Q(aprovisionamiento__materiales__numero_lote__icontains=lote_filter)
        ).distinct()
    
    if odf_filter:
        logs_query = logs_query.filter(
            Q(aprovisionamiento__pedido__odf__icontains=odf_filter) |
            Q(aprovisionamiento__pedido__pedido__icontains=odf_filter)
        ).distinct()
    
    # SKU = Clave PT / artículo terminado del aprovisionamiento.
    if sku_filter:
        logs_query = logs_query.filter(
            Q(aprovisionamiento__articulo__clave__icontains=sku_filter) |
            Q(aprovisionamiento__pedido__clave_pt__clave__icontains=sku_filter)
        ).distinct()

    # Máquina asociada al pedido o a una programación de producción.
    if maquina_filter:
        logs_query = logs_query.filter(
            Q(aprovisionamiento__pedido__maquina_asignada_id=maquina_filter) |
            Q(aprovisionamiento__programaciones_produccion__maquina_id=maquina_filter)
        ).distinct()

    # Clave del material surtido.
    if clave_material_filter:
        logs_query = logs_query.filter(
            aprovisionamiento__materiales__articulo__clave__icontains=clave_material_filter
        ).distinct()

    if fecha_desde:
        try:
            fecha_desde_obj = datetime.strptime(fecha_desde, '%Y-%m-%d')
            logs_query = logs_query.filter(fecha__gte=fecha_desde_obj)
        except ValueError:
            pass
    
    if fecha_hasta:
        try:
            fecha_hasta_obj = datetime.strptime(fecha_hasta, '%Y-%m-%d')
            # Agregar un día para incluir todo el día
            from datetime import timedelta
            fecha_hasta_obj = fecha_hasta_obj + timedelta(days=1)
            logs_query = logs_query.filter(fecha__lt=fecha_hasta_obj)
        except ValueError:
            pass
    
    # Obtener los primeros 100 registros
    logs = logs_query[:100]
    
    # Obtener lista única de lotes para el dropdown
    lotes_disponibles = set()
    odfs_disponibles = set()
    for log in LogAprovisionamiento.objects.select_related('aprovisionamiento__pedido').all()[:500]:
        if log.aprovisionamiento and log.aprovisionamiento.pedido:
            if log.aprovisionamiento.pedido.lote:
                lotes_disponibles.add(log.aprovisionamiento.pedido.lote)
            if log.aprovisionamiento.pedido.odf:
                odfs_disponibles.add(log.aprovisionamiento.pedido.odf)
            if log.aprovisionamiento.pedido.pedido:
                odfs_disponibles.add(str(log.aprovisionamiento.pedido.pedido))
    
    # Catálogos para los filtros del log.
    from maquinas.models import Maquina
    skus_disponibles = sorted({
        str(x) for x in LogAprovisionamiento.objects
        .filter(aprovisionamiento__articulo__clave__isnull=False)
        .values_list('aprovisionamiento__articulo__clave', flat=True)
        if x
    })
    claves_material_disponibles = sorted({
        str(x) for x in MaterialAprovisionado.objects
        .filter(articulo__clave__isnull=False)
        .values_list('articulo__clave', flat=True)
        if x
    })
    maquinas_disponibles = Maquina.objects.all().order_by('nombre')

    # Preparar datos enriquecidos para la plantilla
    logs_detallados = []
    for log in logs:
        materiales_list = []
        if log.aprovisionamiento:
            for mat in log.aprovisionamiento.materiales.all():
                materiales_list.append({
                    'numero_lote': mat.numero_lote,
                    'material_clave': mat.articulo.clave if mat.articulo else '',
                    'material_descripcion': mat.articulo.descripcion if mat.articulo else '',
                    'cantidad': float(mat.cantidad_aprovisonada) if mat.cantidad_aprovisonada else 0,
                    'porcentaje': float(mat.porcentaje) if mat.porcentaje else 0,
                })
        
        # Obtener información del lote desde el pedido
        lote_info = ''
        odf_info = ''
        if log.aprovisionamiento and log.aprovisionamiento.pedido:
            lote_info = log.aprovisionamiento.pedido.lote or ''
            odf_info = log.aprovisionamiento.pedido.odf or ''
        elif log.aprovisionamiento and log.aprovisionamiento.articulo:
            if materiales_list:
                lote_info = materiales_list[0].get('numero_lote', '')
        
        pedido_obj = log.aprovisionamiento.pedido if log.aprovisionamiento else None
        maquina_obj = getattr(pedido_obj, 'maquina_asignada', None) if pedido_obj else None
        if not maquina_obj and log.aprovisionamiento:
            prog = log.aprovisionamiento.programaciones_produccion.select_related('maquina').order_by('-id').first()
            maquina_obj = prog.maquina if prog else None

        logs_detallados.append({
            'id': log.id,
            'fecha': log.fecha,
            'accion': log.get_accion_display(),
            'descripcion': log.descripcion,
            'usuario': log.usuario,
            'aprovisionamiento_id': log.aprovisionamiento.id if log.aprovisionamiento else None,
            'pedido': pedido_obj.pedido if pedido_obj else '',
            'lote': lote_info,
            'odf': odf_info,
            'sku': (
                log.aprovisionamiento.articulo.clave
                if log.aprovisionamiento and log.aprovisionamiento.articulo
                else (pedido_obj.clave_pt.clave if pedido_obj and pedido_obj.clave_pt else '')
            ),
            'maquina': maquina_obj.nombre if maquina_obj else '',
            'materiales': materiales_list,
        })
    
    context = {
        'logs': logs_detallados,
        'lotes_disponibles': sorted(lotes_disponibles),
        'odfs_disponibles': sorted(odfs_disponibles),
        'skus_disponibles': skus_disponibles,
        'claves_material_disponibles': claves_material_disponibles,
        'maquinas_disponibles': maquinas_disponibles,
        'filtros': {
            'lote': lote_filter,
            'odf': odf_filter,
            'sku': sku_filter,
            'maquina': maquina_filter,
            'clave_material': clave_material_filter,
            'fecha_desde': fecha_desde,
            'fecha_hasta': fecha_hasta,
        }
    }
    return render(request, 'aprovisionamiento_materiales/logs.html', context)


@login_required
def elegir_especificacion_pedido(request, pedido_id):
    _require_write_access(request)
    """Guarda en el pedido la especificación elegida para su máquina."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)
    try:
        data = json.loads(request.body or '{}')
        pedido = PedidoProduccion.objects.select_related('clave_pt', 'maquina_asignada').get(id=pedido_id)
        from alta_productos_especificaciones.services import listar_especificaciones_pt
        validas = {sp.id: sp for sp in listar_especificaciones_pt(
            pedido.clave_pt.clave, pedido.maquina_asignada
        )}
        spec = validas.get(int(data.get('especificacion_id') or 0))
        if spec is None:
            return JsonResponse({
                'success': False,
                'error': 'Esa especificación no corresponde a la PT y máquina del pedido.',
            }, status=400)
        # update() evita re-ejecutar la generación de folio/ODF/lote del save().
        PedidoProduccion.objects.filter(pk=pedido.pk).update(
            especificacion=spec, ciclo=spec.ciclo, cavidad=spec.cavidades,
            peso=spec.peso, tiempo_soplado=spec.tiempo_soplado,
        )
        return JsonResponse({'success': True})
    except PedidoProduccion.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Pedido no encontrado'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
def obtener_materiales_pedido(request, pedido_id):
    """
    Devuelve la lista de materiales del PT según Integración EEP.xlsx.

    La selección se hace por la combinación PT + cliente del Pedido de
    Producción. Esto es importante porque el mismo PT puede aparecer para
    distintos clientes con accesorios/materiales diferentes en la fuente.
    """
    try:
        pedido = PedidoProduccion.objects.select_related('clave_pt', 'cliente').get(id=pedido_id)
        if not pedido.clave_pt_id:
            return JsonResponse({'materiales': [], 'fuente': 'Integración EEP.xlsx', 'mensaje': 'El pedido no tiene Clave PT.'})

        requerimientos = RequerimientoMaterialPT.objects.select_related(
            'clave_pt', 'cliente', 'clave_material'
        ).filter(
            clave_pt_id=pedido.clave_pt_id,
            activo=True,
        )

        # Preferimos la combinación exacta PT + cliente. Si por datos históricos
        # el nombre del cliente difiere solo en espacios, el FK ya quedó
        # normalizado durante la carga de la fuente.
        exactos = requerimientos.filter(cliente_id=pedido.cliente_id)
        cliente_coincide = exactos.exists()
        if cliente_coincide:
            requerimientos = exactos
        else:
            # No inventamos una relación: mostramos los materiales del PT y
            # advertimos que el cliente del pedido no aparece en la hoja.
            # Esto permite continuar la captura sin ocultar información.
            requerimientos = requerimientos

        # Especificación de la máquina del pedido: define peso, tolerancia,
        # gramos de pigmento por kilo y piezas por empaque.
        esp = None
        try:
            from alta_productos_especificaciones.services import obtener_especificacion_pedido
            esp = obtener_especificacion_pedido(pedido)
        except Exception:
            esp = None
        peso_base = float((esp.peso if esp and esp.peso else 0) or pedido.clave_pt.peso_cantidad_pieza or pedido.peso or 0)
        kilos_pedido = _kilos_requeridos(pedido.cantidad_requerida, peso_base, _tolerancia_peso(esp))

        materiales = []
        for req in requerimientos.order_by('material_tipo', 'id'):
            articulo = req.clave_material
            # Si ya existe inventario PEPS, esa suma es la disponibilidad real;
            # si todavía no hay lotes, conservamos el stock de Microsip para
            # compatibilidad con inventarios cargados antes de PEPS.
            stock_lotes = LoteExistencia.objects.filter(
                articulo_id=articulo.id, existencia__gt=0
            ).aggregate(total=models.Sum('existencia'))['total']
            existencia_real = stock_lotes if stock_lotes is not None else (articulo.stock or 0)
            materiales.append({
                'id': articulo.id,
                'clave': articulo.clave,
                'descripcion': req.descripcion_material or articulo.descripcion,
                'descripcion_microsip': articulo.descripcion,
                'unidad_medida': articulo.unidad_medida,
                'existencia': float(existencia_real or 0),
                'existencia_disponible': float(existencia_real or 0),
                # Cantidad requerida calculada con peso + tolerancia, % de resina,
                # gramos de pigmento por kilo y piezas por bolsa/caja.
                'cantidad_requerida': _cantidad_requerida_material(
                    req, pedido.cantidad_requerida, kilos_pedido, esp
                ),
                'cantidad_aprovisonada': 0,
                # El porcentaje NO se captura automáticamente. El usuario lo
                # registra manualmente en Aprovisionamiento; la fuente EEP se
                # conserva aparte como porcentaje_resina para consulta técnica.
                'porcentaje': 0,
                'material_tipo': req.material_tipo,
                'opcion': req.opcion,
                'factor': req.factor,
                'peso_envase_tapa': float(req.peso_envase_tapa) if req.peso_envase_tapa is not None else None,
                'porcentaje_resina': float(req.porcentaje_resina) if req.porcentaje_resina is not None else None,
                'peso_bolsa_kg': float(req.peso_bolsa_kg) if req.peso_bolsa_kg is not None else None,
                'piezas_bolsa': float(req.piezas_bolsa) if req.piezas_bolsa is not None else None,
                'resina_nombre_tecnico': req.resina_nombre_tecnico,
                'molido': req.molido,
                'accesorios': req.accesorios,
            })

        return JsonResponse({
            'materiales': materiales,
            'fuente': 'Integración EEP.xlsx / BD_Plantilla',
            'clave_pt': pedido.clave_pt.clave,
            'cliente_pedido': pedido.cliente.nombre if pedido.cliente else '',
            'cliente_coincide': cliente_coincide,
            'total_materiales': len(materiales),
            'mensaje': (
                'Materiales cargados de la lista EEP para PT + cliente.'
                if cliente_coincide else
                'El PT existe en la lista EEP, pero el cliente del pedido no coincide; se muestran las relaciones disponibles del PT para revisión.'
            ),
        })

    except PedidoProduccion.DoesNotExist:
        return JsonResponse({'error': 'Pedido no encontrado'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
def existencias_api(request):
    """Devuelve existencias positivas por lote, ordenadas para PEPS."""
    lotes = LoteExistencia.objects.select_related('articulo').filter(existencia__gt=0).order_by('fecha_ingreso', 'fecha_caducidad', 'id')
    return JsonResponse({
        'existencias': [{
            'id': lote.id,
            'articulo_id': lote.articulo_id,
            'clave': lote.articulo.clave,
            'descripcion': lote.articulo.descripcion,
            'unidad_medida': lote.articulo.unidad_medida,
            'existencia': float(lote.existencia),
            'lote': lote.numero_lote,
            'caducidad': lote.fecha_caducidad.isoformat() if lote.fecha_caducidad else '',
            'almacen': lote.almacen,
            'fecha_ingreso': timezone.localtime(lote.fecha_ingreso).strftime('%d/%m/%Y %H:%M') if lote.fecha_ingreso else '',
        } for lote in lotes]
    })


@login_required
def registro_consumo(request):
    """
    Registro de consumo histórico de materiales y resinas: cuánto se ha
    surtido realmente a producción para fabricar los envases, agrupado por
    material. El Asistente de IA puede responder esta misma información por
    chat mientras esta pantalla sigue evolucionando.
    """
    reporte = consumo_historico_materiales()
    context = {
        'reporte': reporte,
    }
    return render(request, 'aprovisionamiento_materiales/registro_consumo.html', context)


@login_required
def registro_consumo_api(request):
    _require_write_access(request)
    """Versión JSON del registro de consumo, por si se requiere para gráficas."""
    reporte = consumo_historico_materiales()

    def _serializar(materiales):
        return [{
            **m,
            'total_surtido': float(m['total_surtido']),
            'total_requerido': float(m['total_requerido']),
        } for m in materiales]

    return JsonResponse({
        'ok': True,
        'resinas': _serializar(reporte['resinas']),
        'otros_materiales': _serializar(reporte['otros_materiales']),
        'total_resinas_kg': float(reporte['total_resinas_kg']),
        'total_otros_kg': float(reporte['total_otros_kg']),
        'total_general_kg': float(reporte['total_general_kg']),
        'num_materiales_distintos': reporte['num_materiales_distintos'],
        'num_resinas_distintas': reporte['num_resinas_distintas'],
        'nota': reporte['nota'],
    })


@login_required
def existencias(request):
    """
    Vista de existencias - Muestra el inventario de materiales
    """
    lotes = LoteExistencia.objects.select_related('articulo').all()
    context = {
        'lotes': lotes,
        'archivo_nombre': request.session.get('archivo_nombre', ''),
    }
    return render(request, 'aprovisionamiento_materiales/existencias.html', context)


@login_required
@csrf_exempt
def cargar_existencias(request):
    _require_write_access(request)
    """
    Carga existencias desde un archivo Excel
    """
    if request.method == 'POST':
        try:
            # Handle file upload
            if 'archivo' in request.FILES:
                archivo = request.FILES['archivo']
                
                # Store in session (in real app, save to database)
                lotes_data = []
                
                # For now, return success - can be extended to parse Excel
                request.session['lotes_data'] = lotes_data
                request.session['archivo_nombre'] = archivo.name
                
                return JsonResponse({
                    'success': True, 
                    'message': f'Archivo {archivo.name} cargado correctamente',
                    'archivo': archivo.name
                })
            else:
                return JsonResponse({'success': False, 'error': 'No se recibió archivo'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)


@login_required
def limpiar_lotes(request):
    _require_write_access(request)
    """
    Limpia la lista de lotes cargados
    """
    if request.method == 'POST':
        try:
            # Clear session data
            if 'lotes_data' in request.session:
                del request.session['lotes_data']
            if 'archivo_nombre' in request.session:
                del request.session['archivo_nombre']
            
            return JsonResponse({'success': True, 'message': 'Lista de lotes limpiada'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)




def _numero_odf_normalizado(valor, entero=False):
    """Acepta 1,827 / 1.827 como miles y 1,827.50 / 1.827,50 como decimal."""
    texto = str(valor or '').strip().replace(' ', '').replace('\u00a0', '')
    if not texto:
        return ''
    if not re.fullmatch(r'-?\d[\d.,]*', texto):
        raise ValueError(f'Cantidad inválida: {valor}')
    if ',' in texto and '.' in texto:
        dec = ',' if texto.rfind(',') > texto.rfind('.') else '.'
        miles = '.' if dec == ',' else ','
        texto = texto.replace(miles, '').replace(dec, '.')
    elif ',' in texto or '.' in texto:
        sep = ',' if ',' in texto else '.'
        partes = texto.split(sep)
        if len(partes) > 2:
            if all(len(x) == 3 for x in partes[1:]):
                texto = ''.join(partes)
            else:
                raise ValueError(f'Formato numérico ambiguo: {valor}')
        else:
            a, b = partes
            if len(b) == 3:
                texto = a + b
            elif entero:
                texto = a + b
            else:
                texto = a + '.' + b
    if entero:
        try:
            return str(int(float(texto)))
        except Exception:
            raise ValueError(f'La cantidad debe ser entera: {valor}')
    return texto


@login_required
def editar_datos_odf(request, aprovisionamiento_id):
    """Edición del encabezado ODF sin modificar el catálogo de especificaciones."""
    _require_write_access(request)
    apv = get_object_or_404(AprovisionamientoMateriales.objects.select_related(
        'pedido', 'pedido__cliente', 'pedido__clave_pt', 'pedido__maquina_asignada', 'articulo'
    ), pk=aprovisionamiento_id)
    if not _puede_editar_aprovisionamiento(request, apv):
        raise PermissionDenied('Solo el creador de la ODF o el administrador pueden modificar estos datos.')
    pedido = apv.pedido
    datos = dict(apv.datos_odf or {})
    if request.method == 'POST':
        campos = [
            'lote','fecha_impresion','fecha_recibo','preparado','color','tiempo_mezclado',
            'gramos_kilo','peso_pieza_gramos','departamento_inspeccion','piezas_bolsa',
            'maquina','tiempo_soplo','ciclo_general','numero_molde','accesorios','odp',
            'solicitada','requerida','cantidad','total','descripcion_producto','linea_producto',
            'odf','clave_producto','peso_tolerancia','piezas_hora','nombre_cliente','clasificacion_cliente'
        ]
        nuevos = {k: request.POST.get(k, '').strip() for k in campos}
        try:
            for k in ('tiempo_mezclado','gramos_kilo','peso_pieza_gramos','tiempo_soplo','ciclo_general','peso_tolerancia'):
                if nuevos[k]: nuevos[k] = _numero_odf_normalizado(nuevos[k])
            for k in ('piezas_bolsa','cantidad','total','piezas_hora'):
                if nuevos[k]: nuevos[k] = _numero_odf_normalizado(nuevos[k], entero=True)
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect('aprovisionamiento_materiales:editar_odf', aprovisionamiento_id=apv.id)
        apv.datos_odf = nuevos
        apv.save(update_fields=['datos_odf','fecha_actualizacion'])
        try:
            LogAprovisionamiento.objects.create(accion='editar_odf', descripcion=f'Datos del requerimiento ODF actualizados para aprovisionamiento {apv.id}.', usuario=request.user.username)
        except Exception:
            pass
        messages.success(request, 'Los datos del requerimiento ODF se actualizaron correctamente.')
        return redirect('aprovisionamiento_materiales:imprimir', aprovisionamiento_id=apv.id)

    clave = pedido.clave_pt.clave if pedido and pedido.clave_pt_id else (apv.articulo.clave if apv.articulo else '')
    esp = None
    if clave:
        try:
            from alta_productos_especificaciones.services import obtener_especificacion_pedido, obtener_especificacion_pt
            esp = obtener_especificacion_pedido(pedido) if pedido and pedido.clave_pt_id else obtener_especificacion_pt(clave, None)
        except Exception:
            pass
    cliente = getattr(pedido, 'cliente', None) if pedido else None
    maquina = (pedido.maquina_asignada.nombre if pedido and pedido.maquina_asignada else (esp.maquina if esp else getattr(pedido,'tipo_maquina','') if pedido else ''))
    ciclo = (esp.ciclo if esp and esp.ciclo else getattr(pedido,'ciclo','') if pedido else '')
    peso = (esp.peso if esp and esp.peso else getattr(pedido,'peso','') if pedido else '')
    tolerancia = getattr(esp, 'peso_tolerancia', '') if esp else ''
    try:
        from alta_productos_especificaciones.models import EspecificacionPT
        tolerancia = getattr(esp, 'peso_tolerancia', '') if esp else ''
    except Exception:
        pass
    iniciales = {
        'lote': getattr(pedido,'lote','') if pedido else '', 'fecha_impresion': timezone.localtime().strftime('%Y-%m-%dT%H:%M'),
        'fecha_recibo': timezone.localtime(apv.fecha_creacion).strftime('%Y-%m-%dT%H:%M'), 'preparado':'',
        'color':getattr(esp,'color','') if esp else '', 'tiempo_mezclado':apv.tiempo_mezclado or getattr(esp,'tiempo_mezclado','') if esp else apv.tiempo_mezclado,
        'gramos_kilo':getattr(esp,'pigmento_gr_x_kilo','') if esp else '', 'peso_pieza_gramos':peso,
        'departamento_inspeccion':'', 'piezas_bolsa':getattr(esp,'piezas_empaque','') if esp else '',
        'maquina':maquina, 'tiempo_soplo':getattr(esp,'tiempo_soplado','') if esp else getattr(pedido,'tiempo_soplado','') if pedido else '',
        'ciclo_general':ciclo, 'numero_molde':getattr(esp,'molde','') if esp else '', 'accesorios':getattr(esp,'accesorios','') if esp else '',
        'odp':getattr(pedido,'pedido','') if pedido else '', 'solicitada':pedido.fecha_solicitud.isoformat() if pedido and pedido.fecha_solicitud else '',
        'requerida':pedido.fecha_requerida.isoformat() if pedido and pedido.fecha_requerida else '',
        'cantidad':getattr(pedido,'cantidad_requerida','') if pedido else apv.cantidad_produccion,
        'total':getattr(pedido,'cantidad_requerida','') if pedido else apv.cantidad_produccion,
        'descripcion_producto':getattr(getattr(pedido,'clave_pt',None),'descripcion','') if pedido else getattr(apv.articulo,'descripcion',''),
        'linea_producto':getattr(esp,'linea','') if esp else '', 'odf':getattr(pedido,'odf','') if pedido else '',
        'clave_producto':clave, 'peso_tolerancia':tolerancia,
        'piezas_hora':round((3600 / float(ciclo)) * max(int(getattr(esp,'cavidades',0) or getattr(pedido,'cavidad',0) or 1),1)) if ciclo and float(ciclo) else '',
        'nombre_cliente':getattr(cliente,'nombre','') if cliente else '', 'clasificacion_cliente':getattr(cliente,'clasificacion','') if cliente else '',
    }
    for k,v in iniciales.items():
        if k not in datos or datos[k] == '': datos[k] = str(v if v is not None else '')
    return render(request, 'aprovisionamiento_materiales/editar_odf.html', {'aprovisionamiento':apv,'datos':datos})

@login_required
def imprimir_aprovisionamiento(request, aprovisionamiento_id):
    """Vista imprimible del requerimiento de materiales con formato de Orden de Fabricación."""
    aprovisionamiento = get_object_or_404(
        AprovisionamientoMateriales.objects.select_related(
            'pedido', 'pedido__cliente', 'pedido__clave_pt', 'pedido__maquina_asignada', 'articulo'
        ).prefetch_related('materiales__articulo', 'materiales__lotes_asignados'),
        id=aprovisionamiento_id,
    )

    pedido = aprovisionamiento.pedido

    # Clave del producto a usar para buscar la Especificación PT: la del
    # pedido si existe, si no la del artículo elegido directamente en el
    # aprovisionamiento (caso en el que no se ligó a un pedido).
    clave_para_especificacion = ''
    if pedido and pedido.clave_pt:
        clave_para_especificacion = pedido.clave_pt.clave
    elif aprovisionamiento.articulo:
        clave_para_especificacion = aprovisionamiento.articulo.clave

    especificacion = None
    if clave_para_especificacion:
        try:
            from alta_productos_especificaciones.services import (
                obtener_especificacion_pedido, obtener_especificacion_pt,
            )
            if pedido and pedido.clave_pt_id:
                especificacion = obtener_especificacion_pedido(pedido)
            else:
                especificacion = obtener_especificacion_pt(clave_para_especificacion, None)
        except Exception:
            especificacion = None

    # Rendimiento estimado: cavidades por ciclo, expresado en piezas/hora.
    ciclo = 0
    cavidades = 0
    if pedido:
        ciclo = float(pedido.ciclo or 0)
        cavidades = int(pedido.cavidad or 0)
    if especificacion:
        ciclo = float(especificacion.ciclo or ciclo or 0)
        cavidades = int(especificacion.cavidades or cavidades or 0)
    piezas_hora = round((3600 / ciclo) * max(cavidades, 1)) if ciclo else 0

    materiales = aprovisionamiento.materiales.select_related('articulo').all()
    total_requerido = sum(float(m.cantidad_requerida or 0) for m in materiales)

    # El aprovisionamiento puede existir sin pedido asociado (pedido=None).
    # Para impresión usamos valores seguros para que el template nunca intente
    # resolver atributos sobre None.
    pedido_pedido = getattr(pedido, 'pedido', '') if pedido else ''
    pedido_odf = getattr(pedido, 'odf', '') if pedido else ''
    pedido_lote = getattr(pedido, 'lote', '') if pedido else ''
    pedido_fecha_solicitud = getattr(pedido, 'fecha_solicitud', None) if pedido else None
    pedido_fecha_requerida = getattr(pedido, 'fecha_requerida', None) if pedido else None
    pedido_cantidad = getattr(pedido, 'cantidad_requerida', None) if pedido else None

    # Estos cuatro valores son los que deben aparecer en el encabezado del
    # formato. Se preparan explícitamente para no depender de expresiones
    # complejas dentro del template.
    encabezado_odp = pedido_pedido or ''
    encabezado_solicitada = pedido_fecha_solicitud
    encabezado_requerida = pedido_fecha_requerida
    encabezado_cantidad = pedido_cantidad if pedido_cantidad is not None else aprovisionamiento.cantidad_produccion
    pedido_tipo_maquina = getattr(pedido, 'tipo_maquina', '') if pedido else ''
    pedido_ciclo = getattr(pedido, 'ciclo', 0) if pedido else 0
    pedido_peso = getattr(pedido, 'peso', 0) if pedido else 0
    cliente_nombre = getattr(getattr(pedido, 'cliente', None), 'nombre', '') if pedido else ''
    cliente_clasificacion = getattr(getattr(pedido, 'cliente', None), 'clasificacion', '') if pedido else ''
    producto_clave = getattr(getattr(pedido, 'clave_pt', None), 'clave', '') if pedido else ''
    producto_descripcion = getattr(getattr(pedido, 'clave_pt', None), 'descripcion', '') if pedido else ''

    # Si no hay pedido, el artículo seleccionado en el aprovisionamiento sirve
    # como respaldo para mostrar producto/clave.
    if not producto_clave and aprovisionamiento.articulo:
        producto_clave = aprovisionamiento.articulo.clave
    if not producto_descripcion and aprovisionamiento.articulo:
        producto_descripcion = aprovisionamiento.articulo.descripcion

    maquina_nombre = ''
    if pedido and pedido.maquina_asignada:
        maquina_nombre = pedido.maquina_asignada.nombre
    elif especificacion and especificacion.maquina:
        maquina_nombre = especificacion.maquina
    else:
        maquina_nombre = pedido_tipo_maquina

    ciclo_impresion = (float(especificacion.ciclo) if especificacion and especificacion.ciclo else float(pedido_ciclo or 0))
    tiempo_soplado_impresion = (float(especificacion.tiempo_soplado) if especificacion and especificacion.tiempo_soplado is not None else float(getattr(pedido, 'tiempo_soplado', 0) or 0))

    # Peso de pieza: se toma el primer valor disponible entre la
    # Especificación PT, el pedido, y el catálogo de Artículos Microsip.
    # Así el formato no sale en 0 cuando solo se capturó en uno de ellos.
    peso_impresion = 0
    if especificacion and especificacion.peso:
        peso_impresion = float(especificacion.peso)
    elif pedido_peso:
        peso_impresion = float(pedido_peso)
    elif aprovisionamiento.articulo and aprovisionamiento.articulo.peso_cantidad_pieza:
        peso_impresion = float(aprovisionamiento.articulo.peso_cantidad_pieza)

    # Piezas por empaque/bolsa: de la especificación si existe.
    piezas_empaque = 0
    if especificacion and especificacion.piezas_empaque:
        piezas_empaque = especificacion.piezas_empaque

    tolerancia_peso = _tolerancia_peso(especificacion)
    cantidad_impresion = pedido_cantidad if pedido_cantidad is not None else aprovisionamiento.cantidad_produccion
    odf_impresion = pedido_odf or pedido_pedido

    # Kilos requeridos calculados: cantidad x peso de pieza (grs) / 1000.
    kilos_requeridos = aprovisionamiento.kilos_requeridos or 0
    if not kilos_requeridos and peso_impresion and cantidad_impresion:
        kilos_requeridos = round((float(cantidad_impresion) * peso_impresion) / 1000, 3)

    # Avisos para que quien imprime sepa por qué un campo salió vacío.
    avisos = []
    if not pedido:
        avisos.append(
            'Este aprovisionamiento no está ligado a un Pedido de Producción, '
            'por eso ODF, Lote, fechas y cliente aparecen vacíos.'
        )
    if pedido and pedido.clave_pt_id and not pedido.especificacion_id:
        try:
            from alta_productos_especificaciones.services import listar_especificaciones_pt
            n_specs = len(listar_especificaciones_pt(pedido.clave_pt.clave, pedido.maquina_asignada))
            if n_specs > 1:
                avisos.append(
                    f'La máquina tiene {n_specs} especificaciones para esta PT y no se eligió una; '
                    'se usó la primera. Elígela en Aprovisionamiento o en Pedidos de Producción.'
                )
        except Exception:
            pass
    if not especificacion:
        avisos.append(
            'No existe una Especificación PT para la clave '
            f'"{clave_para_especificacion or "—"}", por eso color, gramos por kilo, '
            'piezas por bolsa, molde, accesorios y línea aparecen vacíos.'
        )

    # Tiempo de mezclado: el capturado en el aprovisionamiento y, si es 0, el de la especificación.
    minutos_mezclado = float(aprovisionamiento.tiempo_mezclado or 0) or _minutos_mezclado(especificacion)
    tiempo_mezclado_texto = f'{minutos_mezclado:g} minutos' if minutos_mezclado else '0'
    notas_molino = aprovisionamiento.observaciones_molino or (
        (especificacion.t_mezclado or '').strip() if especificacion else ''
    )

    # Quién elabora la ODF: el usuario que creó el aprovisionamiento (primer
    # movimiento 'crear' de la bitácora; si no existe, el movimiento más antiguo).
    elabora_nombre = ''
    try:
        logs_usuario = LogAprovisionamiento.objects.filter(
            aprovisionamiento=aprovisionamiento
        ).exclude(usuario='')
        log_elabora = (
            logs_usuario.filter(accion='crear').order_by('fecha', 'id').first()
            or logs_usuario.order_by('fecha', 'id').first()
        )
        if log_elabora:
            from django.contrib.auth import get_user_model
            usuario_obj = get_user_model().objects.filter(username=log_elabora.usuario).first()
            elabora_nombre = (usuario_obj.get_full_name() if usuario_obj else '') or log_elabora.usuario
    except Exception:
        elabora_nombre = ''

    datos_odf_print = dict(aprovisionamiento.datos_odf or {})
    for campo, formato in (('fecha_impresion', '%d/%m/%Y %H:%M'), ('fecha_recibo', '%d/%m/%Y %H:%M'), ('solicitada', '%d/%b/%Y'), ('requerida', '%d/%b/%Y')):
        valor = datos_odf_print.get(campo)
        if valor:
            try:
                datos_odf_print[campo + '_display'] = datetime.fromisoformat(valor).strftime(formato)
            except (TypeError, ValueError):
                datos_odf_print[campo + '_display'] = valor
    context = {
        'elabora_nombre': elabora_nombre,
        'tiempo_mezclado_texto': tiempo_mezclado_texto,
        'notas_molino': notas_molino,
        'aprovisionamiento': aprovisionamiento,
        'pedido': pedido,
        'especificacion': especificacion,
        'materiales': materiales,
        'fecha_impresion': timezone.localtime(),
        # La fecha/hora almacenada se guarda en UTC cuando USE_TZ=True.
        # Convertirla explícitamente a la zona configurada evita que el
        # formato impreso muestre una hora distinta a la hora de captura.
        'fecha_recepcion': timezone.localtime(aprovisionamiento.fecha_creacion),
        'piezas_hora': piezas_hora,
        'total_requerido': total_requerido,
        'pedido_pedido': pedido_pedido,
        'pedido_odf': pedido_odf,
        'pedido_lote': pedido_lote,
        'pedido_fecha_solicitud': pedido_fecha_solicitud,
        'pedido_fecha_requerida': pedido_fecha_requerida,
        'encabezado_odp': encabezado_odp,
        'encabezado_solicitada': encabezado_solicitada,
        'encabezado_requerida': encabezado_requerida,
        'encabezado_cantidad': encabezado_cantidad,
        'cantidad_impresion': cantidad_impresion,
        'maquina_nombre': maquina_nombre,
        'ciclo_impresion': ciclo_impresion,
        'tiempo_soplado_impresion': tiempo_soplado_impresion,
        'peso_impresion': peso_impresion,
        'tolerancia_peso': tolerancia_peso,
        'piezas_empaque': piezas_empaque,
        'kilos_requeridos': kilos_requeridos,
        'avisos': avisos,
        'cliente_nombre': cliente_nombre,
        'cliente_clasificacion': cliente_clasificacion,
        'producto_clave': producto_clave,
        'producto_descripcion': producto_descripcion,
        'odf_impresion': odf_impresion,
        'datos_odf': datos_odf_print,
    }
    return render(request, 'aprovisionamiento_materiales/imprimir.html', context)


def _formato_numero_miles(valor):
    """Formatea un entero con punto como separador de miles (42.000)."""
    try:
        return f"{int(round(float(valor))):,}".replace(',', '.')
    except (TypeError, ValueError):
        return "0"


def _formato_decimal_coma(valor):
    """Formatea un decimal usando coma en vez de punto (10,10)."""
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return "0"
    texto = f"{numero:.2f}".rstrip('0').rstrip('.')
    if not texto:
        texto = "0"
    return texto.replace('.', ',')


@login_required
def formato_control_produccion(request, aprovisionamiento_id):
    """
    Formato de control de producción / bitácora de máquina (SOPLO), con el
    mismo diseño que la hoja física de planta: código de desperdicios,
    código de paros, y la tabla de registro y rastreo de producto.

    Todos los datos de encabezado (ODF, LOTE, producto, máquina, cavidad,
    meta, tiempo de ciclo) se toman directamente de la información ya
    capturada en el pedido / aprovisionamiento; el operador solo llena a
    mano la tabla de registro diario cuando imprime el formato.
    """
    aprovisionamiento = get_object_or_404(
        AprovisionamientoMateriales.objects.select_related(
            'pedido', 'pedido__cliente', 'pedido__clave_pt', 'pedido__maquina_asignada', 'articulo'
        ),
        id=aprovisionamiento_id,
    )

    pedido = aprovisionamiento.pedido

    clave_para_especificacion = ''
    if pedido and pedido.clave_pt:
        clave_para_especificacion = pedido.clave_pt.clave
    elif aprovisionamiento.articulo:
        clave_para_especificacion = aprovisionamiento.articulo.clave

    especificacion = None
    if clave_para_especificacion:
        try:
            from alta_productos_especificaciones.services import (
                obtener_especificacion_pedido, obtener_especificacion_pt,
            )
            if pedido and pedido.clave_pt_id:
                especificacion = obtener_especificacion_pedido(pedido)
            else:
                especificacion = obtener_especificacion_pt(clave_para_especificacion, None)
        except Exception:
            especificacion = None

    ciclo = float(pedido.ciclo or 0) if pedido else 0
    cavidad = int(pedido.cavidad or 0) if pedido else 0
    if especificacion:
        ciclo = float(especificacion.ciclo or ciclo or 0)
        cavidad = int(especificacion.cavidades or cavidad or 0)

    # Meta de producción para un turno de 8 horas, calculada con el ciclo
    # y el número de cavidades: (3600 / ciclo) * cavidades * horas de turno.
    meta = round((3600 / ciclo) * max(cavidad, 1) * 8) if ciclo else 0

    maquina_nombre = ''
    if pedido and pedido.maquina_asignada:
        maquina_nombre = pedido.maquina_asignada.nombre
    elif especificacion and especificacion.maquina:
        maquina_nombre = especificacion.maquina

    tipo_maquina = getattr(pedido, 'tipo_maquina', '') if pedido else ''

    odf_no = getattr(pedido, 'pedido', '') if pedido else ''
    lote = getattr(pedido, 'lote', '') if pedido else ''
    molde = getattr(pedido, 'odf', '') if pedido else ''
    if not molde and especificacion:
        molde = especificacion.molde or ''

    cantidad_total = getattr(pedido, 'cantidad_requerida', None) if pedido else None
    if cantidad_total is None:
        cantidad_total = aprovisionamiento.cantidad_produccion

    producto_clave = getattr(getattr(pedido, 'clave_pt', None), 'clave', '') if pedido else ''
    producto_descripcion = getattr(getattr(pedido, 'clave_pt', None), 'descripcion', '') if pedido else ''
    if not producto_clave and aprovisionamiento.articulo:
        producto_clave = aprovisionamiento.articulo.clave
    if not producto_descripcion and aprovisionamiento.articulo:
        producto_descripcion = aprovisionamiento.articulo.descripcion

    context = {
        'aprovisionamiento': aprovisionamiento,
        'pedido': pedido,
        'fecha_impresion': timezone.localtime(),
        'odf_no': odf_no,
        'lote': lote,
        'molde': molde,
        'tipo_maquina': tipo_maquina or 'AUTOMATICA',
        'maquina_nombre': maquina_nombre or '—',
        'cantidad_total': cantidad_total,
        'cantidad_total_fmt': _formato_numero_miles(cantidad_total),
        'meta': meta,
        'meta_fmt': _formato_numero_miles(meta),
        'ciclo_fmt': _formato_decimal_coma(ciclo),
        'cavidad': cavidad,
        'producto_clave': producto_clave,
        'producto_descripcion': producto_descripcion,
        'filas_registro': range(20),
    }
    return render(request, 'aprovisionamiento_materiales/control_produccion.html', context)


@login_required
def formato_hoja_arranque(request, aprovisionamiento_id):
    """
    Hoja de Arranque de Liberación de Proceso (F-CA-03).

    Igual que el formato de control de producción, los datos de
    encabezado (O.D.F, N. de pedido, cantidad, lote, máquina, cavidades,
    producto, accesorios, peso especificado) se toman de lo ya capturado
    en el pedido / aprovisionamiento. Lo que se llena a mano en planta
    (fecha, folio, hora de arranque, registros de peso/fuga/derrame,
    liberación de limpieza, empacado, turno y firmas) se deja en blanco.
    """
    aprovisionamiento = get_object_or_404(
        AprovisionamientoMateriales.objects.select_related(
            'pedido', 'pedido__cliente', 'pedido__clave_pt', 'pedido__maquina_asignada', 'articulo'
        ),
        id=aprovisionamiento_id,
    )

    pedido = aprovisionamiento.pedido

    clave_para_especificacion = ''
    if pedido and pedido.clave_pt:
        clave_para_especificacion = pedido.clave_pt.clave
    elif aprovisionamiento.articulo:
        clave_para_especificacion = aprovisionamiento.articulo.clave

    especificacion = None
    if clave_para_especificacion:
        try:
            from alta_productos_especificaciones.services import (
                obtener_especificacion_pedido, obtener_especificacion_pt,
            )
            if pedido and pedido.clave_pt_id:
                especificacion = obtener_especificacion_pedido(pedido)
            else:
                especificacion = obtener_especificacion_pt(clave_para_especificacion, None)
        except Exception:
            especificacion = None

    ciclo = float(pedido.ciclo or 0) if pedido else 0
    cavidad = int(pedido.cavidad or 0) if pedido else 0
    if especificacion:
        ciclo = float(especificacion.ciclo or ciclo or 0)
        cavidad = int(especificacion.cavidades or cavidad or 0)

    maquina_nombre = ''
    if pedido and pedido.maquina_asignada:
        maquina_nombre = pedido.maquina_asignada.nombre
    elif especificacion and especificacion.maquina:
        maquina_nombre = especificacion.maquina

    odf_no = getattr(pedido, 'pedido', '') if pedido else ''
    lote = getattr(pedido, 'lote', '') if pedido else ''
    molde = getattr(pedido, 'odf', '') if pedido else ''
    if not molde and especificacion:
        molde = especificacion.molde or ''

    cantidad_total = getattr(pedido, 'cantidad_requerida', None) if pedido else None
    if cantidad_total is None:
        cantidad_total = aprovisionamiento.cantidad_produccion

    producto_clave = getattr(getattr(pedido, 'clave_pt', None), 'clave', '') if pedido else ''
    producto_descripcion = getattr(getattr(pedido, 'clave_pt', None), 'descripcion', '') if pedido else ''
    if not producto_clave and aprovisionamiento.articulo:
        producto_clave = aprovisionamiento.articulo.clave
    if not producto_descripcion and aprovisionamiento.articulo:
        producto_descripcion = aprovisionamiento.articulo.descripcion

    accesorios = especificacion.accesorios if especificacion else ''

    peso_impresion = 0
    if especificacion and especificacion.peso:
        peso_impresion = float(especificacion.peso)
    elif pedido and getattr(pedido, 'peso', 0):
        peso_impresion = float(pedido.peso)
    elif aprovisionamiento.articulo and aprovisionamiento.articulo.peso_cantidad_pieza:
        peso_impresion = float(aprovisionamiento.articulo.peso_cantidad_pieza)

    tolerancia_peso = _tolerancia_peso(especificacion)
    peso_minimo = round(peso_impresion - tolerancia_peso, 2) if peso_impresion else ''
    peso_maximo = round(peso_impresion + tolerancia_peso, 2) if peso_impresion else ''

    piezas_empaque = especificacion.piezas_empaque if especificacion and especificacion.piezas_empaque else 0
    total_empaques = ''
    if piezas_empaque and cantidad_total:
        try:
            total_empaques = _formato_numero_miles(round(float(cantidad_total) / float(piezas_empaque)))
        except (TypeError, ValueError, ZeroDivisionError):
            total_empaques = ''

    context = {
        'aprovisionamiento': aprovisionamiento,
        'pedido': pedido,
        'odf_no': odf_no,
        'lote': lote,
        'molde': molde,
        'maquina_nombre': maquina_nombre or '—',
        'cantidad_total': cantidad_total,
        'cantidad_total_fmt': _formato_numero_miles(cantidad_total),
        'cavidad': cavidad,
        'producto_clave': producto_clave,
        'producto_descripcion': producto_descripcion,
        'accesorios': accesorios,
        'peso_especificado': peso_impresion or '',
        'peso_minimo': peso_minimo,
        'peso_maximo': peso_maximo,
        'piezas_empaque': piezas_empaque or '',
        'total_empaques': total_empaques,
    }
    return render(request, 'aprovisionamiento_materiales/hoja_arranque.html', context)


@login_required
def it_pr_05(request):
    """
    Instrucción de Trabajo para la Fabricación del Producto (IT-PR-05).

    Documento informativo y fijo: no depende de un aprovisionamiento en
    particular, así que no recibe id ni consulta datos de un pedido.
    """
    return render(request, 'aprovisionamiento_materiales/it_pr_05.html', {})


@login_required
def documentos_completos(request, aprovisionamiento_id):
    """
    Vista combinada: imprime en un solo trabajo de impresión los dos
    documentos del aprovisionamiento.

      1) Requerimiento de materiales (orden de fabricación)
      2) Formato de control de producción / bitácora de máquina (SOPLO)

    En lugar de duplicar la lógica de contexto, se reutilizan las vistas
    existentes: se renderiza cada una a HTML y se incrusta en un iframe
    aislado (cada documento conserva su propio CSS sin colisiones).
    """
    # Se valida que exista antes de renderizar cada documento
    get_object_or_404(AprovisionamientoMateriales, id=aprovisionamiento_id)

    doc_requerimiento = imprimir_aprovisionamiento(
        request, aprovisionamiento_id
    ).content.decode('utf-8')

    doc_control = formato_control_produccion(
        request, aprovisionamiento_id
    ).content.decode('utf-8')

    context = {
        'aprovisionamiento_id': aprovisionamiento_id,
        'doc_requerimiento': doc_requerimiento,
        'doc_control': doc_control,
    }
    return render(request, 'aprovisionamiento_materiales/documentos_completos.html', context)


@login_required
def obtener_aprovisionamiento(request, aprovisionamiento_id):
    """
    Devuelve en JSON un aprovisionamiento ya guardado, con sus materiales,
    para poder cargarlo en el formulario del módulo y consultarlo o modificarlo.
    """
    aprovisionamiento = get_object_or_404(
        AprovisionamientoMateriales.objects.select_related(
            'pedido', 'pedido__clave_pt', 'articulo'
        ),
        id=aprovisionamiento_id,
    )

    materiales = []
    for mat in aprovisionamiento.materiales.select_related('articulo').prefetch_related('lotes_asignados').all():
        articulo = mat.articulo
        lotes_mat = [
            {'lote_id': la.lote_id, 'numero_lote': la.numero_lote, 'cantidad': float(la.cantidad or 0)}
            for la in mat.lotes_asignados.all()
        ]
        if not lotes_mat:
            # Aprovisionamientos anteriores: reconstruir desde lo consumido por PEPS.
            por_lote = {}
            for c in mat.consumos_lotes.select_related('lote').all():
                por_lote[c.lote_id] = {'lote_id': c.lote_id, 'numero_lote': c.lote.numero_lote, 'cantidad': por_lote.get(c.lote_id, {}).get('cantidad', 0) + float(c.cantidad or 0)}
            lotes_mat = list(por_lote.values())
        materiales.append({
            'id': articulo.id if articulo else None,
            'clave': articulo.clave if articulo else '',
            'descripcion': articulo.descripcion if articulo else '',
            'unidad_medida': (articulo.unidad_medida if articulo else '') or 'Kgs',
            'stock': float(articulo.stock) if articulo and articulo.stock else 0,
            'cantidad_requerida': float(mat.cantidad_requerida or 0),
            'cantidad_aprovisonada': float(mat.cantidad_aprovisonada or 0),
            'porcentaje': float(mat.porcentaje or 0),
            'numero_lote': mat.numero_lote or '',
            'lotes': lotes_mat,
        })

    pedido = aprovisionamiento.pedido
    articulo_clave = ''
    if pedido and pedido.clave_pt:
        articulo_clave = pedido.clave_pt.clave
    elif aprovisionamiento.articulo:
        articulo_clave = aprovisionamiento.articulo.clave

    return JsonResponse({
        'id': aprovisionamiento.id,
        'pedido_id': pedido.id if pedido else None,
        'pedido': getattr(pedido, 'pedido', '') if pedido else '',
        'odf': getattr(pedido, 'odf', '') if pedido else '',
        'lote': getattr(pedido, 'lote', '') if pedido else '',
        'articulo_id': aprovisionamiento.articulo.id if aprovisionamiento.articulo else None,
        'articulo_clave': articulo_clave,
        'cantidad_produccion': aprovisionamiento.cantidad_produccion,
        'kilos_requeridos': float(aprovisionamiento.kilos_requeridos or 0),
        'tiempo_mezclado': float(aprovisionamiento.tiempo_mezclado or 0),
        'completo': aprovisionamiento.completo,
        'estado': aprovisionamiento.estado,
        'observaciones_molino': aprovisionamiento.observaciones_molino or '',
        'observaciones_pedido': aprovisionamiento.observaciones_pedido or '',
        'materiales': materiales,
    })


def _mapear_grupo_articulo(texto_grupo, texto_linea, descripcion):
    # sourcery skip: assign-if-exp, reintroduce-else
    """
    Deduce el grupo del catálogo Microsip a partir del texto de GRUPO/LÍNEA
    del archivo de lotes. Si no se reconoce, se deja como 'componente'.
    """
    base = f"{texto_grupo} {texto_linea} {descripcion}".lower()

    if 'molid' in base:
        return 'resina_molida'
    if 'virgen' in base or 'resina' in base:
        return 'resina_virgen'
    if 'pigment' in base:
        return 'pigmento'
    if 'master' in base:
        return 'master'
    if 'corrug' in base:
        return 'corrugado'
    if 'bolsa recuper' in base:
        return 'bolsa_recuperada'
    if 'bolsa' in base:
        return 'bolsa'
    if 'refac' in base:
        return 'refacciones'
    return 'componente'


def _es_producto_terminado(texto_grupo, texto_linea):
    """
    Detecta si la fila corresponde a producto terminado (PT), que es donde
    después se capturan las especificaciones.
    """
    base = f"{texto_grupo} {texto_linea}".lower()
    return 'terminado' in base or base.strip() in ('pt', 'p.t.', 'producto pt')


@login_required
@csrf_exempt
def sincronizar_articulos_lotes(request):
    _require_write_access(request)
    """
    Da de alta automáticamente, en el catálogo, los artículos que vienen en el
    archivo de lotes que se carga en Existencias PEPS.

    - Todo artículo del archivo se crea/actualiza en ArticuloMicrosip
      (clave, descripción, grupo, unidad de medida y existencia acumulada).
    - NO crea ProductoPT ni EspecificacionPT: Existencias/Lotes es independiente
      del catálogo técnico de Alta de Productos PT.

    No se sobrescriben datos ya capturados a mano: de un artículo existente
    solo se actualiza la existencia y, si estaba vacía, la descripción.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)

    try:
        data = json.loads(request.body)
        filas = data.get('articulos', [])

        # El archivo trae una fila por lote. Conservamos cada lote para que
        # el descuento posterior pueda aplicar PEPS de manera real.
        agrupados = {}
        for fila in filas:
            clave = str(fila.get('clave', '')).strip()
            if not clave:
                continue
            try:
                existencia = float(fila.get('existencia') or 0)
            except (TypeError, ValueError):
                existencia = 0
            agrupados.setdefault(clave, {
                'descripcion': str(fila.get('descripcion', '')).strip()[:200],
                'grupo_texto': str(fila.get('grupo', '')).strip(),
                'linea_texto': str(fila.get('linea', '')).strip(),
                'existencia': 0,
            })['existencia'] += existencia

        creados, actualizados, pt_creados = 0, 0, 0
        sin_especificacion = []

        for clave, info in agrupados.items():
            grupo = _mapear_grupo_articulo(
                info['grupo_texto'], info['linea_texto'], info['descripcion']
            )
            # Las materias primas se manejan en kilos; el resto por pieza
            unidad = 'Kgs' if grupo in (
                'resina_virgen', 'resina_molida', 'bolsa_recuperada', 'pigmento', 'master'
            ) else 'Pza'

            articulo, creado = ArticuloMicrosip.objects.get_or_create(
                clave=clave,
                defaults={
                    'descripcion': info['descripcion'] or clave,
                    'grupo': grupo,
                    'unidad_medida': unidad,
                    'stock': round(info['existencia'], 2),
                },
            )

            if creado:
                creados += 1
            else:
                articulo.stock = round(info['existencia'], 2)
                if not articulo.descripcion and info['descripcion']:
                    articulo.descripcion = info['descripcion']
                articulo.save(update_fields=['stock', 'descripcion'])
                actualizados += 1

            # Persistir el detalle de lotes. Para una recarga del mismo archivo
            # reemplazamos el inventario de lotes de los artículos recibidos.
            filas_clave = [f for f in filas if str(f.get('clave', '')).strip() == clave]
            for orden, fila_lote in enumerate(filas_clave):
                try:
                    existencia_lote = Decimal(str(fila_lote.get('existencia') or 0))
                except Exception:
                    existencia_lote = Decimal('0')
                fecha_cad = fila_lote.get('caducidad') or None
                if fecha_cad:
                    try:
                        if isinstance(fecha_cad, str):
                            fecha_cad = datetime.fromisoformat(fecha_cad.replace('Z', '')).date()
                    except Exception:
                        fecha_cad = None
                numero_lote = str(fila_lote.get('lotes', '')).strip() or f'SIN-LOTE-{orden + 1}'
                almacen = str(fila_lote.get('almacen', '')).strip()
                lote_existente = LoteExistencia.objects.filter(articulo=articulo, numero_lote=numero_lote, almacen=almacen).first()
                if lote_existente:
                    # No reiniciamos la existencia: podría contener descuentos PEPS
                    # ya realizados. Solo actualizamos metadatos del lote.
                    lote_existente.fecha_caducidad = fecha_cad
                    lote_existente.save(update_fields=['fecha_caducidad'])
                else:
                    LoteExistencia.objects.create(
                        articulo=articulo,
                        numero_lote=numero_lote,
                        fecha_caducidad=fecha_cad,
                        existencia=existencia_lote,
                        almacen=almacen,
                        fecha_ingreso=timezone.now() + timezone.timedelta(microseconds=orden),
                    )
            articulo.stock = LoteExistencia.objects.filter(articulo=articulo).aggregate(total=models.Sum('existencia'))['total'] or Decimal('0')
            articulo.save(update_fields=['stock'])

            # IMPORTANTE: Existencias/Lotes y Alta de Productos PT son catálogos independientes.
            # La carga de lotes SOLO actualiza ArticuloMicrosip y LoteExistencia.
            # Nunca crea ProductoPT ni EspecificacionPT automáticamente.

        return JsonResponse({
            'success': True,
            'creados': creados,
            'actualizados': actualizados,
            'pt_creados': pt_creados,
            'sin_especificacion': sin_especificacion[:50],
            'total_sin_especificacion': len(sin_especificacion),
            'message': (
                f'{creados} artículos nuevos, {actualizados} actualizados'
                + (f', {pt_creados} productos PT dados de alta' if pt_creados else '')
            ),
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)
