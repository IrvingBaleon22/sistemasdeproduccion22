# -*- coding: utf-8 -*-
"""
Experto de Aprovisionamiento de Materiales para Transformación de Plásticos.

Motor local, determinista y auditable. No sustituye al responsable de materiales:
calcula con la información existente y marca explícitamente los datos faltantes.

Fuentes principales:
- PedidoProduccion: demanda, fecha requerida, producto, lote, máquina.
- EspecificacionPT: peso, ciclo, cavidades, pigmento, mezcla, molde, línea.
- ArticuloMicrosip: existencia, grupo, unidad.
- MaterialAprovisionado: explosión de materiales y cantidades ya surtidas.
- Escrap / ParoMaquinaria: señales operativas para contexto de riesgo.

No se inventan consumos ni puntos de reorden. Si el sistema no tiene un parámetro,
se reporta como "dato faltante".
"""
from decimal import Decimal, InvalidOperation
from datetime import date

from django.db.models import Q, Sum
from django.utils import timezone


def D(value):
    try:
        return Decimal(str(value or 0))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0")


def _spec_for(clave):
    from alta_productos_especificaciones.models import EspecificacionPT
    if not clave:
        return None
    return (EspecificacionPT.objects
            .filter(Q(clave=clave) | Q(producto_pt__clave=clave))
            .order_by('id').first())


def _pedido_from_term(term):
    from pedidos_produccion.models import PedidoProduccion
    term = (term or '').strip().upper()
    if not term:
        return None
    return (PedidoProduccion.objects
            .filter(Q(pedido__iexact=term) | Q(lote__iexact=term))
            .select_related('cliente', 'clave_pt', 'maquina_asignada')
            .first())


def _find_provision(term=None, aprovisionamiento_id=None):
    from aprovisionamiento_materiales.models import AprovisionamientoMateriales
    qs = AprovisionamientoMateriales.objects.select_related(
        'pedido', 'pedido__cliente', 'pedido__clave_pt',
        'pedido__maquina_asignada', 'articulo'
    )
    if aprovisionamiento_id:
        return qs.filter(pk=aprovisionamiento_id).first()
    if term:
        term = term.strip().upper()
        return (qs.filter(
            Q(pedido__pedido__iexact=term) |
            Q(pedido__lote__iexact=term) |
            Q(articulo__clave__iexact=term)
        ).order_by('-fecha_creacion').first())
    return qs.order_by('-fecha_creacion').first()


def _theoretical_kg(pedido, spec):
    """Calcula kg teóricos a partir de piezas * gramos/pieza."""
    if not pedido:
        return D("0")
    peso = D(spec.peso if spec and spec.peso else pedido.peso)
    piezas = D(pedido.cantidad_requerida)
    if peso <= 0 or piezas <= 0:
        return D("0")
    return (piezas * peso / D("1000")).quantize(Decimal("0.001"))


def _material_rows(aprov):
    rows = []
    for m in aprov.materiales.select_related('articulo').all():
        requerido = D(m.cantidad_requerida)
        surtido = D(m.cantidad_aprovisonada)
        stock = D(m.articulo.stock if m.articulo else 0)
        faltante = max(requerido - surtido, D("0"))
        cobertura = (stock / requerido * D("100")) if requerido > 0 else None
        rows.append({
            "clave": m.articulo.clave if m.articulo else "—",
            "descripcion": m.articulo.descripcion if m.articulo else "Material sin artículo",
            "unidad": m.articulo.unidad_medida if m.articulo else "—",
            "porcentaje": D(m.porcentaje),
            "requerido": requerido,
            "surtido": surtido,
            "faltante": faltante,
            "stock": stock,
            "cobertura_pct": cobertura,
            "lote": m.numero_lote or "",
            "caducidad": m.fecha_caducidad,
        })
    return rows


