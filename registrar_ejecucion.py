"""Genera docs/registro_ejecucion.md con la evidencia de una corrida completa (U3.4, Bloque 41).

Uso, desde la raíz, con el código confirmado en git y la composición levantada:
    python registrar_ejecucion.py

Escribe SOLO la zona automática (entre AUTO:INICIO y AUTO:FIN): ejecuta ahora los escenarios
por la interfaz (con Gemini real) y pytest, y anota commit, prompt activo, imágenes y cifras.
Lo que esté fuera de esa zona (las tres secciones manuales) se conserva.
"""
import datetime
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from buscar_secretos import ASIGNACION, CLAVE_GOOGLE
from escenarios import ESCENARIOS  # noqa: F401 (el verificador compara contra esta lista)

REGISTRO = Path("docs/registro_ejecucion.md")
BITACORA = Path("docs/bitacora_ajustes.md")
ACTIVA = Path("prompts/version_activa.json")
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"

# Lo declaras tú: cada pieza es "real", "simulado" o "respaldo".
COMPONENTES = [
    ("Interfaz web", "real", "contenedor asistente-minero/interfaz"),
    ("API", "real", "contenedor asistente-minero/api (FastAPI)"),
    ("Recuperación", "real", "Chroma en el volumen indice, embeddings gemini-embedding-001, k=3"),
    ("Modelo", "real", "Gemini gemini-3.5-flash-lite por API, con la clave del .env"),
    ("Corpus", "simulado", "4 PTS ficticios y 4 resúmenes propios de normativa (corpus/)"),
    ("Datos de equipos y trabajadores", "simulado", "EQUIPOS y TRABAJADORES en src/agente.py (no los usan los escenarios)"),
]

PARTE_MANUAL = """## Qué se observó

[COMPLETAR] Lo que viste al ejecutar y que las cifras no dicen.

## Qué no se probó

[COMPLETAR] Lo que esta ejecución no demuestra, en una o dos frases.

## Siguiente paso

[COMPLETAR] Una sola acción concreta para la próxima iteración.
"""


def comando(*args):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def commit_del_codigo():
    codigo, hash_corto = comando("git", "rev-parse", "--short", "HEAD")
    if codigo != 0:
        return "sin repositorio git"
    _, cambios = comando("git", "status", "--porcelain", "--", ".", f":!{REGISTRO.as_posix()}")
    estado = "con cambios sin confirmar" if cambios else "sin cambios"
    return f"{hash_corto} ({estado})"


def prompt_activo():
    if not ACTIVA.exists():
        return "desconocido"
    return json.loads(ACTIVA.read_text(encoding="utf-8")).get("prompt_rag", "desconocido")


def imagenes():
    _, texto = comando("docker", "compose", "ps", "--format", "json")
    filas = []
    for ln in texto.splitlines():
        ln = ln.strip()
        if ln.startswith("["):
            filas.extend(json.loads(ln))
        elif ln.startswith("{"):
            filas.append(json.loads(ln))
    return ", ".join(f"{f['Image']} ({f.get('Health') or f.get('State')})" for f in filas) or "ninguna"


def pruebas():
    _, texto = comando(sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider")
    pasan, fallan = re.search(r"(\d+) passed", texto), re.search(r"(\d+) failed", texto)
    return int(pasan.group(1)) if pasan else 0, int(fallan.group(1)) if fallan else 0


def iteraciones():
    if not BITACORA.exists():
        return 0, 0
    filas = [ln for ln in BITACORA.read_text(encoding="utf-8").splitlines()
             if ln.startswith("| ") and ln[2].isdigit()]
    return len(filas), sum(1 for ln in filas if "| conservar |" in ln)


def zona_automatica():
    print("Ejecutando los escenarios por la interfaz (Gemini real, con pausas)...", flush=True)
    resultados = ee.correr("interfaz")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print("Ejecutando pytest...", flush=True)
    pasan, fallan = pruebas()
    hechas, conservadas = iteraciones()
    ahora = datetime.datetime.now(datetime.timezone.utc)
    lineas = [
        "## Ejecución", "",
        "| Campo | Valor |", "|---|---|",
        f"| Fecha (UTC) | {ahora:%Y-%m-%d %H:%M:%S} |",
        f"| Commit del código | {commit_del_codigo()} |",
        f"| Prompt activo | {prompt_activo()} |",
        f"| Python | {platform.python_version()} |",
        f"| Imágenes | {imagenes()} |",
        "", "## Componentes", "",
        "| Componente | Modo | Detalle |", "|---|---|---|",
    ]
    lineas += [f"| {c} | {m} | {d} |" for c, m, d in COMPONENTES]
    reintentos = [r["id"] for r in resultados if r.get("nota")]
    lineas += [
        "", "## Resultados", "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos (por la interfaz).",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan.",
        f"- Ajustes: {hechas} iteraciones, {conservadas} conservadas (ver docs/bitacora_ajustes.md).",
        f"- Reintentos del ejecutor (corte de conexión o cuota): {', '.join(reintentos) or 'ninguno'}.",
        "", "| Escenario | Categoría | Resultado |", "|---|---|---|",
    ]
    for r in resultados:
        veredicto = "pasa" if not r["motivos"] else "; ".join(r["motivos"]).replace("|", "/")
        lineas.append(f"| {r['id']} | {r['categoria']} | {veredicto} |")
    return "\n".join(lineas)


def con_forma_de_secreto(texto):
    return bool(CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto))


def armar(zona, previo):
    if previo and INICIO in previo and FIN in previo:
        antes, _, resto = previo.partition(INICIO)
        _, _, despues = resto.partition(FIN)
        return f"{antes}{INICIO}\n{zona}\n{FIN}{despues}"
    return f"# Registro de ejecución\n\n{INICIO}\n{zona}\n{FIN}\n\n{PARTE_MANUAL}"


def main():
    try:
        httpx2.get(ee.DESTINOS["interfaz"] + "/salud", timeout=5)
    except httpx2.HTTPError:
        print("La solución no responde: ejecuta docker compose up -d --wait")
        return 1
    zona = zona_automatica()
    previo = REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else ""
    texto = armar(zona, previo)
    if con_forma_de_secreto(texto):
        print("El registro tiene forma de secreto: no se escribió.")
        return 1
    REGISTRO.write_text(texto, encoding="utf-8")
    print(f"Registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
