"""Ejecuta la tabla de casos contra el servicio en marcha, con un cliente HTTP real (U3.2, Bloque 36).

Uso, desde la raíz y con el servicio arrancado en otra terminal:
    python cliente_externo.py                         # http://127.0.0.1:8000
    python cliente_externo.py http://127.0.0.1:8001   # otro puerto o un contenedor

V-01 y V-02 hacen dos consultas reales a Gemini.
"""
import sys

import httpx2

from casos import CASOS, ejecutar_caso


def main(base_url):
    with httpx2.Client(base_url=base_url, timeout=5) as chk:
        res = chk.get("/salud")
        if res.status_code != 200:
            print(f"El servicio respondió con estado {res.status_code} en /salud.")
            return False
    cumplidos = 0
    with httpx2.Client(base_url=base_url, timeout=60) as cliente:
        for caso in CASOS:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            print(f"{'PASA ' if ok else 'FALLA'} {caso['id']} {caso['metodo']} {caso['ruta']} "
                  f"-> esperado {caso['estado']}, obtenido {estado}")
            cumplidos += 1 if ok else 0
    print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
    return cumplidos == len(CASOS)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    try:
        resultado = main(base)
    except httpx2.ConnectError:
        sys.exit(f"No se pudo conectar a {base}. Arranca el servicio.")
    sys.exit(0 if resultado else 1)
