# Aceptación F01-A.4

Revalidado: 2026-12-04. Implementación inicial: 2026-12-03. **GO técnico para F01-A.4: 25/25 criterios PASSED.** F01 y F01-A permanecen IN_PROGRESS; no se avanza a A.5/F01-B/F02.

Regresión final: **214 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias. Se conservan las 134 anteriores y se añaden 80 (11 de configuración y 69 PostgreSQL). Resultado real A.1/A.2/A.3: 6/18/20 comprobaciones; escenarios A.4 con API, bootstrap y worker restringidos satisfactorios. No hay criterios BLOCKED ni se utilizó NOT_APPLICABLE para eludir requisitos.

Los 25 criterios se revalidaron mediante PostgreSQL/Keycloak reales y la suite completa. Duración JUnit actual: 120,342 segundos. Las evidencias del 3 de diciembre se conservan en history/2026-12-03; los enlaces de la tabla apuntan a los resultados renovados. [Registro de revalidación](evidence/F01-A4_REVALIDATION.json).

| ID | Criterio | Método | Esperado | Observado | Estado | Evidencia | Limitación |
|---|---|---|---|---|---|---|---|
| A4-001 | Regresión de 134 pruebas | Pytest completo | Conservar casos/aserciones | 214 PASSED; 134 anteriores + 80 nuevas | PASSED | [Registro](evidence/F01-A4_TEST_RESULTS.xml) | Preparación/inspección sigue siendo mantenimiento separado. |
| A4-002 | Regresión real A.1/A.2/A.3 | Keycloak HTTPS y PostgreSQL | 6/18/20 comprobaciones | Todas PASSED con API y CLI restringidos | PASSED | [Registro](evidence/F01-A4_REAL_RESULTS.json) | Harness HTTP sin frontend. |
| A4-003 | Inventario inicial | Catálogos PG y copia previa | Roles, propietarios, ACL, auth y defaults | Superusuario compartido identificado y baseline conservado | PASSED | [Registro](evidence/F01-A4_PRIVILEGE_MATRIX.json) | No se exportan hashes de contraseñas. |
| A4-004 | Propietario separado | pg_class/namespace/database y LOGIN | Owner NOLOGIN; runtime no propietario | autosoc_f01_owner posee objetos; runtime sin propiedad | PASSED | [Registro](evidence/F01-A4_PRIVILEGE_MATRIX.json) | Owner/DBA son frontera de confianza. |
| A4-005 | API restringida | HTTP real y session_user/backend | OIDC/BFF/RBAC/recursos operativos | autosoc_f01_api; casos 200 y asignación válida | PASSED | [Registro](evidence/F01-A4_REAL_RESULTS.json) | Sin nuevo CRUD ni ingesta HTTP. |
| A4-006 | Worker restringido | Proceso real --once | Claim/finish/auditoría | autosoc_f01_worker; dos jobs sintéticos completados | PASSED | [Registro](evidence/F01-A4_REAL_RESULTS.json) | No se arrancó bucle sobre jobs persistentes. |
| A4-007 | Migraciones independientes | Alembic con login migrator | Objetos owner, sin superusuario | session_user migrator; SET LOCAL ROLE owner; drift vacío | PASSED | [Registro](evidence/F01-A4_DATABASE_RESULTS.json) | Privilegio DDL es administrativo deliberado. |
| A4-008 | Bootstrap delimitado | CLI/token y SQL directo | Aprovisionamiento sin DDL | bootstrap propio; sin lectura histórica ni DDL | PASSED | [Registro](evidence/F01-A4_DATABASE_RESULTS.json) | Autoridad local OS explícita. |
| A4-009 | Sin atributos admin runtime | Flags y SQL ejecutado | Sin SUPER/CREATEROLE/CREATEDB/REPL/BYPASS | Flags ausentes y operaciones rechazadas | PASSED | [Registro](evidence/F01-A4_PRIVILEGE_MATRIX.json) | Superusuario anterior se conserva para recuperación. |
| A4-010 | SET ROLE/herencia denegados | Conexiones API/worker | No asumir owner/migrator/super | 42501 y sin membresías runtime | PASSED | [Registro](evidence/F01-A4_DATABASE_RESULTS.json) | Migrator sí puede asumir owner por diseño. |
| A4-011 | Esquema/search_path | ACL y CREATE real | Sin esquemas escribibles ni $user | public confiable; pg_catalog implícito; CREATE denegado | PASSED | [Registro](evidence/DATABASE_PERMISSIONS.md) | No RLS empresarial. |
| A4-012 | Defaults seguros | Nuevos objetos descartables | Sin grants automáticos | Tabla/secuencia/función privadas; procedimiento revisado | PASSED | [Registro](evidence/F01-A4_DATABASE_RESULTS.json) | Futuras concesiones necesitan revisión explícita. |
| A4-013 | INSERT auditoría autorizado | API/worker/bootstrap reales | Append conserva defaults y correlación | INSERT sin SELECT para worker/bootstrap | PASSED | [Registro](evidence/AUDIT_PROTECTION.md) | No prueba criptográfica del actor. |
| A4-014 | UPDATE auditoría rechazado | SQL directo | Denegar y conservar filas | 42501 API/worker | PASSED | [Registro](evidence/F01-A4_DATABASE_RESULTS.json) | DBA puede alterar controles. |
| A4-015 | DELETE auditoría rechazado | SQL directo | Denegar y conservar filas | 42501 API/worker | PASSED | [Registro](evidence/F01-A4_DATABASE_RESULTS.json) | Mantenimiento privilegiado separado. |
| A4-016 | TRUNCATE auditoría rechazado | SQL directo | Denegar y conservar filas | 42501 API/worker | PASSED | [Registro](evidence/F01-A4_DATABASE_RESULTS.json) | No WORM. |
| A4-017 | Vías directas/indirectas | DDL, ON CONFLICT, funciones, ACL | No mutación/escalamiento | Ataques denegados; ACL intacta; sin cascadas de auditoría | PASSED | [Registro](evidence/AUDIT_PROTECTION.md) | GRANT puede avisar sin cambiar ACL; se verifica efecto. |
| A4-018 | Lectura y RBAC conservados | Auditor y Administrator reales | Auditor permitido; Admin sin permiso | Audit:read 200 para Auditor, 403 sin permiso | PASSED | [Registro](evidence/F01-A4_REAL_RESULTS.json) | API comparte conexión SELECT/INSERT por decisión explícita. |
| A4-019 | Atomicidad/rollback/correlación | Retirar INSERT en esquema test | No éxito sin auditoría | 503, rol sin cambios; pruebas A.3 conservadas | PASSED | [Registro](evidence/F01-A4_TEST_RESULTS.xml) | Caída total DB no garantiza persistencia de auditoría. |
| A4-020 | Worker sin administración identidad | SELECT/INSERT/UPDATE/DELETE reales | Sin usuarios/roles/sesiones/catálogo | Todos los intentos rechazados | PASSED | [Registro](evidence/F01-A4_TEST_RESULTS.xml) | Datos/fixtures sintéticos. |
| A4-021 | Durabilidad restringida | Leases, fencing, retries y proceso | Conservar efectos/idempotencia | Pruebas previas pasan como worker; proceso y auditoría correctos | PASSED | [Registro](evidence/F01-A4_REAL_RESULTS.json) | No se promete exactamente una vez. |
| A4-022 | Reproducibilidad/recuperación | Nueva DB, restore y replay policy | Instalación y datos conservados | Restore comprobado; apply repetido; Alembic sin drift | PASSED | [Registro](evidence/DATABASE_PERMISSIONS.md) | No restore sobre instalación ni downgrade inseguro. |
| A4-023 | Secretos/Gitleaks | Archivos, carga separada, escaneo | Fuera Git, sin fallback ni logs sensibles | 0600/0700, rotación válida y escaneo sin hallazgos | PASSED | [Registro](evidence/F01-A4_PRIVILEGE_MATRIX.json) | Usuario OS compartido; PostgreSQL local sin TLS. |
| A4-024 | Escenarios reales A.4 | API/BFF/worker/ataques/rotación | Cumplir escenarios A–F | Todos PASSED con roles reales | PASSED | [Registro](evidence/F01-A4_REAL_RESULTS.json) | El worker se ejecuta acotado y sobre fixtures. |
| A4-025 | Docs y matriz completas | ADR/runbook/artefactos | Trazabilidad verificable | Informe, aceptación, matriz, JUnit y diagnóstico UTF-8 | PASSED | [Registro](evidence/DATABASE_PERMISSIONS.md) | Aprobación formal del mantenedor; A.5 pendiente. |

[Informe](F01-A4_REPORT.md) · [ADR-017](../../adr/ADR-017-postgresql-least-privilege.md) · [Runbook](../../../infrastructure/f01/DATABASE_RUNBOOK.md).
