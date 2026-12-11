from pathlib import Path
from decimal import Decimal, InvalidOperation
import csv
from django.db import migrations, models
import django.db.models.deletion


def dec(value, default='0'):
    if value is None:
        return Decimal(default)
    value = str(value).strip().replace(',', '')
    if not value or value.lower() in {'nan', 'none'}:
        return Decimal(default)
    try:
        return Decimal(value)
    except InvalidOperation:
        return Decimal(default)


def entero(value, default=0):
    if value is None:
        return default
    value = str(value).strip().replace(',', '')
    if not value or value.lower() in {'nan', 'none'}:
        return default
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return default


def cargar_especificaciones(apps, schema_editor):
    ProductoPT = apps.get_model('alta_productos_especificaciones', 'ProductoPT')
    EspecificacionPT = apps.get_model('alta_productos_especificaciones', 'EspecificacionPT')
    ArticuloMicrosip = apps.get_model('articulos_microsip', 'ArticuloMicrosip')

    csv_path = Path(__file__).resolve().parent.parent / 'data' / 'Especificaciones.csv'
    if not csv_path.exists():
        raise RuntimeError(f'No se encontró el archivo de especificaciones: {csv_path}')

    articulos = {
        (a.clave or '').strip(): a
        for a in ArticuloMicrosip.objects.all()
    }

    # Se importa cada fila del archivo como una especificación independiente.
    # Si la PT ya existe en Artículos Microsip se sincroniza su identidad; si
    # todavía no existe en ese catálogo, se crea únicamente el ProductoPT
    # técnico para no inventar un artículo Microsip.
    with csv_path.open('r', encoding='utf-8-sig', newline='') as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            clave = (row.get('Title') or '').strip()
            if not clave:
                continue
            articulo = articulos.get(clave)
            descripcion = (row.get('Descripción') or '').strip()[:200]
            if articulo:
                descripcion = (articulo.descripcion or descripcion)[:200]
                um = articulo.unidad_medida or 'Pza'
                unidad_pt = {'Pza': 'PZA', 'Kgs': 'KGS', 'Jgo': 'JGO'}.get(um, 'PZA')
            else:
                um = 'Pza'
                unidad_pt = 'PZA'

            producto, _ = ProductoPT.objects.get_or_create(
                clave=clave,
                defaults={
                    'descripcion': descripcion or clave,
                    'unidad_medida': unidad_pt,
                },
            )
            # Si existe el artículo maestro, conserva su identidad actualizada.
            if articulo:
                changed = False
                if producto.descripcion != (articulo.descripcion or descripcion)[:200]:
                    producto.descripcion = (articulo.descripcion or descripcion)[:200]
                    changed = True
                if producto.unidad_medida != unidad_pt:
                    producto.unidad_medida = unidad_pt
                    changed = True
                if changed:
                    producto.save(update_fields=['descripcion', 'unidad_medida'])

            tipo_mp = (row.get('Tipo_mp') or '').strip()
            if tipo_mp not in {'PP', 'PE', 'PS', 'Otro'}:
                tipo_mp = 'Otro'

            EspecificacionPT.objects.create(
                producto_pt=producto,
                clave=clave[:50],
                descripcion=descripcion or producto.descripcion,
                um=um[:10],
                maquina=(row.get('Maquina') or '').strip()[:50],
                color=(row.get('Color') or '').strip()[:50],
                # El CSV contiene Peso_pieza como dato propio; Peso ± se deja
                # en 0 porque el archivo no proporciona una tolerancia.
                peso_tolerancia=Decimal('0'),
                materia_prima='',
                notas='',
                nombre_mp=(row.get('Nombre_MP') or '').strip()[:100],
                piezas_empaque=entero(row.get('Pezas_empaque')),
                ciclo=dec(row.get('Ciclo')),
                tipo_mp=tipo_mp,
                cavidades=entero(row.get('Cavidad')),
                pigmento_gr_x_kilo=dec(row.get('Gramos_kilo')),
                peso=dec(row.get('Peso')),
                tiempo_mezclado=Decimal('0'),
                tiempo_soplado=dec(row.get('Tiempo_soplo')),
                peso_pieza=dec(row.get('Peso_pieza')),
                t_mezclado=(row.get('T_mezclado') or '').strip()[:50],
                molde=(row.get('Molde') or '').strip()[:100],
                d_molino='',
                accesorios=(row.get('Accesorios') or '').strip()[:200],
                linea=(row.get('Linea') or '').strip()[:50],
                grup=(row.get('Grupo') or '').strip()[:50],
                estado=((row.get('Estatus') or 'Activo').strip() or 'Activo')[:20],
            )


class Migration(migrations.Migration):
    dependencies = [
        ('alta_productos_especificaciones', '0002_especificacionpt_molde_catalogo'),
        ('articulos_microsip', '0003_articulomicrosip_cliente'),
    ]

    operations = [
        migrations.AddField(
            model_name='especificacionpt',
            name='peso_pieza',
            field=models.DecimalField(decimal_places=4, default=0, max_digits=10, verbose_name='Peso Pieza'),
        ),
        migrations.AddField(
            model_name='especificacionpt',
            name='t_mezclado',
            field=models.CharField(blank=True, max_length=50, verbose_name='T. Mezclado'),
        ),
        migrations.RunPython(cargar_especificaciones, migrations.RunPython.noop),
    ]
