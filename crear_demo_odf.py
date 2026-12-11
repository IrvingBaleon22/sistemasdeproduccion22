"""
Crea un EJEMPLO COMPLETO de demostración para ver el formato de Orden de
Fabricación (y el formato de control SOPLO) con TODOS los campos llenos.

Crea, si no existen:
  1. Producto PT + Especificación PT (color, peso, piezas x bolsa, molde, etc.)
  2. Cliente
  3. Pedido de Producción -> genera ODF y LOTE automáticamente
  4. Aprovisionamiento ligado a ese pedido, con materias primas

Uso:
    python crear_demo_odf.py

Al terminar imprime en pantalla las URLs que debes abrir en el navegador.
Es idempotente: se puede correr varias veces sin duplicar nada.
"""

import os
import sys
import django

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from datetime import date, timedelta
from decimal import Decimal

from alta_productos_especificaciones.models import ProductoPT, EspecificacionPT
from aprovisionamiento_materiales.models import AprovisionamientoMateriales, MaterialAprovisionado
from articulos_microsip.models import ArticuloMicrosip
from clientes.models import Cliente
from pedidos_produccion.models import PedidoProduccion

# Clave del producto de ejemplo.
CLAVE_DEMO = 'CASNDO220050'
DESCRIPCION_DEMO = 'CASCO NATURAL DOSIFICADOR 22-050'


def separador(titulo):
    print()
    print('=' * 62)
    print(titulo)
    print('=' * 62)


def crear_articulo():
    """Artículo del catálogo Microsip (producto terminado)."""
    articulo, creado = ArticuloMicrosip.objects.get_or_create(
        clave=CLAVE_DEMO,
        defaults={
            'descripcion': DESCRIPCION_DEMO,
            'unidad_medida': 'Pza',
            'peso_cantidad_pieza': Decimal('18.50'),
            'stock': Decimal('0'),
        },
    )
    if not creado and not articulo.peso_cantidad_pieza:
        articulo.peso_cantidad_pieza = Decimal('18.50')
        articulo.save()
    print(f"  Artículo PT      : {articulo.clave} ({'creado' if creado else 'ya existía'})")
    return articulo


def crear_materias_primas():
    """Materias primas que se van a surtir en el aprovisionamiento."""
    datos = [
        ('MP-PEAD-001', 'PEAD NATURAL ALTA DENSIDAD', 'Kgs', Decimal('1500')),
        ('MP-PIGM-002', 'PIGMENTO BLANCO MASTERBATCH', 'Kgs', Decimal('300')),
    ]
    materias = []
    for clave, descripcion, um, stock in datos:
        mp, creado = ArticuloMicrosip.objects.get_or_create(
            clave=clave,
            defaults={
                'descripcion': descripcion,
                'unidad_medida': um,
                'stock': stock,
                'peso_cantidad_pieza': Decimal('0'),
            },
        )
        print(f"  Materia prima    : {mp.clave} ({'creada' if creado else 'ya existía'})")
        materias.append(mp)
    return materias


def crear_especificacion():
    """
    Especificación PT: de aquí salen color, gramos por kilo, peso, piezas por
    bolsa, máquina, T.soplo, ciclo, molde, accesorios y línea.
    """
    producto, creado_pt = ProductoPT.objects.get_or_create(
        clave=CLAVE_DEMO,
        defaults={'descripcion': DESCRIPCION_DEMO, 'unidad_medida': 'PZA'},
    )
    print(f"  Producto PT      : {producto.clave} ({'creado' if creado_pt else 'ya existía'})")

    valores = {
        'clave': CLAVE_DEMO,
        'descripcion': DESCRIPCION_DEMO,
        'um': 'PZA',
        'maquina': 'Bekum 03',
        'color': 'NATURAL',
        'peso': Decimal('18.50'),
        'peso_tolerancia': Decimal('0.50'),
        'materia_prima': 'PEAD NATURAL',
        'nombre_mp': 'PEAD NATURAL ALTA DENSIDAD',
        'piezas_empaque': 250,
        'ciclo': Decimal('10.10'),
        'tipo_mp': 'PE',
        'cavidades': 2,
        'pigmento_gr_x_kilo': Decimal('12.00'),
        'tiempo_mezclado': Decimal('5.00'),
        'tiempo_soplado': Decimal('3.50'),
        'molde': 'T-964/26',
        'd_molino': 'MOLINO 02',
        'accesorios': 'TAPA DOSIFICADORA / SELLO INDUCCIÓN',
        'linea': 'BOSTON',
        'grup': 'SOPLO',
        'estado': 'Activo',
    }

    especificacion = EspecificacionPT.objects.filter(clave=CLAVE_DEMO).first()
    if especificacion:
        for campo, valor in valores.items():
            setattr(especificacion, campo, valor)
        especificacion.producto_pt = producto
        especificacion.save()
        print(f"  Especificación PT: {especificacion.clave} (actualizada)")
    else:
        especificacion = EspecificacionPT.objects.create(producto_pt=producto, **valores)
        print(f"  Especificación PT: {especificacion.clave} (creada)")
    return especificacion


