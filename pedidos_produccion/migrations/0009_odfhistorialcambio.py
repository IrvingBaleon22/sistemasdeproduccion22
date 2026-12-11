from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone

class Migration(migrations.Migration):
    dependencies = [('pedidos_produccion', '0008_pedidoproduccion_creado_por'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='ODFHistorialCambio', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('fecha', models.DateTimeField(default=django.utils.timezone.now)), ('cambios', models.JSONField(default=dict)), ('motivo', models.CharField(blank=True, max_length=255)), ('pedido', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='historial_cambios', to='pedidos_produccion.pedidoproduccion')), ('usuario', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL))], options={'verbose_name': 'Cambio de ODF', 'verbose_name_plural': 'Historial de cambios ODF', 'ordering': ['-fecha']})]
