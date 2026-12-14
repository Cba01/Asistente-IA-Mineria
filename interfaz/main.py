"""Interfaz mínima del Asistente IA de Seguridad Minera (U3.3, Bloque 38; RF-08 de la ficha).

Es el segundo servicio de la composición: una página con un campo de texto que envía la
pregunta a la API y muestra la respuesta con sus fuentes. No guarda nada (el historial por
usuario, RF-06, quedó fuera de alcance).

La dirección de la API llega por la variable API_URL. En Docker Compose es http://api:8000:
dentro de la red de Compose, el nombre del servicio es la dirección. "localhost" aquí sería
el propio contenedor de la interfaz, no la API.
"""
import json
import os
import urllib.error
import urllib.request

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

API_URL = os.environ.get("API_URL", "http://api:8000")
# La primera consulta puede tardar más: la API prepara el índice antes de responder.
TIEMPO_LIMITE = 90

app = FastAPI(title="Interfaz del Asistente IA de Seguridad Minera")

PAGINA = """<!doctype html>
<html lang="es">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Asistente IA de Seguridad Minera</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 760px; margin: 2rem auto; padding: 0 1rem;
         color: #1f2933; background: #f7f8fa; }
  h1 { font-size: 1.4rem; margin-bottom: .2rem; }
  p.sub { color: #52606d; margin-top: 0; }
  textarea { width: 100%; box-sizing: border-box; font: inherit; padding: .6rem; border: 1px solid #cbd2d9;
             border-radius: 6px; min-height: 4.5rem; }
  button { margin-top: .5rem; padding: .55rem 1.2rem; font: inherit; border: 0; border-radius: 6px;
           background: #1565c0; color: white; cursor: pointer; }
  button:disabled { background: #9aa5b1; cursor: wait; }
  .ejemplos button { background: #e4e7eb; color: #1f2933; margin-right: .3rem; font-size: .85rem; }
  .caja { background: white; border: 1px solid #e4e7eb; border-radius: 8px; padding: 1rem; margin-top: 1rem; }
  .respuesta { white-space: pre-wrap; line-height: 1.45; }
  .error { border-color: #e12d39; color: #ab091e; }
  .meta { color: #7b8794; font-size: .8rem; margin-top: .6rem; }
  footer { color: #7b8794; font-size: .8rem; margin-top: 2rem; }
</style>
<h1>Asistente IA de Seguridad Minera</h1>
<p class="sub">Responde con los procedimientos y la normativa del corpus, citando la fuente.</p>
<textarea id="q" placeholder="Escribe tu pregunta de seguridad"></textarea>
<div class="ejemplos">
  <button type="button" onclick="ejemplo(this)">¿Qué debo hacer antes de cambiar un rodillo de la correa?</button>
  <button type="button" onclick="ejemplo(this)">¿Qué debe revisar el vigía antes de entrar a un espacio confinado?</button>
</div>
<button id="enviar" onclick="preguntar()">Preguntar</button>
<div id="resultado"></div>
<footer>Orientación de apoyo: no reemplaza el PTS de la faena ni las instrucciones del supervisor.
Los procedimientos, equipos y trabajadores son ficticios.</footer>
<script>
function ejemplo(b) { document.getElementById("q").value = b.textContent; }

function caja(clase) {
  const d = document.createElement("div");
  d.className = "caja " + clase;
  return d;
}

async function preguntar() {
  const boton = document.getElementById("enviar");
  const salida = document.getElementById("resultado");
  const texto = document.getElementById("q").value;
  boton.disabled = true; boton.textContent = "Consultando...";
  salida.replaceChildren();
  try {
    const r = await fetch("/preguntar?texto=" + encodeURIComponent(texto));
    const datos = await r.json();
    if (!r.ok) {
      const c = caja("error");
      c.textContent = datos.mensaje || "Error " + r.status;
      if (datos.campos) c.textContent += " (" + datos.campos.map(x => x.campo + ": " + x.problema).join("; ") + ")";
      salida.append(c);
      return;
    }
    const c = caja("");
    const p = document.createElement("div");
    p.className = "respuesta"; p.textContent = datos.respuesta;      // textContent: nunca se interpreta como HTML
    c.append(p);
    const f = document.createElement("div");
    f.innerHTML = "<strong>Fuentes:</strong> ";
    f.append(datos.fuentes.length ? datos.fuentes.join(", ") : "ninguna (el corpus no cubre la pregunta)");
    c.append(f);
    const m = document.createElement("div");
    m.className = "meta"; m.textContent = "trace_id: " + datos.trace_id;
    c.append(m);
    salida.append(c);
  } catch (e) {
    const c = caja("error"); c.textContent = "No se pudo contactar a la interfaz."; salida.append(c);
  } finally {
    boton.disabled = false; boton.textContent = "Preguntar";
  }
}
</script>
</html>"""


@app.get("/", response_class=HTMLResponse)
def inicio():
    return PAGINA


@app.get("/salud")
def salud():
    return {"estado": "ok", "api": API_URL}


@app.get("/preguntar")
def preguntar(texto: str = ""):
    """Reenvía la pregunta a POST /consultas y devuelve lo que la API contestó, errores incluidos."""
    datos = json.dumps({"pregunta": texto}).encode()
    peticion = urllib.request.Request(API_URL + "/consultas", data=datos,
                                      headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_LIMITE) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return JSONResponse(json.loads(e.read()), status_code=e.code)
    except OSError:
        return JSONResponse({"codigo": "api_no_disponible", "mensaje": "No se pudo contactar a la API."},
                            status_code=502)
