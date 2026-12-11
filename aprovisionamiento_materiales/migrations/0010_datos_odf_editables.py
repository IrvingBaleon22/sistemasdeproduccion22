from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('aprovisionamiento_materiales', '0009_logaccion_devolver')]
    operations = [
        migrations.AddField(
            model_name='aprovisionamientomateriales',
            name='datos_odf',
            field=models.JSONField(blank=True, default=dict, help_text='Datos personalizados del requerimiento ODF'),
        ),
    ]
