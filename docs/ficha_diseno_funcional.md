# Ficha de Diseño Funcional

Proyecto: Asistente IA de Seguridad Minera · Perfil de egreso: Backend / Integración de APIs · Módulo 3 (Gate 3)

## 1. Problema de negocio

En una planta minera ficticia, los supervisores y mecánicos hacen unas 40 consultas semanales (estimación) antes de intervenir equipos: qué dice el procedimiento de trabajo seguro, qué exige la normativa, si el equipo tiene la mantención al día y si quien va a intervenir tiene sus cursos vigentes. Hoy esa información está repartida entre documentos en PDF y planillas distintas, cada consulta toma cerca de 10 minutos (estimación) y la respuesta depende de quién la busque: en las pruebas del Módulo 2 aparecieron pasos de seguridad omitidos y una cifra de oxígeno equivocada. Se espera que cualquier supervisor obtenga en menos de un minuto una respuesta con la fuente exacta que la respalda, y que se le advierta cuando un equipo tiene la mantención vencida o un curso está vencido o por vencer.

## 2. Requerimientos y alcance (MVP)

### Requerimientos funcionales

- RF-01: El usuario envía una pregunta de seguridad al endpoint POST /consultas y recibe un JSON con la respuesta, las fuentes (documento y sección) y el trace_id de la consulta.
- RF-02: Cada respuesta cita al menos un documento del corpus, o declara que los documentos disponibles no tienen información suficiente, sin inventar.
- RF-03: El servicio informa el estado de un equipo (GET /equipos/{codigo}) y las certificaciones de un trabajador (GET /trabajadores/{codigo}/certificaciones) desde datos simulados, advirtiendo mantenciones vencidas y cursos vencidos o por vencer.
- RF-04: Una solicitud de bloqueo de equipo queda pendiente hasta que un supervisor la aprueba o la rechaza por un endpoint, y sin decisión no se ejecuta.
- RF-05: Un agente conversacional con memoria responde en una sola pregunta combinando documentos y datos de equipos y trabajadores.
- RF-06: Una interfaz web muestra el historial de consultas de cada usuario.
- RF-07: El servicio consulta el estado real de los equipos en el sistema de mantención de la faena.
- RF-08: Una página web mínima, en un contenedor aparte, permite escribir una pregunta, la envía a POST /consultas y muestra la respuesta con sus fuentes.

### Requerimientos no funcionales

- RNF-01: El endpoint de consulta responde en menos de 5 segundos en al menos 9 de las 10 consultas de prueba.
- RNF-02: Tras las 10 consultas de prueba, ningún archivo de log contiene el texto de una pregunta ni un código de trabajador (0 coincidencias en la revisión de verificar_entorno).
- RNF-03: El servicio levanta desde cero en un contenedor, siguiendo solo el README, y responde la primera consulta en menos de 15 minutos desde el git clone.
- RNF-04: La recuperación mantiene un recall promedio de al menos 0,90 en las 15 preguntas del conjunto de evaluación del Bloque 27.

### Alcance

Imprescindible: RF-01, RF-02, RF-03, RF-08
Deseable: RF-04, RF-05
Fuera de alcance: RF-06 (un historial por usuario exige cuentas y una base de datos; la página mínima no guarda nada), RF-07 (requiere sistemas y datos reales de una faena; se reemplaza por los datos simulados de equipos y trabajadores)

Presupuesto calculado con `scripts/presupuesto_alcance.py`: con 26 h disponibles quedan 13 h netas para construir. Los cuatro imprescindibles más el contenedor (RNF-03) suman 12 h con el factor de novedad; RF-04 (3 h) y RF-05 (6 h) no caben y solo entran si sobra tiempo. (Revisado en la autorrevisión del 2026-12-13: antes eran 20 h y no estaba RF-08; ver docs/revision_alcance.md.)

## 3. Arquitectura de la solución

Diagrama: docs/diagrama_arquitectura.png

