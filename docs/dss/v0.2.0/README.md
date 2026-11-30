# AutoSOC · Revisión DSS v0.2.0

Fecha 2026-11-28. Revisión candidata a partir de F00. El [DSS v0.1.0](../v0.1.0/AutoSOC_DSS/README.md) conserva los volúmenes, requisitos y contratos base. Esta revisión sustituye las decisiones y supuestos afectados indicados abajo. Los demás requisitos conservan el texto y el identificador de la línea base.

| Volumen | Revisión v0.2.0 |
|---|---|
| V00/V03 | Ubuntu 24.04 LTS para los ensayos y Docker Compose. Docker Desktop WSL 2 para F00 y Docker Engine sobre Linux nativo como destino. Validar recursos efectivos y disco físico, certificados y salud. |
| V02 | Monolito modular Python con workers independientes. PostgreSQL es fuente de casos con límites claros para extracción. Puertos de dominio detallados en [contratos de arquitectura](ARCHITECTURE_BOUNDARIES.md). |
| V04 | Server API para salud, agentes y grupos. Indexer API para consultar alertas con filtros, paginación y referencia. Antes de F03 se decidirá la vía primaria de integración tras medir cursor y spool. VMware continúa pendiente. |
| V05 | Ollama local por CPU verificado en laboratorio. Usar resultados del benchmark para decidir promoción. Conservar triage opcional, contexto inicial 4096, concurrencia 1 y validación de referencias. |
| V06/V07 | Guardar el caso y encolar aviso e IA en la transacción del caso. Separar jobs y reintentos. Telegram queda sujeto a envío real autorizado y el evento original se conserva ante caída del canal. |
| V08 | El sobre de eventos sigue siendo el de v0.1.0. El esquema de triage de diez campos es experimental y su promoción requiere un ADR de versión. |
| V10 | Aplicar desde F01 controles de identidad, secretos, TLS, denegación por defecto, auditoría y separación de IA. |
| V11/V15 | Dimensionar usando tasas medidas, retención, concurrencia y reserva del host. La capacidad de F00 describe el laboratorio. Linux nativo, separación de servicios y perfiles distribuidos mantienen su ruta de piloto. |
| V13/V14 | Aplicar la puerta de aceptación de F00 con evidencia exacta y bloqueos. F01 se autoriza por separado. |

[Estado](../../phases/F00/STATUS.md) · [Aceptación](../../phases/F00/ACCEPTANCE.md) · [Cierre](../../phases/F00/CLOSURE_REPORT.md) · [Trazabilidad](F00-trazabilidad.csv) · [Amenazas](../../security/THREAT_MODEL.md) · [Matriz de tecnologías](../../phases/F00/TECHNOLOGY_MATRIX.md) · [Licencias](../../phases/F00/LICENSE_MATRIX.md) · [Capacidad](../../phases/F00/CAPACITY_PLANNING.md)

[ADR-011](../../adr/ADR-011-wazuh-alert-ingestion.md) · [ADR-012](../../adr/ADR-012-durable-queue-and-case-order.md) · [ADR-013](../../adr/ADR-013-experimental-triage-contract.md)
