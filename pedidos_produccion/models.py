import re

from django.db import models, transaction # pyright: ignore[reportMissingModuleSource]
from django.conf import settings # pyright: ignore[reportMissingModuleSource]
from django.utils import timezone # pyright: ignore[reportMissingModuleSource]
from clientes.models import Cliente

from maquinas.models import Maquina
from articulos_microsip.models import ArticuloMicrosip

class PedidoProduccion(models.Model):
    TIPOS_DOCUMENTO = [
        ('odf', 'ODF'),
        ('muestras', 'Muestras'),
    ]

    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('en_progreso', 'En Progreso'),
        ('completado', 'Completado'),
    ]

    # Número de folio interno consecutivo. Es la base para generar el ODF y
    # el LOTE automáticamente, para que ambos queden ligados entre sí (igual
    # que en el formato físico de la planta, donde el ODF y el LOTE comparten
    # el mismo número consecutivo).
    tipo_documento = models.CharField(
        max_length=20,
        choices=TIPOS_DOCUMENTO,
        default='odf',
        db_index=True,
        help_text='Tipo de folio: ODF o Muestras'
    )

    folio = models.IntegerField(
        unique=False,
        null=True,
        blank=True,
        help_text="Folio consecutivo interno usado para generar ODF y Lote automáticamente"
    )

    pedido = models.CharField(max_length=20, unique=True, blank=True)
    odf = models.CharField(max_length=20, blank=True)
    lote = models.CharField(max_length=20, blank=True)
    fecha_solicitud = models.DateField(default=timezone.now)

    fecha_requerida = models.DateField()
    dias = models.IntegerField(blank=True, null=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    clave_pt = models.ForeignKey(ArticuloMicrosip, on_delete=models.CASCADE)
    cantidad_requerida = models.IntegerField()
    notas = models.TextField(blank=True)
    ciclo = models.FloatField()
    cavidad = models.IntegerField()
    peso = models.FloatField()
    tiempo_soplado = models.FloatField(default=0, verbose_name='Tiempo de Soplo')
    tipo_maquina = models.CharField(max_length=50)
    maquina_asignada = models.ForeignKey(Maquina, on_delete=models.SET_NULL, null=True, blank=True)
    # Especificación técnica elegida para la máquina (puede haber varias por máquina).
    especificacion = models.ForeignKey(
        'alta_productos_especificaciones.EspecificacionPT',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='pedidos', verbose_name='Especificación elegida',
    )
    fecha_capturada = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='pedidos_produccion_creados', verbose_name='Creado por')
    fecha_emision = models.DateField(blank=True, null=True)
    cantidad_producida = models.IntegerField(default=0)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')

    # Prefijo usado para construir el número de ODF/pedido a partir del
    # folio. Se calibró con los folios físicos reales de la planta
    # (ej. "BB24374"), donde el número de 5 dígitos después de "BB" es el
    # mismo que aparece al final del LOTE.
    PREFIJO_PEDIDO_ODF = "BB"
    PREFIJO_PEDIDO_MUESTRAS = "M"
    DIGITOS_FOLIO = 5

    @classmethod
    def _siguiente_folio(cls, tipo_documento=None):
        """
        Obtiene el siguiente folio consecutivo independiente por tipo.

        ODF y Muestras manejan sus propias series y ambas comienzan en 1:
        - ODF: BB00001, BB00002, BB00003...
        - Muestras: M00001, M00002, M00003...
        """
        tipo_documento = tipo_documento or 'odf'
        maximo = 0

        ultimo_folio = (
            cls.objects
            .filter(tipo_documento=tipo_documento, folio__isnull=False)
            .order_by('-folio')
            .first()
        )
        if ultimo_folio:
            maximo = max(maximo, ultimo_folio.folio)

        # Recuperar folios históricos únicamente de la misma serie.
        prefijo = (
            cls.PREFIJO_PEDIDO_MUESTRAS
            if tipo_documento == 'muestras'
            else cls.PREFIJO_PEDIDO_ODF
        )
        patron = re.compile(r'^' + re.escape(prefijo) + r'(\d+)$', re.IGNORECASE)
        for valor in cls.objects.filter(tipo_documento=tipo_documento).exclude(pedido='').values_list('pedido', flat=True):
            m = patron.match(valor or '')
            if m:
                maximo = max(maximo, int(m.group(1)))

        return maximo + 1

    def _obtener_molde_especificacion(self):
        """
        Busca el molde/herramienta capturado en las especificaciones del
        producto terminado (EspecificacionPT) asociado a la clave del
        pedido, para poder auto-completar el campo ODF con ese dato cuando
        no se indique manualmente.
        """
        if not self.clave_pt_id:
            return ''
        try:
            from alta_productos_especificaciones.models import EspecificacionPT
            from django.db.models import Q # pyright: ignore[reportMissingModuleSource]
            from alta_productos_especificaciones.services import obtener_especificacion_pedido
            esp = obtener_especificacion_pedido(self)
            return esp.molde if esp and esp.molde else ''
        except Exception:
            return ''

    def save(self, *args, **kwargs):
        with transaction.atomic():
            # El cliente se captura desde la lista desplegable del pedido.
            # La Clave PT puede proponerlo en la interfaz, pero no se fuerza
            # en el modelo para permitir que el usuario seleccione otro cliente.

            # El folio es la base de la numeración automática. Solo se
            # genera una vez, al crear el registro; nunca se recalcula.
            if not self.folio:
                self.folio = self._siguiente_folio(self.tipo_documento)

            # Folio visible automático según el tipo de documento.
            # ODF conserva la nomenclatura histórica BB#####; Muestras usa M#####.
            if not self.pedido:
                prefijo = (
                    self.PREFIJO_PEDIDO_MUESTRAS
                    if self.tipo_documento == 'muestras'
                    else self.PREFIJO_PEDIDO_ODF
                )
                self.pedido = f"{prefijo}{self.folio:0{self.DIGITOS_FOLIO}d}"

            # ODF: consecutivo independiente y automático. El formato físico
            # es T-####/AA; la primera ODF es T-0001/26, luego T-0002/26, etc.
            # No se captura manualmente y las ODF existentes se conservan.
            if not self.odf and self.tipo_documento == 'odf':
                self.odf = f"T-{self.folio:04d}/{(self.fecha_solicitud or timezone.now().date()).strftime('%y')}"

            # LOTE automático = AAMMDD (fecha de creación de la ODF)
            #                 + NÚMERO DE ODF (consecutivo, mín. 2 dígitos)
            #                 + NÚMERO DE PEDIDO (5 dígitos).
            #
            # Ejemplo: fecha 30/09/2026, ODF T-0001/26 (consecutivo 01),
            # pedido BB23697  =>  2609300123697
            #
            # Se genera una sola vez; los lotes existentes no se modifican.
            if not self.lote:
                fecha_lote = self.fecha_solicitud or timezone.now().date()

                # Número de ODF: consecutivo del folio (T-0001/26 -> 01).
                numero_odf = ''
                if self.odf:
                    m_odf = re.match(r'^\s*[A-Za-z]*-?\s*(\d+)', self.odf)
                    if m_odf:
                        numero_odf = str(int(m_odf.group(1)))
                if not numero_odf:
                    numero_odf = str(self.folio or 0)
                numero_odf = numero_odf.zfill(2)

                # Referencia numérica del pedido: BB23697 -> 23697.
                referencia_pedido = re.sub(r'\D', '', self.pedido or '')
                if not referencia_pedido:
                    referencia_pedido = str(self.folio or 0)
                referencia_pedido = referencia_pedido[-self.DIGITOS_FOLIO:].zfill(self.DIGITOS_FOLIO)

                self.lote = (
                    f"{fecha_lote.strftime('%y%m%d')}"
                    f"{numero_odf}"
                    f"{referencia_pedido}"
                )

            if self.fecha_solicitud and self.fecha_requerida:
                self.dias = (self.fecha_requerida - self.fecha_solicitud).days

            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_tipo_documento_display()} {self.pedido} - {self.clave_pt.descripcion}"


class ODFHistorialCambio(models.Model):
    """Auditoría de cambios realizados a los datos de una ODF."""
    pedido = models.ForeignKey(PedidoProduccion, on_delete=models.CASCADE, related_name='historial_cambios')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    fecha = models.DateTimeField(default=timezone.now)
    cambios = models.JSONField(default=dict)
    motivo = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Cambio de ODF'
        verbose_name_plural = 'Historial de cambios ODF'

    def __str__(self):
        return f"Cambio ODF {self.pedido_id} - {self.fecha:%Y-%m-%d %H:%M}"
