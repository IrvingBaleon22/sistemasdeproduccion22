from django import forms # pyright: ignore[reportMissingModuleSource]
from .models import PedidoProduccion
from clientes.models import Cliente
from maquinas.models import Maquina
from articulos_microsip.models import ArticuloMicrosip


class PedidoProduccionForm(forms.ModelForm):
    # La Clave PT se captura como texto (no como un selector por ID).
    # El clean_clave_pt resuelve la clave contra el catálogo maestro.
    clave_pt = forms.CharField(
        required=True,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control text-uppercase',
            'id': 'id_clave_pt',
            'placeholder': 'Escriba la Clave PT (ej. AL060241020)',
            'autocomplete': 'off',
            'list': 'claves_pt_lista',
        }),
        label='Clave PT'
    )

    # Campo adicional para mostrar la descripción del artículo (solo lectura)
    descripcion_articulo = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'readonly': 'readonly',
            'placeholder': 'Descripción del artículo'
        }),
        label='Descripción del Artículo'
    )

    class Meta:
        model = PedidoProduccion
        fields = [
            'tipo_documento', 'clave_pt', 'cantidad_requerida', 'notas', 'pedido', 'odf', 'lote',
            'fecha_solicitud', 'fecha_requerida', 'dias', 'cliente',
            'ciclo', 'cavidad', 'peso', 'tiempo_soplado', 'tipo_maquina', 'maquina_asignada',
            'especificacion'
        ]
        widgets = {
            'tipo_documento': forms.Select(attrs={'class': 'form-select', 'id': 'id_tipo_documento'}),
            'cantidad_requerida': forms.NumberInput(attrs={'class': 'form-control'}),
            'notas': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'pedido': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el número de pedido',
            }),
            'odf': forms.TextInput(attrs={
                'class': 'form-control bg-light',
                'placeholder': 'Automático',
                'readonly': 'readonly',
                'tabindex': '-1',
            }),
            'lote': forms.TextInput(attrs={
                'class': 'form-control bg-light',
                'placeholder': 'Automático',
                'readonly': 'readonly',
                'tabindex': '-1',
            }),
            'fecha_solicitud': forms.DateInput(attrs={
                'class': 'form-control', 'type': 'date', 'id': 'id_fecha_solicitud'
            }),
            'fecha_requerida': forms.DateInput(attrs={
                'class': 'form-control', 'type': 'date', 'id': 'id_fecha_requerida'
            }),
            'dias': forms.NumberInput(attrs={
                'class': 'form-control', 'readonly': 'readonly', 'id': 'id_dias'
            }),
            'cliente': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_cliente',
                'aria-label': 'Seleccionar cliente',
            }),
            'ciclo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'cavidad': forms.NumberInput(attrs={'class': 'form-control'}),
            'peso': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'tiempo_soplado': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'readonly': 'readonly', 'id': 'id_tiempo_soplado'}),
            'tipo_maquina': forms.TextInput(attrs={'class': 'form-control'}),
            'maquina_asignada': forms.HiddenInput(attrs={'id': 'id_maquina_asignada'}),
            'especificacion': forms.HiddenInput(attrs={'id': 'id_especificacion'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # SOLO las claves PT del catálogo maestro proporcionado, es decir,
        # artículos que ya tienen cliente asignado.
        articulos_pt = (
            ArticuloMicrosip.objects
            .filter(cliente__isnull=False)
            .select_related('cliente')
            .order_by('clave')
        )
        # El catálogo se expone al template para sugerencias de escritura,
        # pero el dato enviado al servidor sigue siendo una clave alfanumérica.
        self.articulos_pt = articulos_pt
        self.fields['cliente'].queryset = Cliente.objects.all()
        self.fields['maquina_asignada'].queryset = Maquina.objects.all()

        self.fields['especificacion'].required = False
        self.fields['tipo_documento'].required = True
        self.fields['pedido'].required = False
        self.fields['odf'].required = False
        self.fields['lote'].required = False
        self.fields['dias'].required = False
        self.fields['cliente'].required = True
        self.fields['clave_pt'].label = 'Clave PT'
        self.fields['cliente'].label = 'Cliente'
        self.fields['cliente'].help_text = 'Seleccione el cliente de la lista. Al elegir una Clave PT se propondrá automáticamente su cliente asociado, pero puede cambiarlo.'

        # Si se está editando, conserva los valores generados.
        if self.instance and self.instance.pk:
            self.initial['pedido'] = self.instance.pedido
            self.initial['odf'] = self.instance.odf
            self.initial['lote'] = self.instance.lote
            self.initial['cliente'] = self.instance.cliente_id
            self.initial['clave_pt'] = self.instance.clave_pt.clave if self.instance.clave_pt else ''

        # Cuando llega una captura nueva, propone el cliente asociado a la
        # clave escrita. El cliente sigue siendo editable en su propio campo.
        clave_escrita = (self.data.get('clave_pt') or '').strip() if self.is_bound else ''
        if clave_escrita:
            articulo = ArticuloMicrosip.objects.filter(
                cliente__isnull=False, clave__iexact=clave_escrita
            ).select_related('cliente').first()
            if articulo:
                self.initial['cliente'] = articulo.cliente_id

    def clean_clave_pt(self):
        clave = (self.cleaned_data.get('clave_pt') or '').strip()
        if not clave:
            raise forms.ValidationError('Escriba la Clave PT.')
        articulo = (
            ArticuloMicrosip.objects
            .filter(cliente__isnull=False, clave__iexact=clave)
            .select_related('cliente')
            .first()
        )
        if articulo is None:
            raise forms.ValidationError(
                f'La Clave PT "{clave}" no existe en el catálogo de artículos PT.'
            )
        return articulo

    def clean(self):
        cleaned_data = super().clean()
        articulo = cleaned_data.get('clave_pt')
        if not articulo:
            return cleaned_data

        # La Clave PT propone un cliente asociado, pero el usuario puede
        # seleccionar libremente otro cliente desde la lista desplegable.
        cliente = cleaned_data.get('cliente')
        if not cliente:
            self.add_error('cliente', 'Seleccione un cliente de la lista.')
            return cleaned_data

        # La máquina seleccionada determina los datos técnicos de la PT.
        # La interfaz los llena por AJAX, pero también los resolvemos en el
        # servidor para que nunca se guarden valores inconsistentes.
        maquina = cleaned_data.get('maquina_asignada')
        if articulo and maquina:
            from alta_productos_especificaciones.services import listar_especificaciones_pt
            candidatas = listar_especificaciones_pt(articulo.clave, maquina)

            # Si el usuario eligió una de las especificaciones de esa máquina se
            # respeta; si no es válida para el PT/máquina se usa la primera.
            elegida = cleaned_data.get('especificacion')
            if elegida is None or elegida.pk not in {c.pk for c in candidatas}:
                elegida = candidatas[0] if candidatas else None
            cleaned_data['especificacion'] = elegida

            if elegida is not None:
                cleaned_data['ciclo'] = elegida.ciclo
                cleaned_data['cavidad'] = elegida.cavidades
                cleaned_data['peso'] = elegida.peso
                cleaned_data['tiempo_soplado'] = elegida.tiempo_soplado
                cleaned_data['tipo_maquina'] = maquina.nombre
        else:
            cleaned_data['especificacion'] = None

        return cleaned_data
