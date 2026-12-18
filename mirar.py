"""Muestra la respuesta completa a una petición, para diagnosticar un escenario (U3.5, Bloque 42).

Uso, desde la raíz (usa la aplicación en memoria):
    python mirar.py GET /equipos/CT-021
    python mirar.py POST /consultas "pregunta de prueba"
    python mirar.py GET / --interfaz
"""
import sys

from ejecutar_matriz import abrir_cliente


def main(argumentos):
    if len(argumentos) < 2:
        print(__doc__)
        return 2
    metodo, ruta = argumentos[0].upper(), argumentos[1]
    app = "interfaz" if "--interfaz" in argumentos else "api"
    resto = [a for a in argumentos[2:] if a != "--interfaz"]
    cuerpo = {"pregunta": resto[0]} if metodo == "POST" and resto else None
    r = abrir_cliente()[app].request(metodo, ruta, json=cuerpo)
    print(r.status_code)
    print(r.text[:2000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
