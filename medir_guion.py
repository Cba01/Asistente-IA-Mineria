"""Mide el guion de la defensa técnica contra el proyecto (U3.7, Gate 3).

Uso, desde la raíz:
    python medir_guion.py

Nueve reglas: las cinco partes y sus minutos, las palabras que caben en cada parte, que los
identificadores citados existan, que se nombren los riesgos de mayor residual, que las cifras
sean las de hoy, que las tecnologías nombradas estén en el código, las diapositivas, que la
demo del guion sea la de ensayo_demo.py, y que no queden pendientes ni secretos.
"""
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import ataques
import riesgos
import transferencia
from alucinaciones import SONDAS
from contar_friccion import normal
from ejecutar_matriz import cargar
from ejemplos_api import EJEMPLOS
from verificar_readme import sin_secretos

GUION = Path("docs/defensa.md")
DECISIONES = Path("docs/decisiones.md")
LIMITACIONES = Path("docs/limitaciones.md")
PALABRAS_POR_MINUTO = 130
MINUTOS_TOTALES = 8
CLAVES = ("problema", "arquitectura", "riesgos", "demo", "cierre")
MAX_DIAPOSITIVAS = 8
TECNOLOGIAS = ("FastAPI", "Docker", "Gemini", "Chroma", "LangChain", "LangGraph", "Redis",
               "PostgreSQL", "Kubernetes", "uvicorn", "pydantic")
IGNORAR = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "tests", "vectorstore", "logs"}
SUFIJOS = {".py", ".txt", ".yaml", ".yml", ""}
# Riesgos, decisiones, limitaciones, observaciones de la transferencia, ataques, sondas de
# alucinación y escenarios de la Matriz de Pruebas. \b evita leer T-1023 o CT-02 como "T-10".
IDENTIFICADOR = re.compile(r"\b(R|D|LIM|T|A|H|MP)-(\d{2})\b")
CIFRA = re.compile(r"\b(\d+)\s+(pruebas|riesgos|decisiones|limitaciones|ejemplos)\b")
PENDIENTE = re.compile(r"\[COMPLETAR\]|\bTODO\b", re.I)


def palabras(texto):
    return len(re.findall(r"\S+", texto))


def hablado(cuerpo):
    """Lo que se dice en voz alta: sin tablas, listas ni código."""
    lineas = [l for l in cuerpo.splitlines()
              if l.strip() and not l.startswith(("|", "- ", "```", "#"))]
    return " ".join(lineas)


def secciones_del_guion(texto):
    """Lista de (clave, minutos, cuerpo) en el orden del archivo."""
    patron = re.compile(r"^## \d+\. ([^\n(]+?) \((\d+) min\)\n(.*?)(?=^## |\Z)", re.M | re.S)
    return [(normal(titulo).split()[0], int(minutos), cuerpo)
            for titulo, minutos, cuerpo in patron.findall(texto)]


def cuerpo_de(texto, clave):
    for c, _, cuerpo in secciones_del_guion(texto):
        if c == clave:
            return cuerpo
    return ""


def ids_existentes():
    decisiones = re.findall(r"^## (D-\d{2})", DECISIONES.read_text(encoding="utf-8"), re.M)
    limitaciones = re.findall(r"^\| (LIM-\d{2}) ", LIMITACIONES.read_text(encoding="utf-8"), re.M)
    return {
        "R": {r["id"] for r in riesgos.RIESGOS},
        "D": set(decisiones),
        "LIM": set(limitaciones),
        "T": {o["id"] for o in transferencia.OBSERVACIONES},
        "A": {a["id"] for a in ataques.ATAQUES},
        "H": {s["id"] for s in SONDAS},
        "MP": {e["id"] for e in cargar("matriz_pruebas")},
    }


def citados(cuerpo):
    return {f"{p}-{n}" for p, n in IDENTIFICADOR.findall(cuerpo)}


def secciones_y_tiempo(texto):
    hechas = secciones_del_guion(texto)
    claves = [c for c, _, _ in hechas]
    faltan = [c for c in CLAVES if c not in claves]
    if faltan:
        return False, "faltan las secciones: " + ", ".join(faltan)
    if claves != list(CLAVES):
        return False, "el orden debe ser: " + ", ".join(CLAVES)
    total = sum(m for _, m, _ in hechas)
    if total != MINUTOS_TOTALES:
        return False, f"las secciones suman {total} min y la defensa dura {MINUTOS_TOTALES}"
    return True, f"5 secciones, {total} minutos en total"


def palabras_por_seccion(texto):
    problemas, partes = [], []
    for clave, minutos, cuerpo in secciones_del_guion(texto):
        if clave == "demo":
            continue
        n, tope = palabras(hablado(cuerpo)), minutos * PALABRAS_POR_MINUTO
        partes.append(f"{clave} {n}/{tope}")
        if n > tope:
            problemas.append(f"{clave}: {n} palabras y caben {tope} en {minutos} min")
    if not partes:
        return False, "no hay secciones habladas que medir"
    if problemas:
        return False, "; ".join(problemas)
    return True, "; ".join(partes)


def identificadores(texto):
    existen = ids_existentes()
    todos = citados(texto)
    problemas = [f"{i} no existe" for i in sorted(todos) if i not in existen[i.split("-")[0]]]
    for clave, prefijo in (("arquitectura", "D"), ("riesgos", "R"), ("riesgos", "LIM")):
        if not any(i.startswith(prefijo + "-") for i in citados(cuerpo_de(texto, clave))):
            problemas.append(f"{clave} no cita ningun {prefijo}-")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(todos)} identificadores citados, todos existen"


