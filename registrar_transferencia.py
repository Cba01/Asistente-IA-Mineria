"""Escribe docs/prueba_transferencia.md desde transferencia.py (U3.6, Bloque 45).

Uso, desde la raíz:
    python registrar_transferencia.py              # resumen
    python registrar_transferencia.py --escribir   # escribe el registro
"""
import hashlib
import json
import sys
from pathlib import Path

import transferencia as t

REGISTRO = Path("docs/prueba_transferencia.md")


def huella():
    datos = {"lector": t.LECTOR, "pasadas": t.PASADAS, "observaciones": t.OBSERVACIONES,
             "no_probado": t.NO_PROBADO, "pendiente": getattr(t, "PENDIENTE", "")}
    texto = json.dumps(datos, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def cumple(pasada):
    return (pasada["llego_a_respuesta"] and pasada["minutos"] <= t.META["minutos"]
            and pasada["preguntas_al_autor"] <= t.META["preguntas"])


def resumen():
    lineas = []
    for p in t.PASADAS:
        veredicto = "cumple la meta" if cumple(p) else "no cumple"
        lineas.append(f"pasada {p['numero']}: {p['minutos']} min, "
                      f"{p['preguntas_al_autor']} preguntas, {veredicto}")
    resueltas = sum(o["estado"] == "resuelta" for o in t.OBSERVACIONES)
    lineas.append(f"{len(t.OBSERVACIONES)} observaciones: {resueltas} resueltas, "
                  f"{len(t.OBSERVACIONES) - resueltas} declaradas")
    if getattr(t, "PENDIENTE", ""):
        lineas.append("pendiente: segunda pasada con una persona")
    return lineas


def celda(texto):
    return str(texto).replace("|", "/")


def escribir_registro():
    lineas = [
        "# Prueba de transferencia",
        "",
        f"Lector: {t.LECTOR}",
        f"Meta: llegar a la primera respuesta en {t.META['minutos']} minutos o menos y sin "
        "preguntas al autor.",
        "Reglas: solo el README y docs/api.md, sin mirar el código; el autor observa sin hablar, "
        "y si pasan dos minutos sin avance se permite preguntar (la pregunta se cuenta).",
        f"Huella del registro: {huella()}",
        "",
        "Tareas:",
        "",
        *[f"- {tarea}" for tarea in t.TAREAS],
        "",
        "## Pasadas",
        "",
        "| Pasada | Fecha | Minutos | Preguntas al autor | Llegó a una respuesta | Resultado |",
        "|--------|-------|---------|--------------------|-----------------------|-----------|",
    ]
    for p in t.PASADAS:
        lineas.append(f"| {p['numero']} | {p['fecha']} | {p['minutos']} | {p['preguntas_al_autor']} "
                      f"| {'sí' if p['llego_a_respuesta'] else 'no'} "
                      f"| {'cumple' if cumple(p) else 'no cumple'} |")
    lineas += ["", "## Observaciones", "",
               "| ID | Pasada | Momento | Qué pasó | Preguntó | Causa | Arreglo | Estado |",
               "|----|--------|---------|----------|----------|-------|---------|--------|"]
    for o in t.OBSERVACIONES:
        lineas.append(f"| {o['id']} | {o['pasada']} | {celda(o['momento'])} | {celda(o['que_paso'])} "
                      f"| {'sí' if o['pregunto'] else 'no'} | {o['causa']} | {celda(o['arreglo'])} "
                      f"| {o['estado']} |")
    lineas += ["", "## Lo que no se probó", "",
               "La persona no llegó a usar estas partes, así que esta prueba no dice nada de ellas:", ""]
    lineas += [f"- {parte}" for parte in t.NO_PROBADO]
    if getattr(t, "PENDIENTE", ""):
        lineas += ["", "## Pendiente", "", t.PENDIENTE]
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_bytes(("\n".join(lineas) + "\n").encode("utf-8"))


def main(argumentos):
    for linea in resumen():
        print(linea)
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
