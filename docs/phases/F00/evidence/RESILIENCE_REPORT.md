# Resiliencia del laboratorio F00

Fecha 2026-11-28. Pruebas limitadas a los recursos creados para F00.

| Escenario | Ensayo y evidencia | Resultado |
|---|---|---|
| A · Ollama ausente | Ollama en estado `exited`. Un segundo evento de Wazuh produjo caso y notificación simulada. El trabajo de análisis quedó `pending` con `network_unavailable`. | PASSED para el flujo degradado ensayado. |
| B · Telegram ausente | HTTP 503 y 429 con espera de 7 s mediante simulador. La alerta permanece y el aviso sigue reintentable. | PASSED con simulador. |
| C · Worker interrumpido | Reclamación con lease corto sin cerrar la tarea. Otro worker la recobra y el token anterior queda invalidado. | PASSED en PostgreSQL real. |
| D · PostgreSQL reiniciado | El servicio se reinició y se comprobó persistencia del caso CRITICAL, auditoría y replay idempotente. | PASSED para reinicio. |
| E · Respuesta inválida | El adaptador rechazó JSON inválido y el segundo rechazo dejó el análisis en error sin perder la alerta. | PASSED con simulador de Ollama. |
| F · Registro no confiable | Entrada de prueba marcada como evidencia y generación sin herramientas. El esquema rechaza campos operativos ajenos y citas inválidas. | PASSED para aislamiento del adaptador. Calidad del modelo se documenta en el benchmark. |
| G · Recursos limitados | Contenedor aislado de 32 MiB intentó asignar 64 MiB y terminó con 137. El PostgreSQL de F00 siguió saludable. | PASSED para el control Docker. |

El caso degradado conservó la correlación `15948d43-6ee6-5c12-a8df-da6545f19cdc` desde la detección hasta el recibo simulado 42. Pasaron creación del caso y notificación, y se auditó `analyze_pending`.

Detalles en [cola](QUEUE_VALIDATION.md), [PostgreSQL](POSTGRESQL_VALIDATION.md), [Docker](DOCKER_VALIDATION.md) y [benchmark](AI_BENCHMARK.md).
