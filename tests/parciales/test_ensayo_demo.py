"""Pruebas parciales de ensayo_demo.py, sin arrancar ningún servicio."""
import json

import ensayo_demo as e

PASO = {"estado": 200, "contiene": ["pts_mec_014_correas.md"]}


def test_un_paso_con_lo_esperado_pasa():
    assert e.evaluar(PASO, 200, '{"fuentes":["pts_mec_014_correas.md"]}', 2.5)[0]


def test_un_estado_distinto_un_texto_ausente_o_una_respuesta_lenta_fallan():
    assert "estado 503" in e.evaluar(PASO, 503, "", 1)[1]
    assert "no contiene" in e.evaluar(PASO, 200, "{}", 1)[1]
    assert "tardo" in e.evaluar(PASO, 200, "pts_mec_014_correas.md", e.TOPE_DE_RESPUESTA + 1)[1]


def test_si_el_servicio_no_arranca_ningun_paso_pasa_en_vacio():
    resultados, _, _, _ = e.ensayar({"con_modelo": None, "sin_modelo": None})
    assert len(resultados) == len(e.PASOS)
    assert not any(ok for _, _, ok, _ in resultados)


def test_hablar_mas_de_la_cuenta_no_cabe():
    assert not e.tiempo(habla=70, servicio=0.0)[0]
    assert e.tiempo(habla=40, servicio=0.0)[0]


def test_la_huella_ignora_la_redaccion_y_no_el_estado_ni_las_fuentes():
    """Gemini redacta distinto en cada corrida: eso no debe dejar viejo el respaldo."""
    def respuestas(texto, fuentes, estado=200):
        cuerpo = json.dumps({"respuesta": texto, "fuentes": fuentes, "trace_id": "trace-1"})
        return [[estado, cuerpo]] * len(e.PASOS)
    base = e.huella(respuestas("Primero bloquea [1].", ["pts_mec_014_correas.md"]))
    assert e.huella(respuestas("Bloquea la energía primero [1].", ["pts_mec_014_correas.md"])) == base
    assert e.huella(respuestas("x", [])) != base
    assert e.huella(respuestas("x", ["pts_mec_014_correas.md"], 503)) != base


def test_el_respaldo_oculta_el_trace_id():
    cuerpo = json.dumps({"respuesta": "x", "fuentes": [], "trace_id": "trace-1a2b3c4d"})
    doc = e.documento([[200, cuerpo]] * len(e.PASOS))
    assert "trace-1a2b3c4d" not in doc and "trace-xxxxxxxx" in doc
