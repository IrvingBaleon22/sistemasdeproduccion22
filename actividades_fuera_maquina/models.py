from django.db import models

class ActividadFueraMaquina(models.Model):
    ACTIVIDAD_CHOICES = [
        ('apoyo_laboratorio', 'Apoyo a laboratorio'),
        ('personal_limpiando_material', 'Personal limpiando material'),
        ('personal_revisando_merma', 'Personal revisando merma'),
        ('apoyo_relevo', 'Apoyo en relevo'),
        ('apoyo_serigrafia', 'Apoyo de serigrafia'),
        ('capacitacion', 'Capacitación'),
        ('cortar_envase', 'Cortar envase'),
        ('limpieza_maquinas', 'Limpieza de maquinas'),
        ('acondicionado_tapa', 'Acondicionado de tapa'),
        ('apoyo_ajustadores', 'Apoyo ajustadores'),
        ('colocacion_disco', 'Colocación de disco'),
        ('muestras', 'Muestras'),
        ('revisado_scrap', 'Revisado de scrap'),
        ('cortado_envase', 'Cortado de envase'),
        ('limpieza_area', 'Limpieza de área'),
        ('acomod_pt', 'Acomod de pt'),
    ]
    
    CUADRILLA_CHOICES = [
        (1, 'Cuadrilla 1'),
        (2, 'Cuadrilla 2'),
        (3, 'Cuadrilla 3'),
        (4, 'Cuadrilla 4'),
        (5, 'Cuadrilla 5'),
    ]
    
    fecha = models.DateField(verbose_name="Fecha")
    hasta = models.DateField(verbose_name="Hasta", blank=True, null=True)
    descripcion_actividad = models.CharField(
        max_length=50,
        choices=ACTIVIDAD_CHOICES,
        verbose_name="Descripción de Actividad"
    )
    cuadrilla = models.IntegerField(
        choices=CUADRILLA_CHOICES,
        default=1,
        verbose_name="Cuadrilla"
    )
    horas = models.IntegerField(default=0, verbose_name="Horas")
    minutos = models.IntegerField(default=0, verbose_name="Minutos")
    total = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Total (horas)")
    notas = models.TextField(blank=True, verbose_name="Notas")
    
    def save(self, *args, **kwargs):
        # Calculate total hours from hours and minutes
        self.total = self.horas + (self.minutos / 60)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.fecha} - {self.get_descripcion_actividad_display()} - Cuadrilla {self.cuadrilla}"
    
    class Meta:
        verbose_name = "Actividad Fuera de Máquina"
        verbose_name_plural = "Actividades Fuera de Máquina"
        ordering = ['-fecha', 'cuadrilla']
