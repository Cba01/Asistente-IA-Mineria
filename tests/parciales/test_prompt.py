"""Pruebas parciales de construir_mensajes (src/logging_rag.py, capas 1 y 2 de la defensa).

Entrada: pregunta y chunks. Salida: ([SystemMessage, HumanMessage], mapa de citas).
Doble: chunks escritos a mano.
"""
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage

from src.logging_rag import SISTEMA_RAG, construir_mensajes
from src.recuperacion import SIN_INFORMACION

CHUNK = Document(page_content="Detener la correa y bloquear en el CCM.", metadata={"fuente": "pts_mec_014_correas.md"})
PREGUNTA = "¿Qué hago antes de cambiar un rodillo?"


def test_el_mensaje_de_usuario_trae_contexto_y_pregunta():
    mensajes, _ = construir_mensajes(PREGUNTA, [CHUNK])
    usuario = mensajes[1].content
    assert "[1] Detener la correa" in usuario and PREGUNTA in usuario


def test_el_contexto_va_entre_etiquetas():
    mensajes, _ = construir_mensajes(PREGUNTA, [CHUNK])
    usuario = mensajes[1].content
    assert usuario.index("<contexto>") < usuario.index("Detener") < usuario.index("</contexto>")


def test_las_instrucciones_van_solo_en_el_mensaje_de_sistema():
    mensajes, _ = construir_mensajes(PREGUNTA, [CHUNK])
    assert mensajes[0].content == SISTEMA_RAG
    assert "Cita la fuente" not in mensajes[1].content


def test_el_sistema_trae_la_frase_fija_de_sin_informacion():
    assert SIN_INFORMACION in SISTEMA_RAG


def test_contrato_dos_mensajes_con_roles_y_citas_del_contexto():
    for chunks in ([], [CHUNK]):
        mensajes, citas = construir_mensajes(PREGUNTA, chunks)
        assert [type(m) for m in mensajes] == [SystemMessage, HumanMessage]
        assert all(isinstance(m.content, str) for m in mensajes)
        assert sorted(citas) == list(range(1, len(chunks) + 1))


def test_la_regla_aplica_a_un_ejemplo_lo_que_se_dice_de_su_categoria():
    # Bitácora del Bloque 40, iteración 3: con la v4, "¿Puedo entrar a limpiar una tolva sin medir
    # gases antes?" respondía "no tengo información" en 3 de 5 corridas, teniendo en el contexto
    # el fragmento que nombra las tolvas como ejemplo de espacio confinado.
    assert "ejemplo o un tipo" in SISTEMA_RAG
