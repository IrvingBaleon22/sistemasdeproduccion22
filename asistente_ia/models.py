from django.db import models


class ModuloAsistente(models.Model):
    """Marcador técnico para gestionar el permiso de consulta del asistente."""

    class Meta:
        managed = False
        default_permissions = ()
        permissions = [
            ('view_asistente', 'Puede consultar el asistente IA'),
        ]
        verbose_name = 'Acceso al asistente IA'
        verbose_name_plural = 'Accesos al asistente IA'
