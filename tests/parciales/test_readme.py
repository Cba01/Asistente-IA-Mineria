"""Pruebas parciales de verificar_readme.py: cada regla recibe texto y devuelve (ok, evidencia).

Se prueban sin ejecutar nada más que la propia función (README-8, que corre pytest, se prueba
con la prueba en frío y no aquí, para no ejecutar la suite dentro de la suite).
"""
import verificar_readme as v

BASE = """# Proyecto

## Requisitos
x
## Instalación
x
## Configuración
x
## Cómo arrancar
x
## Cómo comprobar
x
## Pruebas
x
## Decisiones técnicas
x
## Limitaciones
x
## Estructura del repositorio
x
## Problemas frecuentes
x
"""


def test_secciones_completas_pasan():
    ok, _ = v.secciones_presentes(BASE)
    assert ok


def test_secciones_dice_cuales_faltan():
    ok, evidencia = v.secciones_presentes(BASE.replace("## Decisiones técnicas\nx\n", ""))
    assert not ok and "Decisiones" in evidencia


def test_normal_ignora_tildes_y_mayusculas():
    assert v.normal("Cómo ARRANCAR") == "como arrancar"


def test_ruta_inexistente_se_nombra():
    ok, evidencia = v.rutas_validas("Mira `docs/no_existe.md`.")
    assert not ok and "docs/no_existe.md" in evidencia


def test_ruta_que_genera_el_servicio_no_cuenta_como_falsa():
    """logs/ está en .gitignore: en un clon limpio no existe y no es una promesa falsa."""
    ok, _ = v.rutas_validas("Los logs quedan en `logs/no_existe_aun.jsonl` y el corpus en `corpus/`.")
    assert ok


def test_sin_rutas_no_pasa_en_vacio():
    ok, _ = v.rutas_validas("Sin nada que citar.")
    assert not ok


def test_comando_a_archivo_inexistente_falla():
    ok, evidencia = v.comandos_validos("```\npython no_existe.py\n```")
    assert not ok and "no_existe.py" in evidencia


def test_comando_de_un_modulo_del_proyecto_se_acepta_si_existe():
    assert v.comandos_validos("```\npython -m src.indexar_corpus\n```")[0]
    ok, evidencia = v.comandos_validos("```\npython -m src.archivo\n```")
    assert not ok and "src.archivo" in evidencia


def test_secreto_en_el_readme_se_detecta():
    ok, _ = v.sin_secretos("GEMINI_API_KEY=abcdefgh1234")
    assert not ok
