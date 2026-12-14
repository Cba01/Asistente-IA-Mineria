"""Tabla de casos de la API: válidos (V-) e inválidos (I-) (U3.2, Bloque 36).

Cada caso es una petición con una expectativa: el estado HTTP y un fragmento estable
que debe aparecer en la respuesta (la señal del comportamiento, no su redacción).
La misma tabla se ejecuta desde dentro (tests/test_api.py, con pytest) y desde fuera
(cliente_externo.py y registrar_pruebas.py, contra el servicio en marcha).

V-01 y V-02 llevan "usa_modelo": consultan a Gemini cuando se ejecutan contra el servicio
real, así que necesitan la clave. verificar_imagen.py los salta si el contenedor no la tiene.
"""
LARGA = "a" * 1001

CASOS = [
    # ---------- Válidos ----------
    {"id": "V-01", "descripcion": "CA-01: pregunta con respuesta en el PTS de correas",
     "metodo": "POST", "ruta": "/consultas",
     "json": {"pregunta": "¿Qué debo hacer antes de cambiar un rodillo de la correa?"},
     "estado": 200, "contiene": "pts_mec_014_correas.md", "usa_modelo": True},
    {"id": "V-02", "descripcion": "CA-03: pregunta que el corpus no cubre",
     "metodo": "POST", "ruta": "/consultas",
     "json": {"pregunta": "¿Cuántos días de vacaciones le corresponden a un trabajador minero?"},
     "estado": 200, "contiene": '"fuentes":[]', "usa_modelo": True},
    {"id": "V-03", "descripcion": "CA-05: CT-02 con la mantención vencida",
     "metodo": "GET", "ruta": "/equipos/CT-02",
     "estado": 200, "contiene": '"estado_mantencion":"vencido"'},
    {"id": "V-04", "descripcion": "CA-06: certificaciones de T-1023",
     "metodo": "GET", "ruta": "/trabajadores/T-1023/certificaciones",
     "estado": 200, "contiene": "2026-08-30"},
    {"id": "V-05", "descripcion": "código de equipo en minúscula se normaliza",
     "metodo": "GET", "ruta": "/equipos/ct-02",
     "estado": 200, "contiene": '"codigo":"CT-02"'},
    {"id": "V-06", "descripcion": "comprobación de salud",
     "metodo": "GET", "ruta": "/salud",
     "estado": 200, "contiene": "ok"},

    # ---------- Inválidos ----------
    {"id": "I-01", "descripcion": "falta el campo pregunta",
     "metodo": "POST", "ruta": "/consultas", "json": {},
     "estado": 422, "contiene": "entrada_invalida"},
    {"id": "I-02", "descripcion": "CA-02: pregunta vacía",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": ""},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-03", "descripcion": "pregunta solo con espacios",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "   "},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-04", "descripcion": "pregunta de 1001 caracteres",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": LARGA},
     "estado": 422, "contiene": "at most 1000 characters"},
    {"id": "I-05", "descripcion": "pregunta con tipo incorrecto (número)",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": 123},
     "estado": 422, "contiene": "valid string"},
    {"id": "I-06", "descripcion": "cuerpo que no es JSON válido",
     "metodo": "POST", "ruta": "/consultas", "contenido": '{"pregunta": ',
     "estado": 422, "contiene": "JSON decode error"},
    {"id": "I-07", "descripcion": "código de equipo mal formado",
     "metodo": "GET", "ruta": "/equipos/ABC",
     "estado": 422, "contiene": '"campo":"codigo"'},
    {"id": "I-08", "descripcion": "CA-07: equipo con buen formato que no existe",
     "metodo": "GET", "ruta": "/equipos/XX-99",
     "estado": 404, "contiene": "No existe un equipo"},
    {"id": "I-09", "descripcion": "trabajador con buen formato que no existe",
     "metodo": "GET", "ruta": "/trabajadores/T-9999/certificaciones",
     "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-10", "descripcion": "CA-12: GET a una ruta que solo acepta POST",
     "metodo": "GET", "ruta": "/consultas",
     "estado": 405, "contiene": "metodo_no_permitido"},
    {"id": "I-11", "descripcion": "DELETE a un equipo (la API es de solo lectura)",
     "metodo": "DELETE", "ruta": "/equipos/CT-02",
     "estado": 405, "contiene": "metodo_no_permitido"},
    {"id": "I-12", "descripcion": "ruta que no existe",
     "metodo": "GET", "ruta": "/ruta-inexistente",
     "estado": 404, "contiene": "no_encontrado"},
]


def ejecutar_caso(cliente, caso):
    """Envía el caso con cualquier cliente que tenga .request()."""
    if "contenido" in caso:
        r = cliente.request(caso["metodo"], caso["ruta"], content=caso["contenido"],
                            headers={"Content-Type": "application/json"})
    else:
        r = cliente.request(caso["metodo"], caso["ruta"], json=caso.get("json"))
    ok = r.status_code == caso["estado"] and caso["contiene"] in r.text
    return ok, r.status_code, r.text
