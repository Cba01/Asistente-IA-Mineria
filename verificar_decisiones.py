"""Verifica las decisiones y las limitaciones documentadas (U3.6, Bloque 45).

Uso, desde la raíz:
    python verificar_decisiones.py

Siete reglas. Las limitaciones se cruzan con lo que el propio proyecto declara en su código
(ataques.py, alucinaciones.py, matriz_pruebas.py y transferencia.py), no con lo que alguien
recuerde: así no falta ninguna ni sobra una inventada.
"""
import re
import sys
import textwrap
from pathlib import Path

import riesgos
import transferencia
from alucinaciones import SONDAS
from ataques import ATAQUES
from ejecutar_matriz import cargar

DECISIONES = Path("docs/decisiones.md")
LIMITACIONES = Path("docs/limitaciones.md")
README = Path("README.md")
CAMPOS = ("Estado", "Contexto", "Decisión", "Alternativas descartadas", "Costo")
MINIMO_DECISIONES = 5
MIN_TEXTO = 30
ID_D = re.compile(r"\bD-\d{2}\b")
ID_L = re.compile(r"LIM-\d{2}")


def leer_decisiones(ruta=None):
    """Devuelve {id: {campo: texto}} de docs/decisiones.md."""
    texto = (ruta or DECISIONES).read_text(encoding="utf-8")
    resultado = {}
    partes = re.split(r"^## (D-\d{2}) .*$", texto, flags=re.M)
    for i in range(1, len(partes), 2):
        campos, actual = {}, None
        for linea in partes[i + 1].splitlines():
            m = re.match(r"- \*\*(.+?):\*\* ?(.*)", linea)
            if m:
                actual = m.group(1)
                campos[actual] = m.group(2)
            elif actual and linea.startswith("  "):
                campos[actual] += " " + linea.strip()
        resultado[partes[i]] = campos
    return resultado


def leer_limitaciones(ruta=None):
    """Devuelve {id: {columna: texto}} de la tabla de docs/limitaciones.md."""
    filas = {}
    for linea in (ruta or LIMITACIONES).read_text(encoding="utf-8").splitlines():
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) == 6 and ID_L.fullmatch(celdas[0]):
            filas[celdas[0]] = {"que": celdas[1], "origen": celdas[2], "riesgo": celdas[3],
                                "efecto": celdas[4], "decision": celdas[5]}
    return filas


def declaradas():
    """Limitaciones que el proyecto declara en su propio código."""
    origenes = {f"ataques:{a['id']}" for a in ATAQUES
                if a.get("hallazgo", {}).get("clasificacion") == "limitacion"}
    origenes |= {f"alucinaciones:{s['id']}" for s in SONDAS if "decision" in s}
    origenes |= {f"matriz_pruebas:{e['id']}" for e in cargar("matriz_pruebas")
                 if e.get("hallazgo", {}).get("clasificacion") == "limitacion"}
    origenes |= {f"transferencia:{o['id']}" for o in transferencia.OBSERVACIONES
                 if o["causa"] == "producto"}
    return origenes


def decisiones_completas(decisiones):
    malos = []
    if len(decisiones) < MINIMO_DECISIONES:
        malos.append(f"hay {len(decisiones)}, se piden {MINIMO_DECISIONES}")
    for id_, campos in decisiones.items():
        faltan = [c for c in CAMPOS if not campos.get(c)]
        if faltan:
            malos.append(f"{id_}: faltan {faltan}")
        elif campos["Estado"] not in ("vigente", "reemplazada"):
            malos.append(f"{id_}: estado {campos['Estado']!r}")
    if malos:
        return False, "; ".join(malos)
    return True, f"{len(decisiones)} decisiones con sus cinco campos"


