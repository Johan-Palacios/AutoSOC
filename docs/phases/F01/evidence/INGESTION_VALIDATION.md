# Validación de ingesta F01-B

## Contrato

La API expone POST /api/v1/events con el sobre canónico de V06 y la variante alert.created, schema_version 1.0. Pydantic valida campos extra, UUID, enumeraciones, fechas con zona, longitudes, referencias y prioridad. El cuerpo se limita a 64 KiB. El fixture está en infrastructure/f01/fixtures/alert_created_v1.json.

El sobre original serializado queda en security_alerts.source_event. occurred_at y received_at de la fuente permanecen en él. ingest_receipts.server_received_at registra por separado la hora de recepción asignada por PostgreSQL. La identidad interna del servicio determina la organización; una contradicción se rechaza.

## Autenticación y respuesta

Se exige access token OIDC Bearer de cliente de servicio, identidad interna activa, permiso local alerts:ingest y registro activo de fuente para la organización y tipo de fuente. Una identidad humana BFF no puede usar esta ruta.

HTTP 202 se devuelve después del commit de recibo, alerta, caso, outbox, job y auditoría. Replay idéntico retorna el mismo recurso con Idempotent-Replay: true. Reutilizar clave con contenido distinto devuelve 409.

## Recorrido real

Keycloak emitió el token Client Credentials y la ruta respondió 202. Replay idéntico: 202; replay conflictivo: 409. Anónimo, bearer humano y audience errónea: 401. Organización cruzada: 404. Fuente no autorizada/revocada: 403. Servicio desactivado: 401.

El worker restringido procesó el caso; la consulta BFF autorizada dio 200 y otra organización recibió 404. Resultados: [F01-B_REAL_RESULTS.json](F01-B_REAL_RESULTS.json). Contrato: [F01-B_OPENAPI.json](F01-B_OPENAPI.json). No se guardaron tokens en la evidencia.

## Errores y límites

Los errores operacionales usan application/problem+json sin detalles de credenciales o base de datos. Se documentan estados 401, 403, 404, 409, 413, 422, 429 y 503. El limitador es en memoria por proceso y requiere estado compartido antes de ejecutar varias réplicas.

Esta ruta procesa sólo alertas sintéticas; no es ingesta Wazuh productiva.
