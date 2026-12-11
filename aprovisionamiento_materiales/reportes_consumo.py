# -*- coding: utf-8 -*-
"""
Reporte de consumo histórico de materiales y resinas.

No crea un modelo nuevo: usa como fuente de verdad lo que el propio módulo
de Aprovisionamiento ya registra cuando se surte un pedido
(MaterialAprovisionado.cantidad_aprovisonada). Ese campo es la cantidad que
realmente salió de almacén hacia producción para fabricar los envases, así
que es el dato correcto para "cuánto material/resina se ha ocupado".

Este archivo se puede usar desde:
- Una vista/plantilla del módulo (pantalla "Registro de Consumo").
- El Asistente de IA (asistente_ia), para responder en tiempo real mientras
  la pantalla visual del módulo sigue en desarrollo.
"""
from decimal import Decimal

from django.db.models import Sum, Count, Q

from articulos_microsip.models import ArticuloMicrosip
from .models import MaterialAprovisionado

# Grupos de ArticuloMicrosip que se consideran "resina" para separarlos del
# resto de materiales (pigmento, master, bolsa, corrugado, etc.).
GRUPOS_RESINA = ('resina_virgen', 'resina_molida', 'bolsa_recuperada')


def _dec(valor):
    return valor if isinstance(valor, Decimal) else Decimal(str(valor or 0))


def consumo_historico_materiales(desde=None, hasta=None):
    """
    Agrupa por artículo/material todo lo aprovisionado (surtido) hacia
    producción y separa resinas del resto de materiales.

    Parámetros opcionales `desde`/`hasta` (date) permiten acotar por la
    fecha del aprovisionamiento (AprovisionamientoMateriales.fecha_creacion)
    si en el futuro se requiere un corte por periodo; por defecto es el
    histórico completo de la planta.
    """
    qs = MaterialAprovisionado.objects.select_related('articulo')
    if desde:
        qs = qs.filter(aprovisionamiento__fecha_creacion__date__gte=desde)
    if hasta:
        qs = qs.filter(aprovisionamiento__fecha_creacion__date__lte=hasta)

    agregado = (
        qs.values('articulo_id', 'articulo__clave', 'articulo__descripcion',
                   'articulo__grupo', 'articulo__unidad_medida')
        .annotate(
            total_surtido=Sum('cantidad_aprovisonada'),
            total_requerido=Sum('cantidad_requerida'),
            veces_usado=Count('id'),
        )
        .order_by('-total_surtido')
    )

    materiales = []
    for fila in agregado:
        materiales.append({
            'clave': fila['articulo__clave'] or '—',
            'descripcion': fila['articulo__descripcion'] or 'Material sin artículo',
            'grupo': fila['articulo__grupo'] or '',
            'unidad': fila['articulo__unidad_medida'] or 'Kgs',
            'total_surtido': _dec(fila['total_surtido']),
            'total_requerido': _dec(fila['total_requerido']),
            'veces_usado': fila['veces_usado'],
            'es_resina': fila['articulo__grupo'] in GRUPOS_RESINA,
        })

    resinas = [m for m in materiales if m['es_resina']]
    otros = [m for m in materiales if not m['es_resina']]

    total_resinas = sum((m['total_surtido'] for m in resinas), Decimal('0'))
    total_otros = sum((m['total_surtido'] for m in otros), Decimal('0'))

    return {
        'ok': True,
        'desde': desde,
        'hasta': hasta,
        'materiales': materiales,
        'resinas': resinas,
        'otros_materiales': otros,
        'total_resinas_kg': total_resinas,
        'total_otros_kg': total_otros,
        'total_general_kg': total_resinas + total_otros,
        'num_materiales_distintos': len(materiales),
        'num_resinas_distintas': len(resinas),
        'nota': (
            'Cifras acumuladas a partir de lo realmente surtido a producción '
            'en el módulo de Aprovisionamiento de Materiales (kg entregados '
            'por material/resina). No incluye merma/escrap por separado.'
        ),
    }
