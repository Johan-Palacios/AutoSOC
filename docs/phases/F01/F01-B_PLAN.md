# F01-B · Plan de implementación operacional

## Objetivo

Entregar la primera ruta operacional de AutoSOC Core para recibir alertas sintéticas autenticadas, conservar el evento, abrir un caso antes de cualquier análisis opcional y completar un efecto durable consultable con autorización.

F01-B reutiliza la identidad OIDC/BFF, RBAC, auditoría y PostgreSQL endurecido de F01-A, además de los contratos y la cola de ADR-011 y ADR-012. El alcance se limita a eventos de laboratorio; no activa Wazuh, Ollama, Telegram, SOAR ni servicios externos de producción.

## Línea base preservada

- Rama de trabajo: main. No se crean commits, push ni merge durante esta intervención.
- F01-A: GO técnico aprobado por el mantenedor. F01 general sigue IN_PROGRESS.
- Regresión inicial: 230 PASSED, 0 FAILED, 0 SKIPPED; JUnit conservado.
- PostgreSQL exclusivo F01, migración 0003 y evidencia histórica de auditoría/jobs antes de B.
- Volúmenes y contenedores F00 no se modifican.
- La adenda de línea base prevalece sobre la cifra histórica de 227 del plan original.

## Diseño implementado

1. Contrato estricto alert.created versión 1.0 derivado del sobre canónico de V06 y fixture sintética versionada.
2. POST /api/v1/events para tokens OIDC Client Credentials de servicios registrados, activos y autorizados para la fuente y organización.
3. Validación de entrada, límite de 64 KiB, rate limit por proceso y errores RFC 9457 sanitizados.
4. Transacción PostgreSQL única para recibo idempotente, alerta original, caso, outbox, job y auditoría.
5. Severidad CRITICAL con prioridad efectiva P0 independientemente de la prioridad de fuente.
6. Worker PostgreSQL restringido con lease, fencing, retry y ledger de efecto local idempotente.
7. Proyecciones de alertas/casos consultables con RBAC y ámbito organizacional.

## Secuencia y verificación

La regresión inicial se ejecutó en una base descartable. La migración 0004 se aplicó en PostgreSQL F01 después de una copia privada y validación de preservación. Las pruebas usan PostgreSQL real en bases/esquemas de ensayo separados. El harness OIDC utiliza Keycloak real, sesiones BFF, identidades persistidas y roles operativos PostgreSQL.

La secuencia, métodos y resultados se registran en [F01-B_ACCEPTANCE.md](F01-B_ACCEPTANCE.md). La implementación y el veredicto están en [F01-B_REPORT.md](F01-B_REPORT.md). El plan solicitado y su adenda se conservan en [source](source/).

## Exclusiones

No se implementa frontend React, ingestión Wazuh, correlación empresarial, inferencia Ollama, notificación Telegram ni SOAR. El efecto verificado es local y no equivale a entrega exactamente una vez a un proveedor externo. No constituye certificación de multi-tenancy, capacidad productiva, HA ni TLS PostgreSQL productivo.

La salida incluye contratos verificables para un futuro cliente web, pero no inicia F01-C.
