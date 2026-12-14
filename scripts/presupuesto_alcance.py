"""Presupuesto de alcance del Módulo 3 (U3.1, Bloque 33).

Aplica las cuatro reglas del curso: factor de novedad (x1,5), reserva para pruebas,
documentación y defensa (30 %), margen de imprevistos (20 %) y capas obligatorias.

Uso desde la raíz del repo:  python scripts/presupuesto_alcance.py
"""
FACTOR_NOVEDAD = 1.5
HORAS_DISPONIBLES = 26  # 20 en la primera versión; subido en la autorrevisión
RESERVA_PRUEBAS_DOCS = 0.30
MARGEN_IMPREVISTOS = 0.20
CAPAS_OBLIGATORIAS = {"api", "rag", "contenedor"}

# "novedad": True si la tecnología es nueva para mí (FastAPI y Docker lo son).
funcionalidades = [
    {"id": "RF-01", "horas": 2, "capa": "api", "tipo": "imprescindible", "novedad": True,
     "sistema_real": False, "nombre": "POST /consultas con respuesta, fuentes y trace_id"},
    {"id": "RF-02", "horas": 1, "capa": "rag", "tipo": "imprescindible", "novedad": False,
     "sistema_real": False, "nombre": "Citas o declaración de 'sin información' (ya existe en servicio_rag)"},
    {"id": "RF-03", "horas": 2, "capa": "otra", "tipo": "imprescindible", "novedad": False,
     "sistema_real": False, "nombre": "Endpoints de equipos y certificaciones con datos simulados"},
    {"id": "RNF-03", "horas": 2, "capa": "contenedor", "tipo": "imprescindible", "novedad": True,
     "sistema_real": False, "nombre": "Contenedor Docker con compose, volumen del índice y .env"},
    {"id": "RF-08", "horas": 2, "capa": "otra", "tipo": "imprescindible", "novedad": True,
     "sistema_real": False, "nombre": "Página web mínima en un segundo contenedor (lo pide el compose)"},
    {"id": "RF-04", "horas": 2, "capa": "otra", "tipo": "deseable", "novedad": True,
     "sistema_real": False, "nombre": "Aprobación de bloqueos por endpoint (LangGraph)"},
    {"id": "RF-05", "horas": 4, "capa": "otra", "tipo": "deseable", "novedad": True,
     "sistema_real": False, "nombre": "Agente conversacional con memoria (migrar a LangGraph)"},
    {"id": "RF-06", "horas": 8, "capa": "otra", "tipo": "deseable", "novedad": True,
     "sistema_real": False, "nombre": "Interfaz web con historial"},
    {"id": "RF-07", "horas": 6, "capa": "otra", "tipo": "deseable", "novedad": True,
     "sistema_real": True, "nombre": "Estado real de equipos desde el sistema de mantención"},
]


def horas_reales(f):
    return f["horas"] * (FACTOR_NOVEDAD if f["novedad"] else 1)


def presupuesto():
    return round(HORAS_DISPONIBLES * (1 - RESERVA_PRUEBAS_DOCS - MARGEN_IMPREVISTOS), 2)


def recortar(lista):
    limite, usado = presupuesto(), 0.0
    dentro, fuera = [], []
    for f in sorted(lista, key=lambda f: (f["tipo"] != "imprescindible", horas_reales(f))):
        h = horas_reales(f)
        if f["sistema_real"]:
            fuera.append((f, "requiere datos o sistemas reales"))
        elif usado + h <= limite:
            dentro.append(f)
            usado += h
        else:
            fuera.append((f, "no cabe en el presupuesto"))
    return dentro, fuera, usado


def informe(lista):
    pedido = sum(horas_reales(f) for f in lista)
    dentro, fuera, usado = recortar(lista)
    print(f"Pedido: {pedido:.1f} h | Presupuesto: {presupuesto():.1f} h "
          f"({pedido / presupuesto():.1f} veces lo disponible)")
    print(f"\nDENTRO DEL MVP ({usado:.1f} h):")
    for f in dentro:
        print(f"  {f['id']} {f['nombre']} [{f['capa']}, {horas_reales(f):.1f} h]")
    print("\nFUERA DE ALCANCE:")
    for f, motivo in fuera:
        print(f"  {f['id']} {f['nombre']} -> {motivo}")
    faltantes = CAPAS_OBLIGATORIAS - {f["capa"] for f in dentro}
    imprescindibles_fuera = [f["id"] for f, _ in fuera if f["tipo"] == "imprescindible"]
    if faltantes:
        print("\nATENCION: capas obligatorias sin cubrir:", ", ".join(sorted(faltantes)))
    else:
        print("\nLas tres capas obligatorias estan cubiertas.")
    if imprescindibles_fuera:
        print("ATENCION: imprescindibles fuera del MVP:", ", ".join(imprescindibles_fuera))


if __name__ == "__main__":
    informe(funcionalidades)
