"""Sigue el README al pie de la letra sobre un clon limpio (U3.6, Bloque 44).

Uso, desde la raíz, con todo guardado en git (solo lo que está en un commit llega al clon):
    python probar_en_frio.py

Cinco pasos: clona el repositorio en una carpeta temporal, ejecuta los comandos de la
sección de instalación del README del clon, las pruebas, el comando de arranque sin Docker
y unas consultas. Los comandos se leen del README, no de una lista aparte.

Como quien clona no tiene .env, se prueba sin clave: el README promete que /salud dice
"sin clave", que equipos y trabajadores responden y que /consultas da 503 modelo_no_configurado.
La primera vez tarda unos minutos: la instalación descarga LangChain y Chroma.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.error
import urllib.request
from pathlib import Path

from verificar_readme import README, cuerpo_de

WINDOWS = os.name == "nt"
PUERTO = 8000
PREGUNTA = "¿Qué debo hacer antes de cambiar un rodillo de la correa?"


def lineas_de_codigo(texto, clave, contiene=None):
    """Líneas del primer bloque de código de la sección `clave` (o del primero que contenga algo)."""
    cuerpo = cuerpo_de(texto, clave)
    for bloque in cuerpo.split("```")[1::2]:
        lineas = [l.strip() for l in bloque.splitlines()[1:]]
        lineas = [l for l in lineas if l and not l.startswith("#")]
        if contiene is None or any(contiene in l for l in lineas):
            return lineas
    return []


def ejecutar(orden, carpeta, entorno):
    r = subprocess.run(orden, shell=True, cwd=carpeta, env=entorno, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    salida = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    return r.returncode, (salida[-1][:110] if salida else "")


def carpeta_scripts(venv):
    """Dónde el entorno virtual deja python, pip y uvicorn."""
    return venv / ("Scripts" if WINDOWS else "bin")


def detener(proceso):
    """Cierra el servicio y todo lo que arrancó."""
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proceso.pid)], capture_output=True)
    else:
        proceso.terminate()
    proceso.wait()


def puerto_libre():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PUERTO)) != 0


def pedir(ruta, cuerpo=None):
    """Devuelve (estado, json). Un 4xx o 5xx no es una excepción: es una respuesta que mirar."""
    datos = json.dumps(cuerpo).encode() if cuerpo else None
    peticion = urllib.request.Request(f"http://127.0.0.1:{PUERTO}{ruta}", data=datos,
                                      headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def esperar_salud():
    for _ in range(60):
        try:
            return pedir("/salud")[1]
        except OSError:
            time.sleep(0.5)
    return None


def paso(resultados, id_, nombre, ok, evidencia):
    resultados.append((id_, nombre, ok, evidencia))
    marca = "PASA " if ok else "FALLA"
    print(textwrap.fill(f"{marca} {id_} {nombre} -> {evidencia}", 70, subsequent_indent="      "),
          flush=True)
    return ok


def recorrido(resultados):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        clon = Path(tmp) / "proyecto"
        r = subprocess.run(["git", "clone", "--quiet", ".", str(clon)], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        archivos = subprocess.run(["git", "ls-files"], cwd=clon, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace").stdout.split()
        if not paso(resultados, "FRIO-1", "clon limpio", r.returncode == 0 and bool(archivos),
                    f"{len(archivos)} archivos llegan desde git"):
            return
        texto = (clon / README).read_text(encoding="utf-8")
        entorno = dict(os.environ)
        entorno["PATH"] = f"{carpeta_scripts(clon / '.venv')}{os.pathsep}" + entorno["PATH"]
        for variable in ("PYTHONPATH", "VIRTUAL_ENV", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
            entorno.pop(variable, None)
        entorno["PYTHONUTF8"] = "1"

        pasos = [l for l in lineas_de_codigo(texto, "instalacion")
                 if not l.startswith(("source", ".venv\\"))]
        if not pasos:
            paso(resultados, "FRIO-2", "instalacion", False,
                 "el README no trae comandos de instalacion")
            return
        for orden in pasos:
            print(f"      ... {orden}", flush=True)
            codigo, ultima = ejecutar(orden, clon, entorno)
            if codigo != 0:
                paso(resultados, "FRIO-2", "instalacion", False,
                     f"{orden!r} termina con {codigo}: {ultima}")
                return
        paso(resultados, "FRIO-2", "instalacion", True,
             f"{len(pasos)} comandos del README terminaron bien")

        codigo, ultima = ejecutar("python -m pytest -q -p no:cacheprovider", clon, entorno)
        paso(resultados, "FRIO-3", "pruebas", codigo == 0, ultima)

        arranque = lineas_de_codigo(texto, "arrancar", "uvicorn")
        if not arranque:
            paso(resultados, "FRIO-4", "arranque", False,
                 "el README no dice como arrancar sin Docker")
            return
        if not puerto_libre():
            paso(resultados, "FRIO-4", "arranque", False,
                 f"el puerto {PUERTO} esta ocupado: si es la solucion en Docker, "
                 "docker compose down")
            return
        orden = arranque[0] if WINDOWS else "exec " + arranque[0]
        servidor = subprocess.Popen(orden, shell=True, cwd=clon, env=entorno,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            salud = esperar_salud()
            paso(resultados, "FRIO-4", "arranque", salud is not None,
                 f"/salud responde {salud}" if salud else
                 "el servicio no respondio en 30 segundos")
            if salud:
                e_estado, equipo = pedir("/equipos/CT-02")
                c_estado, consulta = pedir("/consultas", {"pregunta": PREGUNTA})
                ok = (e_estado == 200 and equipo.get("codigo") == "CT-02" and c_estado == 503
                      and consulta.get("codigo") == "modelo_no_configurado")
                paso(resultados, "FRIO-5", "consultas sin clave", ok,
                     f"/equipos/CT-02 {e_estado}; /consultas {c_estado} {consulta.get('codigo')}")
        finally:
            detener(servidor)


def main():
    resultados = []
    recorrido(resultados)
    cumplidas = sum(ok for _, _, ok, _ in resultados)
    print(f"\n{cumplidas} de {len(resultados)} pasos cumplidos")
    return 0 if resultados and all(ok for _, _, ok, _ in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
