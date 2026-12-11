from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('aprovisionamiento_materiales', '0008_materialloteasignado_lote'),
    ]

    operations = [
        migrations.AlterField(
            model_name='logaprovisionamiento',
            name='accion',
            field=models.CharField(
                choices=[
                    ('crear', 'Crear'),
                    ('actualizar', 'Actualizar'),
                    ('enviar', 'Enviar'),
                    ('cancelar', 'Cancelar'),
                    ('liberar', 'Liberar ODF'),
                    ('devolver', 'Devolver materiales'),
                ],
                max_length=20,
            ),
        ),
    ]
