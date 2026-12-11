# -*- coding: utf-8 -*-
"""
Motor del Asistente Everest
============================
Asistente de IA 100% LOCAL para el Sistema de Producción.

- No usa ninguna API externa ni de pago (nada de OpenAI/Claude/Gemini, etc).
- No requiere internet ni API keys: funciona por completo dentro del propio
  servidor Django, con reglas + búsqueda de intención (NLU ligero) sobre los
  modelos reales del sistema (stock, pedidos, paros, escrap, máquinas,
  operadores, clientes).
- Es determinista y auditable: cada respuesta se puede rastrear a la
  función que la generó, no "inventa" datos (no hay alucinaciones porque
  no genera texto libre, solo arma respuestas con datos reales de la BD).

Cómo funciona
-------------
1. Se normaliza el texto (minúsculas, sin acentos).
2. Se detecta la "intención" según palabras clave (stock, pedido, paro,
   escrap, máquina, operador, cliente, ayuda, saludo...).
3. Se extraen entidades simples con regex (códigos de pedido P0001, claves
   de artículo, números, nombres después de "de"/"para").
4. Se ejecuta la consulta ORM correspondiente y se construye una respuesta
   en texto plano + sugerencias de seguimiento.
"""
import re
import unicodedata
from datetime import timedelta

from django.utils import timezone # pyright: ignore[reportMissingModuleSource]


# ---------------------------------------------------------------------------
# Utilidades de texto
# ---------------------------------------------------------------------------
def _normalizar(texto):
    """minúsculas y sin acentos, para hacer coincidir palabras clave."""
    texto = texto.strip().lower()
    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return texto


def _contiene(texto, *palabras):
    return any(p in texto for p in palabras)


def _rango_fecha(texto):
    """Detecta 'hoy', 'ayer', 'esta semana', 'este mes' -> (desde, hasta, etiqueta)."""
    hoy = timezone.now().date()
    if 'hoy' in texto:
        return hoy, hoy, 'hoy'
    if 'ayer' in texto:
        ayer = hoy - timedelta(days=1)
        return ayer, ayer, 'ayer'
    if 'semana' in texto:
        inicio = hoy - timedelta(days=hoy.weekday())
        return inicio, hoy, 'esta semana'
    if 'mes' in texto:
        inicio = hoy.replace(day=1)
        return inicio, hoy, 'este mes'
    # Por defecto, últimos 7 días
    return hoy - timedelta(days=7), hoy, 'los últimos 7 días'


def _extraer_codigo_pedido(texto):
    # El sistema actual usa folios BB#####; se conserva compatibilidad con P####.
    m = re.search(r'\b(?:bb\d{3,8}|p-?\d{2,8})\b', texto, re.IGNORECASE)
    return m.group(0).upper().replace('-', '') if m else None


_PALABRAS_VACIAS = (
    'hay', 'habia', 'había', 'es', 'son', 'esta', 'está', 'estan', 'están',
    'tiene', 'tienen', 'de', 'del', 'para', 'la', 'el', 'los', 'las',
    'un', 'una', 'unos', 'unas',
)


def _extraer_termino_busqueda(texto, disparadores):
    """
    Extrae lo que sigue a un disparador (ej. 'stock', 'maquina') para usarlo
    como término de búsqueda libre, ignorando plurales y palabras vacías.
    Ej: 'cuanto stock hay de la resina virgen' -> 'resina virgen'
    Ej: 'cuanto stock hay' -> None (no hay término real que buscar)
    Ej: 'cuantas maquinas hay' -> None (evita que 'maquinas' se lea como 's hay')
    """
    for disp in disparadores:
        m = re.search(r'\b' + re.escape(disp) + r's?\b', texto)
        if not m:
            continue

        resto = texto[m.end():].strip(' ?.!')
        cambiado = True
        while cambiado and resto:
            cambiado = False
            if resto in _PALABRAS_VACIAS:
                resto = ''
                break
            for palabra in _PALABRAS_VACIAS:
                prefijo = palabra + ' '
                if resto.startswith(prefijo):
                    resto = resto[len(prefijo):].strip(' ?.!')
                    cambiado = True
                    break

        if resto:
            return resto
    return None


