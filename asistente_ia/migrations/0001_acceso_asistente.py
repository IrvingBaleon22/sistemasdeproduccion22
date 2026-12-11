from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name='ModuloAsistente',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ],
            options={
                'verbose_name': 'Acceso al asistente IA',
                'verbose_name_plural': 'Accesos al asistente IA',
                'managed': False,
                'default_permissions': (),
                'permissions': [('view_asistente', 'Puede consultar el asistente IA')],
            },
        ),
    ]
