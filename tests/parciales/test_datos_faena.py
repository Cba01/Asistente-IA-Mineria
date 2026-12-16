"""Pruebas parciales de equipos y certificaciones (servicio/logica.py).

Entrada: código de equipo o trabajador. Salida: dict con la forma de los modelos de la API, o
NoEncontrado. Doble: ninguno, son los datos simulados de src/agente.py. Se usan fechas que ya
pasaron (CT-02 2026-11-01, bloqueo de T-1023 2026-08-30), para que no cambien de estado.
"""
import pytest

from servicio import logica
from servicio.esquemas import CertificacionesTrabajador, EstadoEquipo


def test_ct02_tiene_la_mantencion_vencida():
    equipo = logica.estado_equipo("CT-02")
    assert equipo["proxima_mantencion"] == "2026-11-01" and equipo["estado_mantencion"] == "vencido"


def test_el_codigo_se_normaliza_a_mayusculas():
    assert logica.estado_equipo("  ct-02 ")["codigo"] == "CT-02"


def test_un_curso_vencido_genera_un_aviso():
    datos = logica.certificaciones("T-1023")
    assert any("bloqueo de energías venció el 2026-08-30" in a for a in datos["avisos"])


def test_codigo_inexistente_lanza_no_encontrado_con_el_codigo():
    with pytest.raises(logica.NoEncontrado) as error:
        logica.estado_equipo("XX-99")
    assert "XX-99" in str(error.value)
    with pytest.raises(logica.NoEncontrado):
        logica.certificaciones("T-9999")


def test_contrato_la_forma_es_la_que_espera_la_api():
    # El siguiente componente es la capa HTTP: lo que sale de aquí debe calzar con sus modelos.
    for codigo in ("CT-01", "CT-02", "CH-01"):
        EstadoEquipo.model_validate(logica.estado_equipo(codigo))
    for codigo in ("T-1023", "T-2045"):
        datos = CertificacionesTrabajador.model_validate(logica.certificaciones(codigo))
        for c in datos.certificaciones:
            assert (c.estado == "vencido") == (c.dias_para_vencer < 0)
