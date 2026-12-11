from pathlib import Path
from decimal import Decimal, InvalidOperation
import csv
from django.db import migrations


def dec(value, default='0'):
    value = '' if value is None else str(value).strip().replace(',', '')
    if not value or value.lower() in {'nan', 'none'}:
        return Decimal(default)
    try:
        return Decimal(value)
    except InvalidOperation:
        return Decimal(default)


def entero(value, default=0):
    value = '' if value is None else str(value).strip().replace(',', '')
    if not value or value.lower() in {'nan', 'none'}:
        return default
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return default


def cargar_faltantes(apps, schema_editor):
    ProductoPT = apps.get_model('alta_productos_especificaciones', 'ProductoPT')
    EspecificacionPT = apps.get_model('alta_productos_especificaciones', 'EspecificacionPT')
    ArticuloMicrosip = apps.get_model('articulos_microsip', 'ArticuloMicrosip')

    csv_path = Path(__file__).resolve().parent.parent / 'data' / 'Especificaciones.csv'
    if not csv_path.exists():
        raise RuntimeError(f'No se encontró el archivo de especificaciones: {csv_path}')

    articulos = {(a.clave or '').strip().upper(): a for a in ArticuloMicrosip.objects.all()}

    def norm(v):
        return ''.join(ch for ch in (v or '').casefold() if ch.isalnum())

    with csv_path.open('r', encoding='utf-8-sig', newline='') as fh:
        for row in csv.DictReader(fh):
            clave = (row.get('Title') or '').strip()
            if not clave:
                continue
            articulo = articulos.get(clave.upper())
            descripcion_csv = (row.get('Descripción') or '').strip()[:200]
            descripcion = ((articulo.descripcion if articulo else None) or descripcion_csv or clave)[:200]
            unidad_pt = {'Pza': 'PZA', 'Kgs': 'KGS', 'Jgo': 'JGO'}.get(
                (articulo.unidad_medida if articulo else 'Pza'), 'PZA'
            )
            producto, _ = ProductoPT.objects.get_or_create(
                clave=clave,
                defaults={'descripcion': descripcion, 'unidad_medida': unidad_pt},
            )
            tipo_mp = (row.get('Tipo_mp') or '').strip()
            if tipo_mp not in {'PP', 'PE', 'PS', 'Otro'}:
                tipo_mp = 'Otro'

            values = {
                'descripcion': descripcion,
                'um': (articulo.unidad_medida if articulo else 'Pza')[:10],
                'maquina': (row.get('Maquina') or '').strip()[:50],
                'color': (row.get('Color') or '').strip()[:50],
                'peso_tolerancia': Decimal('0'),
                'materia_prima': '',
                'notas': '',
                'nombre_mp': (row.get('Nombre_MP') or '').strip()[:100],
                'piezas_empaque': entero(row.get('Pezas_empaque')),
                'ciclo': dec(row.get('Ciclo')),
                'tipo_mp': tipo_mp,
                'cavidades': entero(row.get('Cavidad')),
                'pigmento_gr_x_kilo': dec(row.get('Gramos_kilo')),
                'peso': dec(row.get('Peso')),
                'tiempo_mezclado': Decimal('0'),
                'tiempo_soplado': dec(row.get('Tiempo_soplo')),
                'peso_pieza': dec(row.get('Peso_pieza')),
                't_mezclado': (row.get('T_mezclado') or '').strip()[:50],
                'molde': (row.get('Molde') or '').strip()[:100],
                'd_molino': '',
                'accesorios': (row.get('Accesorios') or '').strip()[:200],
                'linea': (row.get('Linea') or '').strip()[:50],
                'grup': (row.get('Grupo') or '').strip()[:50],
                'estado': ((row.get('Estatus') or 'Activo').strip() or 'Activo')[:20],
            }

            # Carga idempotente: no duplica filas si 0003 ya cargó el CSV.
            qs = EspecificacionPT.objects.filter(
                producto_pt_id=producto.id,
                clave__iexact=clave,
                maquina__iexact=values['maquina'],
                ciclo=values['ciclo'],
                cavidades=values['cavidades'],
                peso=values['peso'],
            )
            if not qs.exists():
                EspecificacionPT.objects.create(
                    producto_pt=producto,
                    clave=clave[:50],
                    **values,
                )


class Migration(migrations.Migration):
    dependencies = [
        ('alta_productos_especificaciones', '0003_cargar_especificaciones'),
    ]

    operations = [
        migrations.RunPython(cargar_faltantes, migrations.RunPython.noop),
    ]
