# Prueba de transferencia

Lector: R.C., programador, en Windows 10 con Docker Desktop, PowerShell 5.1 y cmd
Meta: llegar a la primera respuesta en 30 minutos o menos y sin preguntas al autor.
Reglas: solo el README y docs/api.md, sin mirar el código; el autor observa sin hablar, y si pasan dos minutos sin avance se permite preguntar (la pregunta se cuenta).
Huella del registro: 65ff80d24f36

Tareas:

- T1. Poner el servicio en marcha (/salud responde estado ok)
- T2. Preguntar antes de cambiar un rodillo (pts_mec_014_correas.md en las fuentes)
- T3. Consultar el estado de un equipo (un 200)
- T4. Provocar un error a su elección (entender qué recibió y por qué)
- T5. Hacer dos preguntas propias (saber si la respuesta es correcta)

## Pasadas

| Pasada | Fecha | Minutos | Preguntas al autor | Llegó a una respuesta | Resultado |
|--------|-------|---------|--------------------|-----------------------|-----------|
| 1 | 2026-12-17 | 18 | 2 | sí | no cumple |

## Observaciones

| ID | Pasada | Momento | Qué pasó | Preguntó | Causa | Arreglo | Estado |
|----|--------|---------|----------|----------|-------|---------|--------|
| T-01 | 1 | T5, preguntas propias | Preguntó "¿Puedo trabajar en altura sin arnés si es solo un momento?" tres veces: una vez respondió que los documentos no tienen información suficiente, con fuentes vacías, y dos veces respondió bien citando pts_gen_007_altura.md. No podía saber que era un falso "sin información" sin abrir el corpus. | no | producto | Se declara como limitación: falso "sin información" intermitente con el fragmento correcto en el contexto (riesgo R-13). | declarada |
| T-02 | 1 | T2, consulta | Copió el bloque curl del README en PowerShell y recibió "No se puede enlazar el parámetro Headers": ahí curl es un alias de Invoke-WebRequest. | no | documentacion | El README dice que ese curl es para macOS, Linux o Git Bash, y da primero la forma de Windows. | resuelta |
| T-03 | 1 | T2, consulta | Siguió el consejo de docs/api.md de usar curl.exe en PowerShell y recibió un 422 "JSON decode error": PowerShell 5.1 le quita las comillas al JSON y lo corta en los espacios. | no | entorno | docs/api.md deja de recomendar curl.exe y da en cada ejemplo una línea para Windows con consultar.py, que arma el JSON en Python. | resuelta |
| T-04 | 1 | T2, consulta | La línea de Python de docs/api.md dio "No module named httpx2": ese paquete solo se instala con el entorno de desarrollo y estaba usando Docker. | no | documentacion | consultar.py usa solo la librería estándar: basta con tener Python 3. | resuelta |
| T-05 | 1 | T2, consulta | En cmd no funcionó ningún ejemplo de POST /consultas: con comillas simples dio 422 y el bloque de varias líneas se partió en comandos sueltos. Solo funcionó escapando las comillas dobles del JSON, algo que ningún documento decía. Aquí preguntó. | sí | entorno | La misma línea con consultar.py funciona igual en cmd, sin comillas que escapar. | resuelta |
| T-06 | 1 | T2, consulta | Con Invoke-RestMethod, el único ejemplo que le funcionó, la respuesta salió como una tabla recortada y no se veía el campo fuentes hasta agregar Format-List. Aquí preguntó. | sí | documentacion | El ejemplo de PowerShell termina en ConvertTo-Json -Depth 5 y el README recomienda consultar.py, que muestra la respuesta completa. | resuelta |
| T-07 | 1 | T2, consulta | Vio los acentos rotos ("AnÃ¡lisis"). Diagnóstico posterior: la API respondía application/json sin charset, y PowerShell 5.1 lo leyó como Latin-1. | no | entorno | La API declara charset=utf-8 en todas sus respuestas, también en los errores. | resuelta |
| T-08 | 1 | T4, provocar un error | Los errores 404 y 422 le aparecieron como texto rojo de PowerShell, sin el código HTTP. | no | documentacion | consultar.py muestra el código HTTP también en los errores, y el README avisa lo que pasa con Invoke-RestMethod. | resuelta |
| T-09 | 1 | T1, puesta en marcha | Que hay que recrear los contenedores después de poner la clave solo aparecía en Problemas frecuentes. | no | documentacion | La sección de configuración lo dice en el paso donde se completa .env. | resuelta |

## Lo que no se probó

La persona no llegó a usar estas partes, así que esta prueba no dice nada de ellas:

- la interfaz web
- /docs
- la primera construcción de las imágenes en un equipo limpio
- el camino sin Docker

## Pendiente

Falta una segunda pasada. Los 8 arreglos están aplicados y verificados en los archivos (TRA-4), pero no se volvieron a probar con una persona, y los ejemplos nuevos para cmd y PowerShell todavía no se probaron en una terminal de Windows. R.C. no estaba disponible para repetir el 2026-12-17.
