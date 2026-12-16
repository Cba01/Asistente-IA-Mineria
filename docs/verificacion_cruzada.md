# Verificación cruzada del despliegue

Revisor: Sebastian (autorrevisión)
Repositorio revisado: Asistente-IA-Mineria (rama main, commit 3aaf5ac)
Fecha: 2026-12-15
Se siguió únicamente: README.md

Autorrevisión diferida (último recurso del Bloque 38, por no contar con un compañero con Docker), hecha dos días después de la entrega: imágenes de la composición eliminadas antes de empezar (`docker compose down --rmi all`) y clon nuevo desde GitHub en otra carpeta, siguiendo las secciones Configuración, Cómo arrancar, Cómo comprobar que funciona y Cómo detener sin abrir el código.

## Resultado por criterio

- VC-1 (clon limpio): PASA - con las imágenes anteriores eliminadas, docker compose up -d --build construyó las dos imágenes desde cero en el clon nuevo de GitHub y levantó la solución sin copiar nada de la copia de trabajo.
- VC-2 (configuración documentada): PASA - .env.example lista GEMINI_API_KEY, GEMINI_MODEL y ENTORNO, y la sección Configuración del README dice cuál es secreto, de dónde sale cada valor y qué pasa si falta; se creó el .env copiando la plantilla.
- VC-3 (arranque con un comando): PASA - docker compose up -d --build levantó api e interfaz, con la interfaz esperando a que la API estuviera sana.
- VC-4 (servicios sanos y alcanzables): PASA - docker compose ps mostró api e interfaz en healthy, publicados en los puertos 8000 y 8080 que documenta el README.
- VC-5 (comportamiento verificable): PASA - en el clon, la interfaz en http://127.0.0.1:8080 respondió la pregunta de ejemplo del rodillo con citas y la fuente pts_mec_014_correas.md. La tabla completa de casos se ejecutó con verificar_stack.py el 2026-12-13 en la copia de trabajo (7 de 7, 18 de 18 casos con Gemini real), con el mismo código del commit revisado.
- VC-6 (sin secretos y apagado limpio): PASA - docker compose down no dejó contenedores del proyecto; buscar_secretos.py sobre el repositorio en el commit revisado da 5 de 5 (SEC-1 a SEC-4 sobre los archivos y git), y .env no está versionado.

## Hallazgos

- Hallazgo 1 (VC-1): al ejecutar python verificar_entrega.py en el clon limpio (2026-12-16), ENT-4 falló con "el README cita archivos que no existen: ['logs/rag.jsonl']". El README nombra el log, que se genera al usar el servicio y está en .gitignore, así que no existe en un clon; en la copia de trabajo sí existía y la comprobación pasaba.
  Decisión: aceptado - verificar_entrega.py ya no exige que existan los archivos que git ignora (generados al configurar o usar el servicio, como .env y logs/rag.jsonl); se volvió a ejecutar en el repositorio actualizado.
