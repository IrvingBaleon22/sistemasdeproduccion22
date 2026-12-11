from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import UpdateView
from django.urls import reverse_lazy
from django.contrib import messages
from .forms import UserProfileForm, AdminUserForm

class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """
    Vista para actualizar el perfil del usuario logueado.
    """
    form_class = UserProfileForm
    template_name = 'registration/profile_edit.html'
    
    def get_object(self, queryset=None):
        # Retorna el usuario logueado
        return self.request.user
    
    def get_success_url(self):
        return reverse_lazy('home')
    
    def form_valid(self, form):
        messages.success(self.request, 'Perfil actualizado correctamente.')
        return super().form_valid(form)


from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import user_passes_test


def _admin_only(user):
    # La gestión de cuentas y permisos queda reservada al superadministrador.
    return user.is_authenticated and user.is_superuser


@user_passes_test(_admin_only, login_url='/accounts/login/')
def usuarios(request):
    User = get_user_model()
    form = AdminUserForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, f'Usuario {user.username} creado correctamente.')
        return redirect('usuarios')
    return render(request, 'registration/usuarios.html', {
        'form': form,
        'usuarios': User.objects.all().order_by('username'),
        'modo': 'crear',
    })


@user_passes_test(_admin_only, login_url='/accounts/login/')
def usuario_editar(request, user_id):
    User = get_user_model()
    target = get_object_or_404(User, pk=user_id)
    form = AdminUserForm(request.POST or None, instance=target)
    if request.method == 'POST' and form.is_valid():
        # Nunca permitimos que el administrador se quite a sí mismo el privilegio
        # de superusuario por accidente desde esta pantalla.
        if target.pk == request.user.pk:
            form.instance.is_superuser = True
            form.instance.is_active = True
        form.save()
        messages.success(request, f'Usuario {target.username} actualizado correctamente.')
        return redirect('usuarios')
    return render(request, 'registration/usuario_editar.html', {
        'form': form, 'usuario_obj': target,
    })


@user_passes_test(_admin_only, login_url='/accounts/login/')
def usuario_toggle(request, user_id):
    User = get_user_model()
    if request.method == 'POST':
        target = get_object_or_404(User, pk=user_id)
        if target.pk == request.user.pk:
            messages.warning(request, 'No puedes desactivar tu propio usuario.')
        elif target.is_superuser:
            messages.warning(request, 'El usuario superadministrador no puede desactivarse desde este módulo.')
        else:
            target.is_active = not target.is_active
            target.save(update_fields=['is_active'])
            messages.success(request, f'Usuario {target.username}: ' + ('activo' if target.is_active else 'inactivo') + '.')
    return redirect('usuarios')
