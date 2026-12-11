from django.db import models # pyright: ignore[reportMissingModuleSource]
from clientes.models import Cliente

class ArticuloMicrosip(models.Model):
    UNIDAD_MEDIDA_CHOICES = [
        ('Kgs', 'Kilogramos'),
        ('Pza', 'Pieza'),
        ('Jgo', 'Juego'),
    ]
    
    GRUPO_CHOICES = [
        ('resina_virgen', 'Resina Virgen'),
        ('resina_molida', 'Resina Molida'),
        ('bolsa_recuperada', 'Bolsa Recuperada'),
        ('pigmento', 'Pigmento'),
        ('master', 'Master'),
        ('bolsa', 'Bolsa'),
        ('corrugado', 'Corrugado'),
        ('refacciones', 'Refacciones'),
        ('componente', 'Componente'),
    ]
    
    PRIORIDAD_CHOICES = [
        (1, '1 - Alta'),
        (2, '2 - Media'),
        (3, '3 - Baja'),
    ]
    
    clave = models.CharField(max_length=50, unique=True, verbose_name="Clave Microsip")
    descripcion = models.CharField(max_length=200, verbose_name="Descripción Microsip")
    unidad_medida = models.CharField(
        max_length=10,
        choices=UNIDAD_MEDIDA_CHOICES,
        default='Pza',
        verbose_name="Unidad de Medida"
    )
    grupo = models.CharField(
        max_length=20,
        choices=GRUPO_CHOICES,
        default='componente',
        verbose_name="Grupo"
    )
    peso_cantidad_pieza = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        verbose_name="Peso/Cantidad x Pieza"
    )
    stock = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        verbose_name="Stock"
    )
    prioridad = models.IntegerField(
        choices=PRIORIDAD_CHOICES,
        default=3,
        verbose_name="Prioridad"
    )
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='articulos_pt',
        verbose_name='Cliente asignado'
    )

    def __str__(self):
        return f"{self.clave} - {self.descripcion}"

    class Meta:
        verbose_name = "Artículo Microsip"
        verbose_name_plural = "Artículos Microsip"
        ordering = ['clave']
