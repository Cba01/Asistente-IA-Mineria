"""Pruebas parciales de verificar_decisiones.py: lectura de los documentos y los cruces."""
import verificar_decisiones as v


def test_las_decisiones_se_leen_con_sus_campos():
    decisiones = v.leer_decisiones()
    assert decisiones["D-01"]["Estado"] == "reemplazada"
    assert decisiones["D-07"]["Estado"] == "vigente"
    assert "LIM-01" in decisiones["D-07"]["Costo"]


def test_una_decision_sin_costo_no_pasa():
    decisiones = {f"D-0{i}": {"Estado": "vigente", "Contexto": "x", "Decisión": "x",
                              "Alternativas descartadas": "x"} for i in range(1, 6)}
    ok, evidencia = v.decisiones_completas(decisiones)
    assert not ok and "Costo" in evidencia


def test_las_limitaciones_se_leen_de_la_tabla():
    filas = v.leer_limitaciones()
    assert filas["LIM-05"]["riesgo"] == "R-13"
    assert "transferencia:T-01" in filas["LIM-05"]["origen"]


def test_toda_limitacion_declarada_esta_registrada():
    ok, evidencia = v.limitaciones_completas(v.leer_limitaciones())
    assert ok, evidencia


def test_una_limitacion_declarada_y_no_registrada_se_nombra():
    filas = v.leer_limitaciones()
    filas.pop("LIM-01")
    ok, evidencia = v.limitaciones_completas(filas)
    assert not ok and "ataques:A-08" in evidencia


def test_un_id_dentro_de_otra_palabra_no_cuenta_como_decision():
    assert v.ID_D.findall("El PTS-MEC-014, la CORD-01 y D-03.") == ["D-03"]


def test_el_riesgo_debe_listar_los_origenes_de_la_limitacion(monkeypatch):
    otros = [r for r in v.riesgos.RIESGOS if r["id"] != "R-13"]
    r13 = dict(next(r for r in v.riesgos.RIESGOS if r["id"] == "R-13"), limites=[])
    monkeypatch.setattr(v.riesgos, "RIESGOS", otros + [r13])
    ok, evidencia = v.limitaciones_utiles(v.leer_limitaciones())
    assert not ok and "T-01" in evidencia
