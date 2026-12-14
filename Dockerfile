# Imagen del Asistente IA de Seguridad Minera (U3.3, Bloque 37).
#
# Construir:  docker build -t asistente-minero:0.3 .
# Ejecutar:   docker run -d --name asistente -p 8000:8000 asistente-minero:0.3
#
# La clave de Gemini NO va aquí (ni con ENV ni con ARG): se entrega al arrancar el
# contenedor. Sin clave el servicio arranca igual y responde /salud, /docs, /equipos y
# /trabajadores; solo POST /consultas necesita la clave.

# Misma versión de Python que el entorno local (3.13), con etiqueta fija.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 1) Librerías primero: esta capa se reutiliza mientras requirements.txt no cambie.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) El código y los datos que el servicio necesita para ejecutarse, y solo eso.
#    servicio/ es la API; src/ el flujo RAG del Módulo 2; prompts/ la versión aprobada;
#    corpus/ los documentos, para indexar si el índice llega vacío.
COPY servicio/ servicio/
COPY src/ src/
COPY prompts/ prompts/
COPY corpus/ corpus/

# 3) Usuario sin privilegios. logs/ y vectorstore/ son las dos carpetas donde el servicio
#    escribe, así que se crean de antemano con ese usuario como dueño.
RUN useradd --create-home --uid 10001 app \
    && mkdir -p logs vectorstore \
    && chown app:app logs vectorstore
USER app

EXPOSE 8000

# start-period: importar LangChain y Chroma toma unos segundos al arrancar.
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud')"

CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