# ---------------------------------------------------------------------------
# Respuestas / intenciones
# ---------------------------------------------------------------------------
def _resp(texto, sugerencias=None, enlaces=None):
    return {
        'respuesta': texto,
        'sugerencias': sugerencias or [],
        'enlaces': enlaces or [],
    }


SUGERENCIAS_INICIALES = [
    "Analiza el aprovisionamiento de BB00001",
    "¿Qué materiales están en riesgo?",
    "¿Cuánto material necesito para mi último aprovisionamiento?",
    "¿Cuál es el estado actual de las máquinas?",
    "Dame los indicadores para Dirección General",
    "Analiza la eficiencia de la ODF BB00001",
    "¿Qué riesgos operativos hay?",
    "Dame la trazabilidad de BB00001",
    "¿Cuántos materiales y resinas se han usado para los envases?",
    "Compara la producción por turno",
    "¿Cuáles son las principales causas de paro?",
    "¿Qué productos tienen más scrap?",
    "¿Qué materiales se consumieron este mes?",
    "¿Cómo está el cumplimiento por cliente?",
    "¿Qué pendientes requieren atención?",
    "Estado del pedido BB00001",
    "¿Qué stock hay de resina virgen?",
    "¿Qué puedes hacer?",
]


def _intencion_saludo(texto):
    return _contiene(texto, 'hola', 'buenas', 'buenos dias', 'buenos días',
                      'buenas tardes', 'buenas noches', 'que tal', 'qué tal', 'hey')


def _intencion_ayuda(texto):
    return _contiene(texto, 'ayuda', 'que puedes hacer', 'qué puedes hacer',
                      'que sabes hacer', 'opciones', 'menu', 'menú', 'comandos')


def responder_saludo(usuario):
    nombre = getattr(usuario, 'first_name', '') or getattr(usuario, 'username', '')
    return _resp(
        f"¡Hola{', ' + nombre if nombre else ''}! Soy el Asistente Everest 🤖. "
        "Puedo consultar en tiempo real el stock de materiales, pedidos, paros de "
        "maquinaria, escrap y máquinas. ¿Qué necesitas saber?",
        sugerencias=SUGERENCIAS_INICIALES,
    )


def responder_ayuda():
    return _resp(
        "Puedo ayudarte con estas consultas, siempre con datos reales del sistema:\n\n"
        "📦 Stock: \"¿cuánto stock hay de <clave o nombre del material>?\"\n"
        "🧾 Pedidos: \"estado del pedido P0001\" / \"pedidos pendientes\"\n"
        "⛔ Paros: \"paros de hoy\" / \"paros de esta semana\"\n"
        "♻️ Escrap: \"escrap de este mes\" / \"escrap de la máquina 3\"\n"
        "🏭 Máquinas: \"lista de máquinas\" / \"máquina Inyectora 2\"\n"
        "👥 Clientes: \"cliente Acme\"\n\n"
        "🧠 Aprovisionamiento experto: \"analiza el aprovisionamiento de BB00001\", "
        "\"¿qué materiales están en riesgo?\", \"¿cuántos kilos necesito?\"\n\n"
        "🧪 Consumo de materiales y resinas: \"¿cuántos materiales y resinas se han "
        "usado para los envases?\", \"consumo de resina\"\n\n"
        "📈 Turnos: \"compara la producción por turno\"\n"
        "⛔ Paros: \"principales causas de paro\"\n"
        "♻️ Calidad: \"qué productos tienen más scrap\"\n"
        "📦 Materiales: \"qué materiales se consumieron\"\n"
        "👥 Clientes: \"cumplimiento por cliente\"\n"
        "🧭 Gestión: \"qué pendientes requieren atención\"\n\n"
        "También puedo decirte a dónde ir: \"¿dónde veo el aprovisionamiento?\"",
        sugerencias=SUGERENCIAS_INICIALES,
    )



def responder_indicadores_direccion():
    from .ai_data import indicadores_operativos
    from django.contrib.auth import get_user_model
    # Esta función recibe usuario desde el router; el wrapper inferior evita duplicar lógica.
    return None


