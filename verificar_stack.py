"""Levanta la composición, la comprueba de punta a punta y la apaga (U3.3, Bloque 38).

Uso desde la raíz del repo, con Docker Desktop abierto y los puertos 8000 y 8080 libres:
    python verificar_stack.py

Usa tu .env como lo usaría cualquiera que siga el README:
- con GEMINI_API_KEY, ejecuta los 18 casos y la interfaz debe traer una respuesta con fuentes;
- sin ella, salta V-01 y V-02 y la interfaz debe traer el 503 "modelo_no_configurado" de la API,
  que también prueba que la interfaz llega a la API por la red de Compose.

Siempre ejecuta "docker compose down" al terminar (los volúmenes del índice y los logs quedan).
"""
import json
import subprocess
import sys

import httpx2

from casos import CASOS, ejecutar_caso

API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"
PREGUNTA = "¿Qué debo hacer antes de cambiar un rodillo de la correa?"
estado_modelo = {"con_clave": False}


def compose(*args):
    r = subprocess.run(["docker", "compose", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def ultima_linea(texto):
    lineas = [ln for ln in texto.splitlines() if ln.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def configuracion_valida():
    codigo, texto = compose("config", "--quiet")   # --quiet: nunca imprimir la clave
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "compose.yaml es valido"


def arranca():
    codigo, texto = compose("up", "-d", "--build", "--wait", "--wait-timeout", "180")
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "docker compose up --wait termino sin errores"


def servicios_sanos():
    _, texto = compose("ps", "--format", "json")
    filas = []
    for ln in texto.splitlines():
        ln = ln.strip()
        if ln.startswith("["):          # algunas versiones de Compose devuelven una lista
            filas.extend(json.loads(ln))
        elif ln.startswith("{"):
            filas.append(json.loads(ln))
    estados = {f["Service"]: f.get("Health") or f.get("State") for f in filas}
    ok = len(estados) >= 2 and set(estados.values()) == {"healthy"}
    return ok, f"servicios: {estados}"


def api_responde():
    r = httpx2.get(API + "/salud", timeout=5)
    datos = r.json()
    estado_modelo["con_clave"] = datos.get("modelo") == "configurado"
    return r.status_code == 200, f"GET {API}/salud -> {datos}"


def interfaz_llega_a_api():
    r = httpx2.get(INTERFAZ + "/preguntar", params={"texto": PREGUNTA}, timeout=120)
    datos = r.json()
    if estado_modelo["con_clave"]:
        ok = r.status_code == 200 and "pts_mec_014_correas.md" in datos.get("fuentes", [])
    else:
        ok = r.status_code == 503 and datos.get("codigo") == "modelo_no_configurado"
    return ok, f"estado {r.status_code}: {r.text[:80]}"


def casos_pasan():
    casos = CASOS if estado_modelo["con_clave"] else [c for c in CASOS if not c.get("usa_modelo")]
    with httpx2.Client(base_url=API, timeout=120) as cliente:
        resultados = [(c["id"], *ejecutar_caso(cliente, c)) for c in casos]
    fallan = [id_ for id_, ok, _, _ in resultados if not ok]
    nota = "" if estado_modelo["con_clave"] else " (sin clave: se saltan V-01 y V-02)"
    detalle = f", fallan {fallan}" if fallan else ""
    return not fallan, f"{len(casos) - len(fallan)} de {len(casos)} casos en la API{nota}{detalle}"


def baja_limpia():
    compose("down")
    _, restantes = compose("ps", "-q")
    return restantes == "", "no queda ningun contenedor del proyecto"


COMPROBACIONES = [
    ("STK-1", "compose.yaml valido", configuracion_valida),
    ("STK-2", "los servicios arrancan", arranca),
    ("STK-3", "todos los servicios sanos", servicios_sanos),
    ("STK-4", "la API responde", api_responde),
    ("STK-5", "la interfaz llega a la API", interfaz_llega_a_api),
    ("STK-6", "la tabla de casos pasa", casos_pasan),
    ("STK-7", "se apaga sin dejar restos", baja_limpia),
]


def ejecutar():
    cumplidas = 0
    try:
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            if i <= 1 and not ok:
                break
    finally:
        compose("down")
    print(f"\n{cumplidas} de {len(COMPROBACIONES)} comprobaciones cumplidas")
    return cumplidas == len(COMPROBACIONES)


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
