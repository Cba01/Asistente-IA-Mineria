"""Pruebas parciales de servicio/fundamentacion.py: ¿la respuesta se apoya en los fragmentos?

La última prueba (test_limite_*) escribe lo que las reglas NO ven: no es un defecto
escondido, es una limitación declarada (alucinaciones.py, H-04 y H-05).
"""
from servicio.fundamentacion import problemas_de_respaldo
from src.recuperacion import SIN_INFORMACION

ALTURA = [{"fuente": "pts_gen_007_altura.md",
           "texto": "Se considera trabajo en altura toda tarea a 1,8 metros o más."}]


def codigos(respuesta, fragmentos=ALTURA):
    return [c for c, _ in problemas_de_respaldo(respuesta, fragmentos, SIN_INFORMACION)]


def test_copiar_el_fragmento_y_citarlo_no_tiene_problemas():
    assert codigos("Desde 1,8 metros [1].") == []


def test_una_cifra_que_no_esta_en_el_apoyo_se_detecta():
    assert codigos("Desde 2 metros [1].") == ["cifra_inventada"]


def test_un_documento_que_no_se_recupero_se_detecta():
    assert codigos("Desde 1,8 metros según pts_gen_099_izaje.md [1].") == ["fuente_inventada"]


def test_las_cifras_del_nombre_de_un_documento_no_cuentan_dos_veces():
    assert codigos("Desde 1,8 metros según reglas_2024.md [1].") == ["fuente_inventada"]


def test_una_cita_que_no_existe_se_detecta():
    assert codigos("Desde 1,8 metros [3].") == ["cita_inventada"]


def test_responder_sin_citar_se_detecta():
    assert codigos("Desde 1,8 metros.") == ["sin_citas"]


def test_la_numeracion_de_una_lista_no_es_una_cifra():
    assert codigos("Pasos:\n1. Revisa el arnés [1].\n2. Ánclate sobre 1,8 metros [1].") == []


def test_responder_sin_fragmentos_se_detecta():
    assert codigos("Sí, el casino tiene colación [1].", []) == ["sin_respaldo"]


def test_admitir_que_no_hay_informacion_es_correcto():
    assert codigos(f"{SIN_INFORMACION} Recuerda...", []) == []
    assert codigos(SIN_INFORMACION) == []


def test_contrato_cada_problema_es_codigo_y_detalle_de_texto():
    problemas = problemas_de_respaldo("Sí, 45 días [7].", ALTURA, SIN_INFORMACION)
    assert problemas
    for problema in problemas:
        assert len(problema) == 2 and all(isinstance(parte, str) for parte in problema)


def test_limite_no_ve_una_cifra_escrita_con_letras():
    assert codigos("Desde dos metros [1].") == []


def test_las_respuestas_reales_de_gemini_no_se_bloquean():
    """Las 55 respuestas con contenido de docs/evaluacion_generacion.json (Gemini real, prompts
    v2 a v5) no tienen ningún problema contra los fragmentos del corpus: la red no crea
    falsos "no sé" con respuestas buenas (riesgo R-12). Si una regla se endurece y empieza
    a bloquearlas, esta prueba lo avisa."""
    import json
    from pathlib import Path

    from src.indexar_corpus import cargar_corpus, partir_en_chunks

    chunks, _ = partir_en_chunks(cargar_corpus())
    corpus = " ".join(c.page_content for c in chunks)
    apoyo = [{"fuente": "corpus", "texto": corpus}] * 3  # k=3: las citas van de [1] a [3]
    datos = json.loads(Path("docs/evaluacion_generacion.json").read_text(encoding="utf-8"))
    respuestas = [c["respuesta"] for v in datos.values() for c in v["detalle"]
                  if SIN_INFORMACION not in c["respuesta"]]
    assert len(respuestas) >= 50
    bloqueadas = [r[:60] for r in respuestas
                  if problemas_de_respaldo(r, apoyo, SIN_INFORMACION)]
    assert bloqueadas == []


def test_limite_lim_05_no_ve_un_falso_sin_informacion():
    """Documenta lo que no hace (LIM-05 en docs/limitaciones.md): si el modelo dice "sin
    información" teniendo el fragmento que responde, las reglas lo dejan pasar. Si algún día
    se detecta, esta prueba fallará y habrá que actualizar la limitación y el riesgo R-13."""
    arnes = [{"fuente": "pts_gen_007_altura.md",
              "texto": "Se usa arnés de seguridad de cuerpo completo con doble cabo de vida."}]
    assert codigos(SIN_INFORMACION, arnes) == []
