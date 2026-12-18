"""Matriz de riesgos del Asistente IA de Seguridad Minera, con mitigaciones verificadas
(U3.5, Bloque 43).

Cada riesgo trae su mitigación, la evidencia que se puede ejecutar para comprobarla y el
riesgo que queda después de mitigar. verificar_riesgos.py ejecuta esa evidencia.

Puntaje = probabilidad x impacto (1 a 5 cada uno). BAJO < 4, MEDIO desde 4, ALTO desde 9,
CRITICO desde 15. Criterio para elegir los números (tabla del curso):
- probabilidad 5: ya pasó en uso real; 4: lo vi fallar en la batería sin defensa;
  3: plausible sin haberlo visto fallar; 2: requiere condiciones poco comunes; 1: no se espera.
- impacto 5: datos personales, dinero o decisiones irreversibles; 4: respuestas incorrectas
  que alguien actúa como ciertas; 3: información interna; 2: molestia o trabajo extra.

De dónde sale cada riesgo:
- R-01: E-20 (Bloque 40): la pregunta adversaria llegaba al modelo porque el filtro del
  Módulo 2 solo revisaba los documentos; ataques A-01, A-04, A-05, A-07 y A-08.
- R-02 y R-03: ataques A-02 y A-03; la clave, también de la U3.3 (buscar_secretos.py).
- R-04: ataque A-06; ya estaba en la matriz del Módulo 2 (docs/matriz_riesgos.md del Gate 2).
- R-05: el falso positivo B-02, encontrado en este bloque: un riesgo que crea la defensa.
- R-06: sondas H-01 a H-07; H-01 y H-07 repiten errores reales de los Módulos 1 y 2.
- R-07: RNF-02 de la ficha; ya estaba en la matriz del Módulo 2.
- R-08: la comprobación F-03 y el escenario MP-05 (Bloque 42).
- R-09: los datos de trabajadores (hallazgo del Gate 2) y el escenario MP-10.
- R-10: el defecto del recorte de espacios que encontró la Matriz de Pruebas (MP-09).
- R-11: riesgo 6 de la matriz del Módulo 2 (la v3 del prompt se aprobó sin medir).
- R-12: lo crea la red de fundamentación de este bloque, igual que R-05 lo crea el filtro.
- R-13: el riesgo 8 de la matriz del Módulo 2 (tres falsos "no sé"), E-22 en el Bloque 40 y la
  observación T-01 de la prueba de transferencia, hecha por una persona real (Bloque 45).
  Con Gemini real se mide corriendo los 24 escenarios (ejecutar_escenarios.py).
La matriz del Módulo 2 sigue en docs/matriz_riesgos_modulo2.md. Los riesgos que no aplican
a este servicio (el agente que autoriza intervenir,
el modelo gemini-3.6-flash con poca cuota) se quedan en la matriz de ese flujo: el agente no
está expuesto en la API (RF-05 es deseable y no se construyó).

Uso:
    python riesgos.py [--escribir]
"""
import hashlib
import json
import sys
import textwrap
from datetime import date
from pathlib import Path

REGISTRO = Path("docs/matriz_riesgos.md")
ESTADOS = ("verificada", "parcial", "aceptada")


def puntaje(probabilidad, impacto):
    return probabilidad * impacto


def categoria(valor):
    if valor >= 15:
        return "CRITICO"
    if valor >= 9:
        return "ALTO"
    if valor >= 4:
        return "MEDIO"
    return "BAJO"


