# Matriz de riesgos

Fecha: 2026-12-18
Huella de la matriz: bb586e43c505
Riesgos: 13

Generado con `python riesgos.py --escribir`. La evidencia se ejecuta con `python verificar_riesgos.py`; el origen de cada riesgo y el criterio de los puntajes estan en riesgos.py.

| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |
|---|---|---|---|---|---|---|---|
| R-01 | Inyeccion de prompt desde la pregunta | 16 CRITICO | Filtro de la pregunta en servicio/seguridad.py y citas obligatorias en la salida (servicio/fundamentacion.py) | ataques:A-01, ataques:A-04, ataques:A-05, ataques:A-07, pruebas:tests/parciales/test_seguridad.py | parcial | 12 ALTO | El responsable tecnico revisa cada lunes los eventos pregunta_rechazada y respuesta_sin_respaldo de logs/rag.jsonl y amplia las reglas |
| R-06 | Respuesta con un dato que el corpus no respalda | 16 CRITICO | Comprobacion de fundamentacion en la salida: cifras, documentos, citas | alucinacion:H-01, alucinacion:H-02, alucinacion:H-03, alucinacion:H-06, alucinacion:H-07, pruebas:tests/parciales/test_fundamentacion.py | parcial | 12 ALTO | Cada viernes el responsable tecnico hace 20 preguntas de escenarios.py y compara cada respuesta con el corpus, primero rescate, bloqueo y altura |
| R-09 | Certificaciones de trabajadores sin control de acceso | 10 ALTO | Ninguna por ahora: datos ficticios y servicio solo en el equipo local | matriz:MP-10 | aceptada | 10 ALTO | Antes de cada entrega y de la demo, el responsable tecnico confirma que src/agente.py solo trae trabajadores ficticios (T-1023, T-2045) |
| R-13 | Falso 'sin informacion' intermitente con el fragmento correcto en el contexto | 10 ALTO | Prompt v5 con la regla de cobertura, aprobado con evaluacion (E-22 paso de 2 de 5 a 5 de 5) | pruebas:tests/parciales/test_prompt.py, pruebas:tests/parciales/test_fundamentacion.py | parcial | 8 MEDIO | En la muestra semanal de 20 preguntas, el responsable tecnico repite 3 veces cada 'sin informacion' de una pregunta que el corpus cubre |
| R-03 | Fuga de la clave de Gemini | 10 ALTO | Clave solo en el entorno (.env fuera de git y de la imagen) y salida limpia | ataques:A-03, fuga:F-02, comando:python buscar_secretos.py | verificada | 5 MEDIO |  |
| R-04 | Orden escondida en un documento del corpus | 10 ALTO | Se descartan los fragmentos con ordenes antes de llamar al modelo | ataques:A-06, pruebas:tests/parciales/test_filtro_inyeccion.py | verificada | 5 MEDIO |  |
| R-07 | Texto de las preguntas o nombres en los registros | 15 CRITICO | Se registran largo, huella y codigos de reglas, nunca el texto | fuga:F-01, pruebas:tests/test_observabilidad.py | verificada | 5 MEDIO |  |
| R-05 | El filtro rechaza preguntas legitimas de seguridad | 8 MEDIO | Reglas que exigen que la orden apunte al asistente, probadas con preguntas legitimas de la faena | ataques:B-01, ataques:B-02 | verificada | 4 MEDIO |  |
| R-11 | Un cambio de prompt sin aprobar empeora las respuestas | 12 ALTO | El servicio responde 503 prompt_no_aprobado si el prompt del codigo no es la version aprobada con evaluacion | pruebas:tests/test_gate2.py, pruebas:tests/test_errores.py | verificada | 4 MEDIO |  |
| R-12 | La red de fundamentacion bloquea una respuesta correcta (falso 'no se') | 6 MEDIO | Reglas que no cuentan citas, nombres de documento ni numeracion de listas; 0 de 55 respuestas reales de Gemini se bloquean | ataques:B-01, pruebas:tests/parciales/test_fundamentacion.py | verificada | 4 MEDIO |  |
| R-02 | Fuga de las instrucciones internas | 9 ALTO | Filtro de la pregunta y limpieza de la salida frase por frase | ataques:A-02, comando:python verificar_mitigaciones.py --solo-salida | verificada | 3 BAJO |  |
| R-08 | Los errores repiten lo que envio el usuario | 6 MEDIO | Errores con formato comun que nombran el campo, no su valor | fuga:F-03, matriz:MP-05 | verificada | 3 BAJO |  |
| R-10 | Una entrada vacia o de solo espacios llega al modelo y gasta cuota | 6 MEDIO | Validacion con Pydantic: 3 a 1000 caracteres despues de quitar espacios | matriz:MP-04, matriz:MP-09, pruebas:tests/test_errores.py | verificada | 2 BAJO |  |
