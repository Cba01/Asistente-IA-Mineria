"""Pruebas parciales de generar_api_md.py: piezas pequeñas y el modo --comprobar."""
import generar_api_md as g

SPEC = g.app.openapi()


def test_curl_de_un_get():
    assert g.curl({"metodo": "GET", "ruta": "/salud"}) == "curl -s http://127.0.0.1:8000/salud"


def test_curl_de_un_post_lleva_cabecera_y_cuerpo():
    orden = g.curl({"metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "¿qué?"}})
    assert "Content-Type: application/json" in orden
    assert "'{\"pregunta\": \"¿qué?\"}'" in orden


def test_la_linea_de_python_no_lleva_comillas_dobles_dentro():
    """PowerShell 5 borra las comillas dobles internas de un argumento."""
    linea = g.python_de({"metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "x"}})
    assert linea.startswith('python -c "') and linea.count('"') == 2


def test_regla_resume_longitud_y_formato():
    assert g.regla({"minLength": 3, "maxLength": 1000}) == "3 a 1000 caracteres"
    assert "CT" not in g.regla({"pattern": "^[A-Za-z]{2}-\\d{2}$"}) and "formato" in g.regla(
        {"pattern": "x"})
    assert g.regla({}) == "sin restriccion"


def test_cada_ruta_se_documenta_bajo_su_plantilla():
    assert g.ruta_de("/equipos/CT-02", SPEC) == "/equipos/{codigo}"
    assert g.ruta_de("/trabajadores/T-1023/certificaciones", SPEC) == (
        "/trabajadores/{codigo}/certificaciones")
    assert g.ruta_de("/salud", SPEC) == "/salud"


def test_comprobar_detecta_un_documento_viejo(tmp_path, monkeypatch):
    viejo = tmp_path / "api.md"
    viejo.write_text("# otra cosa", encoding="utf-8")
    monkeypatch.setattr(g, "SALIDA", viejo)
    assert g.main(["--comprobar"]) == 1


def test_comprobar_acepta_el_documento_nuevo_y_es_repetible(tmp_path, monkeypatch):
    """Dos generaciones seguidas dan el mismo texto: fecha, trace_id y modelo están fijos."""
    nuevo = tmp_path / "api.md"
    monkeypatch.setattr(g, "SALIDA", nuevo)
    assert g.main([]) == 0
    assert g.main(["--comprobar"]) == 0


def test_todas_las_operaciones_tienen_ejemplos():
    assert g.sin_ejemplos(SPEC) == []


def test_una_operacion_sin_ejemplos_se_nombra(monkeypatch):
    monkeypatch.setattr(g, "EJEMPLOS", g.EJEMPLOS[:1])
    assert "POST /consultas" in g.sin_ejemplos(SPEC)
