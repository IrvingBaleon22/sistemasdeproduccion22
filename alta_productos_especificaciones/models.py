from django.db import models

class ProductoPT(models.Model):
    """Representación técnica de un artículo maestro de Microsip.

    La identidad comercial (clave, descripción y UM) se sincroniza desde
    articulos_microsip.ArticuloMicrosip; las especificaciones se capturan aquí.
    """
    UNIDAD_MEDIDA_CHOICES = [
        ('PZA', 'Pieza'),
        ('KGS', 'Kilogramos'),
        ('JGO', 'Juego'),
    ]
    
    clave = models.CharField(max_length=50, unique=True, verbose_name="Clave PT")
    descripcion = models.CharField(max_length=200, verbose_name="Descripción PT")
    unidad_medida = models.CharField(
        max_length=3,
        choices=UNIDAD_MEDIDA_CHOICES,
        default='PZA',
        verbose_name="Unidad de Medida"
    )
    
    def __str__(self):
        return f"{self.clave} - {self.descripcion}"
    
    class Meta:
        verbose_name = "Producto PT"
        verbose_name_plural = "Productos PT"
        ordering = ['clave']


class EspecificacionPT(models.Model):
    TIPO_MP_CHOICES = [
        ('PP', 'PP'),
        ('PE', 'PE'),
        ('PS', 'PS'),
        ('Otro', 'Otro'),
    ]
    
    producto_pt = models.ForeignKey(ProductoPT, on_delete=models.CASCADE, related_name='especificaciones')
    
    # Campos principales
    clave = models.CharField(max_length=50, verbose_name="Clave")
    descripcion = models.CharField(max_length=200, verbose_name="Descripción")
    um = models.CharField(max_length=10, verbose_name="UM", blank=True)
    maquina = models.CharField(max_length=50, verbose_name="Máquina", blank=True)
    color = models.CharField(max_length=50, verbose_name="Color", blank=True)
    peso_tolerancia = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Peso ±")
    
    # Materia Prima
    materia_prima = models.CharField(max_length=100, verbose_name="Materia Prima", blank=True)
    notas = models.TextField(verbose_name="Notas", blank=True)
    nombre_mp = models.CharField(max_length=100, verbose_name="Nombre MP", blank=True)
    piezas_empaque = models.IntegerField(default=0, verbose_name="Piezas Empaque")
    
    # Producción
    ciclo = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Ciclo")
    tipo_mp = models.CharField(max_length=10, choices=TIPO_MP_CHOICES, default='PP', verbose_name="Tipo MP")
    cavidades = models.IntegerField(default=0, verbose_name="Cavidades")
    
    # Pigmento
    pigmento_gr_x_kilo = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Pigmento Gr X Kilo")
    peso = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Peso")
    
    # Tiempos
    tiempo_mezclado = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Tiempo Mezclado")
    tiempo_soplado = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Tiempo Soplado")
    peso_pieza = models.DecimalField(max_digits=10, decimal_places=4, default=0, verbose_name="Peso Pieza")
    t_mezclado = models.CharField(max_length=50, blank=True, verbose_name="T. Mezclado")
    
    # Molde y Accesorios
    molde = models.CharField(max_length=100, verbose_name="Molde", blank=True)
    molde_catalogo = models.ForeignKey(
        'moldes.Molde', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='especificaciones', verbose_name='Molde del catálogo'
    )
    d_molino = models.CharField(max_length=100, verbose_name="D.Molino", blank=True)
    accesorios = models.CharField(max_length=200, verbose_name="Accesorios", blank=True)
    
    # Línea y Grupo
    linea = models.CharField(max_length=50, verbose_name="Línea", blank=True)
    grup = models.CharField(max_length=50, verbose_name="Grup", blank=True)
    
    # Estado
    estado = models.CharField(max_length=20, default='Activo', verbose_name="Estado")
    
    def __str__(self):
        return f"{self.clave} - {self.descripcion}"
    
    class Meta:
        verbose_name = "Especificación PT"
        verbose_name_plural = "Especificaciones PT"
        ordering = ['clave']
