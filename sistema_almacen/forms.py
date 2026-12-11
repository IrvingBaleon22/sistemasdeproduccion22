from django import forms # pyright: ignore[reportMissingModuleSource]
from django.contrib.auth.models import User, Group, Permission # pyright: ignore[reportMissingModuleSource]
from django.contrib.auth.password_validation import validate_password # pyright: ignore[reportMissingModuleSource]


class UserProfileForm(forms.ModelForm):
    """Formulario para editar el perfil del usuario que inició sesión."""
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre de usuario'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellido'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Correo electrónico'}),
        }
        labels = {'username': 'Usuario', 'first_name': 'Nombre', 'last_name': 'Apellido', 'email': 'Email'}


class AdminUserForm(forms.ModelForm):
    """Alta/edición integral de usuarios desde Administración de usuarios."""
    password1 = forms.CharField(
        label='Nueva contraseña', required=False, widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text='Déjala vacía al editar para conservar la contraseña actual.'
    )
    password2 = forms.CharField(
        label='Confirmar contraseña', required=False, widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    groups = forms.ModelMultipleChoiceField(
        label='Grupos / roles', queryset=Group.objects.all().order_by('name'), required=False,
        widget=forms.CheckboxSelectMultiple
    )
    user_permissions = forms.ModelMultipleChoiceField(
        label='Permisos individuales', queryset=Permission.objects.select_related('content_type').order_by(
            'content_type__app_label', 'content_type__model', 'codename'
        ), required=False, widget=forms.CheckboxSelectMultiple
    )

    class Meta:
        model = User
        fields = [
            'username', 'first_name', 'last_name', 'email',
            'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_staff': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_superuser': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'username': 'Usuario', 'first_name': 'Nombre', 'last_name': 'Apellido', 'email': 'Correo electrónico',
            'is_active': 'Usuario activo', 'is_staff': 'Acceso al panel administrativo de Django',
            'is_superuser': 'Administrador total (todos los permisos)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Para que el catálogo de permisos sea comprensible en pantalla, excluimos
        # permisos técnicos de ContentTypes/ sesiones/ logs que no representan módulos de negocio.
        self.fields['user_permissions'].queryset = Permission.objects.select_related('content_type').filter(
            content_type__app_label__in=[
                'pedidos_produccion', 'aprovisionamiento_materiales', 'programa_produccion',
                'paros_maquinaria', 'escrap', 'alta_productos_especificaciones', 'articulos_microsip',
                'clientes', 'maquinas', 'moldes', 'asistente_ia', 'informes_powerbi', 'sistema_almacen'
            ]
        ).order_by('content_type__app_label', 'content_type__model', 'codename')

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 or p2:
            if p1 != p2:
                self.add_error('password2', 'Las contraseñas no coinciden.')
            else:
                try:
                    validate_password(p1, self.instance)
                except forms.ValidationError as exc:
                    self.add_error('password1', exc)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get('password1')
        if password:
            user.set_password(password)
        if commit:
            user.save()
            self.save_m2m()
        return user
