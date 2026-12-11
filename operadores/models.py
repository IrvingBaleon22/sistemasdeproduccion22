from django.db import models # pyright: ignore[reportMissingModuleSource]

class Operador(models.Model):
    ESTADO_CHOICES = [
        ('descanso', 'Descanso'),
        ('maquina', 'Máquina'),
        ('actividad', 'Actividad'),
        ('incapacidad', 'Incapacidad'),
        ('falta', 'Falta'),
    ]
    
    CUADRILLA_CHOICES = [
        (1, 'Cuadrilla 1'),
        (2, 'Cuadrilla 2'),
        (3, 'Cuadrilla 3'),
        (4, 'Cuadrilla 4'),
        (5, 'Cuadrilla 5'),
    ]
    
    nomina = models.CharField(max_length=20, unique=True, verbose_name="Nómina")
    nombre_completo = models.CharField(max_length=200, verbose_name="Nombre Completo")
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='descanso',
        verbose_name="Estado"
    )
    cuadrilla = models.IntegerField(
        choices=CUADRILLA_CHOICES,
        default=1,
        verbose_name="Cuadrilla"
    )

    def __str__(self):
        return f"{self.nomina} - {self.nombre_completo}"

    class Meta:
        verbose_name = "Operador"
        verbose_name_plural = "Operadores"
        ordering = ['nomina']
