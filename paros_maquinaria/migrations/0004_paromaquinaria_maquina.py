from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('maquinas', '0003_catalogo_maquinas'),
        ('paros_maquinaria', '0003_paromaquinaria_odt_justificacion'),
    ]

    operations = [
        migrations.AddField(
            model_name='paromaquinaria',
            name='maquina',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='paros', to='maquinas.maquina', help_text='Máquina en la que ocurrió el paro'),
        ),
    ]
