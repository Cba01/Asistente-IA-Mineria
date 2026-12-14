# Revisión del alcance (U3.1, Bloque 34)

Ficha revisada: docs/ficha_diseno_funcional.md (versión del 2026-12-08)
Revisor: autorrevisión de Sebastian el 2026-12-13, cinco días después de escribirla, con la pauta de cinco criterios del Bloque 34 y comparando la ficha con lo que piden las unidades 3.2 a 3.7 y con el código del repositorio.

## Hallazgos

- Hallazgo 1 (sección 3, arquitectura): la arquitectura tiene un solo servicio, pero el compose.yaml de la U3.3 (Bloque 38) pide al menos dos y el Gate 3 lista interfaz/ entre los entregables de código. La ficha además dejaba toda interfaz fuera de alcance.
  Decisión: aceptado. Se agrega RF-08 como imprescindible: una página mínima en su propio contenedor que llama a POST /consultas por la red de Compose. RF-06 (historial por usuario) sigue fuera de alcance. Se actualizan la sección 3, el diagrama, CA-13 y el hito H3.
- Hallazgo 2 (sección 4, criterios): CA-08 depende de tests/consultas_prueba.txt, que todavía no existe, y ningún criterio cubre el error 405, que la actividad core del Bloque 36 exige junto al 404 y al 422.
  Decisión: aceptado. Se agrega CA-12 (GET /consultas responde 405 con el formato común de error) y CA-08 indica que el archivo de consultas se crea en H4.
- Hallazgo 3 (sección 5, plan): H5 juntaba en 6 h unas nueve entregas de las unidades 3.4 a 3.7 (pruebas parciales, escenarios con bitácora, registro de ejecución, matriz de pruebas, matriz de riesgos, README verificado, decisiones y limitaciones, guion y verificador del Gate 3), y los hitos sumaban exactamente el tope, sin holgura real.
  Decisión: aceptado. H5 se divide en H5 (QA y riesgos, 5 h) y H6 (documentación y defensa, 5 h); las horas disponibles suben a 26 h con 5 h de margen, y el presupuesto se recalcula con scripts/presupuesto_alcance.py.

## Acierto

Los criterios de aceptación usan datos concretos (códigos CT-02 y T-1023, fechas, nombres de archivo y la frase fija de "sin información") e incluyen casos negativos: pregunta vacía, pregunta que el corpus no cubre y equipo inexistente. Se contrastaron con src/agente.py y src/recuperacion.py y coinciden, por lo que pasan casi directo a la tabla de casos del Bloque 36.
