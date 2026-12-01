# Validación de identidades de servicio · F01-A.2

Fecha: 2026-11-30. Resultado: **PASSED**, con Client Credentials de Keycloak real.

| Comprobación real | Observado |
|---|---|
| Token válido, servicio sin registro local | 401 en /auth/context |
| Registro local CLI con token verificado | Persistido y auditado |
| Servicio registrado y activo | 200, ámbito local esperado |
| Permisos iniciales | Sólo alerts:ingest, role null |
| Token de servicio intentando usar sesión humana sin cookie | 401 |
| Token de servicio presentado a bootstrap humano | Rechazado y auditado |
| Servicio desactivado conservando token válido | 401 |
| Token real del cliente de audiencia incorrecta | 401 |

[Resultados](F01-A2_REAL_RESULTS.json) · [Harness real](../../../../infrastructure/f01/oidc/verify_sessions.py).

La resolución exige issuer, subject y client_id obtenidos del access token verificado; no toma el ámbito ni permisos de headers externos. La organización y permisos proceden de ServiceIdentity. Un registro legacy sin client_id no queda habilitado por esta migración.

[Pruebas PostgreSQL](../../../../apps/api/tests/test_identity_postgres.py) verifican separación humano/servicio, cliente distinto, registro repetido sin cambio silencioso de ámbito, estado desactivado y rechazo de permisos users:manage, roles:manage y settings:manage. La prueba HTTP de contexto firma JWT RSA contra JWKS simulado y conserva la verificación criptográfica y la consulta PostgreSQL real.

El CLI admite únicamente status:read, alerts:ingest y cases:read como permisos preparados para servicios. No se implementan todavía endpoints de ingesta ni RBAC por recurso; entregar un contexto interno no concede acciones de fases posteriores. El endpoint /auth/me conserva su contrato de identidad externa y no certifica reconocimiento local.

No se guardan secretos del cliente en ServiceIdentity. Los secretos de los clientes del laboratorio permanecen en su runtime privado fuera de Git. No se implementaron Wazuh, Ollama ni Telegram.
