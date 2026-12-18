# Informe del Gate 3

Fecha: 2026-12-18
Modo: con Docker
Huella de la evidencia: 0b1a2b991c0f
Puntaje: 97.1 de 100 (umbral 60)
Nota: 6.8 (escala 1 a 7; 60 puntos dan 4.0)
Resultado: NO APRUEBA (un criterio no compensable falla)

## Criterios

| ID | Criterio | Peso | Puntos | Evidencia |
|----|----------|------|--------|-----------|
| C1 | Problema, requerimientos y arquitectura | 10 | 10.0 | ficha 1/1, decisiones 7/7 |
| C2 | Funcionamiento end-to-end | 25 | 23.0 | frio 5/5, demo 7/8, stack 7/7, ejecucion 4/5 |
| C3 | Integracion IA, orquestacion y RAG | 15 | 15.0 | mitigaciones 20/20, ia 63/63 |
| C4 | Backend FastAPI y Docker | 15 | 15.0 | servicio 9/9, api_md 1/1, dockerfile 7/7, compose 7/7 |
| C5 | QA, pruebas y evaluacion de calidad | 10 | 10.0 | pytest 320/320, matriz 6/6, parciales 5/5 |
| C6 | Seguridad, riesgos y trazabilidad | 10 | 10.0 | riesgos 6/6, secretos 5/5, registro 6/6 |
| C7 | Documentacion tecnica | 5 | 4.6 | readme 8/8, transferencia 5/6 |
| C8 | Demo y defensa tecnica | 10 | 9.6 | guion 9/9, demo 7/8, respaldo 8/8 |

## No compensables

| ID | Criterio | Estado |
|----|----------|--------|
| NC-1 | La solucion se ejecuta de punta a punta en el entorno contenerizado | falla demo, ejecucion |
| NC-2 | El servicio expone endpoints funcionales y validados | cumple |
| NC-3 | La demo se ejecuta en vivo sobre la solucion construida, no sobre material grabado | lo confirma el evaluador |
| NC-4 | Sin credenciales ni datos reales en el repositorio ni en el corpus | cumple |

## Lo que confirma el evaluador

| ID | Que confirma |
|----|--------------|
| NC-3 | Que la demostracion corra en vivo, si hay defensa. |
| NC-4 | Que los datos del corpus sean simulados. |

## Entregables

| Entregable | Archivos |
|------------|----------|
| Codigo y contenedor | Dockerfile, compose.yaml, servicio/main.py |
| README tecnico | README.md |
| Matrices de prueba y riesgo | docs/matriz_pruebas.md, docs/matriz_riesgos.md |
| Demo en vivo | ensayo_demo.py, docs/demo_respaldo.md |
| Presentacion ejecutiva | docs/defensa.md |

## Lo que este informe no demuestra

- Que la presentacion se haya construido: solo se mide el guion.
- Que el tiempo de la demo sea el de una persona real: es una estimacion con 130 palabras por minuto y 8 segundos de teclado por paso.
- Que las respuestas de Gemini digan lo mismo en otra corrida: la demo y el respaldo comparan el estado, las fuentes y los codigos, no la redaccion.
- Que los criterios no compensables sean los definitivos: son la propuesta del curso.
- Lo que solo confirma el evaluador (ver la seccion anterior).
- Lo que viva en los contenedores, si el modo fue sin Docker.
