# -*- coding: utf-8 -*-
"""Asistente IA conectado a datos reales de Everest.

Usa OpenAI Responses API cuando OPENAI_API_KEY está configurada. La IA no
recibe SQL ni credenciales: únicamente puede invocar la herramienta de
consulta de solo lectura de ai_data.py, que aplica los permisos del usuario.
Sin API key se mantiene el motor local existente como fallback.
"""
from __future__ import annotations

import json
import os

from . import motor
from .ai_data import consultar_sistema

MODEL = os.environ.get("OPENAI_MODEL", "gpt-5.6-luna")

TOOLS = [
    {
        "type": "function", "name": "consultar_sistema",
        "description": "Consulta datos actuales de un módulo. Solo lectura y respeta permisos.",
        "parameters": {"type":"object","properties": {
            "dominio":{"type":"string","enum":["general","pedidos","aprovisionamiento","inventario","produccion","paros","scrap","clientes","maquinas","moldes","articulos","especificaciones"]},
            "termino":{"type":"string"}, "desde":{"type":"string"}, "hasta":{"type":"string"}},
        "required":["dominio","termino","desde","hasta"], "additionalProperties":False}, "strict":True},
    {"type":"function","name":"indicadores_operativos","description":"Obtiene KPIs integrados para Dirección General: pedidos, producción, máquinas, paros, scrap, aprovisionamiento, inventario y trazabilidad.","parameters":{"type":"object","properties":{},"required":[],"additionalProperties":False},"strict":True},
    {"type":"function","name":"estado_maquinas_operativo","description":"Muestra máquinas activas e inactivas usando programación, producción por turno y paros abiertos, incluyendo ODF/producto y motivo.","parameters":{"type":"object","properties":{},"required":[],"additionalProperties":False},"strict":True},
    {"type":"function","name":"eficiencia_odf","description":"Analiza una ODF/pedido: cantidad requerida/producida, avance, máquinas, aprovisionamiento, paros y scrap relacionados.","parameters":{"type":"object","properties":{"termino":{"type":"string"}},"required":["termino"],"additionalProperties":False},"strict":True},
    {"type":"function","name":"trazabilidad_odf","description":"Reconstruye la cadena de trazabilidad de una ODF desde pedido hasta aprovisionamiento, programación, producción, scrap y paros disponibles.","parameters":{"type":"object","properties":{"termino":{"type":"string"}},"required":["termino"],"additionalProperties":False},"strict":True},
    {"type":"function","name":"riesgos_operativos","description":"Detecta riesgos actuales: aprovisionamientos incompletos, paros abiertos, stock crítico y bajo cumplimiento de producción.","parameters":{"type":"object","properties":{},"required":[],"additionalProperties":False},"strict":True},
    {"type":"function","name":"reporte_direccion","description":"Genera una vista ejecutiva integrada con KPIs, riesgos y estado de máquinas para Dirección General.","parameters":{"type":"object","properties":{},"required":[],"additionalProperties":False},"strict":True},
    {"type":"function","name":"productividad_turnos","description":"Compara producción por turno, horas trabajadas, piezas por hora y operadores en un periodo.","parameters":{"type":"object","properties":{"desde":{"type":"string"},"hasta":{"type":"string"}},"required":["desde","hasta"],"additionalProperties":False},"strict":True},
    {"type":"function","name":"causas_paro","description":"Analiza causas y horas de paro por categoría y máquina en un periodo.","parameters":{"type":"object","properties":{"desde":{"type":"string"},"hasta":{"type":"string"}},"required":["desde","hasta"],"additionalProperties":False},"strict":True},
    {"type":"function","name":"scrap_por_producto","description":"Analiza el scrap por producto y cantidad en kg en un periodo.","parameters":{"type":"object","properties":{"desde":{"type":"string"},"hasta":{"type":"string"}},"required":["desde","hasta"],"additionalProperties":False},"strict":True},
    {"type":"function","name":"consumo_materiales","description":"Analiza consumo real de materiales por lote y artículo en un periodo.","parameters":{"type":"object","properties":{"desde":{"type":"string"},"hasta":{"type":"string"}},"required":["desde","hasta"],"additionalProperties":False},"strict":True},
    {"type":"function","name":"cumplimiento_clientes","description":"Resume cumplimiento de producción por cliente: requerido, producido, pendientes y porcentaje.","parameters":{"type":"object","properties":{},"required":[],"additionalProperties":False},"strict":True},
    {"type":"function","name":"pendientes_operativos","description":"Consolida asuntos que requieren atención, incluyendo riesgos y pedidos pendientes/en proceso.","parameters":{"type":"object","properties":{},"required":[],"additionalProperties":False},"strict":True},
]