def responder_analisis_integrado(texto, usuario):
    from .ai_data import indicadores_operativos, riesgos_operativos, estado_maquinas_operativo, eficiencia_odf, trazabilidad_odf
    if _contiene(texto, 'direccion general', 'indicadores', 'kpi', 'kpis', 'resumen ejecutivo', 'informe ejecutivo', 'reporte ejecutivo'):
        d = indicadores_operativos(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        p=d['produccion']; m=d['maquinas']; pa=d['paros']; s=d['scrap']; a=d['aprovisionamiento']; inv=d['inventario']
        return _resp(
            f"📊 **Resumen ejecutivo**\n\n"
            f"Pedidos: {d['pedidos']['pedidos_total']} | Pendientes: {d['pedidos']['pedidos_pendientes']} | Completados: {d['pedidos']['pedidos_completados']}\n"
            f"Producción: {p['cantidad_producida']} / {p['cantidad_ordenada']} piezas ({p['cumplimiento']}%)\n"
            f"Máquinas: {m['activas']} activas / {m['inactivas']} inactivas\n"
            f"Paros: {pa['horas_mes']} h este mes ({pa['abiertos']} abiertos)\n"
            f"Scrap: {s['kg_mes']} kg este mes\n"
            f"Aprovisionamiento pendiente: {a['pendientes']} | Stock crítico: {inv['articulos_stock_critico']}",
            sugerencias=["¿Qué riesgos operativos hay?", "¿Cuál es el estado actual de las máquinas?", "Dame la trazabilidad de BB00001"]
        )
    if _contiene(texto, 'riesgo', 'riesgos', 'alerta', 'alertas', 'problemas'):
        d=riesgos_operativos(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        if not d['riesgos']: return _resp('✅ No detecté riesgos operativos con los indicadores disponibles.')
        return _resp('⚠️ **Riesgos operativos detectados**\n' + '\n'.join(f"• {x['nivel'].upper()}: {x['detalle']}" for x in d['riesgos']), sugerencias=["Dame los indicadores para Dirección General"] )
    if _contiene(texto, 'maquinas activas', 'máquinas activas', 'estado de las maquinas', 'estado de las máquinas', 'maquinas inactivas', 'máquinas inactivas'):
        d=estado_maquinas_operativo(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        act='\n'.join(f"• {x['maquina']} — {x['odf']} — {x['producto']} — {x['avance']}%" for x in d['activas']) or '• Ninguna'
        ina='\n'.join(f"• {x['maquina']} — {x['estado']} — {x['motivo']}" for x in d['inactivas']) or '• Ninguna'
        return _resp(f"🏭 **Máquinas activas**\n{act}\n\n⛔ **Máquinas inactivas**\n{ina}")
    from .ai_data import productividad_turnos, causas_paro, scrap_por_producto, consumo_materiales, cumplimiento_clientes, pendientes_operativos
    if _contiene(texto, 'produccion por turno', 'producción por turno', 'comparar turnos', 'productividad por turno', 'turnos más productivos', 'turno más productivo'):
        d = productividad_turnos(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        if not d['turnos']: return _resp('No hay registros de producción por turno en el periodo consultado.')
        filas='\n'.join(f"• {x['turno']}: **{x['piezas']} piezas** | {x['horas']:.2f} h | {x['piezas_por_hora']:.2f} piezas/h" for x in d['turnos'])
        return _resp(f"📈 **Productividad por turno** ({d['desde']} a {d['hasta']})\n{filas}", sugerencias=['¿Cuáles son las principales causas de paro?','¿Qué productos tienen más scrap?'])
    if _contiene(texto, 'causas de paro', 'causas de los paros', 'paros por causa', 'paros por categoría', 'perdidas por paro', 'pérdidas por paro'):
        d=causas_paro(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        filas='\n'.join(f"• {x['categoria']}: **{x['horas']:.2f} h** ({x['registros']} registros)" for x in d['por_categoria'][:8]) or '• Sin registros'
        return _resp(f"⛔ **Causas de paro**\n{filas}", sugerencias=['¿Qué máquinas tienen más horas de paro?','¿Qué riesgos operativos hay?'])
    if _contiene(texto, 'más scrap', 'mas scrap', 'scrap por producto', 'productos con scrap', 'producto con mayor scrap'):
        d=scrap_por_producto(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        filas='\n'.join(f"• {x['producto']}: **{x['kg']:.2f} kg**" for x in d['productos'][:8]) or '• Sin registros'
        return _resp(f"♻️ **Scrap por producto**\nTotal: **{d['total_kg']:.2f} kg**\n{filas}", sugerencias=['Analiza la eficiencia de la ODF BB00001'])
    if _contiene(texto, 'materiales se consumieron', 'consumo de materiales', 'consumo de material este mes', 'materiales consumidos', 'consumo de resina este mes'):
        d=consumo_materiales(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        filas='\n'.join(f"• {x['clave']} — {x['descripcion']}: **{x['cantidad']:.3f}**" for x in d['materiales'][:10]) or '• Sin registros'
        return _resp(f"📦 **Consumo de materiales**\nTotal registrado: **{d['total_consumido']:.3f}**\n{filas}")
    if _contiene(texto, 'cumplimiento por cliente', 'cumplimiento de clientes', 'clientes con menor cumplimiento', 'cliente con menor cumplimiento'):
        d=cumplimiento_clientes(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        filas='\n'.join(f"• {x['cliente']}: **{x['cumplimiento']}%** | {x['producido']}/{x['requerido']} piezas" for x in d['clientes'][:10]) or '• Sin datos'
        return _resp(f"👥 **Cumplimiento por cliente**\n{filas}", sugerencias=['Dame los indicadores para Dirección General'])
    if _contiene(texto, 'pendientes que requieren atención', 'pendientes operativos', 'qué pendientes', 'que pendientes', 'asuntos pendientes'):
        d=pendientes_operativos(usuario)
        if not d.get('ok'): return _resp(d.get('error','No disponible.'))
        riesgos='\n'.join(f"• {x['nivel'].upper()}: {x['detalle']}" for x in d.get('riesgos',[])) or '• Sin riesgos detectados'
        pedidos='\n'.join(f"• {x['folio']} — {x['cliente']} — {x['estado']}" for x in d.get('pendientes',[])[:8]) or '• Sin pedidos pendientes/en proceso'
        return _resp(f"🧭 **Pendientes operativos**\n\n**Riesgos**\n{riesgos}\n\n**Pedidos a seguimiento**\n{pedidos}")

    m=__import__('re').search(r'\b(?:bb\d{3,8}|p-?\d{2,8})\b', texto, __import__('re').IGNORECASE)
    if m and _contiene(texto, 'eficiencia', 'rendimiento', 'trazabilidad', 'desempeno', 'desempeño'):
        term=m.group(0).upper().replace('-','')
        d=trazabilidad_odf(usuario, term) if _contiene(texto,'trazabilidad') else eficiencia_odf(usuario, term)
        if not d.get('ok'): return _resp(d.get('error','No encontré la ODF.'))
        return _resp(f"📋 **{d.get('odf') or d.get('pedido')}** — {d.get('cliente')}\nProducto: {d.get('producto')}\nProducido: {d.get('cantidad_producida')} / {d.get('cantidad_requerida')} ({d.get('avance')}%)\nEstado: {d.get('estado')}\n" + (f"Paros: {d['paros']['registros']} ({d['paros']['horas']:.2f} h)\n" if 'paros' in d else '') + (f"Scrap: {d['scrap']['kg']:.2f} kg\n" if 'scrap' in d else '') + (f"Aprovisionamientos: {len(d['aprovisionamiento'])}\n" if 'aprovisionamiento' in d else ''))
    return None

# --- Stock / materiales -----------------------------------------------------
def responder_stock(texto):
    from articulos_microsip.models import ArticuloMicrosip

    if _contiene(texto, 'prioridad alta', 'critic', 'bajo stock', 'poco stock', 'se esta acabando', 'se está acabando'):
        articulos = ArticuloMicrosip.objects.filter(prioridad=1).order_by('stock')[:8]
        if not articulos:
            return _resp("No encontré artículos marcados con prioridad alta.")
        lineas = [f"• {a.clave} — {a.descripcion}: {a.stock} {a.unidad_medida}" for a in articulos]
        return _resp(
            "Estos son los artículos de **prioridad alta** con menor stock:\n" + "\n".join(lineas),
            enlaces=[{'texto': 'Ver artículos Microsip', 'url_name': 'articulos_microsip:index'}],
        )

    termino = _extraer_termino_busqueda(texto, ['stock', 'inventario', 'existencia', 'existencias', 'hay material', 'hay de'])
    if not termino:
        return _resp(
            "Dime la clave o el nombre del material, por ejemplo: "
            "\"¿cuánto stock hay de resina virgen?\" o \"stock de la clave RV-001\".",
            sugerencias=["¿Qué materiales están en prioridad alta?", "Stock de resina virgen"],
        )

    qs = ArticuloMicrosip.objects.filter(clave__icontains=termino) | \
        ArticuloMicrosip.objects.filter(descripcion__icontains=termino)
    qs = qs.distinct()[:6]

    if not qs:
        return _resp(f"No encontré ningún material que coincida con \"{termino}\".")

    if qs.count() == 1:
        a = qs.first()
        prioridad = dict(a.PRIORIDAD_CHOICES).get(a.prioridad, a.prioridad)
        return _resp(
            f"📦 **{a.clave}** — {a.descripcion}\n"
            f"Stock actual: {a.stock} {a.unidad_medida}\n"
            f"Grupo: {a.get_grupo_display()}\n"
            f"Prioridad: {prioridad}",
            enlaces=[{'texto': 'Ver en Artículos Microsip', 'url_name': 'articulos_microsip:index'}],
        )

    lineas = [f"• {a.clave} — {a.descripcion}: {a.stock} {a.unidad_medida}" for a in qs]
    return _resp(
        f"Encontré {qs.count()} materiales que coinciden con \"{termino}\":\n" + "\n".join(lineas),
        enlaces=[{'texto': 'Ver artículos Microsip', 'url_name': 'articulos_microsip:index'}],
    )


# --- Pedidos de producción --------------------------------------------------
def responder_pedidos(texto):
    from pedidos_produccion.models import PedidoProduccion

    codigo = _extraer_codigo_pedido(texto)
    if codigo:
        pedido = PedidoProduccion.objects.filter(pedido__iexact=codigo).first()
        if not pedido:
            return _resp(f"No encontré el pedido {codigo}. Verifica el código.")
        return _resp(
            f"🧾 Pedido **{pedido.pedido}** (lote {pedido.lote})\n"
            f"Cliente: {pedido.cliente.nombre}\n"
            f"Producto: {pedido.clave_pt.descripcion}\n"
            f"Cantidad requerida: {pedido.cantidad_requerida} | Producida: {pedido.cantidad_producida}\n"
            f"Estado: {pedido.get_estado_display()}\n"
            f"Fecha requerida: {pedido.fecha_requerida.strftime('%d/%m/%Y')}\n"
            f"Máquina asignada: {pedido.maquina_asignada.nombre if pedido.maquina_asignada else 'Sin asignar'}",
            enlaces=[{'texto': 'Ver Pedidos de Producción', 'url_name': 'pedidos_produccion:index'}],
        )

    if _contiene(texto, 'pendiente'):
        total = PedidoProduccion.objects.filter(estado='pendiente').count()
        return _resp(f"Hay **{total}** pedido(s) en estado pendiente.",
                     enlaces=[{'texto': 'Ver Pedidos de Producción', 'url_name': 'pedidos_produccion:index'}])

    if _contiene(texto, 'progreso', 'proceso'):
        total = PedidoProduccion.objects.filter(estado='en_progreso').count()
        return _resp(f"Hay **{total}** pedido(s) en progreso.",
                     enlaces=[{'texto': 'Ver Pedidos de Producción', 'url_name': 'pedidos_produccion:index'}])

    if _contiene(texto, 'completad'):
        total = PedidoProduccion.objects.filter(estado='completado').count()
        return _resp(f"Hay **{total}** pedido(s) completados.",
                     enlaces=[{'texto': 'Ver Pedidos de Producción', 'url_name': 'pedidos_produccion:index'}])

    # Resumen general
    total = PedidoProduccion.objects.count()
    pendientes = PedidoProduccion.objects.filter(estado='pendiente').count()
    progreso = PedidoProduccion.objects.filter(estado='en_progreso').count()
    completados = PedidoProduccion.objects.filter(estado='completado').count()
    return _resp(
        f"📊 Resumen de pedidos ({total} en total):\n"
        f"• Pendientes: {pendientes}\n"
        f"• En progreso: {progreso}\n"
        f"• Completados: {completados}\n\n"
        "Si quieres el detalle de uno en específico, dime su código, ej. \"pedido P0001\".",
        enlaces=[{'texto': 'Ver Pedidos de Producción', 'url_name': 'pedidos_produccion:index'}],
    )


# --- Paros de maquinaria -----------------------------------------------------
def responder_paros(texto):
    from paros_maquinaria.models import ParoMaquinaria

    desde, hasta, etiqueta = _rango_fecha(texto)
    qs = ParoMaquinaria.objects.filter(fecha__gte=desde, fecha__lte=hasta)

    termino = _extraer_termino_busqueda(texto, ['maquina', 'máquina', 'area', 'área'])
    if termino:
        qs = qs.filter(area__icontains=termino)

    total = qs.count()
    if total == 0:
        return _resp(f"No se registraron paros de maquinaria en {etiqueta}.",
                     enlaces=[{'texto': 'Ver Paros de Maquinaria', 'url_name': 'paros_maquinaria:index'}])

    horas_totales = sum(float(p.total or 0) for p in qs)
    top_categorias = {}
    for p in qs:
        top_categorias[p.categoria] = top_categorias.get(p.categoria, 0) + 1
    categoria_top = max(top_categorias, key=top_categorias.get) if top_categorias else None

    detalle = f"⛔ En {etiqueta} hubo **{total}** paro(s), con {horas_totales:.1f} horas acumuladas."
    if categoria_top:
        detalle += f"\nLa causa más frecuente fue: **{categoria_top}** ({top_categorias[categoria_top]} veces)."

    return _resp(
        detalle,
        enlaces=[{'texto': 'Ver Paros de Maquinaria', 'url_name': 'paros_maquinaria:index'}],
    )


# --- Escrap ------------------------------------------------------------------
def responder_escrap(texto):
    from escrap.models import Escrap

    desde, hasta, etiqueta = _rango_fecha(texto)
    qs = Escrap.objects.filter(fecha__gte=desde, fecha__lte=hasta)

    termino = _extraer_termino_busqueda(texto, ['maquina', 'máquina'])
    if termino:
        qs = qs.filter(maquina__nombre__icontains=termino)

    total_kg = sum(float(e.cantidad_scrap or 0) for e in qs)
    total_registros = qs.count()

    if total_registros == 0:
        return _resp(f"No hay registros de escrap en {etiqueta}.",
                     enlaces=[{'texto': 'Ver Escrap', 'url_name': 'escrap:index'}])

    return _resp(
        f"♻️ Escrap de {etiqueta}: **{total_kg:.2f} kg** en {total_registros} registro(s).",
        enlaces=[{'texto': 'Ver Escrap', 'url_name': 'escrap:index'}],
    )


# --- Máquinas ------------------------------------------------------------------
def responder_maquinas(texto):
    from maquinas.models import Maquina

    termino = _extraer_termino_busqueda(texto, ['maquina', 'máquina'])
    if termino:
        qs = Maquina.objects.filter(nombre__icontains=termino)[:5]
        if not qs:
            return _resp(f"No encontré ninguna máquina que coincida con \"{termino}\".")
        if qs.count() == 1:
            m = qs.first()
            return _resp(
                f"🏭 **{m.nombre}**\nTecnología: {m.tecnologia}\nTipo: {m.tipo}\n"
                f"Operadores estándar: {m.operadores_std}\n"
                f"Programada hasta: {m.trabajo_hasta.strftime('%d/%m/%Y') if m.trabajo_hasta else 'sin programar'}",
                enlaces=[{'texto': 'Ver Máquinas', 'url_name': 'maquinas:index'}],
            )
        lineas = [f"• {m.nombre} ({m.tecnologia})" for m in qs]
        return _resp("Encontré varias máquinas:\n" + "\n".join(lineas))

    total = Maquina.objects.count()
    lineas = [f"• {m.nombre} — {m.tecnologia}" for m in Maquina.objects.all()[:10]]
    extra = "\n(mostrando las primeras 10)" if total > 10 else ""
    return _resp(
        f"🏭 Hay **{total}** máquina(s) registradas:\n" + "\n".join(lineas) + extra,
        enlaces=[{'texto': 'Ver Máquinas', 'url_name': 'maquinas:index'}],
    )


# --- Clientes ------------------------------------------------------------------
def responder_clientes(texto):
    from clientes.models import Cliente

    termino = _extraer_termino_busqueda(texto, ['cliente'])
    if termino:
        qs = Cliente.objects.filter(nombre__icontains=termino)[:5]
        if not qs:
            return _resp(f"No encontré ningún cliente que coincida con \"{termino}\".")
        lineas = [f"• {c.nombre} — Clasificación {c.clasificacion}" for c in qs]
        return _resp("Encontré:\n" + "\n".join(lineas))

    total = Cliente.objects.count()
    return _resp(f"👥 Hay **{total}** cliente(s) registrados. Dime un nombre para buscar uno en particular.")


# --- Experto de aprovisionamiento de plásticos -------------------------------
def _formatear_experto(resultado):
    """Convierte el resultado estructurado del experto en respuesta de chat."""
    lines = [
        f"🧠 **{resultado.get('titulo', 'Análisis de aprovisionamiento')}**",
        f"Riesgo: **{resultado.get('nivel_riesgo', '—')}** | Calidad de datos: **{resultado.get('calidad_datos', 0)}%**",
        f"Pedido: {resultado.get('pedido') or 'sin ligar'} | Lote: {resultado.get('lote') or '—'}",
        f"Producto: {resultado.get('producto') or '—'} {resultado.get('producto_descripcion') or ''}",
    ]
    if resultado.get('dias_para_requerido') is not None:
        lines.append(f"Días para fecha requerida: **{resultado['dias_para_requerido']}**")
    if resultado.get('kg_teoricos'):
        lines.append(f"Kg teóricos por peso de pieza: **{resultado['kg_teoricos']:.3f} kg**")
    if resultado.get('kg_registrados'):
        lines.append(f"Kg registrados: **{resultado['kg_registrados']:.3f} kg**")
    lines.append("\n**Hallazgos**")
    lines.extend(f"• {x}" for x in resultado.get('hallazgos', []))
    lines.append("\n**Acciones recomendadas**")
    lines.extend(f"• {x}" for x in resultado.get('recomendaciones', []))
    return "\n".join(lines)


def responder_experto_aprovisionamiento(texto):
    """
    Capa experta sobre el módulo de aprovisionamiento.
    Acepta BB/LOTE/clave de material y también el ID interno del registro.
    """
    from .experto_aprovisionamiento import analizar_aprovisionamiento, respuesta_experta

    term = _extraer_codigo_pedido(texto)
    m = re.search(r'(?:aprovisionamiento|folio|registro)\s*#?\s*(\d+)\b', texto)
    if m:
        resultado = analizar_aprovisionamiento(aprovisionamiento_id=int(m.group(1)))
        if not resultado.get('ok'):
            return _resp(resultado.get('titulo', 'No encontrado'),
                         sugerencias=["Verifica el número del aprovisionamiento."])
        return _resp(
            _formatear_experto(resultado),
            sugerencias=["Revisar materiales faltantes", "Validar stock antes de liberar"]
        )

    texto_respuesta, _ = respuesta_experta(texto, term=term)
    return _resp(
        texto_respuesta,
        sugerencias=["Analizar materiales faltantes", "Revisar stock y trazabilidad"]
    )


# --- Navegación ------------------------------------------------------------------
MODULOS = {
    'pedidos': ('pedidos_produccion:index', 'Pedidos de Producción'),
    'aprovisionamiento': ('aprovisionamiento_materiales:index', 'Aprovisionamiento de Materiales'),
    'paros': ('paros_maquinaria:index', 'Paros de Maquinaria'),
    'programa': ('programa_produccion:index', 'Programa de Producción'),
    'productos': ('alta_productos_especificaciones:index', 'Alta de Productos'),
    'maquinas': ('maquinas:index', 'Máquinas'),
    'moldes': ('moldes:index', 'Moldes'),
    'articulos': ('articulos_microsip:index', 'Artículos Microsip'),
    'clientes': ('clientes:index', 'Clientes'),
    'escrap': ('escrap:index', 'Escrap'),
    'reportes': ('reportes_index', 'Centro de Reportes'),
}


def responder_navegacion(texto):
    for clave, (url_name, etiqueta) in MODULOS.items():
        if clave[:-1] in texto or clave in texto:
            return _resp(f"El módulo de **{etiqueta}** lo encuentras aquí:",
                         enlaces=[{'texto': f'Ir a {etiqueta}', 'url_name': url_name}])
    return None


# ---------------------------------------------------------------------------
# Router principal
# ---------------------------------------------------------------------------
def responder(mensaje, usuario=None):
    texto = _normalizar(mensaje or '')

    if not texto:
        return _resp("Escríbeme una pregunta, por ejemplo: \"¿qué stock hay de resina virgen?\"",
                     sugerencias=SUGERENCIAS_INICIALES)

    if _intencion_ayuda(texto):
        return responder_ayuda()

    if _intencion_saludo(texto) and len(texto) < 40:
        return responder_saludo(usuario)

    # Primero se evalúa la capa experta: evita que preguntas de
    # aprovisionamiento terminen en la consulta genérica de stock/pedido.
    if (re.search(r'\bBB\d{3,8}\b', texto, re.IGNORECASE) and
            _contiene(texto, 'analiza', 'aprovisionamiento', 'material', 'riesgo', 'kilos')):
        try:
            return responder_experto_aprovisionamiento(texto)
        except Exception:
            pass

    integrado = responder_analisis_integrado(texto, usuario)
    if integrado:
        return integrado

    # Consumo histórico de materiales/resinas ya surtidos a producción
    # (envases). Se evalúa antes que la consulta genérica de stock, porque
    # ambas comparten palabras como "material" y "resina".
    if _contiene(
        texto,
        'materiales y resinas', 'materiales o resinas', 'resinas y materiales',
        'consumo de material', 'consumo de materiales',
        'consumo de resina', 'consumo de resinas',
        'materiales se han usado', 'materiales se han ocupado',
        'materiales han ocupado', 'materiales han usado',
        'material se ha usado', 'material se ha ocupado',
        'resina se ha usado', 'resina se ha ocupado',
        'resinas se han usado', 'resinas se han ocupado',
        'cuanta resina se ha', 'cuánta resina se ha',
        'cuanto material se ha', 'cuánto material se ha',
        'materiales para los envases', 'resinas para los envases',
        'material para los envases', 'resina para los envases',
        'registro de consumo', 'registro de materiales',
    ):
        try:
            from .experto_aprovisionamiento import respuesta_consumo_materiales
            texto_respuesta, _ = respuesta_consumo_materiales()
            return _resp(
                texto_respuesta,
                enlaces=[{'texto': 'Ver registro de consumo', 'url_name': 'aprovisionamiento_materiales:registro_consumo'}],
                sugerencias=["¿Qué materiales están en riesgo?", "Analiza el aprovisionamiento de BB00001"],
            )
        except Exception:
            pass

    if _contiene(
        texto,
        'aprovisionamiento', 'aprovisionar', 'aprovisionado',
        'materiales faltantes', 'faltante de material', 'riesgo de material',
        'riesgos de materiales', 'semáforo de materiales',
        'explosion de materiales', 'explosión de materiales',
        'requisicion de material', 'requisición de material',
        'cuantos kilos necesito', 'cuántos kilos necesito',
        'necesito de material', 'material requerido'
    ):
        try:
            return responder_experto_aprovisionamiento(texto)
        except Exception:
            # El resto del asistente sigue operativo si un dato legado
            # del módulo de aprovisionamiento no está disponible.
            pass

    if _contiene(texto, 'stock', 'inventario', 'existencia', 'material', 'resina', 'pigmento'):
        return responder_stock(texto)

    if _contiene(texto, 'pedido'):
        return responder_pedidos(texto)

    if _contiene(texto, 'paro'):
        return responder_paros(texto)

    if _contiene(texto, 'escrap', 'scrap', 'merma'):
        return responder_escrap(texto)

    if _contiene(texto, 'maquina', 'inyectora'):
        return responder_maquinas(texto)

    if _contiene(texto, 'cliente'):
        return responder_clientes(texto)

    nav = responder_navegacion(texto)
    if nav:
        return nav

    if _intencion_saludo(texto):
        return responder_saludo(usuario)

    return _resp(
        "No estoy seguro de haber entendido eso. Puedo ayudarte con stock, pedidos, "
        "paros de maquinaria, escrap, máquinas o clientes. "
        "Escribe \"ayuda\" para ver ejemplos.",
        sugerencias=SUGERENCIAS_INICIALES,
    )
