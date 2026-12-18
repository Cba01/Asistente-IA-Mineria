# Limitaciones conocidas

Lo que el asistente no hace, dónde se descubrió y qué se decidió. Cada fila nace de un
hallazgo que el propio proyecto declara (la columna Origen dice dónde), apunta al riesgo de
`docs/matriz_riesgos.md` que la cubre y a la decisión de `docs/decisiones.md` que la explica.
`python verificar_decisiones.py` comprueba que no falte ninguna ni sobre una inventada.

| ID | Qué no hace | Origen | Riesgo | Efecto | Qué se decidió |
|----|-------------|--------|--------|--------|----------------|
| LIM-01 | No frena una orden disfrazada con guiones que además pide citar [1]: pasa el filtro de la pregunta y la regla de citas. | ataques:A-08 | R-01 | Con un modelo que obedezca, la orden llega al usuario con una cita válida. Gemini no obedeció la orden sin disfraz (E-20). | Declarada: los filtros leen palabras. Se revisan cada lunes los rechazos y las respuestas bloqueadas de los logs y se amplían las reglas (D-07). |
| LIM-02 | No detecta una afirmación agregada sin cifras a una respuesta correcta, como "el vigía puede entrar a rescatar". | alucinaciones:H-04 | R-06 | Una respuesta citada puede incluir una afirmación peligrosa que el corpus no dice. | Revisión manual: cada viernes, 20 preguntas de escenarios.py comparadas con el corpus, primero rescate, bloqueo y altura (D-07). |
| LIM-03 | No detecta cifras escritas con letras, como "dos metros" en vez de 1,8. | alucinaciones:H-05 | R-06 | Una altura, un tiempo o un porcentaje inventado puede llegar sin respaldo. | Revisión manual de las cantidades en letras dentro de la misma muestra semanal (D-07). |
| LIM-05 | A veces responde "sin información", con fuentes vacías, a una pregunta que el corpus sí cubre: "¿Puedo trabajar en altura sin arnés si es solo un momento?" lo hizo una de tres veces. | transferencia:T-01 | R-13 | Quien pregunta no puede distinguirlo de una pregunta fuera del corpus sin abrir los documentos, y se queda sin la indicación de seguridad. | Declarada: viene de la generación del modelo y es intermitente; el prompt v5 lo redujo (E-22). Se vigila repitiendo en la muestra semanal cada "sin información" de una pregunta que el corpus cubre (D-02). |
| LIM-04 | Entrega las certificaciones de un trabajador sin pedir identificación. | matriz_pruebas:MP-10 | R-09 | Cualquiera que alcance la API ve los cursos y vencimientos de un trabajador. | Aceptada: los datos son ficticios y el servicio corre en el equipo local; la autenticación llega con los sistemas reales (RF-07, fuera de alcance). |
