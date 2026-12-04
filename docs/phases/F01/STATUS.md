# Estado F01

Actualizado el 3 de diciembre de 2026. Rama activa `main`, creada por petición del mantenedor desde `d9621b4`; base histórica F00 `bbf9704`. F01 permanece **IN_PROGRESS**.

| Actividad | Estado | Evidencia |
|---|---|---|
| Puertos de dominio y controles de salud | IN_PROGRESS | Ocho puertos y API preservados. Liveness y readiness diferenciados; readiness comprueba PostgreSQL y revisión 0003. |
| Dependencias y TestClient | IN_PROGRESS | `uv.lock` del backend generado. `httpx2` elimina la advertencia previa. Falta el lockfile del frontend. |
| PostgreSQL y migración | IN_PROGRESS | Base y volumen exclusivos F01. Migraciones 0001/0002/0003, drift y reversión temporal verificados. Roles operativos y protección avanzada de auditoría pendientes de A.4. |
| Ingesta y cola | IN_PROGRESS | Implementados como servicios Python. Pruebas sobre PostgreSQL real cubren replay concurrente, rollback, workers, leases y reintentos. Falta exposición autenticada por API y recuperación tras reinicio. |
| Permisos | IN_PROGRESS | A.3 GO: permisos PostgreSQL, 18 operaciones protegidas, ámbitos, asignación y revocación comprobados. A.4/A.5 y otros controles F01 pendientes. |
| Identidad, sesiones y auditoría | IN_PROGRESS | A.1, A.2 y A.3 verificados: OIDC, BFF, servicios, RBAC por recurso y auditoría de decisiones. Roles PostgreSQL/protección avanzada de auditoría A.4 y A.5 pendientes. |
| Frontend | PENDING | No implementado. |
| DevSecOps y CI | PENDING | Falta pipeline, escaneos y verificación integral. |
| Documentación y cierre | IN_PROGRESS | Se conservan las excepciones de F00. Faltan criterios, evidencia completa y veredicto de F01. |

F00 mantiene CONDITIONAL GO y sus tres criterios pendientes según [EXCEPCIONES_F00](EXCEPCIONES_F00.md).

## F01-A · 30 de noviembre de 2026

Regresión inicial 14 pruebas aprobadas con PostgreSQL F01. Se añadió un verificador experimental de access tokens OIDC y nueve pruebas con claves y discovery simulados. La última ejecución registró 23 pruebas aprobadas. El verificador aún no está integrado en FastAPI y no constituye una integración OIDC real. Bootstrap, sesiones, identidades de servicio, permisos de PostgreSQL y auditoría protegida siguen pendientes. F01 y F01-A permanecen IN_PROGRESS.

## F01-A.1 · Integración OIDC verificada

Actualización del 30 de noviembre de 2026. **GO para F01-A.1** con 12/12 criterios satisfechos. F01-A y F01 conservan IN_PROGRESS.

FastAPI integra el verificador en una dependencia bearer y expone GET /api/v1/auth/me. Keycloak 26.8.2 emitió tokens reales de servicio y humano. La API devolvió 200 para ambos y 401 para solicitudes anónimas, firma alterada, audiencia incorrecta e ID token. El flujo humano usó Authorization Code con PKCE y state mediante un harness HTTP.

La regresión final dio 43 PASSED, 0 FAILED y 0 SKIPPED. La prueba real, separada de la suite simulada, completó seis escenarios satisfactorios. Keycloak y PostgreSQL F01 están saludables. El proceso FastAPI del harness se detuvo al terminar.

[Tabla de aceptación F01-A.1](F01-A1_ACCEPTANCE.md) · [Evidencia y límites](evidence/OIDC_INTEGRATION.md) · [Runbook](../../../infrastructure/f01/oidc/README.md)

Sesiones, bootstrap, RBAC efectivo y privilegios PostgreSQL siguen pendientes de sus bloques correspondientes.

## F01-A.2 · Identidad interna y sesiones verificadas

