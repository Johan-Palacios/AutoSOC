# Validación RBAC · F01-A.3

Fecha: 2026-12-03. Resultado: PASSED. [JUnit](F01-A3_TEST_RESULTS.xml) · [Resultados reales](F01-A3_REAL_RESULTS.json) · [ADR-016](../../../adr/ADR-016-effective-scoped-authorization.md).

## Autoridad y matriz

El motor operacional consulta PostgreSQL en cada solicitud. Membership conserva un único rol por usuario/organización; RoleGrant y PermissionDefinition resuelven permisos. La matriz Python inicializa un catálogo vacío, sin servir como fallback cuando falta un grant.

| Rol | Permisos iniciales F01 |
|---|---|
| Administrator | status:read, organization:read, users:manage, roles:manage, alerts:read, cases:read, settings:manage, users:read, services:read, roles:read, settings:read |
| Security Manager | status:read, organization:read, alerts:read, cases:read, settings:manage, settings:read |
| SOC Analyst | status:read, organization:read, alerts:read, cases:read |
| Operator | status:read, organization:read, alerts:read, cases:read |
| Approver | status:read, organization:read, alerts:read, cases:read |
| Auditor | status:read, organization:read, audit:read |
| Executive Viewer | status:read, organization:read, aggregates:read |

La matriz representa defaults; las concesiones persistidas pueden retirarse y esa retirada se respeta. users:manage, settings:manage y aggregates:read se conservan como contratos sin nuevos endpoints de modificación/agregación en este bloque. No hay permisos SOAR ni aprobación de acciones.

Servicios: status:read, alerts:ingest y cases:read como catálogo permitido; cada identidad recibe explícitamente sólo los necesarios. alerts:ingest no expone ingesta HTTP. Claims externos y headers de rol/organización no conceden permisos. Un JWT firmado de prueba incluye claims de Administrator y organización ajena sin obtener administración ni cambiar ámbito.

## Pruebas verificadas

Se conservan las 97 pruebas A.2; se añaden 36 pruebas HTTP/PostgreSQL y una de migraciones: total 134 PASSED, cero fallos/omisiones. Las 53 pruebas sin PostgreSQL se distinguen de las 81 que lo usan realmente. El intercambio externo en las nuevas pruebas HTTP es simulado; sus transacciones, consultas y concurrencia son PostgreSQL reales.

Se cubren los siete roles y ausencia de rol; permiso desconocido; pérdida de dependencia con 503 sanitizado; identidad anónima, inválida/desactivada; rechazo de claims/headers; permiso retirado de RoleGrant sin nuevo login; y servicios sin permisos o desactivados.

PUT/DELETE de asignación requieren Administrator humano, roles:manage, organización propia, Origin y CSRF. Se verifican asignación Administrator a otro humano, duplicados, revocación repetida, autoasignación, campos de autoridad inyectados, cambios ajenos y escalamiento rechazados. Revocar deja role=NULL y conserva la membresía/sesión.

Dos administradores revocándose concurrentemente conservan exactamente uno. Una desactivación CLI concurrente con revocación comparte bloqueo y conserva un administrador activo. La prueba previa de desactivación del último administrador sigue pasando. Cambio y auditoría se revierten juntos ante un fallo.

La prueba de migración conserva un grant intencionalmente ausente y rechaza downgrade con role=NULL, sin perder estado ni cambiar revisión. Se mantiene creación en orden, drift vacío y reversión sobre esquema temporal.

## Recorridos reales

Keycloak real, tres humanos, dos organizaciones sintéticas y un servicio:

- Caso propio 200; operación sin permiso 403; caso/ámbito ajeno 404.
- Asignación administrativa y repetición 200.
- Revocación 200; misma cookie conserva sesión 200, pero caso retorna 403.
- Servicio con cases:read obtiene 200; usuarios/asignación de roles 403; otra organización 404.
- Intento de escalamiento de humano limitado 403 con actor, recurso, permiso y Correlation ID auditados.
- Auditor obtiene lectura autorizada 200 después de asignación por otro administrador.

[Harness real](../../../../infrastructure/f01/oidc/verify_rbac.py) · [Escenarios](../../../../infrastructure/f01/oidc/a3_scenarios.py). No se usó ROPC, ni se simularon tokens en estos recorridos. Los esquemas y manifiestos de ensayo se retiran al finalizar; los tokens no se imprimen.

## Auditoría y límites

Se registran decisiones permitidas/denegadas, errores de dependencia cuando la base lo permite, asignación/revocación, valores anterior/nuevo y correlación. Rechazos se registran tras rollback. Los escenarios reales comprueban ausencia de tokens/cookies/contraseñas en registros. Se mantienen los controles caplog A.2. No se afirma inmutabilidad frente a DBA ni protección UPDATE/DELETE/TRUNCATE, pendientes de A.4.

No hay caché de permisos. Garantía: siguiente solicitud iniciada después del commit; no cancelación retroactiva de operaciones ya autorizadas. El worker existente no recibe nuevo API administrativo; mínimo privilegio de su cuenta PostgreSQL sigue pendiente de A.4.
