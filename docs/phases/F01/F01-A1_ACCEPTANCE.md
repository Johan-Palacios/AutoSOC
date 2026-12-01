# Aceptación F01-A.1

Fecha 2026-11-30. **GO para F01-A.1**, 12/12 criterios satisfechos. F01-A y F01 permanecen IN_PROGRESS.

| ID | Criterio | Estado | Método | Resultado observado |
|---|---|---|---|---|
| A1-001 | 23 pruebas anteriores conservadas | PASSED | Regresión con PostgreSQL | 23/23 anteriores y 43/43 totales satisfactorias |
| A1-002 | Proveedor real operativo | PASSED | Compose, health y discovery HTTPS | Keycloak 26.8.2 healthy con realm persistido |
| A1-003 | Verificador conectado a FastAPI | PASSED | Dependencia bearer HTTP | /auth/me invoca el verificador compartido |
| A1-004 | Endpoint protegido disponible | PASSED | HTTP real y pruebas HTTP | 200 solo con credencial válida, respuesta sanitizada |
| A1-005 | Token de servicio real aceptado | PASSED | Client Credentials → HTTPS FastAPI | 200, identity_type service |
| A1-006 | Token humano real aceptado | PASSED | Authorization Code con PKCE S256 | 200, identity_type human, harness HTTP |
| A1-007 | Solicitudes anónimas rechazadas | PASSED | HTTP real y pruebas HTTP | 401 y WWW-Authenticate Bearer |
| A1-008 | Tokens inválidos rechazados | PASSED | HTTP real y JWT de prueba | 401 para firma alterada, vencimiento, issuer, algoritmo e ID token |
| A1-009 | Audiencia incorrecta rechazada | PASSED | Token real de cliente negativo | 401 con cliente permitido y audiencia diferente |
| A1-010 | Configuración y secretos protegidos | PASSED | Validación de Settings y runtime privado | HTTPS, CA, clientes disjuntos y secretos fuera de Git |
| A1-011 | Despliegue reproducible | PASSED | Generador y scripts documentados | Imagen por digest, volumen propio, runbook y generador sin sobrescritura |
| A1-012 | Evidencia real registrada | PASSED | Recorrido reproducido dos veces | Seis escenarios HTTP reales satisfactorios |

Evidencia común [OIDC_INTEGRATION](evidence/OIDC_INTEGRATION.md), [pruebas HTTP](../../../apps/api/tests/test_auth_http.py), [verificación real](../../../infrastructure/f01/oidc/verify.py) y [runbook](../../../infrastructure/f01/oidc/README.md).

La regresión inicial registró 23 PASSED. La última regresión registró **43 PASSED, 0 FAILED y 0 SKIPPED** en 6,25 segundos. Incluye siete pruebas PostgreSQL, nueve pruebas unitarias del verificador previas, siete pruebas anteriores de dominio/salud, dieciséis pruebas HTTP/configuración nuevas y cuatro pruebas nuevas de discovery/JWKS. La integración contra Keycloak se ejecutó por separado con seis escenarios, todos satisfactorios. No hay criterios bloqueados en este bloque.

El recorrido humano utilizó un user-agent HTTP de laboratorio. No se validó una interfaz gráfica ni se implementaron sesiones AutoSOC. El laboratorio tiene H2 y modo de desarrollo con TLS. La configuración y operación de producción, la revocación local, RBAC y bootstrap conservan sus requisitos posteriores. La autenticación por sí sola no concede permisos de dominio.
