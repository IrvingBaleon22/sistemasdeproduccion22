from django.db import migrations, models
import django.db.models.deletion


def reparar_fks_huerfanas(apps, schema_editor):
    """Repara únicamente FK huérfanas preexistentes antes de crear la relación EEP.

    SQLite ejecuta una comprobación global de integridad al cerrar algunas
    operaciones de esquema. Si una instalación anterior dejó una FK huérfana,
    una migración aparentemente no relacionada puede fallar con
    TransactionManagementError. Esta rutina:
      * pone en NULL las FK nullable que apunten a un padre inexistente;
      * elimina sólo la fila hija cuando la FK es NOT NULL y no puede sanearse.
    No toca filas que no estén reportadas por PRAGMA foreign_key_check.
    """
    connection = schema_editor.connection
    quote = connection.ops.quote_name

    for _ in range(10):
        with connection.cursor() as cursor:
            cursor.execute('PRAGMA foreign_key_check;')
            violaciones = cursor.fetchall()

        if not violaciones:
            return

        cambios = 0
        for tabla, rowid, _padre, fk_id in violaciones:
            with connection.cursor() as cursor:
                cursor.execute(f'PRAGMA foreign_key_list({quote(tabla)});')
                fks = cursor.fetchall()
                # SQLite: (id, seq, table, from, to, on_update, on_delete, match)
                fk = next((x for x in fks if x[0] == fk_id), None)
                if not fk:
                    continue
                columna = fk[3]
                cursor.execute(f'PRAGMA table_info({quote(tabla)});')
                info = next((x for x in cursor.fetchall() if x[1] == columna), None)
                nullable = bool(info and info[3] == 0)

                if nullable:
                    cursor.execute(
                        f'UPDATE {quote(tabla)} SET {quote(columna)} = NULL WHERE rowid = %s',
                        [rowid],
                    )
                else:
                    cursor.execute(
                        f'DELETE FROM {quote(tabla)} WHERE rowid = %s',
                        [rowid],
                    )
                cambios += cursor.rowcount

        if not cambios:
            raise RuntimeError(
                'La base de datos contiene relaciones ForeignKey inválidas que no pudieron repararse automáticamente. '
                'Haga una copia de seguridad y ejecute INSTALAR_DESDE_CERO.bat para usar la base limpia incluida.'
            )


class Migration(migrations.Migration):
    dependencies = [
        ('aprovisionamiento_materiales', '0002_existencias_peps'),
        ('articulos_microsip', '0003_articulomicrosip_cliente'),
        ('clientes', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(reparar_fks_huerfanas, migrations.RunPython.noop),
        migrations.CreateModel(
            name='RequerimientoMaterialPT',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cliente_nombre_fuente', models.CharField(blank=True, max_length=150, verbose_name='Cliente según Excel')),
                ('material_tipo', models.CharField(blank=True, max_length=80, verbose_name='Tipo de material')),
                ('descripcion_material', models.CharField(blank=True, max_length=250, verbose_name='Descripción según Excel')),
                ('opcion', models.CharField(blank=True, max_length=80, verbose_name='Opción')),
                ('factor', models.CharField(blank=True, max_length=80, verbose_name='Factor')),
                ('peso_envase_tapa', models.DecimalField(blank=True, decimal_places=3, max_digits=12, null=True, verbose_name='Peso envase/tapa')),
                ('porcentaje_resina', models.DecimalField(blank=True, decimal_places=3, max_digits=8, null=True, verbose_name='Porcentaje de resina')),
                ('peso_bolsa_kg', models.DecimalField(blank=True, decimal_places=3, max_digits=12, null=True, verbose_name='Peso por bolsa (kg)')),
                ('piezas_bolsa', models.DecimalField(blank=True, decimal_places=3, max_digits=12, null=True, verbose_name='Piezas por bolsa')),
                ('resina_nombre_tecnico', models.CharField(blank=True, max_length=200, verbose_name='Resina / nombre técnico')),
                ('molido', models.CharField(blank=True, max_length=200, verbose_name='Molido')),
                ('accesorios', models.CharField(blank=True, max_length=500, verbose_name='Accesorios')),
                ('activo', models.BooleanField(default=True)),
                ('clave_material', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='requerimientos_pt', to='articulos_microsip.articulomicrosip')),
                ('clave_pt', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='requerimientos_materiales', to='articulos_microsip.articulomicrosip')),
                ('cliente', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='requerimientos_materiales_pt', to='clientes.cliente')),
            ],
            options={
                'verbose_name': 'Material requerido por PT',
                'verbose_name_plural': 'Materiales requeridos por PT',
                'ordering': ['clave_pt__clave', 'cliente__nombre', 'material_tipo', 'id'],
            },
        ),
    ]
