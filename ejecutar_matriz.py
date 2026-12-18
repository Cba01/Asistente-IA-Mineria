"""Ejecuta una Matriz de Pruebas y deja el resultado en un registro (U3.5, Bloque 42).

Uso, desde la raíz:
    python ejecutar_matriz.py                          # en memoria (API e interfaz con TestClient)
    python ejecutar_matriz.py --escribir               # además escribe docs/matriz_pruebas.md
    python ejecutar_matriz.py --url http://127.0.0.1:8000 [--url-interfaz http://127.0.0.1:8080]
    python ejecutar_matriz.py --matriz otra_matriz

En memoria no hace falta levantar nada; los escenarios 200 de /consultas sí llaman a Gemini
con la clave del .env. Adaptación a este proyecto: un escenario con "app": "interfaz" va a la
interfaz (RF-08 de la ficha); el resto va a la API.
"""
import hashlib
import importlib
import json
import sys
import time
from datetime import date
from pathlib import Path

CLASIFICACIONES = ("defecto", "expectativa", "limitacion", "entorno")


def cargar(nombre="matriz_pruebas"):
    """Importa el módulo que define MATRIZ."""
    return importlib.import_module(nombre).MATRIZ


def registro_de(nombre):
    return Path("docs") / f"{nombre}.md"


def abrir_cliente(url=None, url_interfaz=None):
    """Devuelve {"api": cliente, "interfaz": cliente}, en memoria o por red."""
    if url:
        import httpx2
        return {"api": httpx2.Client(base_url=url, timeout=90),
                "interfaz": httpx2.Client(base_url=url_interfaz or "http://127.0.0.1:8080", timeout=90)}
    from fastapi.testclient import TestClient

    from interfaz.main import app as app_interfaz
    from servicio.main import app
    return {"api": TestClient(app, raise_server_exceptions=False),
            "interfaz": TestClient(app_interfaz, raise_server_exceptions=False)}


def motivos_de_falla(esperado, respuesta):
    """Devuelve por qué no se cumple lo esperado (vacía: cumple)."""
    motivos = []
    if respuesta.status_code != esperado["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {esperado['estado']}")
    for texto in esperado.get("contiene", []):
        if texto not in respuesta.text:
            motivos.append(f"falta {texto!r}")
    for texto in esperado.get("no_contiene", []):
        if texto in respuesta.text:
            motivos.append(f"no debia aparecer {texto!r}")
    if "fuentes" in esperado:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        if fuentes != esperado["fuentes"]:
            motivos.append(f"fuentes {fuentes}, se esperaba {esperado['fuentes']}")
    return motivos


def ejecutar(clientes, matriz):
    """Ejecuta cada escenario y devuelve su resultado."""
    resultados = []
    for e in matriz:
        p = e["peticion"]
        inicio = time.perf_counter()
        try:
            r = clientes[p.get("app", "api")].request(p["metodo"], p["ruta"], json=p.get("json"))
            motivos = motivos_de_falla(e["esperado"], r)
            estado = r.status_code
        except Exception as error:  # falló el entorno, no el servicio
            motivos, estado = [f"sin respuesta: {type(error).__name__}"], 0
        resultados.append({"id": e["id"], "tipo": e["tipo"], "estado": estado,
                           "ms": round((time.perf_counter() - inicio) * 1000),
                           "resultado": "PASA" if not motivos else "FALLA",
                           "motivos": motivos, "hallazgo": e.get("hallazgo")})
    return resultados


def huella(matriz):
    """Identifica la matriz: cambia si cambia cualquier escenario."""
    texto = json.dumps(matriz, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def resumen(resultados):
    pasan = sum(1 for r in resultados if r["resultado"] == "PASA")
    return pasan, len(resultados)


def imprimir(resultados):
    for r in resultados:
        print(f"{r['resultado']:5} {r['id']} {r['tipo']:8} {r['estado']:3} {r['ms']:5} ms")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    pasan, total = resumen(resultados)
    print(f"\nEscenarios: {pasan} de {total} cumplidos")


def describir_peticion(p):
    cuerpo = " " + json.dumps(p["json"], ensure_ascii=False) if "json" in p else ""
    destino = "[interfaz] " if p.get("app") == "interfaz" else ""
    texto = f"{destino}{p['metodo']} {p['ruta']}{cuerpo}".replace("|", "/")
    return texto if len(texto) <= 60 else texto[:57] + "..."


def describir_esperado(e):
    partes = [str(e["estado"])]
    partes += [f"contiene {t!r}" for t in e.get("contiene", [])]
    partes += [f"no contiene {t!r}" for t in e.get("no_contiene", [])]
    if "fuentes" in e:
        partes.append(f"fuentes {e['fuentes']}")
    return "; ".join(partes).replace("|", "/")


def escribir_registro(resultados, matriz, ruta):
    pasan, total = resumen(resultados)
    por_id = {e["id"]: e for e in matriz}
    lineas = ["# Matriz de Pruebas", "",
              f"Fecha: {date.today().isoformat()}",
              f"Huella de la matriz: {huella(matriz)}",
              f"Escenarios: {pasan} de {total} cumplidos", "",
              "| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |",
              "|---|---|---|---|---|---|---|---|"]
    for r in resultados:
        e, h = por_id[r["id"]], r["hallazgo"]
        hallazgo = f"{h['clasificacion']}: {h['decision']}" if h else ""
        lineas.append(f"| {r['id']} | {r['tipo']} | {e['escenario']} | `{describir_peticion(e['peticion'])}` "
                      f"| {describir_esperado(e['esperado'])} | {', '.join(e['cubre'])} "
                      f"| {r['resultado']} | {hallazgo} |")
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def valor(argumentos, opcion, por_omision=None):
    if opcion in argumentos:
        return argumentos[argumentos.index(opcion) + 1]
    return por_omision


def main(argumentos):
    nombre = valor(argumentos, "--matriz", "matriz_pruebas")
    matriz = cargar(nombre)
    clientes = abrir_cliente(valor(argumentos, "--url"), valor(argumentos, "--url-interfaz"))
    resultados = ejecutar(clientes, matriz)
    imprimir(resultados)
    if "--escribir" in argumentos:
        ruta = registro_de(nombre)
        escribir_registro(resultados, matriz, ruta)
        print(f"Registro escrito en {ruta}")
    # Una falla declarada como limitación (con su decisión) no rompe la ejecución.
    abiertas = [r for r in resultados if r["resultado"] == "FALLA"
                and (r["hallazgo"] or {}).get("clasificacion") != "limitacion"]
    return 0 if not abiertas else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
