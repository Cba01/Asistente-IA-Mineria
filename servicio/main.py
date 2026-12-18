"""La capa HTTP del Asistente IA de Seguridad Minera (U3.2, Bloques 35 y 36).

Cada endpoint recibe datos ya validados por los modelos de esquemas.py, llama a una
sola función de logica.py y devuelve el resultado con la forma del modelo. La lógica
de negocio no vive aquí, y los errores tampoco: servicio/errores.py los convierte
todos al mismo formato ({"codigo", "mensaje", "campos"}).

Arranque, desde la raíz del repo:  uvicorn servicio.main:app --reload
Documentación:                     http://127.0.0.1:8000/docs
"""
from typing import Annotated

from fastapi import FastAPI, Path

from servicio import config, logica
from servicio.errores import JSONUtf8, registrar
from servicio.esquemas import (PATRON_EQUIPO, PATRON_TRABAJADOR, CertificacionesTrabajador,
                               Consulta, ErrorRespuesta, EstadoEquipo, Respuesta)

app = FastAPI(
    default_response_class=JSONUtf8,  # charset=utf-8 en cada respuesta (T-07)
    title="Asistente IA de Seguridad Minera",
    version="0.3.0",
    description="Responde preguntas de seguridad minera citando los procedimientos y la "
                "normativa del corpus, e informa el estado de equipos y las certificaciones "
                "de trabajadores a partir de datos simulados. No reemplaza el PTS de la faena "
                "ni las instrucciones del supervisor.",
)
registrar(app)

# Errores posibles de cada endpoint, para que aparezcan en /docs.
E404 = {404: {"model": ErrorRespuesta, "description": "El código tiene buen formato pero no existe."}}
E422 = {422: {"model": ErrorRespuesta, "description": "Entrada inválida (no repite el valor recibido)."}}
E503 = {503: {"model": ErrorRespuesta,
              "description": "Prompt no aprobado, falta la clave del modelo, o el modelo está sin cuota."}}
E500 = {500: {"model": ErrorRespuesta, "description": "Error inesperado, sin detalles internos."}}

CodigoEquipo = Annotated[str, Path(pattern=PATRON_EQUIPO, description="Código del equipo, por ejemplo CT-02.",
                                   examples=["CT-02"])]
CodigoTrabajador = Annotated[str, Path(pattern=PATRON_TRABAJADOR,
                                       description="Código del trabajador, por ejemplo T-1023.",
                                       examples=["T-1023"])]


@app.get("/salud", tags=["sistema"], summary="Comprobar que el servicio responde")
def salud():
    """Dice si el servicio tiene la clave del modelo, pero nunca cuál es."""
    return {"estado": "ok", "entorno": config.entorno(),
            "modelo": "configurado" if config.modelo_configurado() else "sin clave"}


@app.post("/consultas", response_model=Respuesta, tags=["consultas"],
          summary="Hacer una pregunta de seguridad", responses={**E422, **E503, **E500})
def consultar(consulta: Consulta):
    """Responde con citas a los documentos del corpus y devuelve el trace_id de la consulta."""
    texto, fuentes, trace_id = logica.responder(consulta.pregunta)
    return Respuesta(respuesta=texto, fuentes=fuentes, trace_id=trace_id)


@app.get("/equipos/{codigo}", response_model=EstadoEquipo, tags=["equipos"],
         summary="Consultar el estado de un equipo", responses={**E404, **E422})
def consultar_equipo(codigo: CodigoEquipo):
    """Estado operativo, bloqueo y vigencia de la mantención, según los datos simulados."""
    return logica.estado_equipo(codigo)


@app.get("/trabajadores/{codigo}/certificaciones", response_model=CertificacionesTrabajador,
         tags=["trabajadores"], summary="Consultar las certificaciones de un trabajador",
         responses={**E404, **E422})
def consultar_certificaciones(codigo: CodigoTrabajador):
    """Cursos de seguridad con su vencimiento y avisos de vencidos o por vencer (30 días)."""
    return logica.certificaciones(codigo)
