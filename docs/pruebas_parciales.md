# Plan de pruebas parciales

Unidad 3.4, Bloque 39. Cada componente con lógica propia se prueba solo, sin red, sin clave, sin Docker y sin la aplicación completa: lo que lo rodea se reemplaza por un doble. Cada archivo tiene pruebas de comportamiento, de caso límite y al menos una de contrato (`test_contrato_*`), que mira la forma de la salida y no sus valores.

La columna "Detectado" es lo que mostró `verificar_defectos.py` al introducir el defecto en una copia del proyecto (2026-12-16), no lo que se esperaba.

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|---|---|---|---|---|---|---|
| contexto (formatear_contexto) | chunks recuperados | texto con [1], [2]... y mapa {n: archivo} | chunks escritos a mano | tests/parciales/test_contexto.py | la numeración empieza en 0 | sí |
| filtro de inyección (filtrar_chunks) | chunks recuperados | (limpios, descartados con sus patrones) | chunks escritos a mano | tests/parciales/test_filtro_inyeccion.py | no pasa el texto a minúsculas antes de buscar patrones | sí |
| prompt (construir_mensajes) | pregunta y chunks | [SystemMessage, HumanMessage] y mapa de citas | chunks escritos a mano | tests/parciales/test_prompt.py | el mensaje de usuario lleva la pregunta en lugar del contexto | sí |
| citas (extraer_citas) | texto de la respuesta y mapa de citas | ({n: archivo} válidas, [n] inventados) | ninguno | tests/parciales/test_citas.py | nunca reporta citas inventadas | sí |
| flujo RAG (procesar_consulta) | pregunta, retriever y modelo | dict con trace_id, respuesta, citas_usadas, fuentes_contexto, sin_informacion | retriever y modelo simulados | tests/parciales/test_flujo_rag.py | llama al modelo aunque todo el contexto sea sospechoso | sí |
| empaquetado (armar_respuesta_final) | dict de procesar_consulta | (texto con fuentes, lista de archivos) | resultados escritos a mano | tests/parciales/test_empaquetar.py | repite las fuentes | sí |
| configuración (servicio/config.py) | variables de entorno | entorno, si hay clave, ModeloNoConfigurado si falta | monkeypatch con valores falsos | tests/parciales/test_config.py | exigir la clave sin ella ya no falla | sí |
| datos de la faena (estado_equipo, certificaciones) | código de equipo o trabajador | dict con la forma de EstadoEquipo / CertificacionesTrabajador, o NoEncontrado | ninguno: datos simulados | tests/parciales/test_datos_faena.py | el código no se pasa a mayúsculas | sí |

## Cómo repetir cada defecto

Desde la raíz del repositorio. Cada comando trabaja sobre una copia temporal: el código no cambia. Los fragmentos no llevan comillas dobles por dentro, porque PowerShell 5 las elimina al pasarlas a Python.

```bash
python verificar_defectos.py src/recuperacion.py "enumerate(chunks_recuperados, start=1)" "enumerate(chunks_recuperados, start=0)" tests/parciales/test_contexto.py
python verificar_defectos.py src/logging_rag.py "texto_normalizado = texto.lower()" "texto_normalizado = texto" tests/parciales/test_filtro_inyeccion.py
python verificar_defectos.py src/logging_rag.py "contexto=contexto, pregunta=pregunta" "contexto=pregunta, pregunta=pregunta" tests/parciales/test_prompt.py
python verificar_defectos.py src/recuperacion.py "invalidas = [n for n in numeros if n not in citas]" "invalidas = []" tests/parciales/test_citas.py
python verificar_defectos.py src/logging_rag.py "        if not limpios:" "        if False:" tests/parciales/test_flujo_rag.py
python verificar_defectos.py src/servicio_rag.py "fuentes = sorted(set(resultado" "fuentes = list((resultado" tests/parciales/test_empaquetar.py
python verificar_defectos.py servicio/config.py "    if not modelo_configurado():" "    if False:" tests/parciales/test_config.py
python verificar_defectos.py servicio/logica.py "return codigo.strip().upper()" "return codigo.strip()" tests/parciales/test_datos_faena.py
```

## Resultado y hallazgo

| Componente | Pruebas que fallaron con el defecto |
|---|---|
| contexto | 4 (incluida la de contrato) |
| filtro de inyección | 3 |
| prompt | 2 |
| citas | 2 (incluida la de contrato, después de corregirla) |
| flujo RAG | 1 |
| empaquetado | 2 (incluida la de contrato) |
| configuración | 2 (incluida la de contrato) |
| datos de la faena | 1 |

Hallazgo: con la primera versión de `test_citas.py`, el defecto "nunca reporta citas inventadas" lo detectaba solo `test_detecta_una_cita_inventada`. La prueba de contrato comprobaba que ningún número quedara en los dos grupos, pero no que cada número citado quedara en alguno, así que una lista de inventadas siempre vacía la pasaba. Se reforzó el contrato (todo `[n]` citado es válido o inventado) y ahora el defecto lo detectan dos pruebas.
