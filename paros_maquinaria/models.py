from django.db import models # pyright: ignore[reportMissingModuleSource]
from django.utils import timezone # pyright: ignore[reportMissingModuleSource]
from pedidos_produccion.models import PedidoProduccion
from maquinas.models import Maquina

class CatalogoParo(models.Model):
    """Catálogo de motivos de paro (código, título, categoría y área)."""
    codigo = models.PositiveIntegerField(unique=True, help_text="Código del motivo de paro")
    titulo = models.CharField(max_length=150, help_text="Título / motivo del paro")
    categoria = models.CharField(max_length=50, help_text="Planeado, Rutinario o Inesperado")
    area = models.CharField(max_length=100, help_text="Área responsable")
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.codigo} - {self.titulo}"

    class Meta:
        verbose_name = "Motivo de paro"
        verbose_name_plural = "Catálogo de motivos de paro"
        ordering = ['codigo']


class ParoMaquinaria(models.Model):
    # Código del motivo de paro (se copia del catálogo). Ya no es único:
    # el mismo motivo se registra muchas veces en distintas máquinas y fechas.
    codigo = models.CharField(max_length=20)
    motivo = models.ForeignKey(
        CatalogoParo,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='paros',
        help_text="Motivo del paro según el catálogo"
    )
    # Máquina en la que ocurrió el paro. Es obligatoria en el formulario; en BD
    # es nullable para no romper los paros históricos registrados sin máquina.
    maquina = models.ForeignKey(
        Maquina,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='paros',
        help_text="Máquina en la que ocurrió el paro"
    )
    categoria = models.CharField(max_length=100)
    area = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    # Nuevos campos
    fecha = models.DateField(default=timezone.now, help_text="Fecha del paro")
    descripcion_de_paro = models.TextField(blank=True, help_text="Descripción detallada del paro")
    desde = models.DateTimeField(blank=True, null=True, help_text="Fecha y hora de inicio del paro")
    hasta = models.DateTimeField(blank=True, null=True, help_text="Fecha y hora de fin del paro")
    horas = models.IntegerField(default=0, help_text="Horas de duración")
    minutos = models.IntegerField(default=0, help_text="Minutos de duración")
    total = models.DecimalField(max_digits=6, decimal_places=2, default=0.00, help_text="Total en horas (calculado)")
    yturno = models.CharField(max_length=50, blank=True, help_text="Turno (ej: Mañana, Tarde, Noche)")
    observaciones = models.TextField(blank=True, help_text="Observaciones adicionales")

    # Justificación y trazabilidad de la orden que originó/respaldó el paro.
    # El proyecto no tenía un catálogo independiente de ODT, por lo que la
    # validación consulta las órdenes existentes (pedido/ODF/lote).
    odt = models.CharField(max_length=50, blank=True, help_text="ODT de origen o referencia")
    odt_validada = models.BooleanField(default=False, help_text="Indica si la ODT fue encontrada en las órdenes registradas")
    pedido_produccion = models.ForeignKey(
        PedidoProduccion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='paros_maquinaria',
        help_text="Orden de producción encontrada al validar la ODT"
    )
    fecha_validacion = models.DateTimeField(blank=True, null=True)
    programacion = models.ForeignKey(
        'programa_produccion.ProgramacionProduccion',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='paros',
        help_text="Programación de producción desde la que se capturó el paro"
    )
    justificacion_paro = models.TextField(blank=True, help_text="Justificación del paro y relación con la ODT")

    def save(self, *args, **kwargs):
        # Categoría, área y código salen del catálogo para mantenerlos consistentes.
        if self.motivo_id:
            self.codigo = str(self.motivo.codigo)
            self.categoria = self.motivo.categoria
            self.area = self.motivo.area
        # Calcular total en horas si hay desde y hasta
        if self.desde and self.hasta:
            duracion = self.hasta - self.desde
            total_segundos = duracion.total_seconds()
            self.horas = int(total_segundos // 3600)
            self.minutos = int((total_segundos % 3600) // 60)
            self.total = round(total_segundos / 3600, 2)
        elif self.horas or self.minutos:
            # Captura manual desde Programa de Producción (horas + minutos).
            self.total = round(self.horas + self.minutos / 60, 2)
        super().save(*args, **kwargs)

    def __str__(self):
        maq = f" [{self.maquina.nombre}]" if self.maquina_id else ""
        titulo = self.motivo.titulo if self.motivo_id else self.categoria
        return f"{self.codigo}{maq} - {titulo} ({self.area})"

    class Meta:
        verbose_name = "Paro de Maquinaria"
        verbose_name_plural = "Paros de Maquinaria"
        ordering = ['-fecha', '-id']
