from django import forms
from django.forms import ModelForm, Select, NumberInput, DateInput, TextInput, Textarea, SelectDateWidget
from .models import ProgramacionProduccion
from pedidos_produccion.models import PedidoProduccion
from maquinas.models import Maquina
from clientes.models import Cliente

class ProgramacionProduccionForm(ModelForm):
    class Meta:
        model = ProgramacionProduccion
        fields = [
            'pedido', 'maquina', 'odp_bb', 'cavidades', 'ciclo_segundos',
            'cantidad_ordenada', 'cantidad_producida', 'fecha_pedido_recibo',
            'fecha_requerido', 'fecha_inicio', 'fecha_termino', 'estado', 'operador_asignado', 'notas'
        ]
        widgets = {
            'pedido': Select(attrs={'class': 'form-select'}),
            'maquina': Select(attrs={'class': 'form-select'}),
            'odp_bb': TextInput(attrs={'class': 'form-control', 'placeholder': 'BB23891'}),
            'cavidades': NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'ciclo_segundos': NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '19.00'}),
            'cantidad_ordenada': NumberInput(attrs={'class': 'form-control'}),
            'cantidad_producida': NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'fecha_pedido_recibo': DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_requerido': DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_inicio': DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_termino': DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'estado': Select(attrs={'class': 'form-select'}),
            'operador_asignado': TextInput(attrs={'class': 'form-control', 'list': 'listaOperadoresProg', 'maxlength': 100, 'autocomplete': 'off', 'placeholder': 'Nombre del operador en la máquina'}),
            'notas': Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
        labels = {
            'pedido': 'Identificación de orden (ODF)',
            'maquina': 'Máquina *',
            'odp_bb': 'ODP (BB) *',
            'cavidades': 'No. cavidades *',
            'ciclo_segundos': 'Ciclo (seg)',
            'cantidad_ordenada': 'Cantidad ordenada *',
            'cantidad_producida': 'Cantidad producida',
            'fecha_pedido_recibo': 'Fecha de pedido (recibo)',
            'fecha_requerido': 'Fecha requerida *',
            'fecha_inicio': 'Inicio de producción',
            'fecha_termino': 'Término de producción',
            'estado': 'Status',
            'operador_asignado': 'Operador en máquina',
            'notas': 'Observaciones',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pedido'].queryset = PedidoProduccion.objects.all()  # Allow all for edit
        self.fields['maquina'].queryset = Maquina.objects.all()
        self.fields['pedido'].empty_label = 'Seleccionar...'
        self.fields['maquina'].empty_label = 'Seleccionar...'