Actualización del 30 de noviembre de 2026. **GO para F01-A.2**, 17/17 comprobaciones PASSED; F01 y F01-A permanecen **IN_PROGRESS**. Se conserva el GO de A.1 y las excepciones F00 sin modificar sus resultados históricos.

Implementados: asociación humana issuer/subject reutilizando users, catálogo inicial de roles/permisos, bootstrap CLI con autorización local y token verificado, bloqueo transaccional/concurrencia, sesiones BFF PostgreSQL, cookies seguras, CSRF, expiración absoluta/inactividad, rotación, revocación individual/todas, desactivación y protección del último administrador. Identidades de servicio verificadas y registradas por issuer/subject/cliente, ámbito local y permisos limitados. Contexto interno tipado disponible como dependencia FastAPI; auditoría básica de éxitos y rechazos.

Migración nueva 0002 aplicada en F01, metadata sin drift y reversión verificada sólo en esquema temporal. Regresión: **97 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias; incluye las 43 pruebas anteriores. Keycloak real conserva seis escenarios A.1 y completa dieciocho comprobaciones A.2, incluida persistencia tras reiniciar FastAPI, logout, revocación y rechazo de usuarios/servicios no registrados o desactivados. Gitleaks sin hallazgos en candidatos a Git. Runtime privado excluido.

Keycloak y PostgreSQL F01 saludables; procesos API de prueba detenidos. F00 conserva sus dieciséis volúmenes y cinco servicios detenidos. No se realizaron commits, push ni merge. La instalación sigue siendo de laboratorio; faltan RBAC por recurso (A.3), roles mínimos y protección avanzada de auditoría PostgreSQL (A.4), además de los otros bloques F01.

[Aceptación A.2](F01-A2_ACCEPTANCE.md) · [Informe](F01-A2_REPORT.md) · [ADR-015](../../adr/ADR-015-local-identity-and-bff-sessions.md) · [Runbook](../../../infrastructure/f01/oidc/SESSION_RUNBOOK.md)

## F01-A.3 · RBAC efectivo y recursos

Actualización del 3 de diciembre de 2026. **GO para F01-A.3**, 20/20 criterios PASSED. F01 y F01-A permanecen **IN_PROGRESS**. Se conservan los resultados y excepciones históricas.

Permisos resueltos desde PostgreSQL, dependencias centrales FastAPI, SQL por ámbito en listados/detalles/relaciones/conteos y asignación/revocación transaccional de un rol por usuario/organización. Revocación conserva la sesión pero deniega la siguiente operación. CSRF, separación humano/servicio, autoasignación y escalamiento rechazados; último administrador protegido frente a concurrencia. Nueva migración 0003 sin drift; la reversión insegura con roles revocados se bloquea.

Suite final: **134 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias. Se conservan las 97 anteriores. Keycloak real: A.1 seis escenarios; A.2 dieciocho comprobaciones; A.3 veinte comprobaciones de los seis escenarios de autorización. Gitleaks sin secretos en candidatos a Git. Inventario de 29 operaciones, 18 nuevas con autorización explícita.

Por petición del mantenedor se deja **main activa**, preservando las ramas feature y los commits previos. Cambios A.3 sin commit; no se hizo push ni merge. PostgreSQL y Keycloak F01 saludables; API de prueba detenida. F00 sigue detenido con dieciséis volúmenes presentes.

Roles mínimos PostgreSQL y protección avanzada de auditoría A.4, seguridad restante A.5 y otros bloques F01 siguen pendientes; no se declara producción ni multi-tenancy empresarial.

[Informe A.3](F01-A3_REPORT.md) · [Aceptación](F01-A3_ACCEPTANCE.md) · [RBAC](evidence/RBAC_VALIDATION.md) · [Recursos](evidence/RESOURCE_AUTHORIZATION.md) · [Runbook](../../../infrastructure/f01/oidc/RBAC_RUNBOOK.md)
