"""Consulta la API desde cualquier terminal, sin instalar nada (U3.6, Bloque 45).

Uso, con el servicio arriba:
    python consultar.py "¿Qué debo hacer antes de cambiar un rodillo de la correa?"
    python consultar.py /salud
    python consultar.py /equipos/CT-02
    python consultar.py /trabajadores/T-1023/certificaciones
    python consultar.py --url http://127.0.0.1:8001 /salud

Un texto que empieza con "/" es una ruta (GET); cualquier otro es una pregunta (POST /consultas).
Muestra el código HTTP y la respuesta completa, también cuando es un error.

Por qué existe: en la prueba de transferencia, en Windows no funcionó ningún ejemplo de
POST /consultas tal como estaba escrito (las comillas del JSON se pierden en PowerShell 5.1 y
en cmd, y la línea de Python pedía httpx2, que solo trae el entorno de desarrollo). Aquí el JSON
lo arma Python, así que no hay comillas que escapar. Solo usa la librería estándar.
"""
import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def peticion(base, texto):
    """Arma la petición: una ruta es GET; cualquier otro texto, una pregunta a /consultas."""
    if texto.startswith("/"):
        return urllib.request.Request(base + texto, method="GET")
    cuerpo = json.dumps({"pregunta": texto}, ensure_ascii=False).encode("utf-8")
    return urllib.request.Request(base + "/consultas", data=cuerpo, method="POST",
                                  headers={"Content-Type": "application/json; charset=utf-8"})


def enviar(solicitud):
    """Devuelve (estado, texto). Un 4xx o 5xx es una respuesta que mostrar, no una excepción."""
    try:
        with urllib.request.urlopen(solicitud, timeout=120) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


def formatear(texto):
    try:
        return json.dumps(json.loads(texto), ensure_ascii=False, indent=2)
    except ValueError:
        return texto


def main(argumentos):
    base = BASE
    if "--url" in argumentos:
        i = argumentos.index("--url")
        base = argumentos[i + 1].rstrip("/")
        argumentos = argumentos[:i] + argumentos[i + 2:]
    if len(argumentos) != 1:
        print(__doc__)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        estado, texto = enviar(peticion(base, argumentos[0]))
    except urllib.error.URLError as error:
        print(f"No se pudo conectar con {base}: {error.reason}. ¿Está el servicio arriba? "
              "Revisa docker compose ps.")
        return 1
    print(f"HTTP {estado}")
    print(formatear(texto))
    return 0 if estado < 400 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