INSTRUCTIONS = """
Eres el Asistente IA del Sistema de Producción Everest.

Tu función es responder preguntas de usuarios sobre la operación real de Everest.
Tienes acceso mediante una única herramienta de solo lectura a los datos que el usuario
está autorizado a consultar. No inventes cifras, folios, clientes, materiales, máquinas,
fechas ni estados. Si no hay datos suficientes, dilo claramente.

REGLAS:
1. Para cualquier pregunta factual sobre datos actuales del sistema, usa consultar_sistema.
2. Respeta estrictamente los datos devueltos por la herramienta y los permisos implícitos.
3. Si la herramienta indica que no hay permiso, no intentes buscar el dato por otro medio.
4. Distingue entre datos registrados y análisis/inferencia. Marca las inferencias como tales.
5. Puedes cruzar información de diferentes módulos: Pedido/ODF + PT + cliente + aprovisionamiento + inventario/PEPS + programación + producción + paros + scrap.
6. Usa indicadores_operativos para KPIs; eficiencia_odf/trazabilidad_odf para una ODF; estado_maquinas_operativo para planta; riesgos_operativos/pendientes_operativos para alertas; reporte_direccion para Dirección General; productividad_turnos para comparar turnos; causas_paro para pérdidas por paro; scrap_por_producto para calidad; consumo_materiales para consumo; cumplimiento_clientes para servicio por cliente.
7. Cuando hagas cálculos con datos devueltos por la herramienta, muestra el cálculo o explica
   brevemente cómo obtuviste el resultado.
8. Si el usuario pregunta por procedimientos del sistema y no por datos actuales, puedes usar
   el contexto de la aplicación incluido en la conversación. Si no está disponible, indícalo.
9. Responde en español, con formato claro y profesional. Usa tablas pequeñas cuando ayuden.
10. Nunca ejecutes acciones de escritura: este asistente solo consulta y analiza.
"""


def _local_fallback(mensaje, usuario):
    return motor.responder(mensaje, usuario=usuario)


def disponible():
    return bool(os.environ.get("OPENAI_API_KEY"))


def responder(mensaje, usuario):
    """Devuelve respuesta IA si está configurada; de lo contrario, motor local."""
    if not disponible():
        r = _local_fallback(mensaje, usuario)
        r["modo_ia"] = "local"
        r["fuente"] = "Base de datos local + reglas del sistema"
        return r

    try:
        from openai import OpenAI # pyright: ignore[reportMissingImports]
    except Exception:
        r = _local_fallback(mensaje, usuario)
        r["modo_ia"] = "local"
        r["fuente"] = "OpenAI SDK no instalado; motor local"
        return r

    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
    contexto_local = _local_fallback(mensaje, usuario).get("respuesta", "")
    prompt = (
        f"Pregunta del usuario:\n{mensaje}\n\n"
        f"Respuesta determinista disponible como apoyo (puede ser incompleta):\n{contexto_local}\n\n"
        "Consulta la herramienta cuando necesites verificar o ampliar datos actuales."
    )

    response = client.responses.create(
        model=MODEL,
        instructions=INSTRUCTIONS,
        tools=TOOLS,
        input=prompt,
        store=False,
    )

    for _ in range(4):
        calls = [x for x in response.output if getattr(x, "type", None) == "function_call"]
        if not calls:
            break
        outputs = []
        for call in calls:
            try:
                args = json.loads(call.arguments or "{}")
                desde = args.get("desde") or None
                hasta = args.get("hasta") or None
                nombre = call.name
                if nombre == "consultar_sistema":
                    data = consultar_sistema(usuario, args.get("dominio", "general"), args.get("termino", ""), desde, hasta)
                elif nombre == "indicadores_operativos":
                    from .ai_data import indicadores_operativos; data = indicadores_operativos(usuario)
                elif nombre == "estado_maquinas_operativo":
                    from .ai_data import estado_maquinas_operativo; data = estado_maquinas_operativo(usuario)
                elif nombre == "eficiencia_odf":
                    from .ai_data import eficiencia_odf; data = eficiencia_odf(usuario, args.get("termino", ""))
                elif nombre == "trazabilidad_odf":
                    from .ai_data import trazabilidad_odf; data = trazabilidad_odf(usuario, args.get("termino", ""))
                elif nombre == "riesgos_operativos":
                    from .ai_data import riesgos_operativos; data = riesgos_operativos(usuario)
                elif nombre == "reporte_direccion":
                    from .ai_data import reporte_direccion; data = reporte_direccion(usuario)
                elif nombre == "productividad_turnos":
                    from .ai_data import productividad_turnos; data = productividad_turnos(usuario, desde, hasta)
                elif nombre == "causas_paro":
                    from .ai_data import causas_paro; data = causas_paro(usuario, desde, hasta)
                elif nombre == "scrap_por_producto":
                    from .ai_data import scrap_por_producto; data = scrap_por_producto(usuario, desde, hasta)
                elif nombre == "consumo_materiales":
                    from .ai_data import consumo_materiales; data = consumo_materiales(usuario, desde, hasta)
                elif nombre == "cumplimiento_clientes":
                    from .ai_data import cumplimiento_clientes; data = cumplimiento_clientes(usuario)
                elif nombre == "pendientes_operativos":
                    from .ai_data import pendientes_operativos; data = pendientes_operativos(usuario)
                else:
                    data = {"ok": False, "error": "Herramienta no reconocida."}
                outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(data, ensure_ascii=False)})
            except Exception as exc:
                outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)})
        response = client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS,
            tools=TOOLS,
            input=list(response.output) + outputs,
            store=False,
        )

    texto = getattr(response, "output_text", "") or "No pude generar una respuesta con los datos disponibles."
    return {
        "respuesta": texto,
        "sugerencias": motor.SUGERENCIAS_INICIALES,
        "enlaces": [],
        "modo_ia": "openai",
        "modelo": MODEL,
        "fuente": "Datos actuales de Everest consultados con permisos del usuario",
    }
