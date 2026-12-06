# Aceptación F01-A.5

Fecha: 2026-12-05. **GO técnico, 15/15 criterios PASSED.** Alcance: identidad y seguridad de aplicación de F01-A. No constituye preparación productiva ni cierre de F01.

| ID | Comprobación | Método | Resultado observado | Estado | Evidencia | Limitación |
|---|---|---|---|---|---|---|
| A5-001 | Regresión completa | Pytest con PostgreSQL descartable y roles operativos | 227 PASSED, 0 FAILED, 0 SKIPPED; 289,138 s | PASSED | [Registro](evidence/F01-A5_TEST_RESULTS.xml) | Ejecución local; no CI remoto |
| A5-002 | Recorridos reales A.1–A.4 | Harness existentes, MFA y PostgreSQL real | A1 6/6, A2 18/18, A3 20/20; A4 API/worker y SQL restringidos | PASSED | [Registro](evidence/F01-A5_REAL_RESULTS.json) | A3/A4/A5 comparten una ejecución integrada; no se contabiliza como ejecuciones independientes |
| A5-003 | OIDC y BFF | PKCE, MFA, sesiones y JWT positivos/negativos | OTP ausente/incorrecto/reutilizado rechazado; OTP válido aceptado | PASSED | [Registro](evidence/F01-A5_REAL_RESULTS.json) | JWT/SSO del proveedor y sesión local tienen revocaciones distintas |
| A5-004 | RBAC y organizaciones | Dos organizaciones, servicios y recursos reales | Acceso propio 200; sin permiso 403; ámbito ajeno 404 | PASSED | [Registro](evidence/F01-A5_REAL_RESULTS.json) | Sin multi-tenancy empresarial |
| A5-005 | Revocación y último administrador | Cookie existente, pruebas HTTP y concurrencia PostgreSQL | Permiso revocado conserva sesión y deniega recurso; último administrador protegido | PASSED | [Registro](evidence/F01-A5_TEST_RESULTS.xml) | Administración de usuarios también dispone de CLI local restringido |
| A5-006 | Inventario integral de rutas | Dependencias reales y OpenAPI | 26 operaciones API, 34 método/ruta con documentación; 18 protegidas, cero sin clasificar | PASSED | [Registro](evidence/F01-A5_ROUTE_INVENTORY.json) | Documentación pública del laboratorio clasificada expresamente |
| A5-007 | Seguridad PostgreSQL | Logins reales, SQL positivo/negativo, migraciones/defaults | Identidades separadas, ausencia de escalamiento y objetos futuros privados | PASSED | [Registro](evidence/F01-A5_PRIVILEGES.json) | DBA/owner permanecen privilegiados |
| A5-008 | Auditoría y atomicidad | ACL, ON CONFLICT, transacciones y fallo de INSERT | Mutaciones rechazadas; sin éxito ni cambio de rol al fallar auditoría | PASSED | [Registro](evidence/F01-A5_TEST_RESULTS.xml) | No auditoría durable garantizada durante caída total PG |
| A5-009 | Pruebas adversariales | JWT/CSRF/replay/OTP/escalamiento y privilegios | Negativos satisfechos; sin rebajar las aserciones anteriores | PASSED | [Registro](evidence/F01-A5_REAL_RESULTS.json) | No pentest productivo completo |
| A5-010 | Comportamiento ante fallos | Parada real PG/Keycloak, reinicio API y credencial incorrecta | 503 correlacionado; liveness 200; sesión local recuperada y sin fallback | PASSED | [Registro](evidence/F01-A5_REAL_RESULTS.json) | Una sesión local válida no exige IdP online en cada petición |
| A5-011 | Secretos y dependencias | Gitleaks candidatos/historial, pip-audit y dos instalaciones limpias | Sin secretos ni CVE Python conocidos; lock y compatibilidad reproducibles | PASSED | [Registro](evidence/F01-A5_REPRODUCIBILITY.json) | Scout de imágenes BLOCKED por login Docker Hub; reporte separado, sin atribuirle aprobación |
| A5-012 | Recorrido integral de seguridad | Keycloak → BFF → identidad → RBAC → recurso → API SQL → auditoría | Operación autorizada y rechazos verificados con roles restringidos | PASSED | [Registro](evidence/F01-A5_REAL_RESULTS.json) | Fixtures sintéticos; sin ingesta HTTP operacional |
| A5-013 | Hallazgos bloqueantes | Reproducción, corrección y regresión | Seis hallazgos resueltos, cero bloqueantes abiertos; intentos fallidos preservados | PASSED | [Registro](evidence/SECURITY_FINDINGS.json) | Análisis suplementario de imágenes continúa bloqueado |
| A5-014 | Limitaciones y excepciones | DSS V10/V14, ADR, riesgos y F00 | TLS productivo trazado a F02; H2/laboratorio y excepciones conservados | PASSED | [Registro](evidence/F01-A5_ENVIRONMENT.json) | F01 sigue IN_PROGRESS; no producción |
| A5-015 | Trazabilidad y aceptación integral | 15 originales, 74 complementarios y 15 A5 | Identificadores conservados, evidencias enlazadas y artefactos históricos intactos | PASSED | [Registro](evidence/F01-A_TRACEABILITY.json) | Aprobación formal del mantenedor |

El análisis suplementario de imágenes con Docker Scout está BLOCKED por falta de sesión Docker Hub; no se presenta como satisfactorio ni se afirma ausencia de vulnerabilidades OS. La verificación A5-011 se sustenta en secretos, dependencias Python y reproducibilidad ejecutadas. El pipeline completo y análisis automatizado de imágenes conservan F01-D.

[Informe](F01-A5_REPORT.md) · [Aceptación original F01-A](F01-A_ACCEPTANCE.md).
