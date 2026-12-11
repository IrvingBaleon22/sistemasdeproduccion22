from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('aprovisionamiento_materiales', '0010_datos_odf_editables')]
    operations = [
        migrations.AddField(
            model_name='consumolote',
            name='revertido',
            field=models.BooleanField(db_index=True, default=False, verbose_name='Movimiento revertido'),
        ),
    ]
