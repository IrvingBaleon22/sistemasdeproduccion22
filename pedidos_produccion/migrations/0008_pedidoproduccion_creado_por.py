from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [
        ('pedidos_produccion', '0007_pedidoproduccion_especificacion'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.AddField(
            model_name='pedidoproduccion',
            name='creado_por',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='pedidos_produccion_creados', to=settings.AUTH_USER_MODEL, verbose_name='Creado por'),
        ),
    ]
