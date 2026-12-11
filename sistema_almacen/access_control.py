"""Control centralizado de acceso por módulo y nivel de operación.

Un usuario autenticado necesita permiso de consulta (view) o algún permiso
funcional de escritura para entrar a un módulo. Los métodos HTTP que cambian
datos (POST/PUT/PATCH/DELETE) quedan bloqueados cuando el usuario solo tiene
permisos de consulta.
"""
from django.contrib.auth import REDIRECT_FIELD_NAME # pyright: ignore[reportMissingModuleSource]
from django.contrib.auth.views import redirect_to_login # pyright: ignore[reportMissingModuleSource]
from django.core.exceptions import PermissionDenied # pyright: ignore[reportMissingModuleSource]


MODULES = {
    "/pedidos_produccion/": "pedidos_produccion",
    "/aprovisionamiento_materiales/": "aprovisionamiento_materiales",
    "/paros_maquinaria/": "paros_maquinaria",
    "/programa_produccion/": "programa_produccion",
    "/alta_productos_especificaciones/": "alta_productos_especificaciones",
    "/maquinas/": "maquinas",
    "/moldes/": "moldes",
    "/articulos_microsip/": "articulos_microsip",
    "/clientes/": "clientes",
    "/escrap/": "escrap",
    "/asistente/": "asistente_ia",
    "/informes_powerbi/": "informes_powerbi",
    "/reportes/": "informes_powerbi",
}

# Módulos sin modelos de negocio propios usan permisos personalizados.
CUSTOM_ACCESS_PERMISSIONS = {
    "informes_powerbi": "informes_powerbi.view_informes",
    "asistente_ia": "asistente_ia.view_asistente",
}

# El asistente recibe preguntas por POST, pero ese POST no modifica datos del
# sistema; por eso se considera una operación de consulta.
READ_ONLY_POST_MODULES = {"asistente_ia"}

WRITE_ACTIONS = {"add", "change", "delete"}
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _module_for_path(path):
    for prefix, app_label in MODULES.items():
        if path.startswith(prefix):
            return app_label
    return None


def _has_custom_permission(user, permission_name):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.has_perm(permission_name)


def user_can_access_module(user, app_label):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True

    custom_permission = CUSTOM_ACCESS_PERMISSIONS.get(app_label)
    if custom_permission and _has_custom_permission(user, custom_permission):
        return True

    # Para módulos con modelos: view permite consulta; add/change/delete
    # también permiten entrar porque son permisos funcionales del módulo.
    permissions = user.get_all_permissions()
    prefix = f"{app_label}."
    return any(
        perm.startswith(prefix) and (
            perm.split(".", 1)[1].startswith("view_")
            or perm.split(".", 1)[1].split("_", 1)[0] in WRITE_ACTIONS
        )
        for perm in permissions
    )


def user_can_write_module(user, app_label):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True

    permissions = user.get_all_permissions()
    prefix = f"{app_label}."
    return any(
        perm.startswith(prefix)
        and perm.split(".", 1)[1].split("_", 1)[0] in WRITE_ACTIONS
        for perm in permissions
    )


class ModuleAccessMiddleware:
    """Bloquea acceso al módulo y escritura cuando el perfil es de consulta."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info or request.path

        if path.startswith("/admin/"):
            if not request.user.is_authenticated:
                return redirect_to_login(path, login_url="/accounts/login/", redirect_field_name=REDIRECT_FIELD_NAME)
            if not request.user.is_superuser:
                raise PermissionDenied("El panel administrativo está reservado al administrador.")
            return self.get_response(request)

        app_label = _module_for_path(path)
        if app_label:
            if not request.user.is_authenticated:
                return redirect_to_login(path, login_url="/accounts/login/", redirect_field_name=REDIRECT_FIELD_NAME)

            if not user_can_access_module(request.user, app_label):
                raise PermissionDenied(
                    f"No tienes permisos para acceder al módulo '{app_label}'. "
                    "Solicita al administrador que te asigne el permiso correspondiente."
                )

            # Un perfil con solo view puede consultar, imprimir y exportar,
            # pero no puede alterar información aunque intente llamar la URL
            # directamente. Esto es la protección real en backend.
            if (
                request.method in UNSAFE_METHODS
                and app_label not in READ_ONLY_POST_MODULES
                and not user_can_write_module(request.user, app_label)
            ):
                raise PermissionDenied(
                    f"El usuario '{request.user.username}' tiene acceso de solo lectura al módulo '{app_label}'."
                )

        return self.get_response(request)