def riesgos_mayores(texto):
    mayor = max(riesgos.residual(r) for r in riesgos.RIESGOS)
    debidos = sorted(r["id"] for r in riesgos.RIESGOS if riesgos.residual(r) == mayor)
    propios = citados(cuerpo_de(texto, "riesgos"))
    faltan = [i for i in debidos if i not in propios]
    if faltan:
        return False, f"con residual {mayor}, el mas alto, no se nombra: " + ", ".join(faltan)
    return True, f"se nombran los de residual {mayor}: " + ", ".join(debidos)


def pruebas_que_pasan():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"(\d+) passed", r.stdout)
    return int(m.group(1)) if m else 0


def cifras(texto):
    citadas = CIFRA.findall(texto)
    if not citadas:
        return False, "el guion no cita ninguna cifra que comprobar"
    existen = ids_existentes()
    reales = {"riesgos": len(existen["R"]), "decisiones": len(existen["D"]),
              "limitaciones": len(existen["LIM"]), "ejemplos": len(EJEMPLOS)}
    if any(s == "pruebas" for _, s in citadas):
        reales["pruebas"] = pruebas_que_pasan()
    problemas = [f"dice {n} {s} y hay {reales[s]}" for n, s in citadas if int(n) != reales[s]]
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(citadas)} cifras citadas, todas coinciden"


def archivos_de_codigo():
    """Archivos de código y configuración. No entra a las carpetas ignoradas: recorrer venv/
    archivo por archivo tarda minutos en Windows."""
    for carpeta, subcarpetas, archivos in os.walk("."):
        subcarpetas[:] = [s for s in subcarpetas if s not in IGNORAR]
        for nombre in archivos:
            ruta = Path(carpeta) / nombre
            if nombre != Path(__file__).name and ruta.suffix in SUFIJOS:
                yield ruta


def tecnologias(texto):
    mencionadas = [t for t in TECNOLOGIAS if re.search(rf"\b{t}\b", texto, re.I)]
    if not mencionadas:
        return False, "el guion no nombra ninguna tecnologia"
    codigo = "\n".join(r.read_text(encoding="utf-8", errors="ignore").lower()
                       for r in archivos_de_codigo())
    ausentes = [t for t in mencionadas if t.lower() not in codigo]
    if ausentes:
        return False, ", ".join(ausentes) + " no aparece en el codigo ni en la configuracion"
    return True, "todas existen en el proyecto: " + ", ".join(mencionadas)


def diapositivas(texto):
    m = re.search(r"^## Diapositivas\n(.*)", texto, re.M | re.S)
    if not m:
        return False, "falta la seccion Diapositivas"
    filas = re.findall(r"^\| (\d+) \| ([^|]+?) \| ([^|]+?) \|$", m.group(1), re.M)
    if not filas:
        return False, "la tabla de diapositivas esta vacia"
    if len(filas) > MAX_DIAPOSITIVAS:
        return False, f"{len(filas)} diapositivas y el maximo es {MAX_DIAPOSITIVAS}"
    usadas = {normal(s).split()[0] for _, s, _ in filas}
    sin = [c for c in CLAVES if c not in usadas]
    if sin:
        return False, "ninguna diapositiva para: " + ", ".join(sin)
    return True, f"{len(filas)} diapositivas cubren las 5 secciones"


def demo_coincide(texto):
    import ensayo_demo  # aquí, para no crear un ciclo de importación

    listados = re.findall(r"^- (PASO-\d+) (.+)$", cuerpo_de(texto, "demo"), re.M)
    if not listados:
        return False, "la seccion Demo no lista pasos PASO-n"
    reales = [(p["id"], p["titulo"]) for p in ensayo_demo.PASOS]
    if len(listados) != len(reales):
        return False, f"el guion lista {len(listados)} pasos y la demo tiene {len(reales)}"
    for (id_g, t_g), (id_d, t_d) in zip(listados, reales):
        if id_g != id_d or normal(t_g.strip()) != normal(t_d):
            return False, f"{id_g} dice '{t_g.strip()}' y la demo '{t_d}'"
    return True, f"los {len(reales)} pasos coinciden con ensayo_demo.py"


def pendientes_y_secretos(texto):
    if PENDIENTE.search(texto):
        return False, "quedan marcas de pendiente en el guion"
    ok, evidencia = sin_secretos(texto)
    return ok, "sin pendientes; " + evidencia if ok else evidencia


def main():
    if not GUION.exists():
        print(f"no existe {GUION}")
        return 1
    texto = GUION.read_text(encoding="utf-8")
    comprobaciones = [
        ("GUION-1", "secciones y tiempo", secciones_y_tiempo(texto)),
        ("GUION-2", "palabras", palabras_por_seccion(texto)),
        ("GUION-3", "identificadores", identificadores(texto)),
        ("GUION-4", "riesgos mayores", riesgos_mayores(texto)),
        ("GUION-5", "cifras", cifras(texto)),
        ("GUION-6", "tecnologias", tecnologias(texto)),
        ("GUION-7", "diapositivas", diapositivas(texto)),
        ("GUION-8", "demo", demo_coincide(texto)),
        ("GUION-9", "pendientes y secretos", pendientes_y_secretos(texto)),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        print(textwrap.fill(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}", 70,
                            subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
