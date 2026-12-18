"""Pruebas parciales del registro de la prueba de transferencia."""
import registrar_transferencia as reg
import transferencia as t
import verificar_transferencia as v


def test_la_meta_exige_tiempo_y_cero_preguntas():
    assert reg.cumple({"llego_a_respuesta": True, "minutos": 18, "preguntas_al_autor": 0})
    assert not reg.cumple({"llego_a_respuesta": True, "minutos": 18, "preguntas_al_autor": 2})
    assert not reg.cumple({"llego_a_respuesta": True, "minutos": 31, "preguntas_al_autor": 0})


def test_la_huella_cambia_si_cambia_una_observacion(monkeypatch):
    antes = reg.huella()
    otra = [dict(t.OBSERVACIONES[0], que_paso="otra cosa")] + t.OBSERVACIONES[1:]
    monkeypatch.setattr(t, "OBSERVACIONES", otra)
    assert reg.huella() != antes


def test_las_preguntas_de_la_pasada_coinciden_con_las_observaciones():
    ok, evidencia = v.preguntas_coherentes()
    assert ok, evidencia


def test_un_arreglo_que_no_esta_en_el_archivo_se_nombra(monkeypatch):
    falsa = dict(t.OBSERVACIONES[1], verificacion=("README.md", "frase que no existe en el README"))
    monkeypatch.setattr(t, "OBSERVACIONES", [falsa])
    ok, evidencia = v.arreglos_aplicados()
    assert not ok and "T-02" in evidencia


def test_lo_del_producto_debe_quedar_declarado(monkeypatch):
    mala = dict(t.OBSERVACIONES[0], estado="resuelta")
    monkeypatch.setattr(t, "OBSERVACIONES", [mala])
    ok, evidencia = v.productos_declarados()
    assert not ok and "declarada" in evidencia
