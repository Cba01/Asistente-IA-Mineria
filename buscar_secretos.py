"""Busca secretos donde no deben estar: archivos del repositorio, git y la imagen (U3.3, Bloque 38).

Uso desde la raíz del repo:
    python buscar_secretos.py                          # sin revisar ninguna imagen
    python buscar_secretos.py asistente-minero/api:0.3 # revisa también esa imagen

Los hallazgos se imprimen con el valor casi oculto, para que el propio script no
escriba una clave en tu terminal. Atrapa los errores comunes, no todos: es una red de
seguridad, no reemplaza revisar los cambios antes de cada commit.

Nota: en la página del curso se perdieron las expresiones de NOMBRE/ASIGNACION (el
navegador las leyó como HTML); estas son propias y siguen la misma idea.
"""
import re
import subprocess
import sys
from pathlib import Path

# Clave de Google: "AIza" + 35 caracteres.
CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
# Nombre de variable secreta: en mayúsculas y con KEY, TOKEN, SECRET o PASSWORD.
NOMBRE_SECRETO = re.compile(r"\b[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*\b")
# Una asignación con valor (8+ caracteres) que parece un valor, no una referencia como ${VAR}.
ASIGNACION = re.compile(
    r"\b([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*)\s*[=:]\s*[\"']?([^\s\"'${}<>]{8,})")
# En Python solo cuenta si el valor va entre comillas: GEMINI_API_KEY = "valor".
ASIGNACION_PY = re.compile(
    r"\b([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*)\s*=\s*[\"']([^\"'\s${}<>]{8,})[\"']")
# Variables con nombre de secreto que NO son secretos. Cada una con su motivo:
# - GPG_KEY: la declara la imagen oficial python:3.13-slim (ENV GPG_KEY 7169605F...). Es la huella
#   PÚBLICA de la firma con que se verifica la descarga de Python, no una credencial.
PUBLICAS = {"GPG_KEY"}
# Archivos que no se revisan: binarios y datos generados.
EXTENSIONES_BINARIAS = {".png", ".jpg", ".jpeg", ".pdf", ".zip", ".sqlite3", ".bin", ".pyc"}


def ocultar(valor):
    return valor[:3] + "***"


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def archivos():
    """Los archivos que entrarían al repositorio: versionados y nuevos no ignorados, salvo .env."""
    _, listado = git("ls-files", "--cached", "--others", "--exclude-standard")
    for nombre in listado.splitlines():
        ruta = Path(nombre)
        if ruta.name == ".env" or ruta.suffix.lower() in EXTENSIONES_BINARIAS or not ruta.is_file():
            continue
        yield ruta


def buscar_en_archivos():
    hallazgos = []
    for ruta in archivos():
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        regla = ASIGNACION_PY if ruta.suffix == ".py" else ASIGNACION
        for n, linea in enumerate(texto.splitlines(), start=1):
            for m in CLAVE_GOOGLE.finditer(linea):
                hallazgos.append(f"{ruta}:{n} {ocultar(m.group())}")
            for m in regla.finditer(linea):
                if m.group(1) not in PUBLICAS:
                    hallazgos.append(f"{ruta}:{n} {m.group(1)}={ocultar(m.group(2))}")
    return hallazgos


def archivos_limpios():
    hallazgos = buscar_en_archivos()
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
    return True, "ningun valor con forma de secreto"


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env figura en .gitignore" if codigo == 0 else ".env NO esta en .gitignore"


def env_no_versionado():
    _, listado = git("ls-files", ".env")
    return listado == "", "git no sigue el archivo .env" if listado == "" else "git SIGUE el archivo .env"


def ejemplo_sin_valores():
    ruta = Path(".env.example")
    if not ruta.exists():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.lstrip().startswith("#"):
            continue
        nombre, _, valor = linea.partition("=")
        if NOMBRE_SECRETO.search(nombre) and valor.strip():
            con_valor.append(nombre.strip())
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def docker_salida(*args):
    try:
        r = subprocess.run(["docker", *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return 1, ""
    return r.returncode, r.stdout.strip()


def imagen_limpia():
    imagenes = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not imagenes:
        return True, "sin imagen indicada: no se reviso"
    imagen = imagenes[0]
    codigo, entorno = docker_salida("image", "inspect", "-f",
                                    "{{range .Config.Env}}{{println .}}{{end}}", imagen)
    if codigo != 0:
        return False, f"no existe la imagen {imagen}"
    _, historial = docker_salida("history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen)
    # Se muestran los nombres, nunca los valores.
    sospechosos = [m.group(1) for linea in (entorno + "\n" + historial).splitlines()
                   for m in ASIGNACION.finditer(linea) if m.group(1) not in PUBLICAS]
    if sospechosos:
        return False, f"{imagen} guarda {len(sospechosos)} valores: {sorted(set(sospechosos))}"
    return True, f"{imagen} no guarda valores de secretos (ignoradas por ser publicas: {sorted(PUBLICAS)})"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba()
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(f"\n{cumplidas} de {len(COMPROBACIONES)} comprobaciones cumplidas")
    return cumplidas == len(COMPROBACIONES)


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
