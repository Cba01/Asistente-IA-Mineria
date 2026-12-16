"""Pruebas parciales de extraer_citas (src/recuperacion.py): separa citas válidas de inventadas.

Entrada: texto de la respuesta y mapa {n: archivo}. Salida: ({n: archivo válidas}, [n inventados]).
Doble: ninguno.
"""
from src.recuperacion import extraer_citas

CITAS = {1: "pts_mec_014_correas.md", 2: "pts_gen_002_bloqueo.md"}


def test_resuelve_las_citas_validas():
    validas, invalidas = extraer_citas("Bloquea [1] y verifica [2].", CITAS)
    assert validas == CITAS and invalidas == []


def test_detecta_una_cita_inventada():
    validas, invalidas = extraer_citas("Según [1] y [9].", CITAS)
    assert validas == {1: "pts_mec_014_correas.md"} and invalidas == [9]


def test_citas_juntas_y_repetidas_cuentan_una_vez():
    validas, _ = extraer_citas("Primero [1][2], luego otra vez [1].", CITAS)
    assert validas == CITAS


def test_respuesta_sin_citas():
    assert extraer_citas("No hay corchetes aquí.", CITAS) == ({}, [])


def test_contrato_cada_numero_citado_queda_en_un_solo_grupo():
    # Ningún [n] se pierde: o es válido o es inventado, nunca los dos ni ninguno.
    for texto, numeros in (("", set()), ("[1]", {1}), ("[3]", {3}), ("[1] [2] [7] [7]", {1, 2, 7})):
        validas, invalidas = extraer_citas(texto, CITAS)
        assert isinstance(validas, dict) and isinstance(invalidas, list)
        assert set(validas) | set(invalidas) == numeros
        assert not set(validas) & set(invalidas) and set(validas) <= set(CITAS)