def analizar_aprovisionamiento(aprovisionamiento_id=None, term=None):
    """Devuelve análisis estructurado listo para API, dashboard o chat."""
    aprov = _find_provision(term=term, aprovisionamiento_id=aprovisionamiento_id)
    if not aprov:
        return {
            "ok": False,
            "titulo": "Aprovisionamiento no encontrado",
            "hallazgos": ["No existe un aprovisionamiento que coincida con el criterio indicado."],
            "recomendaciones": ["Verifica el BB/LOTE o abre el módulo de Aprovisionamiento de Materiales."],
        }

    pedido = aprov.pedido
    clave = (pedido.clave_pt.clave if pedido and pedido.clave_pt
             else aprov.articulo.clave if aprov.articulo else "")
    spec = _spec_for(clave)
    rows = _material_rows(aprov)

    # Calidad de datos
    calidad = 100
    faltantes = []
    if not pedido:
        calidad -= 25
        faltantes.append("Pedido de producción no ligado")
    if not clave:
        calidad -= 15
        faltantes.append("Producto/PT no identificado")
    if not spec:
        calidad -= 20
        faltantes.append("Especificación PT no capturada")
    if not rows:
        calidad -= 30
        faltantes.append("No hay explosión de materiales")
    if rows and abs(sum((r["porcentaje"] for r in rows), D("0")) - D("100")) > D("0.01"):
        calidad -= 10
        faltantes.append("Los porcentajes de materiales no suman 100%")
    calidad = max(0, calidad)

    teorico = _theoretical_kg(pedido, spec)
    kilos_registrados = D(aprov.kilos_requeridos)
    diferencia_teorica = (kilos_registrados - teorico) if teorico else None

    # Riesgo de suministro
    insuficientes = [r for r in rows if r["requerido"] > 0 and r["stock"] < r["requerido"]]
    sin_surtir = [r for r in rows if r["faltante"] > 0]
    sin_stock = [r for r in rows if r["requerido"] > 0 and r["stock"] <= 0]

    if sin_stock:
        nivel = "CRÍTICO"
    elif insuficientes:
        nivel = "ALTO"
    elif sin_surtir:
        nivel = "MEDIO"
    else:
        nivel = "CONTROLADO"

    # Producción / fecha
    dias = None
    atraso = False
    if pedido and pedido.fecha_requerida:
        dias = (pedido.fecha_requerida - timezone.now().date()).days
        atraso = dias < 0 and pedido.estado != "completado"

    hallazgos = []
    if sin_stock:
        hallazgos.append(f"{len(sin_stock)} material(es) requerido(s) sin existencia.")
    if insuficientes:
        hallazgos.append(f"{len(insuficientes)} material(es) no cubre(n) la necesidad con el stock actual.")
    if sin_surtir:
        hallazgos.append(f"{len(sin_surtir)} material(es) todavía tiene(n) cantidad pendiente de surtir.")
    if teorico and kilos_registrados:
        if abs(diferencia_teorica) > D("0.001"):
            hallazgos.append(
                f"Los kg registrados ({kilos_registrados:.3f}) difieren de los kg teóricos "
                f"por peso de pieza ({teorico:.3f})."
            )
    if atraso:
        hallazgos.append("El pedido está fuera de su fecha requerida.")
    if spec and D(spec.pigmento_gr_x_kilo) > 0:
        hallazgos.append(
            f"Pigmento configurado: {D(spec.pigmento_gr_x_kilo):.2f} g/kg."
        )
    if not hallazgos:
        hallazgos.append("No se detectaron alertas con los datos disponibles.")

    recomendaciones = []
    if sin_stock:
        recomendaciones.append("Priorizar compra/transferencia de los materiales sin existencia antes de liberar producción.")
    elif insuficientes:
        recomendaciones.append("Reservar el stock disponible y generar la requisición por el faltante real.")
    if sin_surtir:
        recomendaciones.append("Completar el surtido y registrar lote para conservar trazabilidad.")
    if "Los porcentajes" in " ".join(faltantes):
        recomendaciones.append("Corregir la formulación hasta completar 100% antes de liberar el aprovisionamiento.")
    if not spec:
        recomendaciones.append("Completar la Especificación PT: peso, ciclo, cavidades, MP, pigmento, molde y línea.")
    if not rows:
        recomendaciones.append("Capturar la explosión de materiales antes de marcar el documento como completo.")
    if not aprov.pedido_id:
        recomendaciones.append("Vincular el aprovisionamiento con el Pedido de Producción para conservar ODF/LOTE y fecha.")
    if not recomendaciones:
        recomendaciones.append("Mantener trazabilidad por lote y validar el consumo real contra el teórico al cierre.")

    detalle = []
    for r in rows:
        estado = "OK"
        if r["stock"] <= 0 and r["requerido"] > 0:
            estado = "SIN STOCK"
        elif r["stock"] < r["requerido"]:
            estado = "INSUFICIENTE"
        elif r["faltante"] > 0:
            estado = "PENDIENTE DE SURTIR"
        detalle.append({
            **{k: (float(v) if isinstance(v, Decimal) else v) for k, v in r.items()},
            "estado": estado,
        })

    return {
        "ok": True,
        "titulo": f"Análisis de aprovisionamiento #{aprov.id}",
        "aprovisionamiento_id": aprov.id,
        "nivel_riesgo": nivel,
        "calidad_datos": calidad,
        "pedido": pedido.pedido if pedido else "",
        "lote": pedido.lote if pedido else "",
        "odf": pedido.odf if pedido else "",
        "producto": clave,
        "producto_descripcion": pedido.clave_pt.descripcion if pedido and pedido.clave_pt else "",
        "cliente": pedido.cliente.nombre if pedido and pedido.cliente else "",
        "estado_aprovisionamiento": aprov.get_estado_display(),
        "estado_pedido": pedido.get_estado_display() if pedido else "",
        "fecha_requerida": pedido.fecha_requerida.isoformat() if pedido and pedido.fecha_requerida else None,
        "dias_para_requerido": dias,
        "cantidad_produccion": pedido.cantidad_requerida if pedido else aprov.cantidad_produccion,
        "kg_registrados": float(kilos_registrados),
        "kg_teoricos": float(teorico),
        "diferencia_kg": float(diferencia_teorica) if diferencia_teorica is not None else None,
        "especificacion": {
            "peso_g": float(D(spec.peso)) if spec else 0,
            "tolerancia_g": float(D(spec.peso_tolerancia)) if spec else 0,
            "ciclo_s": float(D(spec.ciclo)) if spec else 0,
            "cavidades": int(spec.cavidades or 0) if spec else 0,
            "pigmento_g_kg": float(D(spec.pigmento_gr_x_kilo)) if spec else 0,
            "tiempo_mezclado_min": float(D(spec.tiempo_mezclado)) if spec else 0,
            "molde": spec.molde if spec else "",
            "maquina": spec.maquina if spec else "",
            "linea": spec.linea if spec else "",
            "tipo_mp": spec.tipo_mp if spec else "",
        },
        "materiales": detalle,
        "faltantes_datos": faltantes,
        "hallazgos": hallazgos,
        "recomendaciones": recomendaciones,
    }


