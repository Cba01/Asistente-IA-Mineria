"""Pruebas parciales de medir_guion.py: cada regla nombra lo que está mal."""
import re

import medir_guion as m

TEXTO = m.GUION.read_text(encoding="utf-8")


def test_el_guion_del_proyecto_cumple_las_reglas_baratas():
    for regla in (m.secciones_y_tiempo, m.palabras_por_seccion, m.identificadores,
                  m.riesgos_mayores, m.diapositivas, m.demo_coincide):
        ok, evidencia = regla(TEXTO)
        assert ok, evidencia


def test_una_seccion_que_no_cabe_en_su_tiempo_falla():
    largo = TEXTO.replace("## 2. Arquitectura", "Otra frase de relleno. " * 12 + "\n\n## 2. Arquitectura")
    ok, evidencia = m.palabras_por_seccion(largo)
    assert not ok and "problema" in evidencia


def test_un_tiempo_que_no_suma_ocho_falla():
    ok, evidencia = m.secciones_y_tiempo(TEXTO.replace("## 2. Arquitectura (2 min)",
                                                       "## 2. Arquitectura (3 min)"))
    assert not ok and "9" in evidencia


def test_un_identificador_que_no_existe_se_nombra():
    ok, evidencia = m.identificadores(TEXTO.replace("(D-09)", "(D-12)"))
    assert not ok and "D-12 no existe" in evidencia


def test_los_codigos_de_la_faena_no_son_identificadores():
    """T-1023 y CT-02 no deben leerse como la observación T-10 ni como algo más."""
    assert m.citados("El trabajador T-1023 y la correa CT-02, según R-01 y MP-10.") == {"R-01", "MP-10"}


def test_callar_un_riesgo_de_mayor_residual_falla():
    ok, evidencia = m.riesgos_mayores(TEXTO.replace("R-06,", "R-02,"))
    assert not ok and "R-06" in evidencia


def test_una_cifra_vieja_falla(monkeypatch):
    dice = int(re.search(r"(\d+)\s+pruebas", TEXTO).group(1))
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: dice + 1)
    ok, evidencia = m.cifras(TEXTO)
    assert not ok and f"dice {dice} pruebas y hay {dice + 1}" in evidencia


def test_las_cifras_vigentes_pasan(monkeypatch):
    dice = int(re.search(r"(\d+)\s+pruebas", TEXTO).group(1))
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: dice)
    ok, evidencia = m.cifras(TEXTO)
    assert ok, evidencia


def test_un_guion_sin_cifras_no_pasa_en_vacio():
    assert not m.cifras("Un guion sin numeros.")[0]


def test_una_tecnologia_que_no_esta_en_el_codigo_se_nombra():
    ok, evidencia = m.tecnologias("Usamos FastAPI y Redis.")
    assert not ok and "Redis" in evidencia


def test_un_paso_de_la_demo_que_no_coincide_se_nombra():
    ok, evidencia = m.demo_coincide(TEXTO.replace("- PASO-3 El estado de un equipo",
                                                  "- PASO-3 El estado de un pedido"))
    assert not ok and "PASO-3" in evidencia


def test_un_paso_de_menos_en_el_guion_falla():
    ok, evidencia = m.demo_coincide(TEXTO.replace("- PASO-7 Una falla honesta sin clave\n", ""))
    assert not ok and "6 pasos" in evidencia


def test_un_pendiente_o_una_clave_fallan():
    assert not m.pendientes_y_secretos(TEXTO + "\n[COMPLETAR] algo")[0]
    assert not m.pendientes_y_secretos(TEXTO + "\nGEMINI_API_KEY=" + "AIza" + "x" * 35)[0]
