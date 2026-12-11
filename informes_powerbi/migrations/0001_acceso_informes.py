from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name='ModuloInformes',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ],
            options={
                'verbose_name': 'Acceso a informes',
                'verbose_name_plural': 'Accesos a informes',
                'managed': False,
                'default_permissions': (),
                'permissions': [('view_informes', 'Puede consultar informes y exportaciones')],
            },
        ),
    ]