def resumen_aprovisionamiento():
    """Semáforo global para supervisión de materiales."""
    from aprovisionamiento_materiales.models import AprovisionamientoMateriales
    from articulos_microsip.models import ArticuloMicrosip
    from pedidos_produccion.models import PedidoProduccion

    aprovs = AprovisionamientoMateriales.objects.prefetch_related('materiales__articulo')
    total = aprovs.count()
    pendientes = aprovs.filter(estado__in=["borrador", "enviado"]).count()
    completos = aprovs.filter(estado="completo").count()

    materiales_criticos = []
    for a in aprovs.order_by('-fecha_creacion')[:200]:
        analisis = analizar_aprovisionamiento(aprovisionamiento_id=a.id)
        if analisis.get("nivel_riesgo") in ("CRÍTICO", "ALTO"):
            materiales_criticos.append({
                "id": a.id,
                "pedido": analisis.get("pedido", ""),
                "producto": analisis.get("producto", ""),
                "riesgo": analisis.get("nivel_riesgo"),
                "hallazgos": analisis.get("hallazgos", [])[:3],
            })

    prioridad_alta = list(
        ArticuloMicrosip.objects.filter(prioridad=1).order_by('stock')
        .values('clave', 'descripcion', 'stock', 'unidad_medida')[:10]
    )

    pedidos_atrasados = PedidoProduccion.objects.filter(
        fecha_requerida__lt=timezone.now().date()
    ).exclude(estado="completado").count()

    return {
        "ok": True,
        "aprovisionamientos_total": total,
        "aprovisionamientos_pendientes": pendientes,
        "aprovisionamientos_completos": completos,
        "aprovisionamientos_riesgo": materiales_criticos[:20],
        "articulos_prioridad_alta": [
            {**x, "stock": float(x["stock"])} for x in prioridad_alta
        ],
        "pedidos_atrasados": pedidos_atrasados,
        "nota": "El semáforo usa existencia real y requerimientos registrados; no inventa puntos de reorden.",
    }


