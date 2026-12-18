"""Un único formato de error para todo el servicio (U3.2, Bloque 36).

Todos los errores responden con la misma forma:
    {"codigo": "...", "mensaje": "...", "campos": [...]}   ("campos" solo en los 422)

- "codigo" es estable, para que un programa lo compare;
- "mensaje" es para una persona;
- los 422 NUNCA repiten el valor recibido: una pregunta puede traer datos personales
  (por ejemplo "¿el trabajador T-2045 puede subir?") y el error podría terminar en un log.

Errores previstos (404, 405, 422, 503) se explican con detalle hacia fuera.
Errores imprevistos (500) se explican con lo mínimo hacia fuera y, hacia dentro,
solo el método, la ruta y el TIPO de excepción: el mensaje de una excepción puede
traer partes del prompt, de la pregunta o de una clave.
"""
import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from servicio.config import ModeloNoConfigurado
from servicio.logica import NoEncontrado
from src.servicio_rag import VersionNoAprobada

logger = logging.getLogger("servicio")

CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido"}
MENSAJES = {404: "La ruta no existe.", 405: "Ese método no está permitido en esta ruta."}


class JSONUtf8(JSONResponse):
    """JSON que declara su codificación. Sin "charset=utf-8", PowerShell 5.1 lee la respuesta
    como Latin-1 y los acentos salen rotos ("AnÃ¡lisis"): prueba de transferencia, T-07."""

    media_type = "application/json; charset=utf-8"


def error(estado: int, codigo: str, mensaje: str, **extra) -> JSONResponse:
    return JSONUtf8(status_code=estado, content={"codigo": codigo, "mensaje": mensaje, **extra})


async def entrada_invalida(request, exc):
    campos = []
    for e in exc.errors():
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        campos.append({"campo": ".".join(partes) or "cuerpo", "problema": e["msg"]})
    return error(422, "entrada_invalida", "La petición no cumple el formato esperado.", campos=campos)


async def no_encontrado(request, exc):
    return error(404, "no_encontrado", str(exc))


async def error_http(request, exc):
    # 404 de una ruta que no existe y 405 de un método no permitido, que lanza FastAPI.
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    mensaje = MENSAJES.get(exc.status_code, str(exc.detail))
    return error(exc.status_code, codigo, mensaje)


async def prompt_no_aprobado(request, exc):
    # Supervisión humana del Gate 2: con un prompt sin aprobar el servicio no responde.
    logger.error("consulta rechazada: la versión del prompt no está aprobada")
    return error(503, "prompt_no_aprobado",
                 "El servicio está detenido: la versión del prompt no está aprobada.")


async def modelo_no_configurado(request, exc):
    logger.error("consulta rechazada: falta la clave del modelo (GEMINI_API_KEY)")
    return error(503, "modelo_no_configurado",
                 "El servicio no tiene configurada la clave del modelo; solo responde los "
                 "endpoints de equipos y trabajadores.")


def _es_cuota_agotada(exc: Exception) -> bool:
    texto = str(exc)
    return "429" in texto or "RESOURCE_EXHAUSTED" in texto


async def error_interno(request, exc):
    logger.error("error interno en %s %s: %s", request.method, request.url.path, type(exc).__name__)
    if _es_cuota_agotada(exc):
        return error(503, "modelo_no_disponible",
                     "El modelo no está disponible o se agotó la cuota. Intenta en un minuto.")
    return error(500, "error_interno", "Ocurrió un error inesperado.")


def registrar(app) -> None:
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(NoEncontrado, no_encontrado)
    app.add_exception_handler(VersionNoAprobada, prompt_no_aprobado)
    app.add_exception_handler(ModeloNoConfigurado, modelo_no_configurado)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(Exception, error_interno)
