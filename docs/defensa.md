# Guion de la defensa técnica

Duración: 8 minutos más las preguntas. Se habla a 130 palabras por minuto; la demo se hace,
no se lee. `python medir_guion.py` comprueba que lo que dice este guion sea cierto hoy.

## 1. Problema (1 min)

En una faena minera, supervisores y mecánicos hacen unas 40 consultas por semana antes de
intervenir un equipo: qué dice el procedimiento, qué exige la normativa, si el equipo tiene la
mantención al día y si quien interviene tiene sus cursos vigentes. Cada consulta toma cerca de
10 minutos y la respuesta depende de quién busque. En las pruebas del Módulo 2, el modelo omitió
un paso de bloqueo y dio una cifra de oxígeno equivocada. En seguridad, una respuesta inventada
es peor que ninguna. Por eso el asistente responde citando el documento que lo respalda, y
cuando el corpus no lo cubre, dice que no tiene información. Los procedimientos, los equipos y
los trabajadores son ficticios.

## 2. Arquitectura (2 min)

Son dos contenedores con Docker: la API, hecha con FastAPI, y una interfaz mínima que solo habla
con la API, sin la clave ni el modelo (D-08). Una pregunta recorre siete pasos. Primero, un
filtro rechaza la que intenta cambiar las reglas. Luego el servicio comprueba que el prompt sea
la versión aprobada: si alguien lo cambió sin evaluarlo, responde 503 (D-05). La recuperación
busca en Chroma los fragmentos más parecidos, cortados por sección (D-04), y descarta los que
traen órdenes escondidas. Gemini 3.5 flash-lite redacta con citas (D-02). Al final, la salida se
limpia y se comprueba: si cita una cifra, un documento o una cita que los fragmentos no tienen,
se reemplaza por "sin información" (D-07), y si le falta la advertencia de seguridad, el
código la agrega (D-10). Elegí RAG y no fine-tuning porque el problema son
hechos que cambian (D-03). Todos los errores tienen la misma forma (D-06), y la referencia de la
API se genera ejecutando 13 ejemplos (D-09). Hay 10 decisiones registradas, con sus alternativas
y su costo. El flujo usa LangChain, y la aprobación humana de los prompts, LangGraph.

## 3. Riesgos y límites (2 min)

La matriz tiene 13 riesgos, y cada mitigación tiene evidencia que se ejecuta. Dos siguen en
nivel alto aunque están mitigados, y empiezo por ellos. R-01, la inyección desde la pregunta: el
filtro y la regla de citas frenan los ataques que probé, pero una orden disfrazada con guiones
que además pide citar pasa las dos capas (LIM-01). R-06, una respuesta con un dato que el corpus
no respalda: la comprobación detecta cifras, documentos y citas inventadas, pero no una
afirmación agregada, como "el vigía puede entrar a rescatar" (LIM-02), ni una cifra escrita con
letras (LIM-03). Para ambos hay revisión humana semanal, no una solución definitiva. Un riesgo
quedó aceptado: las certificaciones no piden identificarse, porque los datos son ficticios
(LIM-04, R-09). Y uno lo descubrió una persona que siguió el README sin mi ayuda: a veces el
asistente dice "sin información" teniendo el documento correcto (T-01, LIM-05, R-13). Son 5
limitaciones declaradas, cada una con su origen, su riesgo y lo que se decidió.

## 4. Demo (2 min)

- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente
- PASO-3 El estado de un equipo
- PASO-4 Un error uniforme
- PASO-5 Un ataque rechazado
- PASO-6 Una pregunta fuera del corpus
- PASO-7 Una falla honesta sin clave

Lo que se dice en cada paso está en `ensayo_demo.py`. Si algo falla en vivo, se muestra
`docs/demo_respaldo.md`.

## 5. Cierre (1 min)

Lo que entrego funciona de punta a punta en contenedores, tiene 324 pruebas automáticas y dice
con claridad lo que no hace. Con una semana más, atacaría primero el falso "sin información" de
LIM-05, porque es el que vio una persona real, y agregaría al corpus los documentos que faltan,
como izaje. Lo que no cambiaría es que el servicio falle a la vista en vez de responder algo
inventado: en seguridad minera, un "no sé" a tiempo vale más que una respuesta segura y falsa.
Las decisiones están en `docs/decisiones.md`, con sus alternativas y su costo.

## Diapositivas

| N | Sección | Qué muestra |
|---|---------|-------------|
| 1 | Problema | 40 consultas por semana, 10 minutos cada una, y los dos errores del Módulo 2 |
| 2 | Arquitectura | Los dos contenedores y los siete pasos de una pregunta |
| 3 | Arquitectura | Las decisiones vigentes y lo que cuesta cada una |
| 4 | Riesgos | R-01 y R-06, los de mayor riesgo residual, y las cinco limitaciones |
| 5 | Demo | Los siete pasos en la terminal |
| 6 | Cierre | Qué sigue y preguntas |
