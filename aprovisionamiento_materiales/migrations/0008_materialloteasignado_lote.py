from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [
        ('aprovisionamiento_materiales', '0007_materiallote_asignado'),
    ]
    operations = [
        migrations.AddField(
            model_name='materialloteasignado',
            name='lote',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='asignaciones_material', to='aprovisionamiento_materiales.loteexistencia'),
        ),
    ]
