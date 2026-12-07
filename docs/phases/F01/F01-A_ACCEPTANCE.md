# Aceptación integral F01-A

Consolidada el 2026-12-05; cierre formal aprobado por el mantenedor el 2026-12-06. **F01-A COMPLETED — GO técnico dentro del alcance validado.** Se conservan los 15 identificadores originales. Los 74 criterios A.1–A.4 y los 15 A5 son comprobaciones complementarias, no reemplazos.

| ID original | Criterio | Método y resultado observado | Estado | Complementarios | Limitación |
|---|---|---|---|---|---|
| F01-A-001 | Proveedor seleccionado y justificado | ADR-014 y ADR-018; proveedor único, licencia y MFA | PASSED | A1-002, A1-010, A1-011 | Keycloak de laboratorio; H2/start-dev |
| F01-A-002 | Integración OIDC real | Keycloak HTTPS → PKCE → BFF → API; A1 6/6 y A2 18/18 | PASSED | A1-003, A1-005, A1-006, A2-008 | Harness HTTP, sin frontend |
| F01-A-003 | Validación criptográfica y semántica | Firma RS256, issuer/audience/exp/algoritmo y perfiles; JWKS/rotación simulados y tokens reales | PASSED | A1-008, A1-009, A2-004 | Rotación de claves del verificador simulada; no se afirma rotación real del IdP |
| F01-A-004 | Bootstrap seguro e idempotente | CLI restringido, aprobación local, transacción, replay y concurrencia PostgreSQL | PASSED | A2-005, A2-006, A2-007, A4-008 | Autoridad OS local separada de RBAC empresarial |
| F01-A-005 | Sesiones verificadas | Expiración, logout/CSRF, revocación, cuenta desactivada y reinicios reales | PASSED | A2-008, A2-009, A2-010, A2-011 | Logout local no revoca todos los JWT ni SSO del proveedor |
| F01-A-006 | Servicios limitados | Client Credentials y registro local/ámbito; administración y sesión humana rechazadas | PASSED | A2-012, A2-013, A2-014, A3-014, A4-020 | Integraciones futuras no implementadas |
| F01-A-007 | Matriz RBAC conectada a API | 18 operaciones con dependencia central y permisos desde PostgreSQL; revocación sin fallback | PASSED | A3-004, A3-005, A3-006, A3-007, A3-011 | Aprovisionar/desactivar humanos se realiza por CLI local; no CRUD empresarial HTTP |
| F01-A-008 | Autorización por recurso | Casos propios, listados, filtros y cursores vinculados al ámbito | PASSED | A3-008, A3-010 | Sin RLS ni certificación multi-tenant |
| F01-A-009 | Rechazo entre organizaciones | Dos organizaciones reales de fixture; IDs y rutas ajenas 404 | PASSED | A3-009, A3-012, A3-014 | Ámbito inicial, no aislamiento empresarial validado |
| F01-A-010 | Roles PostgreSQL mínimos | Owner NOLOGIN; API/worker/bootstrap/migrator independientes; SQL real y defaults privados | PASSED | A4-004, A4-005, A4-006, A4-007, A4-009, A4-010, A4-011, A4-012 | DBA y migrator son frontera de confianza |
| F01-A-011 | Auditoría protegida | Append autorizado, mutaciones/DDL/escalamiento rechazados y rollback sin auditoría | PASSED | A4-013, A4-014, A4-015, A4-016, A4-017, A4-019 | No WORM ni inmutabilidad absoluta |
| F01-A-012 | Configuración y secretos | MFA humano obligatorio, TLS OIDC, archivos privados, errores sanitizados y Gitleaks | PASSED | A1-010, A2-016, A4-023 | TLS PostgreSQL productivo corresponde a F02; análisis OS Scout BLOCKED |
| F01-A-013 | Pruebas negativas | JWT/CSRF/replay/OTP, servicios, recursos, privilegios y fallos reales | PASSED | A1-007, A1-008, A3-012, A4-017 | No auditoría ASVS exhaustiva |
| F01-A-014 | Regresión existente | 230 PASSED; 214 anteriores, 13 regresiones de errores y 3 nuevas pruebas HTTP de seguridad; cero fallos y omisiones | PASSED | A4-001 | CI remoto no ejecutado |
| F01-A-015 | Documentación y evidencias | 74 criterios conservados, 15 originales y 15 A5 trazados; hallazgos y riesgos explícitos | PASSED | A1-012, A2-017, A3-020, A4-025 | Cierre formal corresponde al mantenedor |

Evidencias actuales: [JUnit](evidence/F01-A5_TEST_RESULTS.xml), [integración real](evidence/F01-A5_REAL_RESULTS.json), [roles PostgreSQL](evidence/F01-A5_PRIVILEGES.json), [trazabilidad de 74 criterios](evidence/F01-A_TRACEABILITY.json), [hallazgos](evidence/SECURITY_FINDINGS.json) y [aceptación A5](F01-A5_ACCEPTANCE.md).

GO se limita al bloque de identidad y seguridad de aplicación ejecutado. No certifica ASVS completo, aislamiento multi-tenant, operación productiva, retención definitiva ni vulnerabilidades OS de las imágenes. El análisis Scout bloqueado se registra expresamente. F01 general permanece IN_PROGRESS.
