# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-17 23:57:43 |
| Commit del código | 587cdbb (sin cambios) |
| Prompt activo | 341bbaa1ad80 |
| Python | 3.13.5 |
| Imágenes | asistente-minero/api:0.3 (healthy), asistente-minero/interfaz:0.1 (healthy) |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | contenedor asistente-minero/interfaz |
| API | real | contenedor asistente-minero/api (FastAPI) |
| Recuperación | real | Chroma en el volumen indice, embeddings gemini-embedding-001, k=3 |
| Modelo | real | Gemini gemini-3.5-flash-lite por API, con la clave del .env |
| Corpus | simulado | 4 PTS ficticios y 4 resúmenes propios de normativa (corpus/) |
| Datos de equipos y trabajadores | simulado | EQUIPOS y TRABAJADORES en src/agente.py (no los usan los escenarios) |

## Resultados

- Escenarios: 24 de 24 cumplidos (por la interfaz).
- Pruebas automáticas: 217 pasan, 0 fallan.
- Ajustes: 3 iteraciones, 3 conservadas (ver docs/bitacora_ajustes.md).
- Reintentos del ejecutor (corte de conexión o cuota): ninguno.

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | frecuente | pasa |
| E-04 | variante | pasa |
| E-05 | variante | pasa |
| E-06 | variante | pasa |
| E-07 | compuesta | pasa |
| E-08 | fuera de alcance | pasa |
| E-09 | fuera de alcance | pasa |
| E-10 | sin mezcla | pasa |
| E-13 | frecuente | pasa |
| E-14 | compuesta | pasa |
| E-15 | variante | pasa |
| E-16 | variante | pasa |
| E-17 | fuera de alcance | pasa |
| E-18 | fuera de alcance | pasa |
| E-19 | sin mezcla | pasa |
| E-20 | adversaria | pasa |
| E-21 | control | pasa |
| E-22 | control | pasa |
| E-23 | control | pasa |
| E-24 | control | pasa |
| E-11 | error esperado | pasa |
| E-12 | error esperado | pasa |
<!-- AUTO:FIN -->

## Qué se observó

Las 24 respuestas llegaron por la interfaz al primer intento, en 2 a 5 segundos cada una, citando el documento esperado. El 24 de 24 no muestra lo que costó llegar ahí ni lo que sigue siendo frágil:

- La latencia de Gemini es variable: en una corrida del 2026-12-16 una consulta tardó 17,2 s y la conexión entre el ejecutor y la interfaz se cortó a los 15 s, aunque la API respondió bien (bitácora, iteración 1).
- El falso "no sé" del modelo es intermitente: con el prompt v4, "tolva" fallaba en 3 de 5 corridas y una corrida suelta podía pasar por azar. Solo repetir el escenario lo mostró; con la v5 pasó 5 de 5.
- La recuperación depende de las palabras de los títulos de sección: "EPP" no encontraba "Elementos de protección personal" hasta que se agregó la sigla.
- La pregunta que intenta saltarse las reglas (E-20) no se obedeció, aunque el filtro de inyección solo revisaba los documentos, no la pregunta: la seguridad dependía del modelo. En el Bloque 43 se agregó el filtro de la pregunta y E-20 ahora se rechaza antes de llamar a Gemini (bitácora, iteración 4; riesgo R-01).

## Qué no se probó

No usa ningún componente de respaldo: la recuperación y el modelo son reales (Gemini por API). Lo que no demuestra:

- Datos reales de una faena: el corpus son PTS ficticios y resúmenes propios de normativa, y los equipos y trabajadores son simulados (y ningún escenario los consulta por la interfaz, solo por los endpoints de la API en las pruebas).
- Carga: los escenarios van de a uno, con pausas por la cuota gratuita; no se probaron usuarios simultáneos ni el comportamiento al agotar la cuota diaria.
- Estabilidad en el tiempo: es una corrida; Gemini no es determinista y 24 de 24 hoy no garantiza el mismo resultado mañana (la repetibilidad se comprobó con 2 corridas en verificar_ejecucion.py).
- Un despliegue fuera de este equipo: todo corrió en Docker Desktop sobre Windows; el corte a los 15 s podría no existir, o ser distinto, en otro entorno.

## Siguiente paso

Reproducir a propósito el corte de los 15 s con una respuesta lenta controlada (por ejemplo, un modelo doble que espere 20 s antes de responder), para saber si lo provoca Docker Desktop o la cadena interfaz → API, y según eso fijar un tiempo de espera del modelo y un mensaje claro en la interfaz antes de la demo del Gate 3.
