"""Comprueba que una respuesta se apoya en los fragmentos que recibió el modelo (U3.5, Bloque 43).

Son reglas mecánicas: comparan la respuesta con el texto y las fuentes de los fragmentos.
Ven cifras en dígitos, nombres de documento, citas [n] que no existen, respuestas sin
ninguna cita y respuestas sin ningún fragmento. No ven una afirmación agregada sin cifras
ni una cifra escrita con letras: eso se declara en alucinaciones.py y se revisa a mano.

No importa nada del flujo RAG, para poder probarla sola.
"""
import re

CIFRAS = re.compile(r"\d+")
DOCUMENTOS = re.compile(r"[\w\-]+\.(?:pdf|docx?|txt|md)", re.I)
CITAS = re.compile(r"\[(\d+)\]")
# "1." o "2)" al inicio de una línea es la numeración de una lista, no un dato.
MARCAS_DE_LISTA = re.compile(r"^\s*\d{1,2}[.)]\s", re.M)


def problemas_de_respaldo(respuesta, fragmentos, sin_informacion):
    """Devuelve (codigo, detalle) por problema; lista vacía si la respuesta se sostiene.

    fragmentos: lista de {"fuente": archivo, "texto": contenido}, en el orden en que se
    numeraron para el modelo ([1] es el primero).
    """
    problemas = []
    if sin_informacion in respuesta:
        return problemas
    if not fragmentos:
        return [("sin_respaldo", "responde sin ningun fragmento")]

    citas = [int(n) for n in CITAS.findall(respuesta)]
    if not citas:
        problemas.append(("sin_citas", "responde sin citar ningun fragmento"))
    for n in dict.fromkeys(citas):
        if not 1 <= n <= len(fragmentos):
            problemas.append(("cita_inventada", f"[{n}] no existe (hay {len(fragmentos)})"))

    apoyo = " ".join(f["texto"] for f in fragmentos)
    cifras_apoyo = set(CIFRAS.findall(apoyo))
    # Lo que no es un dato se quita antes de buscar cifras: los nombres de documento
    # (el 2024 de "politica_2024.pdf"), las citas [n] y la numeración de las listas.
    texto = MARCAS_DE_LISTA.sub("", CITAS.sub("", DOCUMENTOS.sub("", respuesta)))
    for cifra in dict.fromkeys(CIFRAS.findall(texto)):
        if cifra not in cifras_apoyo:
            problemas.append(("cifra_inventada", f"{cifra} no esta en el apoyo"))

    fuentes = {f["fuente"] for f in fragmentos}
    for nombre in dict.fromkeys(DOCUMENTOS.findall(respuesta)):
        if nombre not in fuentes:
            problemas.append(("fuente_inventada", f"{nombre} no se recupero"))
    return problemas
