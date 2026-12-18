"""Genera docs/api.md ejecutando cada ejemplo contra la aplicación (U3.6, Bloque 45).

Uso, desde la raíz:
    python generar_api_md.py               # escribe docs/api.md
    python generar_api_md.py --comprobar   # falla si no está al día con el servicio

Lo que sale del contrato (OpenAPI): la frase, el método y la ruta, las reglas de cada campo y
los estados. Lo que sale de ejemplos_api.py: solo las peticiones. Las respuestas las produce
el servicio en memoria (TestClient), sin levantarlo.

Para que el documento sea repetible, tres cosas se fijan: la fecha con la que se calculan
vencimientos (FECHA), el trace_id (que es aleatorio) y, en las consultas que necesitan el
modelo, los dobles de dobles.py en lugar de Gemini.
"""
import contextlib
import datetime
import json
import logging
import os
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

import src.agente
from ejemplos_api import EJEMPLOS, SALUD_CAMPOS
from servicio import logica
from servicio.main import app
from src.agente import EQUIPOS, TRABAJADORES

SALIDA = Path("docs/api.md")
BASE = "http://127.0.0.1:8000"
CORRECTA = "Respuesta correcta."
FECHA = datetime.date(2026, 12, 17)
TRAZA = re.compile(r"trace-[0-9a-f]{8}")


class _FechaFija(datetime.date):
    @classmethod
    def today(cls):
        return FECHA


def regla(esquema):
    """Resume las restricciones de un campo en una frase corta."""
    partes = []
    if "minLength" in esquema and "maxLength" in esquema:
        partes.append(f"{esquema['minLength']} a {esquema['maxLength']} caracteres")
    if "pattern" in esquema:
        partes.append(f"formato `{esquema['pattern']}`")
    return ", ".join(partes) or "sin restriccion"


def esquema_de(spec, ref):
    return spec["components"]["schemas"][ref.rsplit("/", 1)[1]]


def curl(ej):
    if "json" in ej:
        cuerpo = json.dumps(ej["json"], ensure_ascii=False)
        return (f"curl -s -X {ej['metodo']} {BASE}{ej['ruta']} \\\n"
                '  -H "Content-Type: application/json" \\\n'
                f"  -d '{cuerpo}'")
    return f"curl -s {BASE}{ej['ruta']}"


def windows_de(ej):
    """El mismo ejemplo con consultar.py, que funciona igual en cmd y en PowerShell.

    En la prueba de transferencia (T-03 a T-05) ningún curl con JSON funcionó en Windows y la
    línea de Python anterior pedía httpx2. consultar.py solo usa la librería estándar. Devuelve
    None si el ejemplo no se puede hacer con él (un cuerpo sin el campo "pregunta").
    """
    if "json" not in ej:
        return f"python consultar.py {ej['ruta']}"
    if set(ej["json"]) == {"pregunta"}:
        return f'python consultar.py "{ej["json"]["pregunta"]}"'
    return None


def ruta_de(ruta_ejemplo, spec):
    """/equipos/CT-02 se documenta bajo /equipos/{codigo}."""
    for plantilla in spec["paths"]:
        patron = "^" + re.sub(r"\{[^}]+\}", "[^/]+", plantilla) + "$"
        if re.match(patron, ruta_ejemplo):
            return plantilla
    return ruta_ejemplo


@contextlib.contextmanager
def con_entorno(entorno):
    """Fija variables de entorno y las restaura al salir."""
    antes = {n: os.environ.get(n) for n in entorno}
    for nombre, valor in entorno.items():
        if valor is None:
            os.environ.pop(nombre, None)
        else:
            os.environ[nombre] = valor
    try:
        yield
    finally:
        for nombre, valor in antes.items():
            if valor is None:
                os.environ.pop(nombre, None)
            else:
                os.environ[nombre] = valor


def ejecutar(cliente, ej):
    from verificar_mitigaciones import montaje
    contexto = montaje() if ej.get("dobles") else contextlib.nullcontext()
    with con_entorno({"ENTORNO": "desarrollo", **ej.get("entorno", {})}), contexto:
        r = cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json"))
    return r.status_code, r.json()


def condicion(ej):
    partes = [f"sin `{n}`" if v is None else f"con `{n}` definida"
              for n, v in ej.get("entorno", {}).items()]
    if ej.get("dobles"):
        partes.append("los dobles de `dobles.py` en lugar de Gemini")
    return f"Se obtiene con {' y '.join(partes)}." if partes else None


def seccion_ejemplo(cliente, ej):
    estado, cuerpo = ejecutar(cliente, ej)
    texto = TRAZA.sub("trace-xxxxxxxx", json.dumps(cuerpo, ensure_ascii=False, indent=2))
    lineas = [f"#### {ej['id']}. {ej['titulo']}", ""]
    if condicion(ej):
        lineas += [condicion(ej), ""]
    lineas += ["En macOS, Linux o Git Bash:", "", "```", curl(ej), "```", ""]
    windows = windows_de(ej)
    if windows:
        lineas += ["En Windows (cmd o PowerShell):", "", "```", windows, "```", ""]
    else:
        lineas += ["En Windows, este caso se provoca desde /docs (Try it out), porque "
                   "consultar.py siempre envía el campo pregunta.", ""]
    return lineas + [f"Respuesta: estado **{estado}**.", "", "```json", texto, "```", ""]


