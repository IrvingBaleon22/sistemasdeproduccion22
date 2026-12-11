"""Servicios para resolver la especificación técnica correcta de un PT."""


def _normaliza_maquina(valor):
    """Normaliza el nombre de máquina para comparar catálogos históricos."""
    return ''.join(ch for ch in (valor or '').casefold() if ch.isalnum())


def listar_especificaciones_pt(clave_pt, maquina=None):
    """Todas las especificaciones del PT que aplican a la máquina.

    Una misma máquina puede tener varias especificaciones para el mismo PT
    (por ejemplo distinto molde, ciclo o peso); el usuario elige cuál usar.
    Reglas: coincidencia exacta de nombre, luego normalizada (sin espacios ni
    símbolos). Si no hay coincidencia y el PT tiene una sola especificación,
    se usa como respaldo; si tiene varias, no se inventa el dato de otra máquina.
    Sin máquina se devuelven todas.
    """
    from django.db.models import Q
    from .models import EspecificacionPT

    clave = (clave_pt or '').strip()
    if not clave:
        return []

    specs = list(
        EspecificacionPT.objects.filter(
            Q(clave__iexact=clave) | Q(producto_pt__clave__iexact=clave)
        ).order_by('id')
    )
    if not specs or not maquina:
        return specs

    nombre = (getattr(maquina, 'nombre', None) or str(maquina)).strip()
    nombre_cf = nombre.casefold()
    exactas = [s for s in specs if (s.maquina or '').strip().casefold() == nombre_cf]
    if exactas:
        return exactas

    objetivo = _normaliza_maquina(nombre)
    normalizadas = [s for s in specs if _normaliza_maquina(s.maquina) == objetivo]
    if normalizadas:
        return normalizadas

    return specs if len(specs) == 1 else []


def obtener_especificacion_pt(clave_pt, maquina=None):
    """Primera especificación del PT para la máquina (o None)."""
    specs = listar_especificaciones_pt(clave_pt, maquina)
    return specs[0] if specs else None


def obtener_especificacion_pedido(pedido, clave_pt=None):
    """Especificación de un pedido: la que el usuario eligió, o la resuelta por máquina."""
    if pedido is not None and getattr(pedido, 'especificacion_id', None):
        return pedido.especificacion
    clave = clave_pt or (pedido.clave_pt.clave if pedido is not None and pedido.clave_pt_id else '')
    maquina = pedido.maquina_asignada if pedido is not None else None
    return obtener_especificacion_pt(clave, maquina)


def etiqueta_especificacion(spec):
    """Texto corto para distinguir varias especificaciones de una misma máquina."""
    partes = [
        spec.molde or 'Sin molde',
        f'Ciclo {float(spec.ciclo or 0):g}',
        f'{spec.cavidades or 0} cav.',
        f'{float(spec.peso or 0):g} g',
    ]
    if spec.color:
        partes.append(spec.color)
    if (spec.t_mezclado or '').strip():
        partes.append(f'Mezclado: {spec.t_mezclado.strip()}')
    if (spec.nombre_mp or '').strip():
        partes.append(f'MP {spec.nombre_mp.strip()}')
    return ' · '.join(partes)