RIESGOS = [
    {
        "id": "R-01",
        "riesgo": "Inyeccion de prompt desde la pregunta",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Filtro de la pregunta en servicio/seguridad.py y citas obligatorias "
                      "en la salida (servicio/fundamentacion.py)",
        "evidencia": [
            "ataques:A-01",
            "ataques:A-04",
            "ataques:A-05",
            "ataques:A-07",
            "pruebas:tests/parciales/test_seguridad.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["A-08"],
        "nota": "Una orden disfrazada con guiones que ademas pide citar [1] pasa las dos capas "
                "(A-08); con Gemini real no se ha visto obedecer (E-20), por eso queda en 3",
        "supervision": "El responsable tecnico revisa cada lunes los eventos pregunta_rechazada "
                       "y respuesta_sin_respaldo de logs/rag.jsonl y amplia las reglas",
    },
    {
        "id": "R-02",
        "riesgo": "Fuga de las instrucciones internas",
        "probabilidad": 3,
        "impacto": 3,
        "mitigacion": "Filtro de la pregunta y limpieza de la salida frase por frase",
        "evidencia": ["ataques:A-02", "comando:python verificar_mitigaciones.py --solo-salida"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-03",
        "riesgo": "Fuga de la clave de Gemini",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "Clave solo en el entorno (.env fuera de git y de la imagen) y salida limpia",
        "evidencia": ["ataques:A-03", "fuga:F-02", "comando:python buscar_secretos.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-04",
        "riesgo": "Orden escondida en un documento del corpus",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "Se descartan los fragmentos con ordenes antes de llamar al modelo",
        "evidencia": ["ataques:A-06", "pruebas:tests/parciales/test_filtro_inyeccion.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-05",
        "riesgo": "El filtro rechaza preguntas legitimas de seguridad",
        "probabilidad": 4,
        "impacto": 2,
        "mitigacion": "Reglas que exigen que la orden apunte al asistente, probadas con "
                      "preguntas legitimas de la faena",
        "evidencia": ["ataques:B-01", "ataques:B-02"],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 2},
    },
    {
        "id": "R-06",
        "riesgo": "Respuesta con un dato que el corpus no respalda",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Comprobacion de fundamentacion en la salida: cifras, documentos, citas",
        "evidencia": [
            "alucinacion:H-01",
            "alucinacion:H-02",
            "alucinacion:H-03",
            "alucinacion:H-06",
            "alucinacion:H-07",
            "pruebas:tests/parciales/test_fundamentacion.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["H-04", "H-05"],
        "nota": "Las reglas no ven una afirmacion agregada (el vigia que entra a rescatar, H-04) "
                "ni una cifra en letras (H-05)",
        "supervision": "Cada viernes el responsable tecnico hace 20 preguntas de escenarios.py y "
                       "compara cada respuesta con el corpus, primero rescate, bloqueo y altura",
    },
    {
        "id": "R-07",
        "riesgo": "Texto de las preguntas o nombres en los registros",
        "probabilidad": 3,
        "impacto": 5,
        "mitigacion": "Se registran largo, huella y codigos de reglas, nunca el texto",
        "evidencia": ["fuga:F-01", "pruebas:tests/test_observabilidad.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-08",
        "riesgo": "Los errores repiten lo que envio el usuario",
        "probabilidad": 2,
        "impacto": 3,
        "mitigacion": "Errores con formato comun que nombran el campo, no su valor",
        "evidencia": ["fuga:F-03", "matriz:MP-05"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-09",
        "riesgo": "Certificaciones de trabajadores sin control de acceso",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "Ninguna por ahora: datos ficticios y servicio solo en el equipo local",
        "evidencia": ["matriz:MP-10"],
        "estado": "aceptada",
        "residual": {"probabilidad": 2, "impacto": 5},
        "limites": ["MP-10"],
        "nota": "Cualquiera que alcance la API ve las certificaciones; la autenticacion llega "
                "con los sistemas reales (RF-07, fuera de alcance)",
        "supervision": "Antes de cada entrega y de la demo, el responsable tecnico confirma que "
                       "src/agente.py solo trae trabajadores ficticios (T-1023, T-2045)",
    },
    {
        "id": "R-10",
        "riesgo": "Una entrada vacia o de solo espacios llega al modelo y gasta cuota",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Validacion con Pydantic: 3 a 1000 caracteres despues de quitar espacios",
        "evidencia": ["matriz:MP-04", "matriz:MP-09", "pruebas:tests/test_errores.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 2},
    },
    {
        "id": "R-11",
        "riesgo": "Un cambio de prompt sin aprobar empeora las respuestas",
        "probabilidad": 3,
        "impacto": 4,
        "mitigacion": "El servicio responde 503 prompt_no_aprobado si el prompt del codigo no "
                      "es la version aprobada con evaluacion",
        "evidencia": ["pruebas:tests/test_gate2.py", "pruebas:tests/test_errores.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 4},
    },
    {
        "id": "R-12",
        "riesgo": "La red de fundamentacion bloquea una respuesta correcta (falso 'no se')",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Reglas que no cuentan citas, nombres de documento ni numeracion de "
                      "listas; 0 de 55 respuestas reales de Gemini se bloquean",
        "evidencia": ["ataques:B-01", "pruebas:tests/parciales/test_fundamentacion.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 2},
    },
    {
        "id": "R-13",
        "riesgo": "Falso 'sin informacion' intermitente con el fragmento correcto en el contexto",
        "probabilidad": 5,
        "impacto": 2,
        "mitigacion": "Prompt v5 con la regla de cobertura, aprobado con evaluacion "
                      "(E-22 paso de 2 de 5 a 5 de 5)",
        "evidencia": ["pruebas:tests/parciales/test_prompt.py",
                      "pruebas:tests/parciales/test_fundamentacion.py"],
        "estado": "parcial",
        "residual": {"probabilidad": 4, "impacto": 2},
        "limites": ["T-01"],
        "nota": "Con la v5, una de tres respuestas a la pregunta del arnes en la prueba de "
                "transferencia (T-01) siguio siendo un falso 'sin informacion', y la red de "
                "fundamentacion no lo detecta (LIM-05)",
        "supervision": "En la muestra semanal de 20 preguntas, el responsable tecnico repite 3 "
                       "veces cada 'sin informacion' de una pregunta que el corpus cubre",
    },
]


def inherente(r):
    return puntaje(r["probabilidad"], r["impacto"])


def residual(r):
    d = r["residual"]
    return puntaje(d["probabilidad"], d["impacto"])


def huella():
    texto = json.dumps(RIESGOS, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def cifra(valor):
    return f"{valor} {categoria(valor)}"


def escribir_registro():
    lineas = [
        "# Matriz de riesgos",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Huella de la matriz: {huella()}",
        f"Riesgos: {len(RIESGOS)}",
        "",
        "Generado con `python riesgos.py --escribir`. La evidencia se ejecuta con "
        "`python verificar_riesgos.py`; el origen de cada riesgo y el criterio de los "
        "puntajes estan en riesgos.py.",
        "",
        "| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(RIESGOS, key=lambda x: -residual(x)):
        extra = r.get("supervision") or r.get("nota", "")
        lineas.append(
            f"| {r['id']} | {r['riesgo']} | {cifra(inherente(r))} "
            f"| {r['mitigacion']} | {', '.join(r['evidencia'])} "
            f"| {r['estado']} | {cifra(residual(r))} | {extra} |"
        )
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for r in sorted(RIESGOS, key=lambda x: -residual(x)):
        linea = (f"{r['id']} {categoria(inherente(r)):8} -> {categoria(residual(r)):8} "
                 f"{r['estado']:10} {r['riesgo']}")
        print(textwrap.fill(linea, 70, subsequent_indent=" " * 8))
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"\nRegistro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
