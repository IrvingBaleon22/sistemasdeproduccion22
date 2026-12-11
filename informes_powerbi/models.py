from django.db import models


class ModuloInformes(models.Model):
    """Marcador técnico para gestionar el permiso de consulta de informes.

    No crea una tabla: solo aporta un ContentType/Permission de Django para
    controlar el acceso al módulo de informes de forma explícita.
    """

    class Meta:
        managed = False
        default_permissions = ()
        permissions = [
            ('view_informes', 'Puede consultar informes y exportaciones'),
        ]
        verbose_name = 'Acceso a informes'
        verbose_name_plural = 'Accesos a informes'
