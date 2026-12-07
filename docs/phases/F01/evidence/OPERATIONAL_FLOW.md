# Flujo vertical operacional sintético

## Secuencia verificada

1. Keycloak emite access token Client Credentials a un servicio de laboratorio.
2. FastAPI valida firma, issuer, audience y cliente, y resuelve la identidad interna activa.
3. RBAC comprueba alerts:ingest y tipo de actor servicio.
4. PostgreSQL valida organización, fuente registrada y estado activo.
5. La API valida alert.created 1.0 y reclama la clave de idempotencia.
6. Una transacción escribe recibo, sobre original, alerta, caso, outbox/job y auditoría.
7. El worker autosoc_f01_worker reclama y completa el efecto local con ledger idempotente.
8. Un usuario BFF con permiso cases:read consulta el caso procesado.

El recorrido se ejecutó con Keycloak, FastAPI y PostgreSQL reales. También se probaron rechazos anónimos, bearer humano, audience errónea, otra organización, fuente revocada/no registrada, servicio desactivado y consulta cruzada.

Para CRITICAL, el caso existía antes del worker: original/effective severity CRITICAL, priority P0 y suggested severity vacía. No se requirió IA.

La alerta y la fuente son sintéticas; no acreditan detección Wazuh ni datos de endpoints.

## Trazabilidad

[Resultados sanitizados](F01-B_REAL_RESULTS.json) · [pruebas](F01-B_TEST_RESULTS.xml) · [OpenAPI](F01-B_OPENAPI.json) · [contrato frontend futuro](FRONTEND_API_CONTRACT.md)