def consumo_historico_materiales():
    """Trae el reporte de consumo histórico (kg surtidos) de materiales y resinas."""
    from aprovisionamiento_materiales.reportes_consumo import consumo_historico_materiales as _reporte
    return _reporte()


def respuesta_consumo_materiales():
    """
    Respuesta conversacional: cuántos materiales y resinas se han ocupado
    (surtido a producción) para fabricar los envases, en total histórico.
    Este dato ya se puede responder aunque la pantalla visual del "Registro
    de Consumo" siga en desarrollo, porque se calcula en vivo sobre lo que
    el módulo de Aprovisionamiento ya tiene registrado.
    """
    r = consumo_historico_materiales()

    lines = [
        "🧠 **Consumo histórico de materiales y resinas para los envases**",
        f"• Resina total usada: **{r['total_resinas_kg']:.2f} kg** "
        f"({r['num_resinas_distintas']} resina(s) distinta(s))",
        f"• Otros materiales usados (pigmento, master, bolsa, corrugado, etc.): "
        f"**{r['total_otros_kg']:.2f} kg**",
        f"• Total general surtido a producción: **{r['total_general_kg']:.2f} kg**",
    ]

    if r["resinas"]:
        lines.append("\n**Top resinas por consumo:**")
        for m in r["resinas"][:5]:
            lines.append(f"• {m['clave']} — {m['descripcion']}: {m['total_surtido']:.2f} {m['unidad']}")

    if r["otros_materiales"]:
        lines.append("\n**Top otros materiales por consumo:**")
        for m in r["otros_materiales"][:5]:
            lines.append(f"• {m['clave']} — {m['descripcion']}: {m['total_surtido']:.2f} {m['unidad']}")

    if not r["materiales"]:
        lines.append("\nTodavía no hay materiales surtidos registrados en Aprovisionamiento.")

    lines.append(f"\n_{r['nota']}_")
    return "\n".join(lines), r


def respuesta_experta(texto, term=None):
    """Respuesta conversacional especializada para el motor principal."""
    t = (texto or "").lower()

    if any(x in t for x in ("resumen de aprovisionamiento", "tablero de aprovisionamiento",
                            "riesgo de materiales", "riesgos de materiales",
                            "semáforo de materiales", "materiales críticos")):
        r = resumen_aprovisionamiento()
        crit = len(r["aprovisionamientos_riesgo"])
        return (
            f"🧠 **Control experto de aprovisionamiento**\n"
            f"• Aprovisionamientos: {r['aprovisionamientos_total']}\n"
            f"• Pendientes/enviados: {r['aprovisionamientos_pendientes']}\n"
            f"• Completos: {r['aprovisionamientos_completos']}\n"
            f"• En riesgo: {crit}\n"
            f"• Pedidos vencidos: {r['pedidos_atrasados']}\n\n"
            "Criterio: CRÍTICO = material requerido sin existencia; "
            "ALTO = existencia menor al requerimiento; MEDIO = hay cantidad pendiente de surtir."
        ), r

    r = analizar_aprovisionamiento(term=term)
    if not r["ok"]:
        return r["titulo"], r

    lines = [
        f"🧠 **{r['titulo']}**",
        f"Riesgo: **{r['nivel_riesgo']}** | Calidad de datos: **{r['calidad_datos']}%**",
        f"Pedido: {r['pedido'] or 'sin ligar'} | Lote: {r['lote'] or '—'}",
        f"Producto: {r['producto'] or '—'} {r['producto_descripcion']}",
    ]
    if r["dias_para_requerido"] is not None:
        lines.append(f"Días para fecha requerida: **{r['dias_para_requerido']}**")
    if r["kg_teoricos"]:
        lines.append(f"Material teórico por peso de pieza: **{r['kg_teoricos']:.3f} kg**")
    if r["kg_registrados"]:
        lines.append(f"Kg registrados en aprovisionamiento: **{r['kg_registrados']:.3f} kg**")

    lines.append("\n**Hallazgos**")
    lines.extend(f"• {x}" for x in r["hallazgos"])
    lines.append("\n**Acciones recomendadas**")
    lines.extend(f"• {x}" for x in r["recomendaciones"])

    return "\n".join(lines), r
