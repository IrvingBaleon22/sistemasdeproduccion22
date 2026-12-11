from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('aprovisionamiento_materiales', '0004_cargar_catalogo_eep'),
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
                ],
                max_length=20,
            ),
        ),
    ]
