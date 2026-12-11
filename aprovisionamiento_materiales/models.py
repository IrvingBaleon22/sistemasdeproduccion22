from django.db import models
from django.utils import timezone
from pedidos_produccion.models import PedidoProduccion
from articulos_microsip.models import ArticuloMicrosip


class AprovisionamientoMateriales(models.Model):
    """
    Modelo principal para gestionar el aprovisionamiento de materiales
    """
    ESTADO_CHOICES = [
        ('borrador', 'Borrador'),
        ('completo', 'Completo'),
        ('enviado', 'Enviado'),
        ('cancelado', 'Cancelado'),
    ]

    pedido = models.ForeignKey(
        PedidoProduccion, 
        on_delete=models.CASCADE, 
        related_name='aprovisionamientos',
        null=True, 
        blank=True,
        help_text="Pedido de producción asociado"
    )
    
    # Información del artículo/producto
    articulo = models.ForeignKey(
        ArticuloMicrosip,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="Artículo Microsip seleccionado"
    )
    
    # Cantidades
    cantidad_produccion = models.IntegerField(
        default=0,
        help_text="Cantidad a producir (piezas)"
    )
    kilos_requeridos = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        default=0,
        help_text="Kilos requeridos totales"
    )
    
    # Porcentajes de materiales
    porcentaje_material_1 = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0,
        help_text="Porcentaje material 1"
    )
    porcentaje_material_2 = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0,
        help_text="Porcentaje material 2"
    )
    
    # Estado
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='borrador'
    )
    completo = models.BooleanField(default=False)
    
    # Tiempos
    tiempo_mezclado = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0,
        help_text="Tiempo de mezclado (minutos)"
    )
    
    # Observaciones
    observaciones_molino = models.TextField(
        blank=True,
        help_text="Observaciones para molino"
    )
    observaciones_pedido = models.TextField(
        blank=True,
        help_text="Observaciones del pedido"
    )

    # Datos editables exclusivos del formato ODF. Se guardan como captura
    # independiente para no alterar el catálogo técnico ni los pedidos históricos.
    datos_odf = models.JSONField(default=dict, blank=True, help_text='Datos personalizados del requerimiento ODF')
    
    # Fechas
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    año = models.IntegerField(default=timezone.now().year)

    class Meta:
        verbose_name = "Aprovisionamiento de Materiales"
        verbose_name_plural = "Aprovisionamientos de Materiales"
        ordering = ['-fecha_creacion']

    def __str__(self):
        if self.pedido:
            return f"Aprovisionamiento - Pedido {self.pedido.pedido}"
        if self.articulo:
            return f"Aprovisionamiento - {self.articulo.clave}"
        return f"Aprovisionamiento #{self.id}"


class MaterialAprovisionado(models.Model):
    """
    Materiales aprovisionados para cada aprovisionamiento
    """
    aprovisionamiento = models.ForeignKey(
        AprovisionamientoMateriales,
        on_delete=models.CASCADE,
        related_name='materiales'
    )
    
    articulo = models.ForeignKey(
        ArticuloMicrosip,
        on_delete=models.CASCADE,
        help_text="Artículo/Material Microsip"
    )
    
    porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Porcentaje del material"
    )
    
    cantidad_requerida = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0,
        help_text="Cantidad requerida en KG"
    )
    
    cantidad_aprovisonada = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0,
        help_text="Cantidad aprovisionada en KG"
    )
    
    # Información de lote
    numero_lote = models.CharField(
        max_length=255,
        blank=True,
        help_text="Número de lote (o lotes separados por coma)"
    )
    
    fecha_caducidad = models.DateField(
        null=True,
        blank=True,
        help_text="Fecha de caducidad"
    )
    
    class Meta:
        verbose_name = "Material Aprovisionado"
        verbose_name_plural = "Materiales Aprovisionados"

    def __str__(self):
        return f"{self.articulo.clave} - {self.porcentaje}%"


class MaterialLoteAsignado(models.Model):
    """Lotes (uno o varios) que se usan para surtir un mismo material.

    Un MaterialAprovisionado puede repartirse entre varios lotes distintos del
    mismo artículo (ej. 300 kg del lote A + 200 kg del lote B). Se guarda desde
    el borrador para que la asignación no se pierda antes de marcar Completo.
    """
    material = models.ForeignKey(
        MaterialAprovisionado,
        on_delete=models.CASCADE,
        related_name='lotes_asignados'
    )
    numero_lote = models.CharField(max_length=100, help_text="Número de lote")
    lote = models.ForeignKey('LoteExistencia', on_delete=models.SET_NULL, null=True, blank=True, related_name='asignaciones_material')
    cantidad = models.DecimalField(max_digits=14, decimal_places=3, default=0, help_text="Cantidad tomada de este lote")

    class Meta:
        verbose_name = "Lote asignado a material"
        verbose_name_plural = "Lotes asignados a materiales"
        ordering = ['id']

    def __str__(self):
        return f"{self.numero_lote}: {self.cantidad}"