def crear_cliente():
    cliente, creado = Cliente.objects.get_or_create(
        nombre='LABORATORIOS VOAM, S.A DE C.V',
        defaults={'clasificacion': 'C'},
    )
    if not creado and not cliente.clasificacion:
        cliente.clasificacion = 'C'
        cliente.save()
    print(f"  Cliente          : {cliente.nombre} ({'creado' if creado else 'ya existía'})")
    return cliente


def crear_pedido(cliente, articulo):
    """El ODF y el LOTE se generan solos en PedidoProduccion.save()."""
    pedido = PedidoProduccion.objects.filter(
        clave_pt=articulo, cantidad_requerida=15000, cliente=cliente
    ).first()

    if pedido:
        print(f"  Pedido           : {pedido.pedido} (ya existía)")
        return pedido

    pedido = PedidoProduccion(
        fecha_solicitud=date.today(),
        fecha_requerida=date.today() + timedelta(days=7),
        cliente=cliente,
        clave_pt=articulo,
        cantidad_requerida=15000,
        ciclo=Decimal('10.10'),
        cavidad=2,
        peso=Decimal('18.50'),
        tipo_maquina='AUTOMATICA',
        estado='pendiente',
    )
    pedido.save()
    print(f"  Pedido           : {pedido.pedido} (creado)")
    print(f"    -> ODF/Molde   : {pedido.odf}")
    print(f"    -> LOTE        : {pedido.lote}")
    return pedido


def crear_aprovisionamiento(pedido, materias):
    aprovisionamiento = AprovisionamientoMateriales.objects.filter(pedido=pedido).first()
    if aprovisionamiento:
        print(f"  Aprovisionamiento: #{aprovisionamiento.id} (ya existía)")
        return aprovisionamiento

    kilos = round((float(pedido.cantidad_requerida) * float(pedido.peso)) / 1000, 3)

    aprovisionamiento = AprovisionamientoMateriales.objects.create(
        pedido=pedido,
        articulo=pedido.clave_pt,
        cantidad_produccion=pedido.cantidad_requerida,
        kilos_requeridos=Decimal(str(kilos)),
        tiempo_mezclado=Decimal('5.00'),
        completo=False,
        observaciones_molino='Moler rebaba del turno anterior antes de arrancar.',
        observaciones_pedido='Entregar en tarimas de 40 cajas.',
        año=date.today().year,
    )

    porcentajes = [Decimal('97.00'), Decimal('3.00')]
    for materia, porcentaje in zip(materias, porcentajes):
        cantidad = (Decimal(str(kilos)) * porcentaje) / Decimal('100')
        MaterialAprovisionado.objects.create(
            aprovisionamiento=aprovisionamiento,
            articulo=materia,
            cantidad_requerida=cantidad.quantize(Decimal('0.001')),
            porcentaje=porcentaje,
            numero_lote=f"L-{date.today().strftime('%y%m%d')}",
        )
        print(f"    -> Material    : {materia.clave} = {cantidad.quantize(Decimal('0.001'))} ({porcentaje}%)")

    print(f"  Aprovisionamiento: #{aprovisionamiento.id} (creado, {kilos} Kgs)")
    return aprovisionamiento


def main():
    separador('CREANDO EJEMPLO DE DEMOSTRACIÓN')

    articulo = crear_articulo()
    materias = crear_materias_primas()
    crear_especificacion()
    cliente = crear_cliente()
    pedido = crear_pedido(cliente, articulo)
    aprovisionamiento = crear_aprovisionamiento(pedido, materias)

    separador('LISTO — ABRE ESTAS URLS EN TU NAVEGADOR')
    print()
    print('  Orden de Fabricación (requerimiento de materiales):')
    print(f'    /aprovisionamiento_materiales/imprimir/{aprovisionamiento.id}/')
    print()
    print('  Formato de control de producción (SOPLO):')
    print(f'    /aprovisionamiento_materiales/formato-control/{aprovisionamiento.id}/')
    print()
    print('  Datos generados automáticamente:')
    print(f'    Pedido / ODF No. : {pedido.pedido}')
    print(f'    Molde (campo ODF): {pedido.odf}')
    print(f'    Lote             : {pedido.lote}')
    print()


if __name__ == '__main__':
    main()
