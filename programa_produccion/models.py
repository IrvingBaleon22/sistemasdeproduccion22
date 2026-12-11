from django.db import models # pyright: ignore[reportMissingModuleSource]
from django.utils import timezone # pyright: ignore[reportMissingModuleSource]
from pedidos_produccion.models import PedidoProduccion
from maquinas.models import Maquina
from aprovisionamiento_materiales.models import AprovisionamientoMateriales

class ProgramacionProduccion(models.Model):
    ESTADOS = [
        ('programado', 'Programado'),
        ('en_proceso', 'En Proceso'),
        ('completado', 'Completado'),
        ('cancelado', 'Cancelado'),
    ]

    pedido = models.ForeignKey(PedidoProduccion, on_delete=models.CASCADE, related_name='programaciones')
    # Fuente de la programación: solo un aprovisionamiento completo puede
    # liberar una ODF para ser programada. Se conserva la relación para
    # trazabilidad completa entre materiales -> ODF -> producción.
    aprovisionamiento = models.ForeignKey(
        AprovisionamientoMateriales,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='programaciones_produccion',
    )
    maquina = models.ForeignKey(Maquina, on_delete=models.CASCADE)
    
    # Fechas
    fecha_inicio = models.DateField()
    fecha_termino = models.DateField()
    fecha_emision = models.DateField(default=timezone.now)
    fecha_requerido = models.DateField()
    
    # Cantidades TOTALES (suma turnos)
    cantidad_ordenada = models.IntegerField()
    cantidad_producida = models.IntegerField(default=0)
    
    # Estado y avance
    estado = models.CharField(max_length=20, choices=ESTADOS, default='programado')
    avance = models.IntegerField(default=0)  # Porcentaje de avance
    
    # Nuevos campos para formulario
    odp_bb = models.CharField(max_length=50, blank=False, default='')
    # Operador asignado actualmente a la máquina para esta programación (se muestra en el Dashboard).
    operador_asignado = models.CharField(max_length=100, blank=True, default='')
    cavidades = models.PositiveIntegerField(default=1)
    ciclo_segundos = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    fecha_pedido_recibo = models.DateField(blank=True, null=True)
    
    # Notas
    notas = models.TextField(blank=True, default='')
    
    # Timestamps
    fecha_capturada = models.DateTimeField(auto_now_add=True)
    fecha_actualizada = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['fecha_requerido', 'fecha_inicio', 'fecha_termino', 'id']
        verbose_name = 'Programación de Producción'
        verbose_name_plural = 'Programaciones de Producción'
    
    def __str__(self):
        return f"{self.pedido.pedido} - {self.maquina.nombre}"
    
    @property
    def pendientes(self):
        return self.cantidad_ordenada - self.cantidad_producida
    
    @property
    def progreso(self):
        if self.cantidad_ordenada > 0:
            return int((self.cantidad_producida / self.cantidad_ordenada) * 100)
        return 0
    
    @property
    def dias_totales(self):
        if self.fecha_inicio and self.fecha_termino:
            return (self.fecha_termino - self.fecha_inicio).days
        return 0

    @property
    def turnos(self):
        return self.turnoproduccion_set.all()
    
    def save(self, *args, **kwargs):
        # Calcular total producida from turnos if not set manually
        if self.pk and self.registros_produccion.exists():
            self.cantidad_producida = sum(r.cantidad for r in self.registros_produccion.all())
        elif self.pk and getattr(self, '_sync_turnos', False):
            self.cantidad_producida = sum(t.cantidad for t in self.turnoproduccion_set.all())
        
        # resto save logic...
        if self.cantidad_ordenada > 0:
            self.avance = int((self.cantidad_producida / self.cantidad_ordenada) * 100)
            
            if self.avance >= 100:
                self.estado = 'completado'
            elif self.avance > 0:
                self.estado = 'en_proceso'
        
        if not self.fecha_requerido:
            self.fecha_requerido = getattr(self.pedido, 'fecha_requerida', None)
        
        if not self.cantidad_ordenada:
            self.cantidad_ordenada = getattr(self.pedido, 'cantidad_requerida', 0)
        
        if not self.odp_bb:
            self.odp_bb = getattr(self.pedido, 'odp_bb', '')
        if not self.fecha_pedido_recibo:
            self.fecha_pedido_recibo = getattr(self.pedido, 'fecha_pedido_recibo', None)
        
        super().save(*args, **kwargs)
        
        self.pedido.maquina_asignada = self.maquina
        self.pedido.cantidad_producida = self.cantidad_producida
        self.pedido.save(update_fields=['maquina_asignada', 'cantidad_producida'])

class TurnoProduccion(models.Model):
    TURNO_CHOICES = [
        ('turno1', 'Turno 1 (Matutino)'),
        ('turno2', 'Turno 2 (Vespertino)'),
        ('turno3', 'Turno 3 (Nocturno)'),
    ]
    
    programacion = models.ForeignKey(ProgramacionProduccion, on_delete=models.CASCADE, related_name='turnoproduccion_set')
    turno = models.CharField(max_length=10, choices=TURNO_CHOICES)
    cantidad = models.IntegerField(default=0)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    operador = models.CharField(max_length=100, blank=True)
    
    class Meta:
        unique_together = ('programacion', 'turno')
        ordering = ['turno']
    
    def __str__(self):
        return f"{self.programacion} - {self.get_turno_display()}: {self.cantidad}"



class RegistroProduccion(models.Model):
    TURNO_CHOICES = TurnoProduccion.TURNO_CHOICES

    programacion = models.ForeignKey(ProgramacionProduccion, on_delete=models.CASCADE, related_name='registros_produccion')
    fecha = models.DateField(default=timezone.now)
    turno = models.CharField(max_length=10, choices=TURNO_CHOICES)
    cantidad = models.PositiveIntegerField(default=0)
    operador = models.CharField(max_length=100, blank=True)
    notas = models.TextField(blank=True, default='')
    # Captura de producción: hora de inicio/término y tiempo trabajado (Hrs T).
    hora_inicio = models.TimeField(null=True, blank=True)
    hora_termino = models.TimeField(null=True, blank=True)
    horas_trabajadas = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    fecha_actualizada = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha', '-id']
        verbose_name = 'Registro de Producción'
        verbose_name_plural = 'Registros de Producción'

    def __str__(self):
        return f"{self.programacion} - {self.fecha} - {self.get_turno_display()}: {self.cantidad}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        programacion = self.programacion
        programacion.cantidad_producida = sum(r.cantidad for r in programacion.registros_produccion.all())
        programacion._skip_production_sync = True
        programacion.save(update_fields=['cantidad_producida', 'avance', 'estado', 'fecha_actualizada'])

    def delete(self, *args, **kwargs):
        programacion = self.programacion
        result = super().delete(*args, **kwargs)
        programacion.cantidad_producida = sum(r.cantidad for r in programacion.registros_produccion.all())
        programacion._skip_production_sync = True
        programacion.save(update_fields=['cantidad_producida', 'avance', 'estado', 'fecha_actualizada'])
        return result