class LogAprovisionamiento(models.Model):
    """
    Log de movimientos del módulo de aprovisionamiento
    """
    ACCION_CHOICES = [
        ('crear', 'Crear'),
        ('actualizar', 'Actualizar'),
        ('enviar', 'Enviar'),
        ('cancelar', 'Cancelar'),
        ('liberar', 'Liberar ODF'),
        ('devolver', 'Devolver materiales'),
    ]

    aprovisionamiento = models.ForeignKey(
        AprovisionamientoMateriales,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    
    accion = models.CharField(
        max_length=20,
        choices=ACCION_CHOICES
    )
    
    descripcion = models.TextField()
    
    usuario = models.CharField(
        max_length=100,
        blank=True
    )
    
    fecha = models.DateTimeField(
        default=timezone.now
    )

    class Meta:
        verbose_name = "Log de Aprovisionamiento"
        verbose_name_plural = "Logs de Aprovisionamiento"
        ordering = ['-fecha']

    def __str__(self):
        return f"{self.accion} - {self.fecha}"



class LoteExistencia(models.Model):
    """Existencia física por lote para aplicar PEPS de forma persistente."""
    articulo = models.ForeignKey(ArticuloMicrosip, on_delete=models.CASCADE, related_name='lotes_existencia')
    numero_lote = models.CharField(max_length=100, verbose_name='Lote')
    fecha_caducidad = models.DateField(null=True, blank=True, verbose_name='Caducidad')
    existencia = models.DecimalField(max_digits=14, decimal_places=3, default=0, verbose_name='Existencia')
    almacen = models.CharField(max_length=150, blank=True, verbose_name='Almacén')
    fecha_ingreso = models.DateTimeField(default=timezone.now, verbose_name='Fecha de ingreso')

    class Meta:
        ordering = ['fecha_ingreso', 'id']
        verbose_name = 'Lote de Existencia'
        verbose_name_plural = 'Lotes de Existencias'

    def __str__(self):
        return f"{self.articulo.clave} - {self.numero_lote} ({self.existencia})"


class ConsumoLote(models.Model):
    """Detalle de qué cantidad salió de cada lote durante un aprovisionamiento."""
    material = models.ForeignKey(MaterialAprovisionado, on_delete=models.CASCADE, related_name='consumos_lotes')
    lote = models.ForeignKey(LoteExistencia, on_delete=models.PROTECT, related_name='consumos')
    cantidad = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='Cantidad consumida')
    fecha = models.DateTimeField(default=timezone.now)
    # Debe corresponder con la migración 0011_consumolote_revertido.
    # El registro se conserva para auditoría; revertido=True indica que su
    # cantidad ya fue restituida al lote y no debe contarse como consumo activo.
    revertido = models.BooleanField(default=False, db_index=True, verbose_name='Movimiento revertido')

    class Meta:
        ordering = ['fecha', 'id']
        verbose_name = 'Consumo de Lote'
        verbose_name_plural = 'Consumos de Lotes'


class RequerimientoMaterialPT(models.Model):
    """BOM/lista de materiales requerida para un PT y cliente.

    Fuente: Integración EEP.xlsx, hoja BD_Plantilla. Se conserva el tipo de
    material y los datos de apoyo del Excel para que al seleccionar PT +
    Pedido el aprovisionamiento muestre exactamente los artículos asociados.
    """
    clave_pt = models.ForeignKey(
        ArticuloMicrosip,
        on_delete=models.CASCADE,
        related_name='requerimientos_materiales',
        verbose_name='Clave PT',
    )
    cliente = models.ForeignKey(
        'clientes.Cliente',
        on_delete=models.CASCADE,
        related_name='requerimientos_materiales_pt',
        verbose_name='Cliente',
    )
    cliente_nombre_fuente = models.CharField(max_length=150, blank=True, verbose_name='Cliente según Excel')
    material_tipo = models.CharField(max_length=80, blank=True, verbose_name='Tipo de material')
    clave_material = models.ForeignKey(
        ArticuloMicrosip,
        on_delete=models.PROTECT,
        related_name='requerimientos_pt',
        verbose_name='Artículo requerido',
    )
    descripcion_material = models.CharField(max_length=250, blank=True, verbose_name='Descripción según Excel')
    opcion = models.CharField(max_length=80, blank=True, verbose_name='Opción')
    factor = models.CharField(max_length=80, blank=True, verbose_name='Factor')
    peso_envase_tapa = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True, verbose_name='Peso envase/tapa')
    porcentaje_resina = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True, verbose_name='Porcentaje de resina')
    peso_bolsa_kg = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True, verbose_name='Peso por bolsa (kg)')
    piezas_bolsa = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True, verbose_name='Piezas por bolsa')
    resina_nombre_tecnico = models.CharField(max_length=200, blank=True, verbose_name='Resina / nombre técnico')
    molido = models.CharField(max_length=200, blank=True, verbose_name='Molido')
    accesorios = models.CharField(max_length=500, blank=True, verbose_name='Accesorios')
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Material requerido por PT'
        verbose_name_plural = 'Materiales requeridos por PT'
        ordering = ['clave_pt__clave', 'cliente__nombre', 'material_tipo', 'id']

    def __str__(self):
        return f'{self.clave_pt.clave} - {self.clave_material.clave} - {self.material_tipo}'
