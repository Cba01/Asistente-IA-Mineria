"""Configuración y secretos del servicio, leídos del entorno (U3.3, Bloque 38).

Regla: la imagen se construye SIN secretos y el contenedor se arranca CON ellos.
- En Docker, las variables llegan desde compose.yaml, que las toma del .env de tu equipo.
- En tu equipo, sin Docker, load_dotenv() lee el .env de la raíz. En el contenedor ese
  archivo no existe (está en .dockerignore), así que solo cuentan las variables recibidas.

Nada se lee al importar salvo ese archivo: los valores se consultan dentro de funciones,
cuando se necesitan. Así el servicio arranca sin clave y /salud lo informa sin revelarla.
"""
import os

from dotenv import load_dotenv

load_dotenv()


class ModeloNoConfigurado(Exception):
    """Falta la clave de Gemini: es un problema de configuración conocido, no un error inesperado.
    servicio/errores.py lo convierte en 503."""


def entorno() -> str:
    """Dato de configuración: no es secreto y tiene valor por omisión."""
    return os.environ.get("ENTORNO", "desarrollo")


def modelo_configurado() -> bool:
    """Dice SI hay clave, nunca cuál es.

    Solo GEMINI_API_KEY: es la que declara .env.example y la que compose.yaml pasa al
    contenedor. Hasta el Bloque 44 también se aceptaba GOOGLE_API_KEY, un segundo nombre
    para la misma clave que no estaba documentado en ningún lado (docs/diario_de_friccion.md, fila 7).
    """
    return bool(os.environ.get("GEMINI_API_KEY"))


def exigir_modelo() -> None:
    """Se llama justo antes de usar Gemini. Un secreto no tiene valor por omisión: si falta, es un error."""
    if not modelo_configurado():
        raise ModeloNoConfigurado("Falta la variable de entorno GEMINI_API_KEY.")
