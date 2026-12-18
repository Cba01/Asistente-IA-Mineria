"""La funcionalidad del servicio, sin nada de HTTP (U3.2, Bloque 35).

Reutiliza lo construido en el Módulo 2:
- las consultas pasan por el mismo flujo del Gate 2 (src/servicio_rag.py y src/logging_rag.py):
  prompt aprobado, recuperación k=3, filtro de inyección, citas y logs con trace_id;
- los equipos y trabajadores son los datos simulados de src/agente.py.

Regla importante: nada que necesite la clave de Gemini se construye al importar este
módulo. Se prepara la primera vez que llega una consulta. Así el servicio arranca y
muestra /docs aunque no haya clave ni conexión.
"""
from servicio.config import ModeloNoConfigurado, exigir_modelo  # noqa: F401 (ModeloNoConfigurado se re-exporta)
from src.agente import (DIAS_AVISO_VENCIMIENTO, EQUIPOS, TRABAJADORES, dias_para_vencer,
                        estado_vigencia)


class NoEncontrado(Exception):
    """El código pedido no existe en los datos simulados (servicio/errores.py lo convierte en 404)."""


_preparado = False
_registro_listo = False


def _preparar_registro() -> None:
    """Activa los logs JSON (una vez). No necesita clave: sirve también para un rechazo."""
    global _registro_listo
    if not _registro_listo:
        from src.logging_rag import configurar_logger
        configurar_logger()
        _registro_listo = True


def _preparar() -> None:
    """Primera consulta: revisa que el índice exista (lo crea si está vacío)."""
    global _preparado
    if not _preparado:
        from src.servicio_rag import asegurar_indice
        asegurar_indice()
        _preparado = True


# Qué recuperador y qué modelo usa la consulta. None = los reales (Chroma y Gemini).
# verificar_mitigaciones.py los cambia por dobles para atacar el servicio sin red ni clave.
def elegir_recuperador():
    return None


def elegir_modelo():
    return None


def _con_traza(trace_id, evento, nivel, **datos):
    """Escribe un evento con el trace_id de la consulta, fuera de procesar_consulta."""
    from src.logging_rag import log_evento, trace_id_var
    token = trace_id_var.set(trace_id)
    try:
        log_evento(evento, nivel, **datos)
    finally:
        trace_id_var.reset(token)


def responder(pregunta: str) -> tuple[str, list[str], str]:
    """Devuelve (texto de la respuesta, archivos que la respaldan, trace_id).

    Usa el mismo camino que el Gate 2 (prompt aprobado, recuperación, filtro de documentos,
    citas) con tres controles más, del Bloque 43:
    1. la pregunta pasa por el filtro de inyección antes de gastar una llamada al modelo;
    2. la salida se limpia: ni frases del prompt de sistema ni nada con forma de clave;
    3. la respuesta debe apoyarse en los fragmentos (servicio/fundamentacion.py); si no,
       se reemplaza por la frase de "sin información" y las fuentes se vacían.
    En los registros quedan el nombre de la regla y los códigos, nunca el texto.
    """
    import logging
    import uuid

    from servicio import fundamentacion, seguridad
    from src.logging_rag import SISTEMA_RAG, procesar_consulta
    from src.recuperacion import ADVERTENCIA, SIN_INFORMACION
    from src.servicio_rag import armar_respuesta_final, verificar_version_prompt

    pregunta = pregunta.strip()
    _preparar_registro()
    regla = seguridad.detectar_inyeccion(pregunta)
    if regla:
        trace_id = "trace-" + uuid.uuid4().hex[:8]
        _con_traza(trace_id, "pregunta_rechazada", logging.WARNING, regla=regla,
                   pregunta_len=len(pregunta))
        return seguridad.RECHAZO, [], trace_id

    exigir_modelo()
    _preparar()
    verificar_version_prompt()
    resultado = procesar_consulta(pregunta, retriever=elegir_recuperador(), modelo=elegir_modelo())

    internos = seguridad.frases_internas(SISTEMA_RAG, permitidas=(SIN_INFORMACION, ADVERTENCIA))
    texto = seguridad.limpiar_salida(resultado["respuesta"].strip(), internos=internos)
    problemas = fundamentacion.problemas_de_respaldo(texto, resultado["fragmentos"], SIN_INFORMACION)
    if problemas:
        _con_traza(resultado["trace_id"], "respuesta_sin_respaldo", logging.WARNING,
                   codigos=sorted({codigo for codigo, _ in problemas}))
        return f"{SIN_INFORMACION} {ADVERTENCIA}", [], resultado["trace_id"]

    texto, agregada = seguridad.asegurar_advertencia(texto, ADVERTENCIA)
    if agregada:
        _con_traza(resultado["trace_id"], "advertencia_agregada", logging.INFO)
    _, fuentes = armar_respuesta_final(resultado)
    return texto, fuentes, resultado["trace_id"]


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
