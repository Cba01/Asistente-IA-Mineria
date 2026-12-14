"""El contrato del servicio: qué entra y qué sale de cada endpoint (U3.2, Bloque 35).

Cada campo lleva una descripción y los de entrada un ejemplo, para que la
documentación automática de /docs explique la API sin tener que leer el código.
Aquí no hay lógica: solo la forma de los datos.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PREGUNTA_EJEMPLO = "¿Qué debo hacer antes de cambiar un rodillo de la correa?"

# Formato de los códigos de los datos simulados. Se aceptan en minúscula (ct-02) y la
# lógica los normaliza. Un código con otro formato es un 422; uno con el formato
# correcto que no existe es un 404.
PATRON_EQUIPO = r"^[A-Za-z]{2}-\d{2}$"
PATRON_TRABAJADOR = r"^[Tt]-\d{4}$"


class Consulta(BaseModel):
    # Quita los espacios de los bordes ANTES de validar: "   " queda vacía y se rechaza con 422,
    # en vez de llegar al modelo y gastar una consulta.
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=3,
        max_length=1000,
        description="Pregunta de seguridad, en lenguaje natural, de 3 a 1000 caracteres "
                    "(sin contar los espacios de los bordes).",
        examples=[PREGUNTA_EJEMPLO],
    )


class Respuesta(BaseModel):
    respuesta: str = Field(
        description="Texto de la respuesta, con citas [n] a los documentos y la advertencia final. "
                    "Si el corpus no cubre la pregunta, lo dice en vez de inventar.")
    fuentes: list[str] = Field(
        description="Archivos del corpus que respaldan la respuesta; vacía si no hay información.")
    trace_id: str = Field(
        description="Identificador de la consulta, para buscarla en logs/rag.jsonl.")


class EstadoEquipo(BaseModel):
    codigo: str = Field(description="Código del equipo en la faena, por ejemplo CT-02.")
    nombre: str = Field(description="Nombre y ubicación del equipo.")
    estado: str = Field(description="Estado operativo según los datos simulados.")
    bloqueado: bool = Field(description="True si el equipo tiene un bloqueo de energías instalado.")
    proxima_mantencion: str = Field(description="Fecha de la mantención programada (AAAA-MM-DD).")
    estado_mantencion: Literal["vigente", "vencido"] = Field(
        description="'vencido' si la fecha de la mantención programada ya pasó.")


class Certificacion(BaseModel):
    curso: str = Field(description="Nombre del curso de seguridad.")
    vence: str = Field(description="Fecha de vencimiento (AAAA-MM-DD).")
    estado: Literal["vigente", "vencido"] = Field(description="Estado del curso a la fecha de hoy.")
    dias_para_vencer: int = Field(description="Días que faltan para el vencimiento; negativo si ya venció.")


class CertificacionesTrabajador(BaseModel):
    codigo: str = Field(description="Código del trabajador, por ejemplo T-1023.")
    certificaciones: list[Certificacion] = Field(description="Cursos del trabajador con su estado.")
    avisos: list[str] = Field(
        description="Cursos vencidos o que vencen en 30 días o menos; vacía si no hay nada que avisar.")


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla ('cuerpo' si el JSON está mal formado).")
    problema: str = Field(description="Qué regla incumple. Nunca repite el valor recibido.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Código estable del error, por ejemplo 'no_encontrado'.")
    mensaje: str = Field(description="Explicación del error para una persona.")
    campos: list[CampoInvalido] | None = Field(
        default=None, description="Detalle por campo; solo en los errores 422.")
