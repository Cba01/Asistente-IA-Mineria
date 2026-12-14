"""La tabla de casos ejecutada desde dentro, sin servidor (U3.2, Bloque 36).

Gemini se reemplaza por un doble: estas pruebas comprueban el CONTRATO de la API
(estados, formas, validación, errores) y, como las otras pruebas del repo, corren sin
clave ni cuota. La consulta real a Gemini la hacen cliente_externo.py y
registrar_pruebas.py contra el servicio en marcha.
"""
import pytest
from fastapi.testclient import TestClient

from casos import CASOS, ejecutar_caso
from servicio import logica
from servicio.main import app

cliente = TestClient(app, raise_server_exceptions=False)


def responder_doble(pregunta):
    """Imita a logica.responder: el PTS de correas para el rodillo, 'sin información' para lo demás."""
    if "rodillo" in pregunta:
        return "Bloquea la energía en el CCM antes de intervenir [1].", ["pts_mec_014_correas.md"], "trace-doble"
    return ("Los documentos disponibles no tienen información suficiente para responder esta pregunta.",
            [], "trace-doble")


@pytest.fixture(autouse=True)
def sin_gemini(monkeypatch):
    monkeypatch.setattr(logica, "responder", responder_doble)


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(caso):
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    assert ok, (f"{caso['id']}: esperado {caso['estado']} con {caso['contiene']!r}, "
                f"obtenido {estado}: {cuerpo[:120]}")
