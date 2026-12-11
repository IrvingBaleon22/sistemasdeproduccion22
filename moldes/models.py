from django.db import models # pyright: ignore[reportMissingModuleSource]


class Molde(models.Model):
    """Catálogo maestro de moldes.

    Los valores iniciales provienen de la lista maestra proporcionada para el
    módulo Moldes. Las cantidades representan ENTRADAS, SALIDAS y EXISTENCIA
    del archivo fuente.
    """
    clave = models.CharField(max_length=100, unique=True, verbose_name='Clave')
    familia = models.CharField(max_length=100, blank=True, verbose_name='Familia')
    unidad_medida = models.CharField(max_length=50, blank=True, verbose_name='UM')
    descripcion = models.CharField(max_length=500, blank=True, verbose_name='Descripción')
    entradas = models.IntegerField(default=0, verbose_name='Entradas')
    salidas = models.IntegerField(default=0, verbose_name='Salidas')
    existencia = models.IntegerField(default=0, verbose_name='Existencia')
    ubicacion = models.CharField(max_length=200, blank=True, verbose_name='Ubicación')
    status = models.CharField(max_length=50, blank=True, verbose_name='Status')
    observaciones = models.TextField(blank=True, verbose_name='Observaciones')
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['familia', 'clave']
        verbose_name = 'Molde'
        verbose_name_plural = 'Moldes'

    def __str__(self):
        return f'{self.clave} - {self.familia}'

    @property
    def disponible(self):
        return self.existencia > 0
