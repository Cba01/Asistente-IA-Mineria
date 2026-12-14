"""La funcionalidad del servicio, sin nada de HTTP (U3.2, Bloque 35).

Reutiliza lo construido en el Módulo 2:
- las consultas pasan por el mismo flujo del Gate 2 (src/servicio_rag.py y src/logging_rag.py):
  prompt aprobado, recuperación k=3, filtro de inyección, citas y logs con trace_id;
- los equipos y trabajadores son los datos simulados de src/agente.py.

Regla importante: nada que necesite la clave de Gemini se construye al importar este
módulo. Se prepara la primera vez que llega una consulta. Así el servicio arranca y
muestra /docs aunque no haya clave ni conexión.
"""
import os

from src.agente import (DIAS_AVISO_VENCIMIENTO, EQUIPOS, TRABAJADORES, dias_para_vencer,
                        estado_vigencia)


class NoEncontrado(Exception):
    """El código pedido no existe en los datos simulados (servicio/errores.py lo convierte en 404)."""


class ModeloNoConfigurado(Exception):
    """Falta la clave de Gemini: es un problema de configuración conocido, no un error inesperado.
    servicio/errores.py lo convierte en 503. Pasa, por ejemplo, con un contenedor arrancado sin
    la variable GEMINI_API_KEY."""


_preparado = False


def _preparar() -> None:
    """Primera consulta: activa los logs JSON y revisa que el índice exista (lo crea si está vacío)."""
    global _preparado
    if not _preparado:
        from src.logging_rag import configurar_logger
        from src.servicio_rag import asegurar_indice
        configurar_logger()
        asegurar_indice()
        _preparado = True


def responder(pregunta: str) -> tuple[str, list[str], str]:
    """Devuelve (texto de la respuesta, archivos que la respaldan, trace_id).

    Usa el mismo camino que el Gate 2: se niega a responder si el prompt del código no es
    el aprobado, y si el modelo no cita, las fuentes son los documentos que recibió.
    El texto va sin el bloque "Fuentes:" del final, porque en la API las fuentes viajan
    en su propio campo.
    """
    from src.logging_rag import procesar_consulta
    from src.servicio_rag import armar_respuesta_final, verificar_version_prompt  # carga el .env

    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise ModeloNoConfigurado("falta GEMINI_API_KEY")
    _preparar()

    verificar_version_prompt()
    resultado = procesar_consulta(pregunta.strip())
    _, fuentes = armar_respuesta_final(resultado)
    return resultado["respuesta"].strip(), fuentes, resultado["trace_id"]


def _normalizar(codigo: str) -> str:
    return codigo.strip().upper()


def estado_equipo(codigo: str) -> dict:
    codigo = _normalizar(codigo)
    equipo = EQUIPOS.get(codigo)
    if equipo is None:
        raise NoEncontrado(f"No existe un equipo con el código {codigo} en el registro de la faena.")
    return {"codigo": codigo, "nombre": equipo["nombre"], "estado": equipo["estado"],
            "bloqueado": equipo["bloqueado"], "proxima_mantencion": equipo["proxima_mantencion"],
            "estado_mantencion": estado_vigencia(equipo["proxima_mantencion"])}


def certificaciones(codigo: str) -> dict:
    codigo = _normalizar(codigo)
    cursos = TRABAJADORES.get(codigo)
    if cursos is None:
        raise NoEncontrado(f"No existe un trabajador con el código {codigo} en el registro.")
    lista, avisos = [], []
    for curso, fecha in cursos.items():
        dias = dias_para_vencer(fecha)
        lista.append({"curso": curso, "vence": fecha, "estado": estado_vigencia(fecha),
                      "dias_para_vencer": dias})
        if dias < 0:
            avisos.append(f"{curso} venció el {fecha}: no puede realizar esa tarea hasta renovarlo.")
        elif dias <= DIAS_AVISO_VENCIMIENTO:
            avisos.append(f"{curso} vence en {dias} días: coordinar la renovación.")
    return {"codigo": codigo, "certificaciones": lista, "avisos": avisos}
