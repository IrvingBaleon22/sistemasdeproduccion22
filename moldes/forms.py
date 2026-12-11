from django import forms # pyright: ignore[reportMissingModuleSource]
from .models import Molde


class MoldeForm(forms.ModelForm):
    class Meta:
        model = Molde
        fields = [
            'clave', 'familia', 'unidad_medida', 'descripcion',
            'entradas', 'salidas', 'existencia', 'ubicacion',
            'status', 'observaciones',
        ]
        widgets = {
            'clave': forms.TextInput(attrs={'class': 'form-control'}),
            'familia': forms.TextInput(attrs={'class': 'form-control'}),
            'unidad_medida': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'entradas': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'salidas': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'existencia': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'ubicacion': forms.TextInput(attrs={'class': 'form-control'}),
            'status': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ACTIVO / INACTIVO / BAJA'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
        }

    def clean_clave(self):
        return self.cleaned_data['clave'].strip()
