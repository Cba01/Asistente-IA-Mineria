"""Verifica el servicio FastAPI contra los criterios de aceptación de la ficha (U3.2, Bloque 35).

Usa el cliente de pruebas de FastAPI: llama a la aplicación directamente, sin levantar
un servidor. Cada comprobación devuelve (se_cumplio, evidencia). Las dos primeras
revisan la documentación; el resto son criterios de docs/ficha_diseno_funcional.md.

CA-01 y CA-03 hacen dos consultas reales a Gemini (necesitan GEMINI_API_KEY en el .env).
Los criterios que no pasan por la API (CA-04, CA-08 a CA-11) tienen sus propios scripts.

Uso desde la raíz del repo:  python verificar_servicio.py
"""
from pathlib import Path

from fastapi.testclient import TestClient

from servicio.esquemas import PREGUNTA_EJEMPLO
from servicio.main import app

cliente = TestClient(app)
LOG = Path("logs/rag.jsonl")
MODELOS = ("Consulta", "Respuesta", "EstadoEquipo", "Certificacion", "CertificacionesTrabajador")


def esquema():
    return cliente.get("/openapi.json").json()


def docs_navegables():
    r = cliente.get("/docs")
    if r.status_code != 200:
        return False, f"/docs responde {r.status_code}"
    return True, f"rutas documentadas: {sorted(esquema()['paths'])}"


def campos_documentados():
    esquemas = esquema()["components"]["schemas"]
    sin = [f"{nombre}.{campo}" for nombre in MODELOS
           for campo, datos in esquemas[nombre]["properties"].items() if "description" not in datos]
    if sin:
        return False, f"sin descripcion: {sin}"
    return True, f"todos los campos de {len(MODELOS)} modelos tienen descripcion"


def eventos_consumo():
    if not LOG.exists():
        return 0
    return LOG.read_text(encoding="utf-8").count('"consumo_llm"')


def ca_01():
    r = cliente.post("/consultas", json={"pregunta": PREGUNTA_EJEMPLO})
    datos = r.json()
    ok = (r.status_code == 200 and set(datos) == {"respuesta", "fuentes", "trace_id"}
          and "pts_mec_014_correas.md" in datos["fuentes"])
    return ok, f"estado {r.status_code}, campos {sorted(datos)}, fuentes {datos.get('fuentes')}"


def ca_02():
    antes = eventos_consumo()
    r = cliente.post("/consultas", json={"pregunta": ""})
    despues = eventos_consumo()
    ok = r.status_code == 422 and antes == despues
    return ok, f"estado {r.status_code}, eventos consumo_llm nuevos: {despues - antes}"


def ca_03():
    r = cliente.post("/consultas", json={
        "pregunta": "¿Cuántos días de vacaciones le corresponden a un trabajador minero?"})
    datos = r.json()
    ok = (r.status_code == 200 and "no tienen información suficiente" in datos["respuesta"]
          and datos["fuentes"] == [])
    return ok, f"estado {r.status_code}, fuentes {datos.get('fuentes')}"


def ca_05():
    r = cliente.get("/equipos/CT-02")
    datos = r.json()
    ok = (r.status_code == 200 and datos["proxima_mantencion"] == "2026-11-01"
          and datos["estado_mantencion"] == "vencido")
    return ok, f"estado {r.status_code}, mantencion {datos.get('proxima_mantencion')} {datos.get('estado_mantencion')}"


def ca_06():
    r = cliente.get("/trabajadores/T-1023/certificaciones")
    cursos = {c["curso"]: c for c in r.json().get("certificaciones", [])}
    bloqueo, altura = cursos.get("bloqueo de energías", {}), cursos.get("trabajo en altura", {})
    ok = (r.status_code == 200
          and (bloqueo.get("vence"), bloqueo.get("estado")) == ("2026-08-30", "vencido")
          and (altura.get("vence"), altura.get("estado")) == ("2027-03-10", "vigente"))
    return ok, (f"estado {r.status_code}, bloqueo {bloqueo.get('estado')} ({bloqueo.get('vence')}), "
                f"altura {altura.get('estado')} ({altura.get('vence')})")


def ca_07():
    r = cliente.get("/equipos/XX-99")
    ok = r.status_code == 404 and "No existe un equipo" in r.text
    return ok, f"estado {r.status_code}, cuerpo {r.text}"


def ca_12():
    # Por ahora solo el código 405. El formato común de error se agrega en el Bloque 36.
    r = cliente.get("/consultas")
    return r.status_code == 405, f"estado {r.status_code}"


COMPROBACIONES = [
    ("DOC-1", "documentacion en /docs", docs_navegables),
    ("DOC-2", "campos documentados", campos_documentados),
    ("CA-01", "respuesta, fuentes y trace_id; cita el PTS de correas", ca_01),
    ("CA-02", "pregunta vacia: 422 sin llamar al modelo", ca_02),
    ("CA-03", "sin informacion: no inventa y no cita", ca_03),
    ("CA-05", "CT-02 con la mantencion vencida", ca_05),
    ("CA-06", "certificaciones de T-1023", ca_06),
    ("CA-07", "equipo inexistente: 404", ca_07),
    ("CA-12", "metodo no permitido: 405", ca_12),
]


def ejecutar(comprobaciones):
    cumplidas = 0
    for id_, descripcion, prueba in comprobaciones:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {type(error).__name__}({error})"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return cumplidas == len(comprobaciones)


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar(COMPROBACIONES) else 1)
