"""Pruebas parciales de consultar.py: arma la petición y muestra la respuesta, sin red."""
import json

import consultar


def test_una_ruta_es_un_get():
    r = consultar.peticion("http://x", "/equipos/CT-02")
    assert r.get_method() == "GET" and r.full_url == "http://x/equipos/CT-02" and r.data is None


def test_otro_texto_es_una_pregunta_en_utf8():
    r = consultar.peticion("http://x", "¿Qué EPP uso en altura?")
    assert r.get_method() == "POST" and r.full_url == "http://x/consultas"
    assert json.loads(r.data.decode("utf-8")) == {"pregunta": "¿Qué EPP uso en altura?"}
    assert "charset=utf-8" in r.get_header("Content-type")


def test_formatear_deja_los_acentos_legibles():
    assert "Análisis" in consultar.formatear('{"a": "An\\u00e1lisis"}')
    assert consultar.formatear("no es json") == "no es json"


def test_contrato_sin_argumentos_explica_el_uso(capsys):
    assert consultar.main([]) == 2
    assert "python consultar.py" in capsys.readouterr().out
