# -*- coding: utf-8 -*-
"""Capa de datos de solo lectura para el Asistente IA de Everest.

La IA nunca recibe acceso directo a SQL. Este módulo expone consultas controladas
sobre los modelos Django y respeta los permisos de módulos del usuario actual.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.apps import apps
from django.db.models import Count, Sum, Q
from django.utils import timezone

from sistema_almacen.access_control import user_can_access_module

MODULES = {
    "pedidos": "pedidos_produccion",
    "aprovisionamiento": "aprovisionamiento_materiales",
    "inventario": "aprovisionamiento_materiales",
    "produccion": "programa_produccion",
    "paros": "paros_maquinaria",
    "scrap": "escrap",
    "escrap": "escrap",
    "clientes": "clientes",
    "maquinas": "maquinas",
    "moldes": "moldes",
    "articulos": "articulos_microsip",
    "materiales": "articulos_microsip",
    "especificaciones": "alta_productos_especificaciones",
}

DOMAIN_MODELS = {
    "pedidos": [("pedidos_produccion", "PedidoProduccion")],
    "aprovisionamiento": [
        ("aprovisionamiento_materiales", "AprovisionamientoMateriales"),
        ("aprovisionamiento_materiales", "MaterialAprovisionado"),
    ],
    "inventario": [("aprovisionamiento_materiales", "LoteExistencia")],
    "produccion": [
        ("programa_produccion", "ProgramacionProduccion"),
        ("programa_produccion", "RegistroProduccion"),
        ("programa_produccion", "TurnoProduccion"),
    ],
    "paros": [("paros_maquinaria", "ParoMaquinaria")],
    "scrap": [("escrap", "Escrap")],
    "escrap": [("escrap", "Escrap")],
    "clientes": [("clientes", "Cliente")],
    "maquinas": [("maquinas", "Maquina")],
    "moldes": [("moldes", "Molde")],
    "articulos": [("articulos_microsip", "ArticuloMicrosip")],
    "materiales": [("articulos_microsip", "ArticuloMicrosip")],
    "especificaciones": [
        ("alta_productos_especificaciones", "ProductoPT"),
        ("alta_productos_especificaciones", "EspecificacionPT"),
    ],
}

ALIASES = {
    "odf": "pedidos", "pedido": "pedidos", "pedidos de produccion": "pedidos",
    "material": "articulos", "resina": "articulos", "stock": "inventario",
    "existencia": "inventario", "inventario": "inventario",
    "programa de produccion": "produccion", "turno": "produccion",
    "paro": "paros", "paros de maquinaria": "paros",
    "scrap": "scrap", "escrap": "scrap", "merma": "scrap",
    "cliente": "clientes", "maquina": "maquinas", "molde": "moldes",
    "pt": "especificaciones", "especificacion": "especificaciones",
}


def _json_value(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if hasattr(value, "pk") and not isinstance(value, (str, int, float, bool)):
        return str(value)
    return value


def _can(user, app_label):
    return bool(user and user.is_authenticated and user_can_access_module(user, app_label))


def _allowed_domains(user):
    return sorted({d for d, app_label in MODULES.items() if _can(user, app_label)})


def _tokens(text):
    return [x for x in re.findall(r"[\w-]{3,}", (text or "").lower()) if x not in {
        "que", "como", "para", "del", "las", "los", "una", "uno", "por", "con",
        "hay", "esta", "este", "hoy", "quiero", "dame", "cuanto", "cuanta", "cuantos",
        "cuantas", "cual", "cuales", "donde", "tiene", "tienen", "sobre", "entre",
    }]


def _model(app_label, model_name):
    try:
        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


def _serialize(obj, max_fields=30):
    data = {"id": getattr(obj, "pk", None)}
    for f in obj._meta.concrete_fields[:max_fields]:
        name = f.name
        try:
            value = getattr(obj, name)
        except Exception:
            continue
        if getattr(f, "remote_field", None):
            data[name] = str(value) if value is not None else None
            data[name + "_id"] = getattr(obj, f.attname, None)
        else:
            data[name] = _json_value(value)
    return data


def _text_fields(model):
    return [f.name for f in model._meta.concrete_fields if f.get_internal_type() in {
        "CharField", "TextField", "EmailField", "SlugField"
    }]


def _date_field(model):
    for f in model._meta.concrete_fields:
        if f.get_internal_type() in {"DateField", "DateTimeField"} and f.name in {
            "fecha", "fecha_creacion", "fecha_capturada", "fecha_registro", "fecha_ingreso"
        }:
            return f.name
    return None


def _apply_date_range(qs, model, desde, hasta):
    field = _date_field(model)
    if not field or not (desde or hasta):
        return qs
    try:
        if desde:
            qs = qs.filter(**{f"{field}__gte": desde})
        if hasta:
            if model._meta.get_field(field).get_internal_type() == "DateTimeField":
                end = datetime.combine(hasta, datetime.max.time())
                if timezone.is_aware(timezone.now()):
                    end = timezone.make_aware(end)
                qs = qs.filter(**{f"{field}__lte": end})
            else:
                qs = qs.filter(**{f"{field}__lte": hasta})
    except Exception:
        pass
    return qs


def _generic_search(model, termino, desde=None, hasta=None, limit=25):
    qs = model.objects.all()
    qs = _apply_date_range(qs, model, desde, hasta)
    terms = _tokens(termino)
    fields = _text_fields(model)
    if terms and fields:
        q = Q()
        for term in terms[:6]:
            for field in fields:
                q |= Q(**{f"{field}__icontains": term})
        qs = qs.filter(q)
    try:
        return [_serialize(x) for x in qs[:limit]]
    except Exception:
        return []


def _summary(domain, user, termino="", desde=None, hasta=None):
    app_label = MODULES.get(domain)
    if not app_label or not _can(user, app_label):
        return {"ok": False, "error": "El usuario no tiene permiso para consultar este módulo."}

    result = {"ok": True, "dominio": domain, "registros": [], "totales": {}, "permiso": app_label}

    # Agregaciones operativas específicas.
    if domain == "produccion":
        Programacion = _model("programa_produccion", "ProgramacionProduccion")
        Registro = _model("programa_produccion", "RegistroProduccion")
        if Registro:
            qs = Registro.objects.all()
            qs = _apply_date_range(qs, Registro, desde, hasta)
            if termino:
                qs = qs.filter(Q(programacion__pedido__pedido__icontains=termino) |
                               Q(programacion__pedido__odf__icontains=termino) |
                               Q(programacion__maquina__nombre__icontains=termino) |
                               Q(operador__icontains=termino))
            result["totales"] = {
                "registros_turno": qs.count(),
                "piezas_producidas": int(qs.aggregate(v=Sum("cantidad"))["v"] or 0),
            }
            result["registros"] = [_serialize(x) for x in qs.select_related("programacion", "programacion__pedido", "programacion__maquina")[:50]]
        if Programacion:
            result["totales"]["programaciones"] = Programacion.objects.count()
        return result

    if domain == "scrap":
        Model = _model("escrap", "Escrap")
        qs = Model.objects.all() if Model else []
        if Model:
            qs = _apply_date_range(qs, Model, desde, hasta)
            if termino:
                qs = qs.filter(Q(codigo__icontains=termino) | Q(categoria__icontains=termino) |
                               Q(maquina__nombre__icontains=termino) | Q(pedido_produccion__pedido__icontains=termino))
            result["totales"] = {"registros": qs.count(), "scrap_kg": float(qs.aggregate(v=Sum("cantidad_scrap"))["v"] or 0)}
            result["registros"] = [_serialize(x) for x in qs.select_related("maquina", "pedido_produccion")[:50]]
        return result

    if domain == "paros":
        Model = _model("paros_maquinaria", "ParoMaquinaria")
        if Model:
            qs = _apply_date_range(Model.objects.all(), Model, desde, hasta)
            if termino:
                qs = qs.filter(Q(codigo__icontains=termino) | Q(categoria__icontains=termino) |
                               Q(area__icontains=termino) | Q(descripcion__icontains=termino) |
                               Q(motivo__titulo__icontains=termino) | Q(maquina__nombre__icontains=termino) |
                               Q(odt__icontains=termino))
            result["totales"] = {"registros": qs.count(), "horas_paro": float(qs.aggregate(v=Sum("total"))["v"] or 0)}
            result["registros"] = [_serialize(x) for x in qs[:50]]
        return result

    if domain == "inventario":
        Model = _model("aprovisionamiento_materiales", "LoteExistencia")
        if Model:
            qs = Model.objects.select_related("articulo").all()
            if termino:
                qs = qs.filter(Q(articulo__clave__icontains=termino) | Q(articulo__descripcion__icontains=termino) |
                               Q(numero_lote__icontains=termino))
            result["totales"] = {"lotes": qs.count(), "existencia_total": float(qs.aggregate(v=Sum("existencia"))["v"] or 0)}
            result["registros"] = [_serialize(x) for x in qs[:80]]
        return result

    for app_label, model_name in DOMAIN_MODELS.get(domain, []):
        Model = _model(app_label, model_name)
        if not Model:
            continue
        rows = _generic_search(Model, termino, desde, hasta, 30)
        result["totales"][model_name] = Model.objects.count()
        result["registros"].extend(rows)
    return result


def consultar_sistema(user, dominio="general", termino="", desde=None, hasta=None):
    """Consulta de solo lectura, limitada por permisos del usuario."""
    dominio = (dominio or "general").strip().lower()
    dominio = ALIASES.get(dominio, dominio)
    if dominio == "general":
        domains = _allowed_domains(user)
        result = {"ok": True, "dominio": "general", "modulos_disponibles": domains, "resumen": {}}
        for d in domains:
            if d in {"pedidos", "aprovisionamiento", "inventario", "produccion", "paros", "scrap", "clientes", "maquinas", "articulos", "moldes", "especificaciones"}:
                r = _summary(d, user, termino, desde, hasta)
                result["resumen"][d] = {"totales": r.get("totales", {}), "registros": r.get("registros", [])[:8]}
        return result
    return _summary(dominio, user, termino, desde, hasta)

# ---------------------------------------------------------------------------
# Indicadores transversales para Dirección General / IA
# ---------------------------------------------------------------------------
def indicadores_operativos(user):
    if not user or not user.is_authenticated:
        return {"ok": False, "error": "Usuario no autenticado."}
    # El informe ejecutivo requiere acceso de lectura a los módulos que lo alimentan.
    requeridos = ["pedidos", "aprovisionamiento", "produccion", "maquinas", "paros", "scrap", "inventario"]
    if not all(_can(user, d) for d in requeridos):
        return {"ok": False, "error": "Tu usuario no tiene acceso de lectura a todos los módulos necesarios para el informe ejecutivo."}
    from sistema_almacen.operacion import resumen_ia
    return {"ok": True, **resumen_ia()}


def estado_maquinas_operativo(user):
    if not _can(user, "maquinas") or not _can(user, "produccion"):
        return {"ok": False, "error": "Se requiere acceso a Máquinas y Producción para consultar el estado operativo integrado."}
    from sistema_almacen.operacion import dashboard_context
    c = dashboard_context()
    return {"ok": True, "fecha": str(c["hoy"]), "activas": [
        {"maquina": x["maquina"].nombre, "odf": x["odf"], "producto": x["producto"], "avance": x["avance"], "producido": x["cantidad_producida"], "ordenado": x["cantidad_ordenada"]}
        for x in c["maquinas_activas"]
    ], "inactivas": [
        {"maquina": x["maquina"].nombre, "estado": x["estado"], "motivo": x["motivo"], "odf": x.get("odf", "-"), "odt": x.get("odt", "-"), "justificacion": x.get("justificacion", "")}
        for x in c["maquinas_inactivas"]
    ]}


def eficiencia_odf(user, termino):
    if not _can(user, "pedidos"):
        return {"ok": False, "error": "El usuario no tiene permiso para consultar pedidos."}
    from pedidos_produccion.models import PedidoProduccion
    from django.db.models import Sum
    q = (termino or "").strip()
    pedido = PedidoProduccion.objects.select_related("cliente", "clave_pt", "maquina_asignada").filter(
        Q(pedido__iexact=q) | Q(odf__iexact=q) | Q(lote__iexact=q)
    ).first()
    if not pedido:
        pedido = PedidoProduccion.objects.filter(Q(pedido__icontains=q) | Q(odf__icontains=q) | Q(lote__icontains=q)).first()
    if not pedido:
        return {"ok": False, "error": f"No encontré una ODF/pedido que coincida con '{q}'."}

    progs = list(pedido.programaciones.select_related("maquina").prefetch_related("registros_produccion"))
    producido = sum((p.cantidad_producida or 0) for p in progs)
    ordenado = pedido.cantidad_requerida or sum((p.cantidad_ordenada or 0) for p in progs)
    avance = round((producido / ordenado * 100), 1) if ordenado else 0

    data = {"ok": True, "pedido": pedido.pedido, "odf": pedido.odf, "lote": pedido.lote,
            "cliente": pedido.cliente.nombre, "producto": pedido.clave_pt.descripcion,
            "cantidad_requerida": pedido.cantidad_requerida, "cantidad_producida": producido,
            "avance": avance, "estado": pedido.get_estado_display(),
            "maquinas": [{"maquina": p.maquina.nombre, "estado": p.get_estado_display(), "producido": p.cantidad_producida, "ordenado": p.cantidad_ordenada, "avance": p.progreso} for p in progs]}

    if _can(user, "aprovisionamiento"):
        from aprovisionamiento_materiales.models import AprovisionamientoMateriales
        ap = list(AprovisionamientoMateriales.objects.filter(pedido=pedido).prefetch_related("materiales__articulo"))
        data["aprovisionamiento"] = [{"id": x.id, "estado": x.get_estado_display(), "completo": x.completo,
            "kilos_requeridos": float(x.kilos_requeridos), "materiales": x.materiales.count()} for x in ap]
    if _can(user, "paros"):
        from paros_maquinaria.models import ParoMaquinaria
        paros = ParoMaquinaria.objects.filter(pedido_produccion=pedido)
        data["paros"] = {"registros": paros.count(), "horas": float(paros.aggregate(v=Sum("total"))["v"] or 0), "abiertos": paros.filter(hasta__isnull=True).count()}
    if _can(user, "scrap"):
        from escrap.models import Escrap
        scrap = Escrap.objects.filter(pedido_produccion=pedido)
        data["scrap"] = {"registros": scrap.count(), "kg": float(scrap.aggregate(v=Sum("cantidad_scrap"))["v"] or 0)}
    return data


def riesgos_operativos(user):
    result = {"ok": True, "riesgos": []}
    from sistema_almacen.operacion import dashboard_context
    c = dashboard_context()
    if _can(user, "aprovisionamiento") and c["aprovisionamientos_pendientes"]:
        result["riesgos"].append({"tipo": "aprovisionamiento", "nivel": "atencion", "detalle": f"{c['aprovisionamientos_pendientes']} aprovisionamientos incompletos."})
    if _can(user, "paros") and c["paros_abiertos"]:
        result["riesgos"].append({"tipo": "maquinaria", "nivel": "critico", "detalle": f"{c['paros_abiertos']} paros abiertos."})
    if _can(user, "inventario") and c["articulos_stock_critico"]:
        result["riesgos"].append({"tipo": "inventario", "nivel": "critico", "detalle": f"{c['articulos_stock_critico']} artículos con prioridad alta y stock en cero o menor."})
    if _can(user, "produccion") and c["cumplimiento"] < 80:
        result["riesgos"].append({"tipo": "produccion", "nivel": "atencion", "detalle": f"Cumplimiento acumulado de producción: {c['cumplimiento']}%."})
    result["total"] = len(result["riesgos"])
    return result


def trazabilidad_odf(user, termino):
    data = eficiencia_odf(user, termino)
    if not data.get("ok"):
        return data
    data["cadena"] = ["Pedido/ODF", "Aprovisionamiento", "Programación", "Producción"]
    if "scrap" in data:
        data["cadena"].append("Scrap")
    if "paros" in data:
        data["cadena"].append("Paros")
    return data



def _fecha_mes_actual():
    hoy = timezone.localdate()
    return hoy.replace(day=1), hoy


def productividad_turnos(user, desde=None, hasta=None):
    """Producción agrupada por turno y operador; solo lectura."""
    if not _can(user, "produccion"):
        return {"ok": False, "error": "No tienes acceso al módulo de Producción."}
    from programa_produccion.models import RegistroProduccion
    inicio, fin = _fecha_mes_actual()
    try:
        d = datetime.fromisoformat(desde).date() if desde else inicio
        h = datetime.fromisoformat(hasta).date() if hasta else fin
    except Exception:
        d, h = inicio, fin
    qs = RegistroProduccion.objects.filter(fecha__range=(d, h)).select_related("programacion", "programacion__maquina", "programacion__pedido")
    agrupado = {}
    for r in qs:
        turno = r.get_turno_display() if hasattr(r, 'get_turno_display') else r.turno
        item = agrupado.setdefault(turno, {"turno": turno, "piezas": 0, "registros": 0, "horas": 0.0, "operadores": set()})
        item["piezas"] += int(r.cantidad or 0)
        item["registros"] += 1
        item["horas"] += float(r.horas_trabajadas or 0)
        if r.operador:
            item["operadores"].add(r.operador)
    salida=[]
    for x in agrupado.values():
        x["operadores"] = sorted(x["operadores"])
        x["piezas_por_hora"] = round(x["piezas"] / x["horas"], 2) if x["horas"] else 0
        salida.append(x)
    salida.sort(key=lambda x: x["piezas"], reverse=True)
    return {"ok": True, "desde": str(d), "hasta": str(h), "turnos": salida, "total_piezas": sum(x["piezas"] for x in salida)}


def causas_paro(user, desde=None, hasta=None):
    if not _can(user, "paros"):
        return {"ok": False, "error": "No tienes acceso a Paros de Maquinaria."}
    from paros_maquinaria.models import ParoMaquinaria
    d, h = _fecha_mes_actual()
    try:
        d = datetime.fromisoformat(desde).date() if desde else d
        h = datetime.fromisoformat(hasta).date() if hasta else h
    except Exception:
        pass
    qs = ParoMaquinaria.objects.filter(fecha__range=(d,h)).select_related("maquina", "motivo")
    categorias={}; maquinas={}
    for p in qs:
        cat=p.categoria or (p.motivo.titulo if p.motivo else 'Sin categoría')
        categorias.setdefault(cat, {"categoria":cat,"registros":0,"horas":0.0})
        categorias[cat]["registros"] += 1; categorias[cat]["horas"] += float(p.total or 0)
        nom=p.maquina.nombre if p.maquina else 'Sin máquina'
        maquinas.setdefault(nom, {"maquina":nom,"registros":0,"horas":0.0})
        maquinas[nom]["registros"] += 1; maquinas[nom]["horas"] += float(p.total or 0)
    return {"ok":True,"desde":str(d),"hasta":str(h),"por_categoria":sorted(categorias.values(),key=lambda x:x['horas'],reverse=True)[:10],"por_maquina":sorted(maquinas.values(),key=lambda x:x['horas'],reverse=True)[:10]}


def scrap_por_producto(user, desde=None, hasta=None):
    if not _can(user, "scrap"):
        return {"ok": False, "error": "No tienes acceso a Scrap."}
    from escrap.models import Escrap
    d,h=_fecha_mes_actual()
    try:
        d=datetime.fromisoformat(desde).date() if desde else d; h=datetime.fromisoformat(hasta).date() if hasta else h
    except Exception: pass
    qs=Escrap.objects.filter(fecha__range=(d,h)).select_related("pedido_produccion","pedido_produccion__clave_pt","maquina")
    grupos={}
    for e in qs:
        producto='Sin producto'
        if e.pedido_produccion and e.pedido_produccion.clave_pt: producto=e.pedido_produccion.clave_pt.descripcion
        x=grupos.setdefault(producto,{"producto":producto,"kg":0.0,"registros":0})
        x['kg']+=float(e.cantidad_scrap or 0); x['registros']+=1
    total=sum(x['kg'] for x in grupos.values())
    return {"ok":True,"desde":str(d),"hasta":str(h),"total_kg":round(total,3),"productos":sorted(grupos.values(),key=lambda x:x['kg'],reverse=True)[:15]}


def consumo_materiales(user, desde=None, hasta=None):
    if not _can(user, "inventario") and not _can(user, "aprovisionamiento"):
        return {"ok": False, "error": "No tienes acceso al consumo de materiales."}
    from aprovisionamiento_materiales.models import ConsumoLote
    d,h=_fecha_mes_actual()
    try:
        d=datetime.fromisoformat(desde).date() if desde else d; h=datetime.fromisoformat(hasta).date() if hasta else h
    except Exception: pass
    qs=ConsumoLote.objects.filter(fecha__date__range=(d,h)).select_related("material","material__articulo","lote","lote__articulo")
    grupos={}
    for c in qs:
        art=c.lote.articulo if c.lote and c.lote.articulo else (c.material.articulo if c.material else None)
        clave=getattr(art,'clave','Sin clave'); desc=getattr(art,'descripcion','Sin descripción')
        x=grupos.setdefault(clave,{"clave":clave,"descripcion":desc,"cantidad":0.0,"registros":0})
        x['cantidad']+=float(c.cantidad or 0); x['registros']+=1
    return {"ok":True,"desde":str(d),"hasta":str(h),"total_consumido":round(sum(x['cantidad'] for x in grupos.values()),3),"materiales":sorted(grupos.values(),key=lambda x:x['cantidad'],reverse=True)[:20]}


def cumplimiento_clientes(user):
    if not _can(user,"pedidos"):
        return {"ok":False,"error":"No tienes acceso a Pedidos."}
    from pedidos_produccion.models import PedidoProduccion
    grupos={}
    for p in PedidoProduccion.objects.select_related('cliente'):
        cliente=p.cliente.nombre if p.cliente else 'Sin cliente'
        x=grupos.setdefault(cliente,{"cliente":cliente,"pedidos":0,"completados":0,"pendientes":0,"en_proceso":0,"requerido":0,"producido":0})
        x['pedidos']+=1; x['requerido']+=int(p.cantidad_requerida or 0); x['producido']+=int(p.cantidad_producida or 0)
        if p.estado=='completado': x['completados']+=1
        elif p.estado=='en_progreso': x['en_proceso']+=1
        else: x['pendientes']+=1
    for x in grupos.values(): x['cumplimiento']=round(x['producido']/x['requerido']*100,1) if x['requerido'] else 0
    return {"ok":True,"clientes":sorted(grupos.values(),key=lambda x:x['cumplimiento'])}


def pendientes_operativos(user):
    """Lista de asuntos que requieren atención, sin modificar datos."""
    r=riesgos_operativos(user)
    if not r.get('ok'): return r
    pendientes=[]
    if _can(user,'pedidos'):
        from pedidos_produccion.models import PedidoProduccion
        for p in PedidoProduccion.objects.filter(estado__in=['pendiente','en_progreso']).select_related('cliente')[:20]:
            pendientes.append({"tipo":"pedido","folio":p.pedido,"cliente":p.cliente.nombre if p.cliente else '',"estado":p.get_estado_display()})
    r['pendientes']=pendientes
    return r

def reporte_direccion(user):
    return {"ok": True, "indicadores": indicadores_operativos(user), "riesgos": riesgos_operativos(user), "maquinas": estado_maquinas_operativo(user)}
