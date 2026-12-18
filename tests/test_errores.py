"""Lo que nunca debe salir en un error (U3.2, Bloque 36).

Reemplaza los scripts temporales demo_500.py y lanzar_500.py de la lección por pruebas
permanentes: si alguien cambia servicio/errores.py y se cuela un detalle interno o el
valor recibido, estas pruebas fallan.
"""
from fastapi.testclient import TestClient

from servicio import logica
from servicio.main import app
from src.servicio_rag import VersionNoAprobada

cliente = TestClient(app, raise_server_exceptions=False)


def consultar(monkeypatch, excepcion):
    def falla(pregunta):
        raise excepcion
    monkeypatch.setattr(logica, "responder", falla)
    return cliente.post("/consultas", json={"pregunta": "¿Qué EPP necesito en altura?"})


def test_500_no_revela_el_mensaje_de_la_excepcion(monkeypatch):
    r = consultar(monkeypatch, RuntimeError("clave secreta abc123 en C:/ruta/interna"))
    assert r.status_code == 500
    assert r.json() == {"codigo": "error_interno", "mensaje": "Ocurrió un error inesperado."}
    assert "abc123" not in r.text and "ruta" not in r.text


def test_cuota_agotada_es_503_y_no_500(monkeypatch):
    r = consultar(monkeypatch, RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded"))
    assert r.status_code == 503
    assert r.json()["codigo"] == "modelo_no_disponible"
    assert "quota" not in r.text


def test_prompt_no_aprobado_es_503(monkeypatch):
    r = consultar(monkeypatch, VersionNoAprobada("El código usa la versión abc, aprobada xyz"))
    assert r.status_code == 503
    assert r.json()["codigo"] == "prompt_no_aprobado"
    assert "abc" not in r.text


def test_sin_clave_es_503_y_no_llama_al_modelo(monkeypatch):
    # Sin GEMINI_API_KEY (por ejemplo, un contenedor arrancado sin --env-file): 503 claro.
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    preparado = []
    monkeypatch.setattr(logica, "_preparar", lambda: preparado.append(True))
    r = cliente.post("/consultas", json={"pregunta": "¿Qué EPP necesito en altura?"})
    assert r.status_code == 503
    assert r.json()["codigo"] == "modelo_no_configurado"
    assert preparado == []


def test_422_no_repite_lo_que_escribio_el_usuario():
    dato_personal = "¿El trabajador T-2045 con RUT 12.345.678-9 puede subir? " + "x" * 1000
    r = cliente.post("/consultas", json={"pregunta": dato_personal})
    assert r.status_code == 422
    assert "T-2045" not in r.text and "12.345.678-9" not in r.text


def test_todos_los_errores_tienen_el_mismo_formato():
    respuestas = [cliente.get("/equipos/XX-99"), cliente.get("/consultas"),
                  cliente.get("/equipos/ABC"), cliente.get("/no-existe")]
    for r in respuestas:
        assert {"codigo", "mensaje"} <= set(r.json()), r.text


def test_docs_muestran_los_errores_de_cada_endpoint():
    rutas = cliente.get("/openapi.json").json()["paths"]
    assert {"404", "422"} <= set(rutas["/equipos/{codigo}"]["get"]["responses"])
    assert {"422", "503", "500"} <= set(rutas["/consultas"]["post"]["responses"])


def test_salud_dice_si_hay_clave_pero_no_cual(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-falsa-123")
    r = cliente.get("/salud")
    assert r.json()["modelo"] == "configurado" and "clave-falsa" not in r.text
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert cliente.get("/salud").json()["modelo"] == "sin clave"


def test_las_respuestas_declaran_utf8():
    """T-07 de la prueba de transferencia: sin charset, PowerShell 5.1 rompe los acentos."""
    for ruta in ("/salud", "/equipos/CT-02", "/equipos/CT2", "/equipos/CT-99", "/no-existe"):
        assert cliente.get(ruta).headers["content-type"] == "application/json; charset=utf-8"
