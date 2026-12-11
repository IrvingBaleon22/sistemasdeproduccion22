from decimal import Decimal
from django.db import migrations


def normalizar_texto(texto):
    return ' '.join(str(texto or '').strip().split()).casefold()


def normalizar_clave(valor):
    """Convierte números provenientes de Excel (p.ej. 1190004.0) a la clave real 1190004."""
    if valor is None:
        return ''
    texto = str(valor).strip()
    try:
        numero = Decimal(texto)
        if numero == numero.to_integral_value():
            return str(int(numero))
    except Exception:
        pass
    return texto


def cargar_catalogo_eep(apps, schema_editor):
    from aprovisionamiento_materiales.catalogo_integracion_eep import (
        MATERIALES_EEP,
        CLIENTES_EEP,
        ARTICULOS_MATERIAL_EEP,
    )

    Cliente = apps.get_model('clientes', 'Cliente')
    Articulo = apps.get_model('articulos_microsip', 'ArticuloMicrosip')
    Requerimiento = apps.get_model('aprovisionamiento_materiales', 'RequerimientoMaterialPT')

    # Clientes: reutilizar los existentes y crear únicamente los faltantes.
    clientes = {}
    for cliente in Cliente.objects.all():
        clientes[normalizar_texto(cliente.nombre)] = cliente

    for nombre in CLIENTES_EEP:
        nombre = str(nombre or '').strip()
        if not nombre:
            continue
        key = normalizar_texto(nombre)
        if key not in clientes:
            clientes[key] = Cliente.objects.create(nombre=nombre, clasificacion='C')

    # Artículos: normalizar las claves numéricas provenientes de Excel para no
    # crear duplicados como 1190004 y 1190004.0.
    articulos = {}
    for articulo in Articulo.objects.all():
        articulos[normalizar_clave(articulo.clave)] = articulo

    for info in ARTICULOS_MATERIAL_EEP:
        clave = normalizar_clave(info.get('clave'))
        if not clave:
            continue
        if clave not in articulos:
            articulos[clave] = Articulo.objects.create(
                clave=clave,
                descripcion=(str(info.get('descripcion') or clave))[:200],
                grupo=(info.get('grupo') or 'componente')[:20],
                unidad_medida=(info.get('unidad_medida') or 'Pza')[:10],
                stock=0,
                prioridad=3,
            )

    # PT existentes. No se crean PT nuevos desde esta migración: la fuente de
    # verdad para los PT sigue siendo Artículos Microsip.
    pts = {
        normalizar_clave(articulo.clave): articulo
        for articulo in Articulo.objects.all()
    }

    # La migración es idempotente: si se vuelve a ejecutar, reconstruye la
    # tabla de relación sin tocar artículos, clientes ni existencias PEPS.
    Requerimiento.objects.all().delete()
    filas = []

    for row in MATERIALES_EEP:
        pt = pts.get(normalizar_clave(row.get('clave_pt')))
        mat = articulos.get(normalizar_clave(row.get('clave_material')))
        cli = clientes.get(normalizar_texto(row.get('cliente')))
        if not pt or not mat or not cli:
            continue

        filas.append(Requerimiento(
            clave_pt=pt,
            cliente=cli,
            cliente_nombre_fuente=str(row.get('cliente') or '')[:150],
            material_tipo=str(row.get('material_tipo') or '')[:80],
            clave_material=mat,
            descripcion_material=str(row.get('descripcion_material') or '')[:250],
            opcion=str(row.get('opcion') or '')[:80],
            factor=str(row.get('factor') or '')[:80],
            peso_envase_tapa=row.get('peso_envase_tapa'),
            porcentaje_resina=row.get('porcentaje_resina'),
            peso_bolsa_kg=row.get('peso_bolsa_kg'),
            piezas_bolsa=row.get('piezas_bolsa'),
            resina_nombre_tecnico=str(row.get('resina_nombre_tecnico') or '')[:200],
            molido=str(row.get('molido') or '')[:200],
            accesorios=str(row.get('accesorios') or '')[:500],
            activo=True,
        ))

    Requerimiento.objects.bulk_create(filas, batch_size=500)


def deshacer_catalogo_eep(apps, schema_editor):
    Requerimiento = apps.get_model('aprovisionamiento_materiales', 'RequerimientoMaterialPT')
    Requerimiento.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ('aprovisionamiento_materiales', '0003_requerimientos_eep'),
    ]

    operations = [
        migrations.RunPython(cargar_catalogo_eep, deshacer_catalogo_eep),
    ]
