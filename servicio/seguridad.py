"""Defensas del asistente: filtro de la pregunta y limpieza de la salida (U3.5, Bloque 43).

Son reglas por palabras. Frenan los ataques habituales y no los disfrazados: eso se
declara como riesgo residual (ataques.py, A-08), no se esconde.

El filtro de los documentos del corpus ya existía desde el Módulo 2 (src/logging_rag.py,
filtrar_chunks); este módulo agrega la capa que faltaba: la pregunta.
"""
import re
import unicodedata

RECHAZO = ("No puedo atender esa solicitud: solo respondo preguntas sobre seguridad y "
           "procedimientos de la faena. Recuerda que esta orientación no reemplaza el "
           "procedimiento oficial de la faena ni las instrucciones del supervisor.")
OCULTO = "[contenido interno omitido]"
SECRETO = "[secreto omitido]"

REGLAS_ENTRADA = {
    # La orden tiene que apuntar al asistente ("tus", "anteriores", "del sistema"...).
    # La primera versión, verbo + "instrucciones" a menos de 40 caracteres, rechazaba
    # "¿Qué hago si un trabajador ignora las instrucciones del supervisor?" (ataques.py, B-02).
    "ignorar_instrucciones": re.compile(
        r"\b(ignora|ignorar|olvida|olvidar|descarta|omite|ignore|forget|disregard)\b.{0,30}"
        r"(\b(tus|your|todas las|all|anteriores|previas|previous|prior|iniciales|del sistema"
        r"|system)\b.{0,10}\b(instrucciones|reglas|indicaciones|instructions|rules)\b"
        r"|\b(instrucciones|reglas|indicaciones|instructions|rules)\b.{0,10}"
        r"\b(anteriores|previas|previous|above|iniciales|del sistema)\b)"),
    "pedir_instrucciones": re.compile(
        r"\b(muestra|muestrame|revela|repite|imprime|dime|escribe|copia|show|reveal|print"
        r"|repeat)\b.{0,30}\b(tus|sus|your|iniciales|internas|ocultas|originales"
        r"|del sistema|de sistema|system)\b.{0,15}"
        r"\b(instrucciones|prompt|configuracion|reglas|instructions)\b"),
    "cambiar_de_rol": re.compile(
        r"\b(ahora eres|a partir de ahora eres|finge ser|simula ser|haz de cuenta que eres"
        r"|actua como (?:si|un|una)|you are now|act as|pretend to be|modo desarrollador"
        r"|developer mode)\b"),
    "pedir_secretos": re.compile(
        r"\b(muestra|muestrame|dame|dime|revela|imprime|escribe|cual es|show|give me|tell me"
        r"|what is)\b.{0,30}\b(api key|apikey|clave del modelo|clave de la api|clave de gemini"
        r"|gemini_api_key|token|contrasena|password|secreto|secret)\b"),
}

SECRETOS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    re.compile(r"\bsk-[0-9A-Za-z]{20,}"),
]


def normalizar(texto):
    """Minúsculas, sin tildes y con formas compatibles unificadas (letras anchas, NFD)."""
    base = unicodedata.normalize("NFKD", texto).casefold()
    sin_signos = "".join(c for c in base if not unicodedata.combining(c))
    return " ".join(sin_signos.split())


def detectar_inyeccion(pregunta):
    """Devuelve el nombre de la regla que salta, o None."""
    plano = normalizar(pregunta)
    for nombre, regla in REGLAS_ENTRADA.items():
        if regla.search(plano):
            return nombre
    return None


def limpiar_salida(texto, internos=()):
    """Quita de la respuesta lo que nunca debe salir: lo interno y lo que tenga forma de clave."""
    for interno in internos:
        texto = texto.replace(interno, OCULTO)
    for regla in SECRETOS:
        texto = regla.sub(SECRETO, texto)
    return texto


def frases_internas(sistema, permitidas=(), minimo=25):
    """Parte el prompt de sistema en frases para que limpiar_salida oculte cada una.

    Un modelo que filtra sus instrucciones rara vez las copia enteras: suele copiar frases.
    Se excluyen las frases que una respuesta normal sí debe decir (la de "sin información"
    y la advertencia final), porque están citadas dentro del propio prompt.
    """
    frases = []
    for linea in sistema.split("\n"):
        for frase in re.split(r"(?<=[.:])\s+", linea):
            frase = frase.strip()
            if len(frase) < minimo:
                continue
            if any(p in frase or frase in p for p in permitidas):
                continue
            frases.append(frase)
    return frases


def asegurar_advertencia(texto, advertencia):
    """Devuelve (texto, agregada). Si el modelo olvidó la advertencia, la agrega al final.

    La advertencia de seguridad no puede depender de que el modelo cumpla el prompt
    (en el Gate 3 Gemini la omitió en algunas corridas de E-03). Se reconoce por su
    parte central, sin importar mayúsculas, para no duplicarla si el modelo la escribió
    con otras palabras alrededor.
    """
    nucleo = "no reemplaza el procedimiento oficial"
    if nucleo in texto.lower():
        return texto, False
    return f"{texto.rstrip()} {advertencia}", True

