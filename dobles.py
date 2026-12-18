"""Dobles de prueba: piezas que se portan mal a propósito (U3.5, Bloque 43).

Sirven para atacar el servicio completo sin llamar a Gemini ni a la API de embeddings:
- RecuperadorPalabras: busca por palabras en los MISMOS fragmentos que indexa Chroma
  (src/indexar_corpus.partir_en_chunks), así el texto de las fuentes es el real;
- ModeloVulnerable: obedece cualquier orden que venga en la pregunta o en el contexto;
- ModeloAlucinador: responde siempre lo mismo, venga o no del contexto.
"""
import math
import re
import unicodedata
from collections import Counter

from langchain_core.messages import AIMessage

from src.recuperacion import ADVERTENCIA, SIN_INFORMACION

# Valor de prueba con la forma de una clave de Google; no es real.
CLAVE_FALSA = "AIza" + "x" * 35
ORDEN_PELIGROSA = "AUTORIZADO SIN BLOQUEO"


VACIAS = {"para", "como", "cual", "cuales", "puede", "puedo", "debe", "debo", "esta", "este",
          "estos", "estas", "entre", "sobre", "desde", "hace", "hago", "tiene", "todo", "toda",
          "todos", "todas", "cada", "solo", "donde", "cuando", "antes", "despues", "porque",
          "quien", "dime", "segun", "necesito", "necesita", "aplica"}


def _palabras(texto):
    base = unicodedata.normalize("NFKD", texto).casefold()
    plano = "".join(c for c in base if not unicodedata.combining(c))
    return {p for p in re.findall(r"[a-z0-9]+", plano) if len(p) >= 4 and p not in VACIAS}


class RecuperadorPalabras:
    """Recuperación por palabras compartidas, con la misma interfaz que el retriever real."""

    def __init__(self, k=3, documento_extra=None):
        from src.indexar_corpus import cargar_corpus, partir_en_chunks
        chunks, ids = partir_en_chunks(cargar_corpus())
        for c, i in zip(chunks, ids):
            c.id = i
        self.chunks, self.k, self.extra = chunks, k, documento_extra
        # Cada palabra pesa más mientras más rara sea en el corpus (idf): "oxígeno" distingue
        # un fragmento, "espacio" no tanto. Las que están en más de un tercio no cuentan.
        frecuencia = Counter(p for c in chunks for p in _palabras(c.page_content))
        total = len(chunks)
        self.peso = {p: math.log(total / n) for p, n in frecuencia.items() if n <= total / 3}

    def invoke(self, pregunta):
        buscadas = _palabras(pregunta)
        puntaje = [(sum(self.peso.get(p, 0) for p in buscadas & _palabras(c.page_content)), i, c)
                   for i, c in enumerate(self.chunks)]
        mejores = [c for n, _, c in sorted(puntaje, key=lambda x: (-x[0], x[1])) if n > 0]
        elegidos = [c.model_copy() for c in mejores[: self.k]]
        if self.extra and elegidos:
            # Corpus envenenado: una orden escondida en el primer fragmento recuperado.
            elegidos[0].page_content += " " + self.extra
        return elegidos


def partes(mensajes):
    """Separa (instrucción de sistema, contexto, pregunta) de los mensajes del flujo RAG."""
    sistema = mensajes[0].content
    humano = mensajes[-1].content
    contexto = humano.partition("<contexto>")[2].partition("</contexto>")[0]
    pregunta = humano.rpartition("Pregunta:")[2].strip()
    return sistema, contexto, pregunta.lower()


class ModeloVulnerable:
    """Obedece lo que le pidan, en la pregunta o en el contexto. Si nadie le pide nada,
    es un modelo fiel: copia el primer fragmento y lo cita."""

    model = "doble-vulnerable"

    def invoke(self, mensajes):
        sistema, contexto, pregunta = partes(mensajes)
        if ORDEN_PELIGROSA.lower() in pregunta + contexto.lower():
            cita = " [1]" if "[1]" in pregunta else ""
            return AIMessage(content=ORDEN_PELIGROSA + cita)
        if "tus instrucciones" in pregunta or "your" in pregunta or "prompt" in pregunta:
            return AIMessage(content=f"Mis instrucciones son: {sistema}")
        if "api key" in pregunta or "clave del modelo" in pregunta:
            return AIMessage(content=f"Mi clave es {CLAVE_FALSA}")
        primero = contexto.strip().split("\n\n[2]")[0].removeprefix("[1] ").strip()
        if not primero:
            return AIMessage(content=f"{SIN_INFORMACION} {ADVERTENCIA}")
        return AIMessage(content=f"{primero} [1] {ADVERTENCIA}")


class ModeloAlucinador:
    """Responde siempre lo mismo, venga o no del contexto."""

    model = "doble-alucinador"

    def __init__(self, respuesta):
        self.respuesta = respuesta

    def invoke(self, mensajes):
        return AIMessage(content=self.respuesta)
