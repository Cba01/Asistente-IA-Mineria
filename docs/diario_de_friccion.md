# Diario de fricción

Proyecto seguido: este mismo repositorio, clonado en una carpeta limpia y con el README
reemplazado por uno de seis líneas ("docker compose up" y "Abrir http://localhost:8000/docs").
Recorrido hecho el 2026-12-17 en un entorno Linux con Python 3.13, un entorno virtual nuevo
y sin `.env`, usando solo lo que mostraban el README y la carpeta. Sin Docker: se siguió el
camino de Python, que es el que un README de seis líneas deja sin guía.

Cada fila es un momento en que me detuve, tuve que adivinar o abrí un archivo que el README
no nombraba.

| Nº | Qué pasó | Qué faltaba | Sección |
|----|----------|-------------|---------|
| 1 | La carpeta tiene 45 entradas, 17 de ellas verificar_*.py o registrar_*.py, y tres archivos main.py (el de la raíz es la miniaplicación del Gate 1). No supe cuál era el servicio. | Qué hay en cada carpeta y qué archivo es el servicio. | Estructura |
| 2 | El README solo decía "docker compose up". No supe si necesitaba Docker, qué versión de Python ni qué puertos debían estar libres. | Lo que hay que tener antes de empezar. | Requisitos |
| 3 | Con un entorno nuevo y requirements.txt, pytest dijo "No module named pytest". | Los pasos de instalación. | Instalación |
| 4 | Instalé pytest a mano, sin versión, y las pruebas pasaron. Después vi requirements-dev.txt, que trae pytest con la versión fija: había dos archivos y nada decía cuál usar. | Qué archivo instalar y para qué sirve cada uno. | Instalación |
| 5 | Sin Docker no supe cómo arrancar. El comando (uvicorn servicio.main:app) estaba en la última línea del Dockerfile, no en el main.py de la raíz. | El comando para arrancar sin contenedor. | Cómo arrancar |
| 6 | /salud respondió "modelo": "sin clave" y no supe si era un error o lo normal. | Qué debe verse cuando todo va bien. | Cómo comprobar |
| 7 | El archivo .env.example estaba oculto. Una vez encontrado, explica bien sus tres variables, pero el código lee además GOOGLE_API_KEY, que no aparece en ningún lado. | Cada variable, si es secreto y su valor por omisión. | Configuración |
| 8 | No supe qué enviar a /consultas: con "question" dio 422, y sin la cabecera Content-Type el error hablaba de un "cuerpo" inválido. | Las operaciones y un ejemplo de petición que se pueda copiar. | Descripción |
| 9 | /equipos/CT2 y /trabajadores/1023/certificaciones dieron 422: los formatos CT-00 y T-0000 solo aparecían en el mensaje de error, y los códigos que existen (CT-02, T-1023) solo en src/agente.py. | El formato de cada código y ejemplos que existan. | Descripción |
| 10 | Una consulta bien formada respondió 503 modelo_no_configurado. No sabía que hacía falta una clave de Gemini ni dónde se obtiene. | Que /consultas necesita una clave de Gemini, y que lo demás funciona sin ella. | Requisitos |
| 11 | /trabajadores/T-1023/certificaciones entregó los cursos de un trabajador sin pedir identificación. No supe si era un fallo de seguridad. | Lo que se sabe que no hace y por qué se acepta. | Limitaciones |
| 12 | /docs documenta un 503 en /consultas y nada explica cuándo aparece. Tampoco por qué Gemini flash-lite, por qué Chroma local, ni por qué hay prompts aprobados en prompts/. | Por qué se eligió cada pieza y qué controla cada 503. | Decisiones |
| 13 | Con el puerto 8000 ocupado, uvicorn dijo "Application startup complete" y después "address already in use". | Qué hacer cuando el puerto está ocupado (también si Docker sigue arriba). | Problemas frecuentes |
