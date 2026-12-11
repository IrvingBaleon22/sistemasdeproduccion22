from django.db import models
from django.utils import timezone

class Maquina(models.Model):
    nombre = models.CharField(max_length=100)
    tecnologia = models.CharField(max_length=100, default='Sin tecnología')
    tipo = models.CharField(max_length=50, default='General')
    operadores_std = models.IntegerField(default=1, help_text="Número de operadores estándar")
    trabajo_hasta = models.DateField(blank=True, null=True, help_text="Fecha límite de trabajo programado")
    fecha_creacion = models.DateTimeField(default=timezone.now)



    def __str__(self):
        return f"{self.nombre} ({self.tecnologia})"

    class Meta:
        verbose_name = "Máquina"
        verbose_name_plural = "Máquinas"
        ordering = ['nombre']
