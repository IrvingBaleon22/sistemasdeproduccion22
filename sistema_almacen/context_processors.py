# Contexto de permisos para menú y modo consulta.
from .access_control import MODULES, user_can_access_module, user_can_write_module


def module_access(request):
    user = getattr(request, 'user', None)
    return {
        'module_access': {
            app_label: user_can_access_module(user, app_label)
            for app_label in set(MODULES.values())
        },
        'module_write_access': {
            app_label: user_can_write_module(user, app_label)
            for app_label in set(MODULES.values())
        },
    }
