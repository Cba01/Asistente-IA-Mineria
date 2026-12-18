"""Registro de la prueba de transferencia (U3.6, Bloque 45).

Una persona que no conoce el proyecto lo puso en marcha desde cero usando solo el README y
docs/api.md, mientras el autor observaba sin ayudar. Aquí se anota lo que pasó, no lo que el
documento quiso decir. La causa y el arreglo de cada observación se clasificaron después.
"""
LECTOR = "R.C., programador, en Windows 10 con Docker Desktop, PowerShell 5.1 y cmd"
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")
TAREAS = [
    "T1. Poner el servicio en marcha (/salud responde estado ok)",
    "T2. Preguntar antes de cambiar un rodillo (pts_mec_014_correas.md en las fuentes)",
    "T3. Consultar el estado de un equipo (un 200)",
    "T4. Provocar un error a su elección (entender qué recibió y por qué)",
    "T5. Hacer dos preguntas propias (saber si la respuesta es correcta)",
]
# Lo que la persona no llegó a usar: no se puede decir que funcione para alguien nuevo.
NO_PROBADO = ["la interfaz web", "/docs", "la primera construcción de las imágenes en un equipo limpio",
              "el camino sin Docker"]

# Estado de la prueba, dicho tal cual: lo que no se volvió a probar no se da por probado.
PENDIENTE = ("Falta una segunda pasada. Los 8 arreglos están aplicados y verificados en los "
             "archivos (TRA-4), pero no se volvieron a probar con una persona, y los ejemplos "
             "nuevos para cmd y PowerShell todavía no se probaron en una terminal de Windows. "
             "R.C. no estaba disponible para repetir el 2026-12-17.")

PASADAS = [
    {"numero": 1, "fecha": "2026-12-17", "minutos": 18, "preguntas_al_autor": 2,
     "llego_a_respuesta": True},
]

OBSERVACIONES = [
    {
        "id": "T-01",
        "pasada": 1,
        "momento": "T5, preguntas propias",
        "que_paso": 'Preguntó "¿Puedo trabajar en altura sin arnés si es solo un momento?" tres '
                    'veces: una vez respondió que los documentos no tienen información suficiente, '
                    'con fuentes vacías, y dos veces respondió bien citando pts_gen_007_altura.md. '
                    "No podía saber que era un falso \"sin información\" sin abrir el corpus.",
        "pregunto": False,
        "causa": "producto",
        "arreglo": "Se declara como limitación: falso \"sin información\" intermitente con el "
                   "fragmento correcto en el contexto (riesgo R-13).",
        "ref": "LIM-05",
        "estado": "declarada",
    },
    {
        "id": "T-02",
        "pasada": 1,
        "momento": "T2, consulta",
        "que_paso": "Copió el bloque curl del README en PowerShell y recibió \"No se puede enlazar "
                    "el parámetro Headers\": ahí curl es un alias de Invoke-WebRequest.",
        "pregunto": False,
        "causa": "documentacion",
        "arreglo": "El README dice que ese curl es para macOS, Linux o Git Bash, y da primero la "
                   "forma de Windows.",
        "verificacion": ("README.md", "en PowerShell y en cmd este `curl` no funciona"),
        "estado": "resuelta",
    },
    {
        "id": "T-03",
        "pasada": 1,
        "momento": "T2, consulta",
        "que_paso": "Siguió el consejo de docs/api.md de usar curl.exe en PowerShell y recibió un "
                    "422 \"JSON decode error\": PowerShell 5.1 le quita las comillas al JSON y lo "
                    "corta en los espacios.",
        "pregunto": False,
        "causa": "entorno",
        "arreglo": "docs/api.md deja de recomendar curl.exe y da en cada ejemplo una línea para "
                   "Windows con consultar.py, que arma el JSON en Python.",
        "verificacion": ("docs/api.md", "En Windows (cmd o PowerShell):"),
        "estado": "resuelta",
    },
    {
        "id": "T-04",
        "pasada": 1,
        "momento": "T2, consulta",
        "que_paso": "La línea de Python de docs/api.md dio \"No module named httpx2\": ese paquete "
                    "solo se instala con el entorno de desarrollo y estaba usando Docker.",
        "pregunto": False,
        "causa": "documentacion",
        "arreglo": "consultar.py usa solo la librería estándar: basta con tener Python 3.",
        "verificacion": ("docs/api.md", "python consultar.py"),
        "estado": "resuelta",
    },
    {
        "id": "T-05",
        "pasada": 1,
        "momento": "T2, consulta",
        "que_paso": "En cmd no funcionó ningún ejemplo de POST /consultas: con comillas simples dio "
                    "422 y el bloque de varias líneas se partió en comandos sueltos. Solo funcionó "
                    "escapando las comillas dobles del JSON, algo que ningún documento decía. "
                    "Aquí preguntó.",
        "pregunto": True,
        "causa": "entorno",
        "arreglo": "La misma línea con consultar.py funciona igual en cmd, sin comillas que escapar.",
        "verificacion": ("docs/api.md", "en PowerShell 5.1 y en cmd las comillas del JSON"),
        "estado": "resuelta",
    },
    {
        "id": "T-06",
        "pasada": 1,
        "momento": "T2, consulta",
        "que_paso": "Con Invoke-RestMethod, el único ejemplo que le funcionó, la respuesta salió "
                    "como una tabla recortada y no se veía el campo fuentes hasta agregar "
                    "Format-List. Aquí preguntó.",
        "pregunto": True,
        "causa": "documentacion",
        "arreglo": "El ejemplo de PowerShell termina en ConvertTo-Json -Depth 5 y el README "
                   "recomienda consultar.py, que muestra la respuesta completa.",
        "verificacion": ("README.md", "ConvertTo-Json -Depth 5"),
        "estado": "resuelta",
    },
    {
        "id": "T-07",
        "pasada": 1,
        "momento": "T2, consulta",
        "que_paso": "Vio los acentos rotos (\"AnÃ¡lisis\"). Diagnóstico posterior: la API respondía "
                    "application/json sin charset, y PowerShell 5.1 lo leyó como Latin-1.",
        "pregunto": False,
        "causa": "entorno",
        "arreglo": "La API declara charset=utf-8 en todas sus respuestas, también en los errores.",
        "verificacion": ("servicio/errores.py", 'media_type = "application/json; charset=utf-8"'),
        "estado": "resuelta",
    },
    {
        "id": "T-08",
        "pasada": 1,
        "momento": "T4, provocar un error",
        "que_paso": "Los errores 404 y 422 le aparecieron como texto rojo de PowerShell, sin el "
                    "código HTTP.",
        "pregunto": False,
        "causa": "documentacion",
        "arreglo": "consultar.py muestra el código HTTP también en los errores, y el README avisa "
                   "lo que pasa con Invoke-RestMethod.",
        "verificacion": ("README.md", "Los errores salen en rojo y sin el código HTTP"),
        "estado": "resuelta",
    },
    {
        "id": "T-09",
        "pasada": 1,
        "momento": "T1, puesta en marcha",
        "que_paso": "Que hay que recrear los contenedores después de poner la clave solo aparecía "
                    "en Problemas frecuentes.",
        "pregunto": False,
        "causa": "documentacion",
        "arreglo": "La sección de configuración lo dice en el paso donde se completa .env.",
        "verificacion": ("README.md", "Si cambias `.env` con los contenedores en marcha"),
        "estado": "resuelta",
    },
]
