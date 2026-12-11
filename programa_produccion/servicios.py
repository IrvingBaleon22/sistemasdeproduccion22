# -*- coding: utf-8 -*-
"""
Sincronización automática y cálculo de aprovisionamiento de materiales.
"""
from decimal import Decimal, InvalidOperation
from datetime import timedelta
from django.utils import timezone
from .models import ProgramacionProduccion

def registrar_odf_desde_aprovisionamiento(pedido, cantidad_produccion=0):
    """Compatibilidad con versiones anteriores.

    Ya no crea una programación automáticamente. Devuelve la información
    necesaria para que la ODF aparezca como disponible en Programa de
    Producción.
    """
    if pedido is None:
        return {'creado': False, 'disponible': False, 'programacion': None,
                'motivo': 'Sin pedido asociado.'}

    existente = (
        ProgramacionProduccion.objects
        .filter(pedido=pedido)
        .order_by('-fecha_capturada')
        .first()
    )
    if existente:
        return {'creado': False, 'disponible': False, 'programacion': existente,
                'motivo': 'Ya existe una programación para esta ODF.'}

    return {'creado': False, 'disponible': True, 'programacion': None,
            'motivo': 'ODF liberada para selección en Programa de Producción.'}


def calcular_aprovisionamiento_orden(programacion):
    """
    Calcula el material requerido exacto eliminando duplicaciones
    de cavidades y ajustando unidades de gramos a kilogramos.
    """
    total_piezas = Decimal(str(getattr(programacion, 'cantidad_programada', None) or getattr(programacion, 'cantidad_requerida', None) or 0))

    especificacion = getattr(programacion, 'especificacion', None)
    
    if especificacion:
        peso_pieza_gr = Decimal(str(getattr(especificacion, 'peso_pieza_gramos', None) or getattr(especificacion, 'peso', None) or 0))
        peso_colada_gr = Decimal(str(getattr(especificacion, 'peso_colada_gramos', None) or 0))
        cavidades = Decimal(str(getattr(especificacion, 'cavidades', None) or 1))
        if cavidades <= 0:
            cavidades = Decimal(1)
        porcentaje_merma = Decimal(str(getattr(especificacion, 'porcentaje_merma', None) or 0))
        porcentaje_pigmento = Decimal(str(getattr(especificacion, 'porcentaje_pigmento', None) or getattr(especificacion, 'pigmento_gr_x_kilo', None) or 0))
    else:
        articulo = getattr(programacion, 'articulo', None)
        peso_pieza_gr = Decimal(str(getattr(articulo, 'peso_gr', None) or getattr(programacion, 'peso', None) or 0))
        peso_colada_gr = Decimal(0)
        cavidades = Decimal(1)
        porcentaje_merma = Decimal(0)
        porcentaje_pigmento = Decimal(0)

    # Peso total por golpe (pieza + parte proporcional de colada por cavidad)
    peso_unitario_total_gr = peso_pieza_gr + (peso_colada_gr / cavidades)

    # Cálculo de peso total en Kilogramos sin duplicar cavidades
    kilos_teoricos = (total_piezas * peso_unitario_total_gr) / Decimal('1000.0')

    # Aplicar porcentaje de merma estándar
    kilos_con_merma = kilos_teoricos * (Decimal('1.0') + (porcentaje_merma / Decimal('100.0')))

    # Desglose de Resina Base y Pigmento/Masterbatch
    if porcentaje_pigmento > 0:
        kilos_pigmento = kilos_con_merma * (porcentaje_pigmento / Decimal('100.0'))
        kilos_resina_base = kilos_con_merma - kilos_pigmento
    else:
        kilos_pigmento = Decimal('0.0')
        kilos_resina_base = kilos_con_merma

    return {
        'total_piezas': float(total_piezas),
        'kilos_totales_requeridos': float(round(kilos_con_merma, 3)),
        'kilos_resina_base': float(round(kilos_resina_base, 3)),
        'kilos_pigmento': float(round(kilos_pigmento, 3)),
    }
