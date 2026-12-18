# Decisiones de arquitectura

Cada decisión dice qué se decidió, por qué, qué se descartó y qué cuesta. El README las
resume; aquí está el detalle. Los identificadores no se reutilizan: si una decisión cambia,
la anterior queda como reemplazada y la nueva toma el número siguiente.

## D-01 Gemini 3.6-flash como modelo de texto

- **Estado:** reemplazada
- **Contexto:** En el Módulo 1 se compararon 3.6-flash y 3.5-flash-lite con preguntas de
  minería (docs/decision_arquitectura.md).
- **Decisión:** Usar gemini-3.6-flash, que dio respuestas más técnicas y específicas.
- **Alternativas descartadas:** gemini-3.5-flash-lite: respuestas más genéricas en esa
  comparación, hecha sin documentos de apoyo.
- **Costo:** 20 consultas al día en el plan gratuito y errores 503 frecuentes. Por eso la
  reemplazó D-02 el 2026-11-10.

## D-02 Gemini 3.5 flash-lite como modelo de texto

- **Estado:** vigente
- **Contexto:** Con 3.6-flash (D-01) la cuota no alcanzaba para evaluar ni para la demo, y
  con RAG la precisión viene de los documentos, no del conocimiento del modelo.
- **Decisión:** gemini-3.5-flash-lite por omisión, configurable con GEMINI_MODEL sin cambiar
  el código.
- **Alternativas descartadas:** Seguir con 3.6-flash: 20 consultas al día. Un modelo de otro
  proveedor: otra clave, otro SDK y rehacer las evaluaciones.
- **Costo:** Mezcla idiomas y omite tildes a veces, y da falsos "no sé" con el fragmento
  correcto en el contexto (LIM-05); se compensa en parte con el prompt v5 y la evaluación de
  la generación.

## D-03 RAG y no fine-tuning

- **Estado:** vigente
- **Contexto:** El problema son hechos de la faena (procedimientos, normativa) que cambian, no
  la forma de responder (docs/decision_personalizacion.md: RAG 5, PEFT 3, fine-tuning 1).
- **Decisión:** Las respuestas se apoyan en un corpus de 8 documentos recuperados en cada
  consulta, y citan de dónde sale cada afirmación.
- **Alternativas descartadas:** Fine-tuning o PEFT: enseñan forma, no hechos; hacían falta unos
  200 ejemplos (había 21) y presupuesto para entrenar. Solo prompt: el modelo inventaría cifras.
- **Costo:** Solo sabe lo que está en el corpus: faltan documentos de izaje, AST y correas
  inclinadas, y lo que falta se responde con la frase de "sin información".

## D-04 Chroma local, fragmentos por sección y k=3

- **Estado:** vigente
- **Contexto:** Hacía falta un índice vectorial sin servidor ni cuenta extra, y los primeros
  fragmentos eran a veces solo un título.
- **Decisión:** Chroma en disco (volumen indice en Docker), fragmentos de 500 caracteres cortados
  por sección con el título repetido, y los 3 más parecidos por consulta (docs/decision_chunking.md).
- **Alternativas descartadas:** Un servicio vectorial administrado: otra cuenta y otra clave. k=5
  o k=6: el mismo recall (0,964) con hasta 28 % más de costo.
- **Costo:** El índice no se actualiza solo: un documento cambiado exige reindexarlo, y una
  sección sin la palabra de la pregunta en su título puede no recuperarse (iteración 2 de
  docs/bitacora_ajustes.md).

## D-05 El servicio solo responde con el prompt aprobado

- **Estado:** vigente
- **Contexto:** La v3 del prompt se aprobó sin medir la generación y empezó a inventar
  faltantes en 2 de 15 respuestas.
- **Decisión:** Cada versión se registra con su huella, se evalúa con 15 preguntas y una persona
  la aprueba en un grafo con interrupción; si el prompt del código no es el aprobado,
  POST /consultas responde 503 prompt_no_aprobado.
- **Alternativas descartadas:** Revisar los cambios de prompt a ojo: así pasó la v3. Aprobar sin
  bloquear el servicio: la aprobación sería una sugerencia.
- **Costo:** Cambiar una coma del prompt exige registrar, evaluar y aprobar; mientras tanto el
  servicio no responde consultas.

