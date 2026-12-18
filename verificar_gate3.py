"""Calcula el puntaje del Gate 3 con la evidencia del proyecto (U3.7).

Uso, desde la raíz:
    python verificar_gate3.py                # sin Docker: resultado provisional
    python verificar_gate3.py --con-docker   # también lo que vive en los contenedores
    python verificar_gate3.py --escribir     # además guarda docs/gate3.md

No repite ninguna comprobación: ejecuta los verificadores que ya existen, lee cuántas reglas
cumplió cada uno y las agrupa por criterio de rubrica_gate3.py. Con --con-docker parte con todo
apagado (la prueba en frío y la demo usan el puerto 8000), la fuente "stack" levanta y apaga la
solución, y se vuelve a levantar para "ejecucion" y "registro". Al terminar deja todo apagado.
Usa Gemini real (demo, matriz, servicio, stack): necesita la clave en .env y algo de cuota.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from rubrica_gate3 import CRITERIOS, ENTREGABLES, NO_COMPENSABLES, UMBRAL

INFORME = Path("docs/gate3.md")
# La prueba en frío instala LangChain y Chroma en un entorno nuevo: en Windows tarda minutos.
TOPE_DE_UNA_FUENTE = 900
PY = sys.executable
IA = ["tests/parciales/" + n for n in (
    "test_fundamentacion.py", "test_prompt.py", "test_flujo_rag.py", "test_citas.py",
    "test_contexto.py", "test_filtro_inyeccion.py", "test_empaquetar.py", "test_seguridad.py",
)]
# fuente -> (orden, requiere Docker)
FUENTES = {
    "ficha": ([PY, "scripts/verificar_ficha_completa.py"], False),
    "decisiones": ([PY, "verificar_decisiones.py"], False),
    "frio": ([PY, "probar_en_frio.py"], False),
    "demo": ([PY, "ensayo_demo.py"], False),
    "respaldo": ([PY, "ensayo_demo.py", "--comprobar"], False),
    "mitigaciones": ([PY, "verificar_mitigaciones.py"], False),
    "ia": ([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", *IA], False),
    "servicio": ([PY, "verificar_servicio.py"], False),
    "api_md": ([PY, "generar_api_md.py", "--comprobar"], False),
    "dockerfile": ([PY, "verificar_dockerfile.py"], False),
    "compose": ([PY, "verificar_entrega.py"], False),
    "pytest": ([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"], False),
    "matriz": ([PY, "verificar_matriz.py"], False),
    "parciales": ([PY, "verificar_parciales.py"], False),
    "riesgos": ([PY, "verificar_riesgos.py"], False),
    "secretos": ([PY, "buscar_secretos.py"], False),
    "readme": ([PY, "verificar_readme.py"], False),
    "transferencia": ([PY, "verificar_transferencia.py"], False),
    "guion": ([PY, "medir_guion.py"], False),
    "stack": ([PY, "verificar_stack.py"], True),
    "ejecucion": ([PY, "verificar_ejecucion.py"], True),
    "registro": ([PY, "verificar_registro.py"], True),
}
LIMITES_DEL_INFORME = [
    "Que la presentacion se haya construido: solo se mide el guion.",
    "Que el tiempo de la demo sea el de una persona real: es una estimacion con 130 palabras "
    "por minuto y 8 segundos de teclado por paso.",
    "Que las respuestas de Gemini digan lo mismo en otra corrida: la demo y el respaldo "
    "comparan el estado, las fuentes y los codigos, no la redaccion.",
    "Que los criterios no compensables sean los definitivos: son la propuesta del curso.",
    "Lo que solo confirma el evaluador (ver la seccion anterior).",
    "Lo que viva en los contenedores, si el modo fue sin Docker.",
]
CUMPLIDAS = re.compile(r"(\d+) de (\d+) (?:comprobaciones|reglas|pasos|escenarios)")


def cifras_de_pytest(salida):
    cuentas = {c: sum(int(n) for n in re.findall(rf"(\d+) {c}", salida))
               for c in ("passed", "failed", "error")}
    return cuentas["passed"], sum(cuentas.values())


def leer_cifras(salida, codigo, es_pytest=False):
    """(cumplidas, total) de lo que imprime un verificador."""
    if es_pytest:
        cumplidas, total = cifras_de_pytest(salida)
        if total:
            return cumplidas, total
    vistas = CUMPLIDAS.findall(salida)
    if vistas:
        cumplidas, total = map(int, vistas[-1])
        if codigo != 0 and cumplidas == total:
            total += 1  # algo falló después de la cuenta
        return cumplidas, total
    return (1, 1) if codigo == 0 else (0, 1)


def primera_causa(salida, codigo):
    """La primera línea que explica un fallo, ya sin sangrías."""
    lineas = salida.splitlines()
    for i, linea in enumerate(lineas):
        if linea.startswith(("FALLA", "FAILED")):
            causa = [linea.split(" ", 1)[1].strip()]
            for siguiente in lineas[i + 1:]:
                if not siguiente.startswith("      "):
                    break
                causa.append(siguiente.strip())
            return " ".join(causa)
    utiles = [l.strip() for l in lineas if l.strip()]
    return utiles[-1] if codigo != 0 and utiles else ""


def correr_fuente(nombre):
    """(cumplidas, total, causa del primer fallo o cadena vacía)."""
    orden, _ = FUENTES[nombre]
    try:
        r = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env={**os.environ, "PYTHONUTF8": "1"},
                           timeout=TOPE_DE_UNA_FUENTE)
    except subprocess.TimeoutExpired:
        return 0, 1, f"tardo mas de {TOPE_DE_UNA_FUENTE} s"
    salida = r.stdout + r.stderr
    cumplidas, total = leer_cifras(salida, r.returncode, "pytest" in orden)
    causa = primera_causa(salida, r.returncode)
    return cumplidas, total, causa if cumplidas != total else ""


def puntuar(resultados):
    """[(criterio, puntos, evidencia)] con la media por fuente."""
    filas = []
    for c in CRITERIOS:
        usadas = [f for f in c["fuentes"] if f in resultados]
        if not usadas:
            filas.append((c, 0.0, "sin evidencia"))
            continue
        fracciones = [resultados[f][0] / resultados[f][1] for f in usadas]
        puntos = c["peso"] * sum(fracciones) / len(fracciones)
        evidencia = ", ".join(f"{f} {resultados[f][0]}/{resultados[f][1]}" for f in usadas)
        filas.append((c, puntos, evidencia))
    return filas


def no_compensables_que_fallan(resultados):
    fallan = []
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue  # solo lo confirma el evaluador
        usadas = [f for f in nc["fuentes"] if f in resultados]
        rotas = [f for f in usadas if resultados[f][0] != resultados[f][1]]
        if not usadas:
            fallan.append((nc, "sin evidencia"))
        elif rotas:
            fallan.append((nc, "falla " + ", ".join(rotas)))
    return fallan


def decidir(puntaje, fallan, omitidas):
    if fallan:
        return "NO APRUEBA", "un criterio no compensable falla"
    if puntaje < UMBRAL:
        return "NO APRUEBA", f"el puntaje no llega a {UMBRAL}"
    if omitidas:
        return "PROVISIONAL", "faltan las comprobaciones con Docker: " + ", ".join(omitidas)
    return "APRUEBA", f"puntaje de al menos {UMBRAL} y nada que falle"


def nota(puntaje):
    """Nota de 1,0 a 7,0 con 60 % de exigencia: UMBRAL puntos dan 4,0."""
    if puntaje < UMBRAL:
        return 1.0 + 3.0 * puntaje / UMBRAL
    return 4.0 + 3.0 * (puntaje - UMBRAL) / (100 - UMBRAL)


def confirma_el_evaluador():
    return [(nc["id"], nc["evaluador"]) for nc in NO_COMPENSABLES if "evaluador" in nc]


def entregables_que_faltan():
    faltan = []
    for nombre, archivos in ENTREGABLES:
        ausentes = [a for a in archivos if not Path(a).is_file()]
        if ausentes:
            faltan.append((nombre, ausentes))
    return faltan


def huella(resultados):
    return hashlib.sha256(json.dumps(resultados, sort_keys=True).encode()).hexdigest()[:12]


def informe(modo, resultados, filas, puntaje, fallan, veredicto):
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    lineas = ["# Informe del Gate 3", "",
              f"Fecha: {datetime.date.today().isoformat()}",
              f"Modo: {modo}",
              f"Huella de la evidencia: {huella(resultados)}",
              f"Puntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})",
              f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos dan 4.0)",
              f"Resultado: {veredicto[0]} ({veredicto[1]})", "",
              "## Criterios", "",
              "| ID | Criterio | Peso | Puntos | Evidencia |",
              "|----|----------|------|--------|-----------|"]
    for c, puntos, evidencia in filas:
        lineas.append(f"| {c['id']} | {c['nombre']} | {c['peso']} | {puntos:.1f} | {evidencia} |")
    lineas += ["", "## No compensables", "", "| ID | Criterio | Estado |", "|----|----------|--------|"]
    for nc in NO_COMPENSABLES:
        sin_programa = "cumple" if nc["fuentes"] else "lo confirma el evaluador"
        lineas.append(f"| {nc['id']} | {nc['nombre']} | {rotos.get(nc['id'], sin_programa)} |")
    lineas += ["", "## Lo que confirma el evaluador", "", "| ID | Que confirma |", "|----|--------------|"]
    lineas += [f"| {i} | {que} |" for i, que in confirma_el_evaluador()]
    lineas += ["", "## Entregables", "", "| Entregable | Archivos |", "|------------|----------|"]
    lineas += [f"| {n} | {', '.join(a)} |" for n, a in ENTREGABLES]
    lineas += ["", "## Lo que este informe no demuestra", ""]
    lineas += [f"- {limite}" for limite in LIMITES_DEL_INFORME]
    return "\n".join(lineas) + "\n"


def imprimir(marca, nombre, detalle):
    print(textwrap.fill(f"{marca} {nombre} {detalle}", 70, subsequent_indent="      "), flush=True)


def bajar():
    subprocess.run(["docker", "compose", "down"], capture_output=True, text=True,
                   encoding="utf-8", errors="replace")


def levantar():
    """Vuelve a levantar la solución; devuelve la causa si no pudo."""
    r = subprocess.run(["docker", "compose", "up", "-d", "--build", "--wait", "--wait-timeout", "180"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 0:
        return ""
    lineas = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def correr_todas(con_docker):
    resultados, omitidas = {}, []
    if con_docker:
        bajar()
    try:
        _correr(con_docker, resultados, omitidas)
    finally:
        if con_docker:
            bajar()
    return resultados, omitidas


def _correr(con_docker, resultados, omitidas):
    for nombre, (_, docker) in FUENTES.items():
        if docker and not con_docker:
            omitidas.append(nombre)
            imprimir("OMITE", nombre, "-> requiere Docker")
            continue
        cumplidas, total, causa = correr_fuente(nombre)
        resultados[nombre] = (cumplidas, total)
        detalle = f"-> {cumplidas} de {total}" + (f": {causa}" if causa else "")
        imprimir("PASA " if cumplidas == total else "FALLA", nombre, detalle)
        if con_docker and nombre == "stack":
            causa = levantar()
            if causa:
                imprimir("FALLA", "levantar", "-> " + causa)


def main(argumentos):
    sys.stdout.reconfigure(errors="replace")  # la consola de Windows no escribe todo
    con_docker = "--con-docker" in argumentos
    faltan = entregables_que_faltan()
    if faltan:
        for nombre, ausentes in faltan:
            imprimir("FALTA", nombre, "-> " + ", ".join(ausentes))
        print(f"\n{len(faltan)} de {len(ENTREGABLES)} entregables incompletos: no hay nada que evaluar")
        return 1
    resultados, omitidas = correr_todas(con_docker)
    filas = puntuar(resultados)
    puntaje = sum(p for _, p, _ in filas)
    print()
    for c, puntos, _ in filas:
        print(f"{c['id']} {c['nombre']:<40} {puntos:>4.1f} / {c['peso']}")
    print(f"\nPuntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})")
    print(f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos dan 4.0)")
    fallan = no_compensables_que_fallan(resultados)
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    for nc in NO_COMPENSABLES:
        if nc["fuentes"]:
            motivo = rotos.get(nc["id"])
            imprimir("FALLA" if motivo else "PASA ", nc["id"],
                     nc["nombre"] + (f" -> {motivo}" if motivo else ""))
    for id_, que in confirma_el_evaluador():
        imprimir("EVALUA", id_, "-> " + que)
    veredicto = decidir(puntaje, fallan, omitidas)
    print()
    imprimir("Resultado:", veredicto[0], f"({veredicto[1]})")
    if "--escribir" in argumentos:
        modo = "con Docker" if con_docker else "sin Docker"
        INFORME.write_bytes(informe(modo, resultados, filas, puntaje, fallan, veredicto).encode("utf-8"))
        print(f"escrito {INFORME}")
    return {"APRUEBA": 0, "PROVISIONAL": 2}.get(veredicto[0], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