def datos_extra(ruta):
    """Tablas que el contrato no tiene y quien usa la API necesita."""
    if ruta == "/salud":
        lineas = ["**Campos de la respuesta**", "", "| Campo | Significado |", "|-------|-------------|"]
        lineas += [f"| `{n}` | {t} |" for n, t in SALUD_CAMPOS.items()]
        return lineas + [""]
    if ruta.startswith("/equipos/"):
        lineas = ["**Equipos que existen (datos simulados de `src/agente.py`)**", "",
                  "| Código | Nombre |", "|--------|--------|"]
        lineas += [f"| `{c}` | {e['nombre']} |" for c, e in EQUIPOS.items()]
        return lineas + ["", "Cualquier otro código con buen formato da 404.", ""]
    if ruta.startswith("/trabajadores/"):
        lineas = ["**Trabajadores que existen (datos ficticios de `src/agente.py`)**", "",
                  "| Código | Cursos registrados |", "|--------|--------------------|"]
        lineas += [f"| `{c}` | {', '.join(cursos)} |" for c, cursos in TRABAJADORES.items()]
        return lineas + ["", "Cualquier otro código con buen formato da 404. `estado` y "
                         "`dias_para_vencer` se calculan con la fecha del día; en este documento, "
                         f"con {FECHA.isoformat()}.", ""]
    return []


def seccion_operacion(cliente, spec, metodo, ruta, op):
    lineas = [f"## {metodo.upper()} {ruta}", "", op["summary"] + ".", ""]
    if op.get("description"):
        lineas += [op["description"].strip(), ""]
    for p in op.get("parameters", []):
        lineas += ["**Parámetro de ruta**", "", "| Nombre | Regla | Descripción |",
                   "|--------|-------|-------------|",
                   f"| `{p['name']}` | {regla(p['schema'])} | {p.get('description', '')} |", ""]
    if "requestBody" in op:
        ref = op["requestBody"]["content"]["application/json"]["schema"]["$ref"]
        lineas += ["**Cuerpo (JSON)**", "", "| Campo | Regla | Descripción |",
                   "|-------|-------|-------------|"]
        for nombre, e in esquema_de(spec, ref)["properties"].items():
            lineas.append(f"| `{nombre}` | {regla(e)} | {e.get('description', '')} |")
        lineas.append("")
    lineas += ["**Respuestas**", "", "| Estado | Significado |", "|--------|-------------|"]
    for codigo, r in op["responses"].items():
        lineas.append(f"| {codigo} | {CORRECTA if codigo == '200' else r['description']} |")
    lineas += [""] + datos_extra(ruta) + ["**Ejemplos**", ""]
    for ej in EJEMPLOS:
        if ej["metodo"] == metodo.upper() and ruta_de(ej["ruta"], spec) == ruta:
            lineas += seccion_ejemplo(cliente, ej)
    return lineas


def seccion_errores(spec):
    campos = esquema_de(spec, "#/components/schemas/ErrorRespuesta")
    lineas = ["## Formato de los errores", "", "Todos los errores tienen la misma forma:", "",
              "| Campo | Descripción |", "|-------|-------------|"]
    lineas += [f"| `{n}` | {e.get('description', '')} |" for n, e in campos["properties"].items()]
    return lineas + [""]


def sin_ejemplos(spec):
    """Operaciones del servicio que ningún ejemplo ilustra."""
    cubiertas = {(ej["metodo"], ruta_de(ej["ruta"], spec)) for ej in EJEMPLOS}
    return [f"{m.upper()} {r}" for r, ms in spec["paths"].items() for m in ms
            if (m.upper(), r) not in cubiertas]


def documento():
    # Sin líneas sueltas en la terminal: los avisos del servicio no son parte del documento.
    for nombre in ("asistente_rag", "servicio"):
        logging.getLogger(nombre).addHandler(logging.NullHandler())
    guardado = (logica._preparar_registro, src.agente.date)
    logica._preparar_registro = lambda: None   # sin logs en disco ni en la terminal
    src.agente.date = _FechaFija
    try:
        cliente = TestClient(app, raise_server_exceptions=False)
        spec = app.openapi()
        lineas = ["# Referencia de la API", "",
                  "Generado por `generar_api_md.py`: cada respuesta es la que el servicio devuelve. "
                  "No se edita a mano; se regenera con `python generar_api_md.py`.", "",
                  f"Dirección base: {BASE}. Documentación interactiva: {BASE}/docs.", "",
                  "Cada ejemplo trae dos formas de hacerlo. En macOS, Linux o Git Bash, con `curl`. "
                  "En Windows (cmd o PowerShell), con `python consultar.py`, que solo necesita "
                  "Python 3 (sin instalar nada más), muestra el código HTTP también en los errores "
                  "y no exige escapar comillas. En PowerShell, `curl` es otra orden "
                  "(Invoke-WebRequest), y en PowerShell 5.1 y en cmd las comillas del JSON se "
                  "pierden: por eso los `curl` con cuerpo no funcionan ahí.", "",
                  "El `trace_id` cambia en cada consulta; aquí se muestra como `trace-xxxxxxxx`.", ""]
        for ruta, metodos in spec["paths"].items():
            for metodo, op in metodos.items():
                lineas += seccion_operacion(cliente, spec, metodo, ruta, op)
        lineas += seccion_errores(spec)
        return "\n".join(lineas)
    finally:
        logica._preparar_registro, src.agente.date = guardado


def main(argumentos):
    faltan = sin_ejemplos(app.openapi())
    if faltan:
        print("sin ejemplos: " + ", ".join(faltan))
        return 1
    texto = documento()
    if "--comprobar" in argumentos:
        actual = SALIDA.read_text(encoding="utf-8") if SALIDA.exists() else ""
        if actual != texto:
            print(f"{SALIDA} esta desactualizado: ejecuta python generar_api_md.py")
            return 1
        print(f"{SALIDA} esta al dia con el servicio")
        return 0
    SALIDA.write_bytes(texto.encode("utf-8"))
    print(f"escrito {SALIDA}: {len(EJEMPLOS)} ejemplos ejecutados")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
