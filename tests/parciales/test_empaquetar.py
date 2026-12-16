"""Pruebas parciales de armar_respuesta_final (src/servicio_rag.py): decide las fuentes de la respuesta.

Entrada: el dict de procesar_consulta. Salida: (texto con el bloque de fuentes, lista de archivos).
Doble: resultados escritos a mano.
"""
from src.servicio_rag import armar_respuesta_final


def resultado(**cambios):
    base = {"respuesta": "Bloquea [1] y verifica [2].", "sin_informacion": False,
            "citas_usadas": {1: "pts_mec_014_correas.md", 2: "pts_mec_014_correas.md"},
            "fuentes_contexto": ["pts_gen_002_bloqueo.md", "pts_mec_014_correas.md"],
            "detalle_citas": {1: "pts_mec_014_correas.md · Pasos", 2: "pts_mec_014_correas.md · Requisitos"}}
    return {**base, **cambios}


def test_con_citas_las_fuentes_son_las_citadas_sin_repetir():
    _, fuentes = armar_respuesta_final(resultado())
    assert fuentes == ["pts_mec_014_correas.md"]


def test_con_citas_el_texto_lista_cada_cita_con_su_seccion():
    texto, _ = armar_respuesta_final(resultado())
    assert "Fuentes:" in texto and "[2] pts_mec_014_correas.md · Requisitos" in texto


def test_sin_citas_usa_los_documentos_del_contexto():
    texto, fuentes = armar_respuesta_final(resultado(citas_usadas={}))
    assert fuentes == ["pts_gen_002_bloqueo.md", "pts_mec_014_correas.md"]
    assert "la respuesta no los citó" in texto


def test_sin_informacion_no_hay_fuentes():
    texto, fuentes = armar_respuesta_final(resultado(citas_usadas={}, sin_informacion=True,
                                                     respuesta="No tienen información."))
    assert fuentes == [] and texto == "No tienen información."


def test_contrato_texto_y_lista_de_archivos_sin_repetir():
    for r in (resultado(), resultado(citas_usadas={}),
              resultado(citas_usadas={}, sin_informacion=True), resultado(fuentes_contexto=[], citas_usadas={})):
        texto, fuentes = armar_respuesta_final(r)
        assert isinstance(texto, str) and isinstance(fuentes, list)
        assert all(isinstance(f, str) and f.endswith(".md") for f in fuentes)
        assert len(fuentes) == len(set(fuentes))
