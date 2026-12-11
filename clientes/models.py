from django.db import models

class Cliente(models.Model):
    CLASIFICACION_CHOICES = [
        ('A', 'Clase A'),
        ('B', 'Clase B'),
        ('C', 'Clase C'),
    ]
    
    nombre = models.CharField(max_length=100)
    clasificacion = models.CharField(
        max_length=1,
        choices=CLASIFICACION_CHOICES,
        default='C',
        help_text="Clasificación del cliente (A, B, C)"
    )

    def __str__(self):
        return f"{self.nombre} ({self.clasificacion})"

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
        ordering = ['nombre']