- Modelo: Gemini (gemini-3.5-flash-lite para generar y gemini-embedding-001 para los embeddings) mediante API, con la clave en el archivo .env, que nunca entra a la imagen. Elegido en la U1.4 y revisado en el Módulo 2 por cuota y costo.
- Vector store: Chroma persistido en la carpeta vectorstore/ (44 chunks de 8 documentos), montado como volumen del contenedor para no reindexar en cada arranque. Construido en la U2.5.
- Orquestación: el flujo de src/servicio_rag.py (versión de prompt aprobada, recuperación k=3, filtro de inyección, roles separados, citas y logs JSON con trace_id), y LangGraph para la aprobación humana de prompts y, si entra RF-04, de bloqueos. Construido en las U2.5 y U2.7 y en el Gate 2.
- Exposición: servicio FastAPI con POST /consultas, GET /equipos/{codigo} y GET /trabajadores/{codigo}/certificaciones, con validación de entradas y documentación automática en /docs. Se construye en la U3.2.
- Interfaz: página mínima en su propio contenedor (carpeta interfaz/), con un campo de texto que llama a la API por la red de Compose (http://api:8000, nunca localhost). Es el segundo servicio que pide la composición. Se construye en la U3.3.
- Empaquetado: docker compose con dos servicios (api e interfaz), la interfaz arranca cuando la API está sana, el índice va en un volumen y la clave como variable de entorno. Se construye en la U3.3.

## 4. Criterios de aceptación

- CA-01 (RF-01): Al enviar POST /consultas con {"pregunta": "¿Qué debo hacer antes de cambiar un rodillo de la correa?"}, la respuesta es HTTP 200 con los campos "respuesta", "fuentes" y "trace_id", y "fuentes" incluye "pts_mec_014_correas.md".
- CA-02 (RF-01): Al enviar POST /consultas con {"pregunta": ""}, la respuesta es HTTP 422 y en logs/rag.jsonl no aparece ningún evento "consumo_llm" para esa petición.
- CA-03 (RF-02): Ante la pregunta "¿Cuántos días de vacaciones le corresponden a un trabajador minero?", que el corpus no cubre, la respuesta contiene "no tienen información suficiente" y "fuentes" va vacía.
- CA-04 (RF-02): Al correr python -m src.evaluar_generacion con la versión activa del prompt, las 14 preguntas con respuesta del conjunto de evaluación dan "sin_citas" = 0.
- CA-05 (RF-03): GET /equipos/CT-02 responde HTTP 200 e indica que la mantención programada del 2026-11-01 está "vencido".
- CA-06 (RF-03): GET /trabajadores/T-1023/certificaciones responde HTTP 200, marca "bloqueo de energías" como "vencido" (2026-08-30) y "trabajo en altura" como "vigente" (2027-03-10).
- CA-07 (RF-03): GET /equipos/XX-99 responde HTTP 404 con un mensaje que dice "No existe un equipo".
- CA-08 (RNF-01): Al enviar las 10 consultas de prueba de tests/consultas_prueba.txt (archivo que se crea en H4), al menos 9 reciben respuesta en menos de 5 segundos.
- CA-09 (RNF-02): Tras las 10 consultas de prueba, python -m src.verificar_entorno imprime "Datos personales en logs: ninguno" y ninguna línea de logs/rag.jsonl contiene el texto completo de una de esas preguntas.
- CA-10 (RNF-03): En un equipo limpio, siguiendo solo el README (git clone, crear .env, docker compose up), CA-01 se cumple a los 15 minutos o antes desde el git clone.
- CA-11 (RNF-04): python -m src.evaluacion_recuperacion con k=3 imprime un recall promedio de 0,90 o más.
- CA-12 (RF-01): Al enviar GET /consultas, la respuesta es HTTP 405 y el cuerpo tiene el mismo formato de error que el 404 de CA-07 y el 422 de CA-02.
- CA-13 (RF-08): Con docker compose up, http://localhost:8080 responde HTTP 200 con un formulario; al enviar la pregunta de CA-01, la página muestra la respuesta y "pts_mec_014_correas.md" entre las fuentes.

## 5. Plan de construcción por hitos

Horas disponibles: 26 h
Margen de imprevistos: 5 h
- H1 (3 h): Servicio FastAPI con POST /consultas sobre servicio_rag, con validación de la pregunta y errores HTTP claros con un formato común. Cubre: RF-01, RF-02. Se comprueba con: CA-01, CA-02, CA-03, CA-04, CA-12.
- H2 (2 h): Endpoints de equipos y certificaciones con los datos simulados y los avisos de vencimiento. Cubre: RF-03. Se comprueba con: CA-05, CA-06, CA-07.
- H3 (4 h): Imágenes Docker de la API y de la interfaz mínima, y docker compose con los dos servicios, el índice en un volumen y la clave por variable de entorno. Cubre: RNF-03, RF-08. Se comprueba con: CA-10, CA-13.
- H4 (2 h): Prueba end-to-end con las 10 consultas de tests/consultas_prueba.txt: latencia, logs sin datos personales y recall. Cubre: RNF-01, RNF-02, RNF-04. Se comprueba con: CA-08, CA-09, CA-11.
- H5 (5 h): QA y riesgos: pruebas parciales por componente, escenarios end-to-end con bitácora, registro de la ejecución, matriz de pruebas y matriz de riesgos con mitigaciones verificadas. Cubre: RF-02, RNF-02. Se comprueba con: CA-03, CA-09.
- H6 (5 h): Documentación y defensa: README técnico verificado y probado en frío, decisiones y limitaciones, guion de 8 minutos, ensayo de la demo y verificador del Gate 3. Cubre: RF-01, RNF-03. Se comprueba con: CA-01, CA-10.
