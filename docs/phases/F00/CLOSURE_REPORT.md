# AutoSOC · Informe de cierre técnico F00

**Veredicto: CONDITIONAL GO, sujeto a aprobación.** Evidencia del 28 de noviembre de 2026. AutoSOC puede construirse y validarse por etapas con el equipo disponible. El laboratorio demostró detección Wazuh, caso durable, auditoría, inferencia local y aviso simulado. La aceptación de F00 queda incompleta con **17 criterios satisfechos y 3 bloqueados**.

## Estado inicial y trabajo realizado

El directorio de trabajo tenía Git inicializado en `master`, sin archivos ni commits. Se creó la rama local `feature/f00-technical-validation`, se importó el DSS v0.1.0 y se contrastaron sus volúmenes, contratos, diagramas y matriz. Se instrumentaron los ensayos y se preparó un proyecto Compose aislado con servicios y volúmenes propios. Se registraron factibilidad de red, tres matrices tecnológicas, riesgos y cambios de diseño. [Plan](PLAN.md) · [Actividades](TASKS.md) · [Estado](STATUS.md)

## Hardware, versiones y pruebas

- Windows 11 Home con Ryzen 7 5800HS y 39,4 GiB de RAM física visible. Ubuntu 24.04.5 en WSL 2.7.14, 19 GiB y systemd. Docker Desktop 29.9.2 con Compose 5.6.1. El disco físico de Windows es el límite del VHDX. [Hardware](evidence/HARDWARE_REPORT.md) · [Entorno](evidence/ENVIRONMENT_REPORT.md) · [Docker](evidence/DOCKER_VALIDATION.md)
- Wazuh 4.14.11 validado en Manager, Indexer y Dashboard, con TLS, sesión autenticada, roles de lectura y recuperación. La alerta benigna 100101 llegó desde el Manager al Indexer y al conector con referencia y replay. [Wazuh](evidence/WAZUH_VALIDATION.md) · [Conector](evidence/WAZUH_CONNECTOR_VALIDATION.md)
- PostgreSQL 17.12, cuatro workers de prueba, bloqueo de filas, leases, reintentos y deduplicación. El caso y su auditoría sobrevivieron a reinicio del servicio. Pasaron 11 pruebas automatizadas en la suite de integración. [PostgreSQL](evidence/POSTGRESQL_VALIDATION.md) · [Cola](evidence/QUEUE_VALIDATION.md) · [Resiliencia](evidence/RESILIENCE_REPORT.md)
- Ollama 0.40.4 en CPU, con Qwen3 4B Instruct y 1.7B Q4_K_M. Ambos entregaron JSON válido en 10/10 casos comparables. Ninguno recuperó la severidad de la única alerta crítica. La mediana total de respuesta fue 53,53 s para 4B y 20,69 s para 1.7B. El benchmark de CPU y plantillas debe ampliarse antes de promover un modelo. [Ollama](evidence/OLLAMA_VALIDATION.md) · [Benchmark](evidence/AI_BENCHMARK.md)
- Un recorrido real de laboratorio produjo caso, análisis estructurado y aviso simulado con una misma correlación. El caso se guardó antes del análisis. [Recorrido integral](evidence/END_TO_END_VALIDATION.md)

## Rendimiento, incidencias y riesgos

La pila llegó a ejecutar los cinco servicios simultáneamente, y Ollama 4B usó hasta unos 6,16 GiB en las muestras. La cola de Wazuh llegó a 10 712 MiB de almacenamiento. La latencia del PoC PostgreSQL fue variable entre arranque y régimen estable. Falta confirmar capacidad sostenida y SLO en Linux nativo.

El daemon Docker estaba detenido al inicio. Se inició Docker Desktop y se fijaron los artefactos por digest. Se corrigió el montaje de la clave TLS del Manager, se emitieron certificados compatibles con validación X.509 estricta y se ajustó el timeout de operaciones RBAC dentro del contenedor. Se mantuvo CA verificada y aislamiento de red. Los principales riesgos pendientes son espacio físico, VMs de laboratorio, el canal externo, carga y semántica de modelos. [Factibilidad](FEASIBILITY_REPORT.md) · [Capacidad y TCO](CAPACITY_PLANNING.md) · [Red](NETWORK_FEASIBILITY.md) · [Riesgos](RISK_REGISTER.md)

## Decisiones, DSS y aceptación

El diseño conserva Wazuh como autoridad de detección, PostgreSQL como estado y cola inicial, y Ollama como análisis opcional. La consulta de Indexer de F00 complementa la arquitectura de integración y spool a contrastar en F03. Se formalizaron ocho fronteras para separar workers, inferencia, persistencia, mensajería y sedes según mediciones. [Decisiones y revisión DSS v0.2.0](../../dss/v0.2.0/README.md) · [Modelo de amenazas](../../security/THREAT_MODEL.md)

| Bloqueo | Para cerrar |
|---|---|
| CA-F00-006 | Incorporar y validar agentes reales Windows y Linux en las VMs VMware autorizadas. |
| CA-F00-013 | Enviar una notificación ficticia a un bot y chat expresamente autorizados. |
| CA-F00-014 | Repetir el recorrido integral desde ambos endpoints hasta una notificación autorizada. |

Para F01, una decisión de avance debe aprobar las excepciones con responsables. La base técnica para revisar es el monolito modular, los contratos, identidad y RBAC, secretos y TLS, pruebas negativas y auditoría. La detección y el caso de Lite deben conservar funcionamiento con IA y Telegram desactivados. [Aceptación completa](ACCEPTANCE.md) · [Trazabilidad](../../dss/v0.2.0/F00-trazabilidad.csv)

## Inventario entregado

- `docs/phases/F00/` y `evidence/`: plan, matrices, resultados, riesgo, arquitectura, estado y aceptación.
- `docs/dss/`: línea base preservada y revisión v0.2.0 por volumen con trazabilidad.
- `docs/adr/` y `docs/security/`: decisiones justificadas y modelo de amenazas.
- `experiments/f00/`: Compose, imágenes fijadas, conector, cola, adaptadores, benchmark, fixtures, suite de integración y runbook.
- `scripts/diagnostics/`: diagnósticos Windows y WSL. `README.md` enlaza los entregables y `.gitignore` excluye el runtime y secretos.

La factibilidad de laboratorio se considera demostrada. El cierre completo sigue condicionado a las tres comprobaciones pendientes. El trabajo queda disponible en la rama local para revisión.

Se detuvieron los cinco contenedores del proyecto al finalizar para limitar el uso de memoria y disco. Los volúmenes del laboratorio permanecen disponibles. Manager y Dashboard terminaron con código 137 durante esa detención. El reinicio y recuperación probados se registran en la evidencia de Wazuh. Para pausas posteriores el runbook indica dar más tiempo a los servicios para detenerse.
