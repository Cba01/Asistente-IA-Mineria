"""Pruebas parciales de la configuración (servicio/config.py).

Entrada: variables de entorno. Salida: entorno, si hay clave, y el error cuando falta.
Doble: monkeypatch fija variables falsas y las deshace al terminar. Nunca se lee el entorno real:
las pruebas que dependen de la ausencia de clave la borran explícitamente. También se borra
GOOGLE_API_KEY, que LangChain lee por su cuenta, para que una clave del equipo no cambie el resultado.
"""
import pytest

from servicio import config


@pytest.fixture
def sin_clave(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)


def test_entorno_por_omision_es_desarrollo(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)
    assert config.entorno() == "desarrollo"


def test_entorno_toma_el_valor_de_la_variable(monkeypatch):
    monkeypatch.setenv("ENTORNO", "produccion")
    assert config.entorno() == "produccion"


def test_sin_clave_el_modelo_no_esta_configurado(sin_clave):
    assert config.modelo_configurado() is False


def test_con_clave_el_modelo_esta_configurado(sin_clave, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert config.modelo_configurado() is True


def test_clave_vacia_cuenta_como_ausente(sin_clave, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert config.modelo_configurado() is False


def test_sin_clave_exigirla_falla_nombrando_la_variable(sin_clave):
    with pytest.raises(config.ModeloNoConfigurado) as error:
        config.exigir_modelo()
    assert "GEMINI_API_KEY" in str(error.value)


def test_contrato_bool_y_el_error_nunca_trae_el_valor(sin_clave, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert config.modelo_configurado() is True and config.exigir_modelo() is None
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert config.modelo_configurado() is False
    with pytest.raises(config.ModeloNoConfigurado) as error:
        config.exigir_modelo()
    assert "clave-de-prueba" not in str(error.value)


def test_solo_gemini_api_key_cuenta_como_clave(sin_clave, monkeypatch):
    """GOOGLE_API_KEY ya no se acepta: el único nombre documentado es GEMINI_API_KEY."""
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    assert config.modelo_configurado() is False
