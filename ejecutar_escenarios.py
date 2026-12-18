"""Ejecuta los escenarios de extremo a extremo (U3.4, Bloque 40).

Uso, desde la raíz y con la composición levantada (docker compose up -d --build --wait):
    python ejecutar_escenarios.py                     # por la interfaz, como una persona
    python ejecutar_escenarios.py --destino api       # directo a la API, para diagnosticar
    python ejecutar_escenarios.py --dos-veces         # repite y compara las dos corridas
    python ejecutar_escenarios.py --solo E-21,E-22    # solo esos escenarios (para diagnosticar)

Diferencias con el ejemplo del curso, porque aquí el modelo es Gemini real:
- Pausa entre escenarios que consultan al modelo, para no pasar la cuota gratuita
  (15 peticiones por minuto). Si igual llega un 503 "modelo_no_disponible", espera y reintenta una vez.
- "fuentes" con archivos significa "debe citarlos" (no exige que no cite otros).
- La firma de una corrida es si cada escenario pasa o falla, no el texto de los motivos:
  la redacción del modelo cambia, lo que debe repetirse es el resultado.
- Si la conexión se corta SIN respuesta (ReadError, ConnectError...), reintenta una vez y lo
  avisa. Motivo (bitácora, iteración 1): el 2026-12-16 Gemini tardó 17,2 s en E-19 y la conexión
  ejecutor -> interfaz se cortó a los 15 s en Windows/Docker Desktop, aunque la API respondió bien.
  Los errores del servicio (500, 503...) NO se reintentan: siguen contando como fallas.
"""
import re
import sys
import time

import httpx2

from escenarios import ESCENARIOS

DESTINOS = {
    "interfaz": "http://127.0.0.1:8080",
    "api": "http://127.0.0.1:8000",
}
PAUSA_MODELO = 5          # segundos entre escenarios que llaman a Gemini
ESPERA_CUOTA = 40         # segundos antes de reintentar un 503 por cuota
ESPERA_CORTE = 5          # segundos antes de reintentar una conexión cortada sin respuesta
TIEMPO_LIMITE = 90        # la primera consulta puede indexar el corpus


def usa_modelo(escenario):
    return escenario["estado"] == 200


def enviar(base, pregunta, destino):
    """Hace la petición por el camino que corresponda al destino."""
    if destino == "interfaz":
        return httpx2.get(base + "/preguntar", params={"texto": pregunta}, timeout=TIEMPO_LIMITE)
    return httpx2.post(base + "/consultas", json={"pregunta": pregunta}, timeout=TIEMPO_LIMITE)


def cuota_agotada(respuesta):
    return respuesta.status_code == 503 and "modelo_no_disponible" in respuesta.text


def evaluar(escenario, respuesta):
    """Devuelve los motivos por los que no se cumple (vacía: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {escenario['estado']}")
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    if escenario.get("cita") and not re.search(r"\[\d+\]", texto):
        motivos.append("no cita con [n] en el texto")
    if "fuentes" in escenario or "no_fuentes" in escenario:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        esperadas = escenario.get("fuentes")
        if fuentes is None:
            motivos.append("la respuesta no trae 'fuentes'")
        else:
            if esperadas == [] and fuentes != []:
                motivos.append(f"fuentes {fuentes}, se esperaba ninguna")
            faltan = [f for f in (esperadas or []) if f not in fuentes]
            if faltan:
                motivos.append(f"fuentes {fuentes}, faltan {faltan}")
            sobran = [f for f in escenario.get("no_fuentes", []) if f in fuentes]
            if sobran:
                motivos.append(f"no debia citar {sobran}")
    return motivos


def correr(destino="interfaz", escenarios=None):
    """Ejecuta todos los escenarios; devuelve un resultado por cada uno."""
    base = DESTINOS[destino]
    resultados = []
    for i, e in enumerate(escenarios or ESCENARIOS):
        if i and usa_modelo(e):
            time.sleep(PAUSA_MODELO)
        inicio, nota = time.perf_counter(), ""
        try:
            try:
                respuesta = enviar(base, e["pregunta"], destino)
            except httpx2.TransportError as corte:
                nota = f"reintento tras corte de conexion ({type(corte).__name__})"
                time.sleep(ESPERA_CORTE)
                respuesta = enviar(base, e["pregunta"], destino)
            if cuota_agotada(respuesta):
                nota = "reintento tras 503 por cuota"
                time.sleep(ESPERA_CUOTA)
                respuesta = enviar(base, e["pregunta"], destino)
            motivos = evaluar(e, respuesta)
            estado, cuerpo = respuesta.status_code, respuesta.text
        except httpx2.HTTPError as error:
            motivos, estado, cuerpo = [f"sin respuesta: {type(error).__name__}"], 0, ""
        resultados.append({"id": e["id"], "categoria": e["categoria"], "estado": estado,
                           "ms": round((time.perf_counter() - inicio) * 1000), "motivos": motivos,
                           "cuerpo": cuerpo, "descripcion": e["descripcion"], "nota": nota})
    return resultados


def imprimir(resultados):
    for r in resultados:
        marca = "PASA " if not r["motivos"] else "FALLA"
        print(f"{marca} {r['id']} {r['categoria']:<16} {r['estado']:>3} {r['ms']:>6} ms  {r['descripcion']}")
        if r.get("nota"):
            print(f"      (nota: {r['nota']})")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print(f"\n{cumplidos} de {len(resultados)} escenarios cumplidos")
    return cumplidos == len(resultados)


def firma(resultados):
    """Lo que debe repetirse igual en dos corridas: estado y si pasa o falla."""
    return [(r["id"], r["estado"], not r["motivos"]) for r in resultados]


if __name__ == "__main__":
    destino = sys.argv[sys.argv.index("--destino") + 1] if "--destino" in sys.argv else "interfaz"
    elegidos = None
    if "--solo" in sys.argv:
        ids = sys.argv[sys.argv.index("--solo") + 1].split(",")
        elegidos = [e for e in ESCENARIOS if e["id"] in ids]
    primera = correr(destino, elegidos)
    todo_bien = imprimir(primera)
    if "--dos-veces" in sys.argv:
        segunda = correr(destino, elegidos)
        igual = firma(primera) == firma(segunda)
        print("Segunda corrida: " + ("mismos resultados" if igual else "RESULTADOS DISTINTOS"))
        if not igual:
            for ra, rb in zip(primera, segunda):
                a, b = firma([ra])[0], firma([rb])[0]
                if a != b:
                    print(f"   {a[0]}: primera {'pasa' if a[2] else 'falla'}, segunda {'pasa' if b[2] else 'falla'}")
                    for motivo in ra["motivos"] + rb["motivos"]:
                        print(f"      -> {motivo}")
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)
