# Registro de pruebas de la API

Fecha: 2026-12-13
Servicio probado: http://127.0.0.1:8000 (cliente: httpx2, Gemini real en V-01 y V-02)
Resultado: 18 de 18 casos cumplidos

| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |
|---|---|---|---|---|---|
| V-01 | CA-01: pregunta con respuesta en el PTS de correas | POST /consultas {"pregunta": "¿Qué debo hacer antes de c... | 200 | 200 | PASA |
| V-02 | CA-03: pregunta que el corpus no cubre | POST /consultas {"pregunta": "¿Cuántos días de vacacione... | 200 | 200 | PASA |
| V-03 | CA-05: CT-02 con la mantención vencida | GET /equipos/CT-02 | 200 | 200 | PASA |
| V-04 | CA-06: certificaciones de T-1023 | GET /trabajadores/T-1023/certificaciones | 200 | 200 | PASA |
| V-05 | código de equipo en minúscula se normaliza | GET /equipos/ct-02 | 200 | 200 | PASA |
| V-06 | comprobación de salud | GET /salud | 200 | 200 | PASA |
| I-01 | falta el campo pregunta | POST /consultas {} | 422 | 422 | PASA |
| I-02 | CA-02: pregunta vacía | POST /consultas {"pregunta": ""} | 422 | 422 | PASA |
| I-03 | pregunta solo con espacios | POST /consultas {"pregunta": "   "} | 422 | 422 | PASA |
| I-04 | pregunta de 1001 caracteres | POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | pregunta con tipo incorrecto (número) | POST /consultas {"pregunta": 123} | 422 | 422 | PASA |
| I-06 | cuerpo que no es JSON válido | POST /consultas {"pregunta":  | 422 | 422 | PASA |
| I-07 | código de equipo mal formado | GET /equipos/ABC | 422 | 422 | PASA |
| I-08 | CA-07: equipo con buen formato que no existe | GET /equipos/XX-99 | 404 | 404 | PASA |
| I-09 | trabajador con buen formato que no existe | GET /trabajadores/T-9999/certificaciones | 404 | 404 | PASA |
| I-10 | CA-12: GET a una ruta que solo acepta POST | GET /consultas | 405 | 405 | PASA |
| I-11 | DELETE a un equipo (la API es de solo lectura) | DELETE /equipos/CT-02 | 405 | 405 | PASA |
| I-12 | ruta que no existe | GET /ruta-inexistente | 404 | 404 | PASA |
