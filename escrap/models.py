from django.db import models
from django.utils import timezone
from maquinas.models import Maquina
from pedidos_produccion.models import PedidoProduccion

class CodigoScrap(models.Model):
    """Catálogo de códigos de scrap (defectos) por categoría: Envase, Tapa u Otro."""
    CATEGORIAS = [
        ('Envase', 'Envase'),
        ('Tapa', 'Tapa'),
        ('Otro', 'Otro'),
    ]

    codigo = models.CharField(max_length=20, verbose_name='Código')
    descripcion = models.CharField(max_length=200, verbose_name='Descripción')
    categoria = models.CharField(max_length=10, choices=CATEGORIAS, default='Envase', verbose_name='Categoría')

    class Meta:
        ordering = ['categoria', 'id']
        unique_together = [('categoria', 'codigo')]
        verbose_name = 'Código de scrap'
        verbose_name_plural = 'Códigos de scrap'

    def __str__(self):
        return f"{self.codigo} - {self.descripcion} ({self.categoria})"


class Escrap(models.Model):
    codigo = models.CharField(max_length=50, verbose_name='Código')
    codigo_catalogo = models.ForeignKey(
        CodigoScrap, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='escraps', verbose_name='Código del catálogo'
    )
    categoria = models.CharField(max_length=100, verbose_name='Categoría')
    cantidad_scrap = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Cantidad Scrap (kg)')
    maquina = models.ForeignKey(Maquina, on_delete=models.SET_NULL, null=True, blank=True, related_name='escraps', verbose_name='Máquina')
    pedido_produccion = models.ForeignKey(
        PedidoProduccion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='escraps',
        verbose_name='ODF de origen',
        help_text='Orden de producción (ODF) donde se generó el scrap.'
    )
    programacion = models.ForeignKey(
        'programa_produccion.ProgramacionProduccion',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='escraps', verbose_name='Programación de producción',
    )
    turno = models.CharField(max_length=10, blank=True, verbose_name='Turno')
    fecha = models.DateField(default=timezone.now, verbose_name='Fecha')
    notas = models.TextField(blank=True, verbose_name='Notas')
    
    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Escrap'
        verbose_name_plural = 'Escraps'
    
    def __str__(self):
        odf = self.pedido_produccion.odf if self.pedido_produccion else 'Sin ODF'
        return f"{self.codigo} - {self.categoria} ({self.cantidad_scrap}kg) - {odf}"

