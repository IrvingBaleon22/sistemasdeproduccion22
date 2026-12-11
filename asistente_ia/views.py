import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.urls import reverse, NoReverseMatch
from django.views.decorators.http import require_POST

from . import motor
from . import ai_engine


def _resolver_enlaces(enlaces):
    resueltos = []
    for enlace in enlaces or []:
        url = enlace.get('url')
        if not url and enlace.get('url_name'):
            try:
                url = reverse(enlace['url_name'])
            except NoReverseMatch:
                url = None
        if url:
            resueltos.append({'texto': enlace.get('texto', 'Ver más'), 'url': url})
    return resueltos


@login_required
@require_POST
def consultar(request):
    """
    Endpoint del asistente. Recibe {"mensaje": "..."} y responde con
    {"respuesta": "...", "sugerencias": [...], "enlaces": [...]}.

    Todo se resuelve LOCALMENTE contra la base de datos del sistema:
    no se llama a ninguna API externa ni de pago.
    """
    try:
        datos = json.loads(request.body.decode('utf-8') or '{}')
    except json.JSONDecodeError:
        datos = {}

    mensaje = (datos.get('mensaje') or '').strip()[:500]

    try:
        resultado = ai_engine.responder(mensaje, usuario=request.user)
    except Exception:
        resultado = {
            'respuesta': "Tuve un problema consultando esa información. Intenta reformular la pregunta.",
            'sugerencias': motor.SUGERENCIAS_INICIALES,
            'enlaces': [],
        }

    return JsonResponse({
        'respuesta': resultado.get('respuesta', ''),
        'sugerencias': resultado.get('sugerencias', []),
        'enlaces': _resolver_enlaces(resultado.get('enlaces', [])),
    })


@login_required
def analisis_aprovisionamiento(request, aprovisionamiento_id):
    """API estructurada del experto de aprovisionamiento."""
    from .experto_aprovisionamiento import analizar_aprovisionamiento
    resultado = analizar_aprovisionamiento(aprovisionamiento_id=aprovisionamiento_id)
    return JsonResponse(resultado)
