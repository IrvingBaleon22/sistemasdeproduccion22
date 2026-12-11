from django.db import migrations, models


def normaliza(valor):
    return ''.join(ch for ch in (valor or '').casefold() if ch.isalnum())


def cargar_tiempos_soplo(apps, schema_editor):
    Pedido = apps.get_model('pedidos_produccion', 'PedidoProduccion')
    Especificacion = apps.get_model('alta_productos_especificaciones', 'EspecificacionPT')

    specs = list(Especificacion.objects.all().order_by('id'))
    by_key = {}
    for spec in specs:
        clave = (spec.clave or '').strip().casefold()
        if clave:
            by_key.setdefault(clave, []).append(spec)

    for pedido in Pedido.objects.select_related('clave_pt', 'maquina_asignada').all():
        clave = ((pedido.clave_pt.clave if pedido.clave_pt else '') or '').strip().casefold()
        candidatos = by_key.get(clave, [])
        if not candidatos:
            continue

        elegido = None
        maquina = normaliza(pedido.maquina_asignada.nombre if pedido.maquina_asignada else '')
        if maquina:
            elegido = next((s for s in candidatos if normaliza(s.maquina) == maquina), None)
        if elegido is None and len(candidatos) == 1:
            elegido = candidatos[0]
        if elegido is not None:
            pedido.tiempo_soplado = elegido.tiempo_soplado or 0
            pedido.save(update_fields=['tiempo_soplado'])


class Migration(migrations.Migration):
    dependencies = [
        ('pedidos_produccion', '0005_folio_no_global_unique'),
        ('alta_productos_especificaciones', '0005_normalizar_valores_numericos'),
    ]

    operations = [
        migrations.AddField(
            model_name='pedidoproduccion',
            name='tiempo_soplado',
            field=models.FloatField(default=0, verbose_name='Tiempo de Soplo'),
        ),
        migrations.RunPython(cargar_tiempos_soplo, migrations.RunPython.noop),
    ]
