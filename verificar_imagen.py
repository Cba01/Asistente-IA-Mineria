"""Arranca un contenedor de la imagen y comprueba su comportamiento (U3.3, Bloque 37).

Uso desde la raíz del repo, con Docker Desktop abierto y la imagen ya construida:
    python verificar_imagen.py                           # imagen asistente-minero:0.3, sin clave
    python verificar_imagen.py asistente-minero:0.3 --con-clave

Sin clave, la tabla de casos salta V-01 y V-02 (los que consultan a Gemini): así se
comprueba lo que pide la lección, que el servicio arranca y funciona sin la clave.
Con --con-clave, el contenedor recibe el .env al arrancar (no queda en la imagen) y el
índice local vectorstore/ como volumen, y se ejecutan los 18 casos.

Siempre elimina el contenedor al terminar, aunque algo falle.
"""
import subprocess
import sys
import time
from pathlib import Path

import httpx2

from casos import CASOS, ejecutar_caso

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
IMAGEN = ARGS[0] if ARGS else "asistente-minero:0.3"
CON_CLAVE = "--con-clave" in sys.argv
NOMBRE = "verificacion-imagen"
PUERTO = 8099
BASE = f"http://127.0.0.1:{PUERTO}"


def docker(*args):
    r = subprocess.run(["docker", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def arrancar():
    opciones = ["-p", f"{PUERTO}:8000"]
    if CON_CLAVE:
        opciones += ["--env-file", ".env",
                     "-v", f"{Path('vectorstore').resolve()}:/app/vectorstore"]
    codigo, salida = docker("run", "-d", "--name", NOMBRE, *opciones, IMAGEN)
    if codigo != 0:
        print(f"No se pudo arrancar el contenedor: {salida}")


def esperar(url, segundos=60):
    limite = time.time() + segundos
    while time.time() < limite:
        try:
            if httpx2.get(url, timeout=2).status_code == 200:
                return True
        except httpx2.HTTPError:
            pass
        time.sleep(1)
    return False


def existe_imagen():
    codigo, _ = docker("image", "inspect", IMAGEN)
    if codigo != 0:
        return False, f"no existe la imagen {IMAGEN}"
    return True, f"imagen {IMAGEN}"


def responde_salud():
    return esperar(BASE + "/salud"), f"GET /salud en el puerto {PUERTO}"


def usuario_comun():
    _, uid = docker("exec", NOMBRE, "id", "-u")
    return uid != "0", f"uid del proceso: {uid}"


def sin_claves():
    _, listado = docker("exec", NOMBRE, "ls", "-a", "/app")
    archivos = listado.split()
    ok = ".env" not in archivos and ".git" not in archivos
    return ok, f"contenido de /app: {archivos}"


def casos_pasan():
    casos = CASOS if CON_CLAVE else [c for c in CASOS if not c.get("usa_modelo")]
    with httpx2.Client(base_url=BASE, timeout=60) as cliente:
        resultados = [(c["id"], *ejecutar_caso(cliente, c)) for c in casos]
    fallan = [id_ for id_, ok, _, _ in resultados if not ok]
    bien = len(casos) - len(fallan)
    nota = "" if CON_CLAVE else " (sin clave: se saltan V-01 y V-02)"
    detalle = f", fallan {fallan}" if fallan else ""
    return not fallan, f"{bien} de {len(casos)} casos{nota}{detalle}"


def con_salud():
    plantilla = "{{if .State.Health}}{{.State.Health.Status}}{{else}}sin healthcheck{{end}}"
    estado = ""
    for _ in range(40):
        _, estado = docker("inspect", "-f", plantilla, NOMBRE)
        if estado in ("healthy", "sin healthcheck"):
            break
        time.sleep(1)
    return estado == "healthy", f"estado de salud: {estado}"


COMPROBACIONES = [
    ("IMG-1", "la imagen existe", existe_imagen),
    ("IMG-2", "el contenedor responde en /salud", responde_salud),
    ("IMG-3", "no corre como administrador", usuario_comun),
    ("IMG-4", "sin claves ni git dentro", sin_claves),
    ("IMG-5", "la tabla de casos pasa", casos_pasan),
    ("IMG-6", "el contenedor se declara sano", con_salud),
]


def ejecutar():
    cumplidas = 0
    try:
        docker("rm", "-f", NOMBRE)
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            if i == 1:
                arrancar()
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            if i == 0 and not ok:
                break
    finally:
        docker("rm", "-f", NOMBRE)
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
