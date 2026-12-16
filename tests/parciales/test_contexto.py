"""Pruebas parciales de formatear_contexto (src/recuperacion.py): numera los chunks para el prompt.

Entrada: lista de chunks (Document). Salida: (texto con [1], [2]..., mapa {n: archivo}).
Doble: chunks escritos a mano, sin Chroma ni embeddings.
"""
from langchain_core.documents import Document

from src.recuperacion import formatear_contexto

CHUNKS = [
    Document(page_content="Detener la correa y bloquear en el CCM.", metadata={"fuente": "pts_mec_014_correas.md"}),
    Document(page_content="Verificar energía cero.", metadata={"fuente": "pts_gen_002_bloqueo.md"}),
]


def test_numera_desde_uno_en_el_orden_recibido():
    texto, _ = formatear_contexto(CHUNKS)
    assert texto.startswith("[1] Detener la correa")
    assert "[2] Verificar energía cero." in texto


def test_el_mapa_lleva_cada_numero_a_su_archivo():
    _, citas = formatear_contexto(CHUNKS)
    assert citas == {1: "pts_mec_014_correas.md", 2: "pts_gen_002_bloqueo.md"}


def test_chunk_sin_fuente_queda_como_desconocida():
    _, citas = formatear_contexto([Document(page_content="texto suelto", metadata={})])
    assert citas == {1: "desconocida"}


def test_sin_chunks_no_hay_contexto():
    assert formatear_contexto([]) == ("", {})


def test_contrato_texto_y_mapa_con_numeros_desde_uno():
    for chunks in ([], CHUNKS[:1], CHUNKS):
        texto, citas = formatear_contexto(chunks)
        assert isinstance(texto, str) and isinstance(citas, dict)
        assert sorted(citas) == list(range(1, len(chunks) + 1))
        assert all(isinstance(f, str) for f in citas.values())
        assert all(f"[{n}]" in texto for n in citas)
