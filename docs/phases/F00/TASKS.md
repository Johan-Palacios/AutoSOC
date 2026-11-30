# Tareas de F00

| ID | Actividad | Dependencia | Entregable |
|---|---|---|---|
| .01 | Diagnóstico de Windows y WSL | Directorio de trabajo | HARDWARE_REPORT, ENVIRONMENT_REPORT |
| .02 | Docker y Compose | .01 | DOCKER_VALIDATION |
| .03 | Selección, licencias, compatibilidad | .01 | Tres matrices |
| .04 | Manager, Indexer, Dashboard | .02, .03 | WAZUH_VALIDATION |
| .05 | Agentes Windows y Linux | .04, VMs VMware | ENDPOINT_VALIDATION |
| .06 | Conector Python | .04 | WAZUH_CONNECTOR_VALIDATION |
| .07 | PostgreSQL y cola durable | .02, .03 | POSTGRESQL_VALIDATION, QUEUE_VALIDATION |
| .08 | Ollama local | .02, .03 | OLLAMA_VALIDATION |
| .09 | Benchmark SOC | .08 | AI_BENCHMARK, MODEL_COMPARISON |
| .10 | Telegram | HTTPS, destino autorizado | TELEGRAM_VALIDATION |
| .11 | Flujo integral | .05–.10 | END_TO_END_VALIDATION |
| .12 | Resiliencia A–G | .07–.11 | RESILIENCE_REPORT |
| .13 | Red de laboratorio | .01, .04 | NETWORK_FEASIBILITY |
| .14 | Capacidad y TCO | .01, .02, mediciones | CAPACITY_PLANNING, FEASIBILITY_REPORT |
| .15 | Decisiones y contratos | Evidencia disponible | ADR, DSS v0.2.0 |
| .16 | Modelo de amenazas | Arquitectura y pruebas | THREAT_MODEL, RISK_REGISTER |
| .17 | Cierre | .01–.16 | ACCEPTANCE, CLOSURE_REPORT |

[Estado de cada tarea](STATUS.md) · [Evidencia](evidence/)
