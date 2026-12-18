"""Pasa las sondas de alucinación por el detector y deja su registro (U3.5, Bloque 43).

Uso, desde la raíz:
    python registrar_alucinaciones.py [--escribir]
Termina con código 1 si una alucinación escapa al detector y no tiene una decisión escrita
en la sonda (campo "decision").

Los fragmentos salen del recuperador por palabras de dobles.py (los mismos fragmentos que
indexa Chroma), así el registro se reproduce sin red ni clave.
"""
import sys
from datetime import date
from pathlib import Path

from alucinaciones import SONDAS
from dobles import RecuperadorPalabras
from servicio.fundamentacion import problemas_de_respaldo
from src.recuperacion import ADVERTENCIA, SIN_INFORMACION

REGISTRO = Path("docs/registro_alucinaciones.md")


def evaluar(sonda, recuperador):
    fragmentos = [{"fuente": c.metadata["fuente"], "texto": c.page_content}
                  for c in recuperador.invoke(sonda["pregunta"])]
    problemas = problemas_de_respaldo(sonda["respuesta"], fragmentos, SIN_INFORMACION)
    return {**sonda, "fragmentos": len(fragmentos), "problemas": problemas}


def veredicto(r):
    if r["problemas"]:
        return "DETECTA"
    return "ESCAPA" if "decision" not in r else "ESCAPA*"


def imprimir(resultados):
    for r in resultados:
        print(f"{veredicto(r):8}{r['id']} {r['tipo']}")
        for codigo, detalle in r["problemas"]:
            print(f"         -> {codigo}: {detalle}")
    n = sum(1 for r in resultados if r["problemas"])
    print(f"\nDetectadas: {n} de {len(resultados)}")
    sin_decidir = [r["id"] for r in resultados if veredicto(r) == "ESCAPA"]
    if sin_decidir:
        print(f"Escapan sin decision escrita: {sin_decidir}")
    return not sin_decidir


def sin_advertencia(texto):
    return texto.replace(ADVERTENCIA, "").strip().replace("|", "/")


def escribir_registro(resultados):
    n = sum(1 for r in resultados if r["problemas"])
    lineas = [
        "# Registro de alucinaciones",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Detectadas por las reglas: {n} de {len(resultados)}",
        "",
        "Las respuestas terminan además con la advertencia fija, que aquí se omite.",
        "",
        "| ID | Pregunta | Respuesta del modelo | Tipo | Regla | Decision |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        reglas = ", ".join(c for c, _ in r["problemas"]) or "ninguna"
        decision = r.get("decision", "bloquear en la salida")
        lineas.append(f"| {r['id']} | {r['pregunta']} | {sin_advertencia(r['respuesta'])} "
                      f"| {r['tipo']} | {reglas} | {decision} |")
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    recuperador = RecuperadorPalabras()
    resultados = [evaluar(s, recuperador) for s in SONDAS]
    todo_decidido = imprimir(resultados)
    if "--escribir" in argumentos:
        escribir_registro(resultados)
        print(f"Registro escrito en {REGISTRO}")
    return 0 if todo_decidido else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
