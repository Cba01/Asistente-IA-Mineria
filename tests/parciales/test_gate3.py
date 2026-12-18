"""Pruebas parciales de verificar_gate3.py: no ejecutan ninguna fuente, usan resultados inventados."""
from pathlib import Path

import verificar_gate3 as g
from rubrica_gate3 import CRITERIOS


def perfectos():
    return {f: (5, 5) for f in g.FUENTES}


def test_los_pesos_suman_cien():
    assert sum(c["peso"] for c in CRITERIOS) == 100


def test_toda_fuente_de_la_rubrica_tiene_un_comando_y_viceversa():
    usadas = {f for c in CRITERIOS for f in c["fuentes"]}
    assert usadas == set(g.FUENTES)


def test_cada_comando_apunta_a_un_archivo_que_existe():
    for orden, _ in g.FUENTES.values():
        if orden[1] != "-m":
            assert Path(orden[1]).is_file(), orden[1]


def test_todo_perfecto_da_cien_y_nota_siete():
    puntaje = sum(p for _, p, _ in g.puntuar(perfectos()))
    assert puntaje == 100 and g.nota(puntaje) == 7.0 and g.nota(60) == 4.0


def test_una_fuente_a_medias_resta_solo_su_parte():
    resultados = perfectos()
    resultados["transferencia"] = (5, 6)
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert abs(por_id["C7"] - 5 * (1 + 5 / 6) / 2) < 1e-9
    assert por_id["C1"] == 10


def test_un_criterio_sin_evidencia_vale_cero():
    resultados = {f: v for f, v in perfectos().items() if f not in ("readme", "transferencia")}
    assert {c["id"]: p for c, p, _ in g.puntuar(resultados)}["C7"] == 0


def test_un_secreto_expuesto_no_se_compensa_con_el_resto():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-4"]
    assert g.decidir(95.0, fallan, [])[0] == "NO APRUEBA"


def test_sin_docker_el_resultado_es_provisional():
    assert g.decidir(100.0, [], ["stack"])[0] == "PROVISIONAL"
    assert g.decidir(100.0, [], [])[0] == "APRUEBA"


def test_leer_cifras_entiende_cada_formato():
    assert g.leer_cifras("PASA\n\n6 de 6 comprobaciones cumplidas", 0) == (6, 6)
    assert g.leer_cifras("24 de 24 escenarios cumplidos", 0) == (24, 24)
    assert g.leer_cifras("5 de 5 pasos cumplidos", 1) == (5, 6)  # falló después de contar
    assert g.leer_cifras("3 passed, 1 failed in 0.1s", 1, es_pytest=True) == (3, 4)
    assert g.leer_cifras("", 0) == (1, 1) and g.leer_cifras("", 1) == (0, 1)
