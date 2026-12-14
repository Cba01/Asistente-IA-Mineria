"""La capa HTTP del Asistente IA de Seguridad Minera (U3.2, Bloque 35).

Cada endpoint recibe datos ya validados por los modelos de esquemas.py, llama a una
sola función de logica.py y devuelve el resultado con la forma del modelo. La lógica
de negocio no vive aquí.

Arranque, desde la raíz del repo:  uvicorn servicio.main:app --reload
Documentación:                     http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI, HTTPException

from servicio import logica
from servicio.esquemas import CertificacionesTrabajador, Consulta, EstadoEquipo, Respuesta

app = FastAPI(
    title="Asistente IA de Seguridad Minera",
    version="0.1.0",
    description="Responde preguntas de seguridad minera citando los procedimientos y la "
                "normativa del corpus, e informa el estado de equipos y las certificaciones "
                "de trabajadores a partir de datos simulados. No reemplaza el PTS de la faena "
                "ni las instrucciones del supervisor.",
)


@app.get("/salud", tags=["sistema"], summary="Comprobar que el servicio responde")
def salud():
    return {"estado": "ok"}


@app.post("/consultas", response_model=Respuesta, tags=["consultas"],
          summary="Hacer una pregunta de seguridad")
def consultar(consulta: Consulta):
    """Responde con citas a los documentos del corpus y devuelve el trace_id de la consulta."""
    texto, fuentes, trace_id = logica.responder(consulta.pregunta)
    return Respuesta(respuesta=texto, fuentes=fuentes, trace_id=trace_id)


@app.get("/equipos/{codigo}", response_model=EstadoEquipo, tags=["equipos"],
         summary="Consultar el estado de un equipo")
def consultar_equipo(codigo: str):
    """Estado operativo, bloqueo y vigencia de la mantención, según los datos simulados."""
    try:
        return logica.estado_equipo(codigo)
    except logica.NoEncontrado as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.get("/trabajadores/{codigo}/certificaciones", response_model=CertificacionesTrabajador,
         tags=["trabajadores"], summary="Consultar las certificaciones de un trabajador")
def consultar_certificaciones(codigo: str):
    """Cursos de seguridad con su vencimiento y avisos de vencidos o por vencer (30 días)."""
    try:
        return logica.certificaciones(codigo)
    except logica.NoEncontrado as error:
        raise HTTPException(status_code=404, detail=str(error))