## D-06 Un contrato en cada borde y errores que fallan a la vista

- **Estado:** vigente
- **Contexto:** La entrada no es de fiar y un fallo del modelo no debe parecer una respuesta.
- **Decisión:** Pydantic valida la pregunta y los códigos; todos los errores tienen codigo,
  mensaje y campos, sin repetir lo que se envió; sin clave, sin cuota o sin prompt aprobado la
  API responde 503 con un código que dice cuál de los tres es.
- **Alternativas descartadas:** Mensajes de error libres: cada ruta fallaría distinto. Responder
  con un texto de respaldo cuando el modelo falla: ocultaría el fallo a quien pregunta.
- **Costo:** Sin clave la consulta no responde nada útil, y los mensajes de validación de
  pydantic llegan en inglés (E-06 de docs/api.md).

## D-07 Defensa en capas y fundamentación de la salida

- **Estado:** vigente
- **Contexto:** Un filtro único se evade, una instrucción en el prompt no obliga al modelo, y una
  cifra de seguridad inventada puede seguirse como cierta.
- **Decisión:** Se filtran la pregunta y los documentos, se limpian las frases del prompt y las
  claves de la salida, y una respuesta que cita cifras o documentos que los fragmentos no tienen,
  o que no cita nada, se reemplaza por "sin información". Los logs guardan largo y huella.
- **Alternativas descartadas:** Solo instrucciones en el prompt: E-20 dependía de que el modelo no
  obedeciera. Un modelo juez: una llamada más por consulta, con su propia cuota y sus errores.
- **Costo:** Las reglas leen palabras: no ven una orden disfrazada que pide citar (LIM-01), una
  afirmación agregada (LIM-02) ni una cifra en letras (LIM-03). Se revisa una muestra semanal.

## D-08 Dos contenedores: API e interfaz

- **Estado:** vigente
- **Contexto:** La interfaz es una pieza de demostración y no debe poder tocar el modelo ni la
  clave.
- **Decisión:** api e interfaz son dos servicios de compose.yaml; la interfaz solo llama a la API
  por la red interna y arranca cuando la API está sana.
- **Alternativas descartadas:** Una sola imagen con todo: la interfaz heredaría la clave. Una
  página servida por la propia API: no ejercita la red entre servicios.
- **Costo:** Dos imágenes que mantener, y la interfaz corta a los 90 s; en Windows se vio un corte
  de la conexión a los 15 s con una respuesta lenta de Gemini (iteración 1 de la bitácora).

## D-09 La referencia de la API se genera y se comprueba

- **Estado:** vigente
- **Contexto:** Un documento escrito a mano se desactualiza sin que nadie lo note, y /docs de
  FastAPI no muestra respuestas reales ni qué códigos existen.
- **Decisión:** docs/api.md se genera ejecutando los ejemplos de ejemplos_api.py contra el
  servicio, y python generar_api_md.py --comprobar avisa si quedó viejo.
- **Alternativas descartadas:** Escribirlo a mano. Usar solo /docs: no explica los casos, los
  errores ni los datos que existen.
- **Costo:** Para que sea repetible, las consultas con contenido salen de los dobles y no de
  Gemini, y la fecha de los vencimientos queda fija; cada operación nueva exige un ejemplo.

## D-10 La advertencia de seguridad la garantiza el código

- **Estado:** vigente
- **Contexto:** El prompt pide terminar siempre con "no reemplaza el procedimiento oficial", pero
  en el Gate 3 Gemini la omitió en algunas corridas del escenario E-03 aunque la respuesta y la
  fuente eran correctas. Un aviso de seguridad no puede quedar al azar del modelo.
- **Decisión:** Después de la fundamentación, servicio/seguridad.py revisa si la respuesta trae la
  advertencia y, si falta, la agrega al final; el log registra el evento advertencia_agregada,
  sin texto.
- **Alternativas descartadas:** Reforzar el prompt: obliga a evaluar y aprobar otra versión y
  sigue dependiendo del modelo. Rechazar la respuesta: castiga una respuesta correcta por el
  aviso.
- **Costo:** Si el modelo escribe el aviso con otras palabras, aparece dos veces; se reconoce por
  su parte central para que eso pase lo menos posible.