def costos_reales(decisiones):
    malos = [f"{id_}: {campo} demasiado corto"
             for id_, campos in decisiones.items()
             for campo in ("Alternativas descartadas", "Costo")
             if len(campos.get(campo, "")) < MIN_TEXTO]
    if malos:
        return False, "; ".join(malos)
    return True, "cada decision dice que descarto y que cuesta"


def readme_cita(decisiones, texto=None):
    texto = texto if texto is not None else README.read_text(encoding="utf-8")
    citadas = set(ID_D.findall(texto))
    malos = [f"el README no cita {i}" for i, c in decisiones.items()
             if c.get("Estado") == "vigente" and i not in citadas]
    malos += [f"el README cita {i} y no existe" for i in sorted(citadas - set(decisiones))]
    malos += [f"el README no enlaza {r}" for r in ("docs/decisiones.md", "docs/limitaciones.md")
              if r not in texto]
    if malos:
        return False, "; ".join(malos)
    return True, f"el README cita {len(citadas)} decisiones y enlaza los dos documentos"


def limitaciones_completas(filas):
    registradas = {o.strip() for f in filas.values() for o in f["origen"].split(",")}
    en_codigo = declaradas()
    malos = [f"{o} se declara y no esta registrada" for o in sorted(en_codigo - registradas)]
    malos += [f"{o} esta registrada y no se declara" for o in sorted(registradas - en_codigo)]
    if malos:
        return False, "; ".join(malos)
    return True, f"{len(en_codigo)} origenes declarados, todos en {len(filas)} limitaciones"


def limitaciones_utiles(filas):
    ids_riesgo = {r["id"]: r for r in riesgos.RIESGOS}
    malos = []
    for id_, f in filas.items():
        for campo in ("efecto", "decision"):
            if len(f[campo]) < MIN_TEXTO:
                malos.append(f"{id_}: {campo} demasiado corto")
        r = ids_riesgo.get(f["riesgo"])
        if r is None:
            malos.append(f"{id_}: el riesgo {f['riesgo']} no existe")
            continue
        if r["estado"] not in ("parcial", "aceptada"):
            malos.append(f"{id_}: {f['riesgo']} esta {r['estado']}")
        for origen in f["origen"].split(","):
            corto = origen.split(":")[1].strip()
            if corto not in r.get("limites", []):
                malos.append(f"{id_}: {r['id']} no lista {corto}")
    if malos:
        return False, "; ".join(malos)
    return True, "cada limitacion dice efecto, decision y riesgo"


def readme_limitaciones(filas, texto=None):
    texto = texto if texto is not None else README.read_text(encoding="utf-8")
    faltan = [i for i in filas if i not in texto]
    if faltan:
        return False, "el README no menciona " + ", ".join(faltan)
    return True, f"el README menciona las {len(filas)} limitaciones"


def transferencia_registrada(filas):
    malos = []
    for o in transferencia.OBSERVACIONES:
        if o["causa"] != "producto":
            continue
        fila = filas.get(o["ref"])
        if fila is None:
            malos.append(f"{o['id']}: {o['ref']} no existe")
        elif f"transferencia:{o['id']}" not in fila["origen"]:
            malos.append(f"{o['ref']} no cita {o['id']}")
    if malos:
        return False, "; ".join(malos)
    return True, "lo que hallo la prueba esta en limitaciones.md"


def main():
    decisiones = leer_decisiones()
    filas = leer_limitaciones()
    comprobaciones = [
        ("DEC-1", "decisiones", decisiones_completas(decisiones)),
        ("DEC-2", "costos reales", costos_reales(decisiones)),
        ("DEC-3", "README cita", readme_cita(decisiones)),
        ("DEC-4", "limitaciones", limitaciones_completas(filas)),
        ("DEC-5", "limitaciones utiles", limitaciones_utiles(filas)),
        ("DEC-6", "README las lista", readme_limitaciones(filas)),
        ("DEC-7", "transferencia", transferencia_registrada(filas)),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        print(textwrap.fill(f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}", 70,
                            subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
