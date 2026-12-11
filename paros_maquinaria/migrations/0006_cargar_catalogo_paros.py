from django.db import migrations

# (código, título, categoría, área)
CATALOGO = [
    (1, 'MANTENIMIENTO PREVENTIVO', 'Planeado', 'Mantenimiento'),
    (2, 'MUESTRAS DE PRODUCTO', 'Rutinario', 'Produccion'),
    (3, 'CAMBIO DE MOLDE', 'Planeado', 'Produccion'),
    (4, 'LIMPIEZA Y AJUSTEDE MAQUINA', 'Rutinario', 'Produccion'),
    (5, 'MANTENIMIENTO CORRECTIVO', 'Inesperado', 'Mantenimiento'),
    (6, 'FALTA DE ENERGIA ELECTRICA', 'Inesperado', 'Produccion'),
    (7, 'FALTA DE MATERIA PRIMA (MOLINO)', 'Inesperado', 'Produccion'),
    (8, 'FALTA DE PERSONAL', 'Planeado', 'Produccion'),
    (9, 'FALTA DE ODF', 'Planeado', 'Planeacion'),
    (10, 'TALLER MECANICO', 'Planeado', 'Taller Mecanico'),
    (11, 'CAMBIO DE CAVIDADES', 'Inesperado', 'Produccion'),
    (12, 'FALLA ELECTRICA', 'Inesperado', 'Mantenimiento'),
    (13, 'FALLA MECANICA', 'Inesperado', 'Mantenimiento'),
    (14, 'FALLA HIDRAULICA', 'Inesperado', 'Mantenimiento'),
    (15, 'FALLA NEUMATICA', 'Inesperado', 'Mantenimiento'),
    (16, 'SIN PEDIDO', 'Planeado', 'Comercial'),
    (17, 'PEDIDO SUSPENDIDO/ HASTA NUEVO AVISO', 'Planeado', 'Comercial'),
    (18, 'PEDIDO SIN FECHA DE ARRAQUE', 'Planeado', 'Comercial'),
    (19, 'PEDIDO FECHA DE ARRANQUE EXTENDIDA', 'Planeado', 'Comercial'),
    (20, 'FALTA DE MATERIA PRIMA (ALMACEN)', 'Inesperado', 'Almacen'),
    (21, 'FALTA DE MATERIA PRIMA (PROCESO/AJUSTADOR/SUPERVISORA)', 'Inesperado', 'Produccion'),
    (22, 'FALTA DE MATERIA PRIMA (PEDIDO CORTO)', 'Planeado', 'Planeacion'),
    (23, 'CAMBIO DE COLOR', 'Planeado', 'Produccion'),
    (24, 'SUPERVISION NO REPORTA', 'Inesperado', 'Produccion'),
    (25, 'DIA FERIADO', 'Planeado', 'Produccion'),
    (26, 'FALTA DE PIGMENTO', 'Planeado', 'Planeacion'),
    (27, 'FALTA DE MASTER', 'Planeado', 'Planeacion'),
    (28, 'FALTA DE BOLSA', 'Planeado', 'Planeacion'),
    (29, 'FALTA DE CORRUGADO', 'Planeado', 'Planeacion'),
    (30, 'FALTA DE RESINA', 'Planeado', 'Planeacion'),
    (31, 'FALTA DE PARAMETROS/ESPECIFICACION', 'Inesperado', 'Calidad'),
    (32, 'FALTA DE ESPACIO EN ALMACEN', 'Planeado', 'Almacen'),
    (33, 'VALIDACION DE MATERIA PRIMA', 'Rutinario', 'Calidad'),
    (34, 'CAMBIO DE CABEZAL', 'Inesperado', 'Mantenimiento'),
    (35, 'JUNTA GENERAL', 'Inesperado', 'Produccion'),
    (36, 'FUERA DE TONO', 'Inesperado', 'Produccion'),
    (37, 'RESINA CONTAMINADA', 'Inesperado', 'Produccion'),
    (38, 'PRIORIDAD A OTRO PRODUCTO', 'Inesperado', 'Comercial'),
    (39, 'EMERGENCIA', 'Inesperado', 'Produccion'),
    (40, 'PARO DE PLANTA', 'Planeado', 'Produccion'),
    (41, 'VARIACION DE CICLO', 'Inesperado', 'Produccion'),
    (42, 'CAVIDAD TAPADA', 'Planeado', 'Produccion'),
    (43, 'FUERA DE SERVICIO', 'Planeado', 'Produccion'),
    (44, 'DESICION DE PRODUCCION', 'Inesperado', 'Produccion'),
    (45, 'SIMULACRO', 'Inesperado', 'Produccion'),
    (46, 'PARO POR SISMO', 'Inesperado', 'Produccion'),
    (47, 'ODF A DESTIEMPO', 'Inesperado', 'Comercial'),
    (48, 'FALTA DE PIGMENTO POR ALMACEN', 'Inesperado', 'Almacen'),
    (49, 'MANTENIMIENTO CORRECTIVO EXTERNO', 'Planeado', 'Taller Mecanico'),
    (50, 'FALTA DE AJUSTADOR', 'Inesperado', 'Produccion'),
    (51, 'RECLUTAMIENTO', 'Inesperado', 'RRHH'),
    (52, 'FALTA DE DESBARBADORA', 'Inesperado', 'Produccion'),
    (53, 'APROBACION CALIDAD', 'Inesperado', 'Calidad'),
]


def cargar(apps, schema_editor):
    CatalogoParo = apps.get_model('paros_maquinaria', 'CatalogoParo')
    for codigo, titulo, categoria, area in CATALOGO:
        CatalogoParo.objects.update_or_create(
            codigo=codigo,
            defaults={'titulo': titulo, 'categoria': categoria, 'area': area, 'activo': True},
        )


class Migration(migrations.Migration):
    dependencies = [
        ('paros_maquinaria', '0005_catalogoparo_motivo'),
    ]

    operations = [
        migrations.RunPython(cargar, migrations.RunPython.noop),
    ]
