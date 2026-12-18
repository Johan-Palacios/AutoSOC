# Estado F01

Actualizado el 7 de diciembre de 2026. Rama activa `main`, HEAD de referencia `8564b97`; base histórica F00 `bbf9704`. F01-A queda **COMPLETED (GO formal dentro del alcance validado)**; F01-B queda **COMPLETED en el alcance sintético/local autorizado**; F01-C **CONDITIONAL GO técnico**; F01-D **NO-GO** por hallazgos críticos de imágenes y CI no ejecutada/con gate E2E pendiente. F01 general permanece **IN_PROGRESS y NO-GO técnico integral**. La evidencia histórica A.1–A.5 no se reescribe.

| Actividad | Estado | Evidencia |
|---|---|---|
| Puertos de dominio y controles de salud | PASSED | Ocho puertos y API preservados. Liveness y readiness diferenciados; readiness comprueba PostgreSQL y revisión 0004. |
| Dependencias y TestClient | PASSED | `uv.lock` y `package-lock.json`; advertencia TestClient resuelta por combinación compatible y `httpx2`. |
| PostgreSQL y migración | GO técnico F01-B | Migración 0004 sin drift, copia/restauración descartable verificada y auditoría/jobs históricos preservados. A.4: owner NOLOGIN, roles separados, ACL/defaults y auditoría append-only. TLS PostgreSQL e infraestructura productiva siguen pendientes de F02. |
| Ingesta y cola | COMPLETED — F01-B | Ingesta OIDC real, alerta/caso/outbox/job/auditoría transaccionales, idempotencia, worker restringido, recuperación de lease/reinicio y consulta RBAC verificados; suite actual 251/251. |
| Permisos | GO técnico F01-A | A.3 GO: permisos PostgreSQL, 18 operaciones protegidas, ámbitos, asignación y revocación comprobados. A.4/A.5 verificados; otros bloques F01 pendientes. |
| Identidad, sesiones y auditoría | COMPLETED — F01-A | Cierre formal aprobado: OIDC, BFF, servicios, RBAC por recurso, auditoría protegida y MFA humano según A.1–A.5. Límites de laboratorio y TLS productivo PostgreSQL documentados. |
| Frontend | CONDITIONAL GO técnico | React/TypeScript conectado a API; Chrome E2E real y 9 pruebas frontend; C-013/C-019/C-022 conservan condiciones. |
| DevSecOps y CI | NO-GO | Lint, tests y npm audit pasan; Trivy reporta críticos/altos, Java Keycloak NOT RUN, CI remoto NOT RUN y gate E2E incompleto. |
| Documentación y cierre | NO-GO integral documentado | Matrices A/B/C/D, reporte final, evidencia de seguridad y runbook disponibles. F00 conserva sus excepciones. |

F00 mantiene CONDITIONAL GO y sus tres criterios pendientes según [EXCEPCIONES_F00](EXCEPCIONES_F00.md).

## F01-B · Línea base del 6 de diciembre de 2026

La suite completa previa a cambios operacionales pasó: **230 PASSED, 0 FAILED, 0 SKIPPED**, 120,74 s. El arnés aplicó migraciones hasta `head`, ejecutó `alembic check` y utilizó una base PostgreSQL desechable con credenciales de prueba limitadas; la base dedicada y su volumen se conservaron. Se iniciaron únicamente servicios PostgreSQL de F01. Keycloak, Wazuh y Ollama no se usaron en esta regresión inicial. La integración operacional de F01-B no está aceptada por esta prueba.

[Plan y adenda F01-B](F01-B_PLAN.md) · [Criterios de aceptación](F01-B_ACCEPTANCE.md)

## F01-B · Validación final del 6 de diciembre de 2026

**GO técnico de F01-B en el alcance sintético/local comprobado.** Regresión: **239 PASSED, 0 FAILED, 0 SKIPPED** sobre PostgreSQL descartable, 134.56 s. La línea base previa de 230 pruebas se conserva. Harness real con Keycloak, BFF, PostgreSQL y worker restringido: aceptación, replay idempotente y conflicto, rechazos de identidad/organización/fuente, persistencia tras reinicios, recuperación de trabajo abandonado, consulta autorizada y mutaciones de auditoría denegadas.

Migración 0004 y Alembic check sin drift. Carga sintética concurrente: 100/100 eventos, 37.18 por segundo; p50 257.06 ms, p95 331.27 ms, p99 394.35 ms. Gitleaks: 317 candidatos y 2,224,326 bytes sin hallazgos; pip-audit no reporta vulnerabilidades Python conocidas. Inventario: 27 operaciones API, 19 protegidas, cero sin clasificar.

Al cierre, Keycloak B quedó detenido conservando su volumen; PostgreSQL F01 quedó saludable. Wazuh y Ollama permanecieron apagados. F01-B no valida Wazuh productivo, capacidad empresarial, HA ni TLS PostgreSQL productivo. Se mantienen rate limit por proceso y documentación OpenAPI pública por defecto. No se ejecutaron CI remoto ni Docker Scout en este bloque. F01 general continúa **IN_PROGRESS**. No se inició F01-C.

[Informe F01-B](F01-B_REPORT.md) · [Aceptación](F01-B_ACCEPTANCE.md) · [Flujo](evidence/OPERATIONAL_FLOW.md) · [Seguridad](evidence/F01-B_SECURITY_VALIDATION.md) · [Runbook](../../runbooks/F01/INGESTION_RUNBOOK.md)

## F01-A · 30 de noviembre de 2026

Regresión inicial 14 pruebas aprobadas con PostgreSQL F01. Se añadió un verificador experimental de access tokens OIDC y nueve pruebas con claves y discovery simulados. La última ejecución registró 23 pruebas aprobadas. El verificador aún no está integrado en FastAPI y no constituye una integración OIDC real. Bootstrap, sesiones, identidades de servicio, permisos de PostgreSQL y auditoría protegida siguen pendientes. F01 y F01-A permanecen IN_PROGRESS.

## F01-A.1 · Integración OIDC verificada

Actualización del 30 de noviembre de 2026. **GO para F01-A.1** con 12/12 criterios satisfechos. F01-A y F01 conservan IN_PROGRESS.

FastAPI integra el verificador en una dependencia bearer y expone GET /api/v1/auth/me. Keycloak 26.8.2 emitió tokens reales de servicio y humano. La API devolvió 200 para ambos y 401 para solicitudes anónimas, firma alterada, audiencia incorrecta e ID token. El flujo humano usó Authorization Code con PKCE y state mediante un harness HTTP.

La regresión final dio 43 PASSED, 0 FAILED y 0 SKIPPED. La prueba real, separada de la suite simulada, completó seis escenarios satisfactorios. Keycloak y PostgreSQL F01 están saludables. El proceso FastAPI del harness se detuvo al terminar.

[Tabla de aceptación F01-A.1](F01-A1_ACCEPTANCE.md) · [Evidencia y límites](evidence/OIDC_INTEGRATION.md) · [Runbook](../../runbooks/F01/oidc/README.md)

Sesiones, bootstrap, RBAC efectivo y privilegios PostgreSQL siguen pendientes de sus bloques correspondientes.

## F01-A.2 · Identidad interna y sesiones verificadas

Actualización del 30 de noviembre de 2026. **GO para F01-A.2**, 17/17 comprobaciones PASSED; F01 y F01-A permanecen **IN_PROGRESS**. Se conserva el GO de A.1 y las excepciones F00 sin modificar sus resultados históricos.

Implementados: asociación humana issuer/subject reutilizando users, catálogo inicial de roles/permisos, bootstrap CLI con autorización local y token verificado, bloqueo transaccional/concurrencia, sesiones BFF PostgreSQL, cookies seguras, CSRF, expiración absoluta/inactividad, rotación, revocación individual/todas, desactivación y protección del último administrador. Identidades de servicio verificadas y registradas por issuer/subject/cliente, ámbito local y permisos limitados. Contexto interno tipado disponible como dependencia FastAPI; auditoría básica de éxitos y rechazos.

Migración nueva 0002 aplicada en F01, metadata sin drift y reversión verificada sólo en esquema temporal. Regresión: **97 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias; incluye las 43 pruebas anteriores. Keycloak real conserva seis escenarios A.1 y completa dieciocho comprobaciones A.2, incluida persistencia tras reiniciar FastAPI, logout, revocación y rechazo de usuarios/servicios no registrados o desactivados. Gitleaks sin hallazgos en candidatos a Git. Runtime privado excluido.

Keycloak y PostgreSQL F01 saludables; procesos API de prueba detenidos. F00 conserva sus dieciséis volúmenes y cinco servicios detenidos. No se realizaron commits, push ni merge. La instalación sigue siendo de laboratorio; faltan RBAC por recurso (A.3), roles mínimos y protección avanzada de auditoría PostgreSQL (A.4), además de los otros bloques F01.

[Aceptación A.2](F01-A2_ACCEPTANCE.md) · [Informe](F01-A2_REPORT.md) · [ADR-015](../../adr/ADR-015-local-identity-and-bff-sessions.md) · [Runbook](../../runbooks/F01/oidc/SESSION_RUNBOOK.md)

## F01-A.3 · RBAC efectivo y recursos

Actualización del 3 de diciembre de 2026. **GO para F01-A.3**, 20/20 criterios PASSED. F01 y F01-A permanecen **IN_PROGRESS**. Se conservan los resultados y excepciones históricas.

Permisos resueltos desde PostgreSQL, dependencias centrales FastAPI, SQL por ámbito en listados/detalles/relaciones/conteos y asignación/revocación transaccional de un rol por usuario/organización. Revocación conserva la sesión pero deniega la siguiente operación. CSRF, separación humano/servicio, autoasignación y escalamiento rechazados; último administrador protegido frente a concurrencia. Nueva migración 0003 sin drift; la reversión insegura con roles revocados se bloquea.

Suite final: **134 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias. Se conservan las 97 anteriores. Keycloak real: A.1 seis escenarios; A.2 dieciocho comprobaciones; A.3 veinte comprobaciones de los seis escenarios de autorización. Gitleaks sin secretos en candidatos a Git. Inventario de 29 operaciones, 18 nuevas con autorización explícita.

Por petición del mantenedor se deja **main activa**, preservando las ramas feature y los commits previos. Cambios A.3 sin commit; no se hizo push ni merge. PostgreSQL y Keycloak F01 saludables; API de prueba detenida. F00 sigue detenido con dieciséis volúmenes presentes.

Roles mínimos PostgreSQL y protección avanzada de auditoría A.4, seguridad restante A.5 y otros bloques F01 siguen pendientes; no se declara producción ni multi-tenancy empresarial.

[Informe A.3](F01-A3_REPORT.md) · [Aceptación](F01-A3_ACCEPTANCE.md) · [RBAC](evidence/RBAC_VALIDATION.md) · [Recursos](evidence/RESOURCE_AUTHORIZATION.md) · [Runbook](../../runbooks/F01/oidc/RBAC_RUNBOOK.md)

## F01-A.4 · PostgreSQL y auditoría protegida

Actualización del 3 de diciembre de 2026. **GO técnico F01-A.4, 25/25 criterios PASSED.** F01 y F01-A continúan IN_PROGRESS; no se avanza a A.5/F01-B/F02.

Owner NOLOGIN, migrator independiente con SET ROLE controlado, API, worker y bootstrap con credenciales/ACL por responsabilidad. Auditoría append-only frente a roles operativos; UPDATE/DELETE/TRUNCATE y escalamiento rechazados. API conserva SELECT/INSERT de auditoría bajo RBAC por decisión del mantenedor; worker/bootstrap sólo INSERT. Sin RLS ni nuevas funciones privilegiadas.

Todas las conexiones ordinarias verifican identidad real y ausencia de privilegios administrativos; no hay fallback al superusuario. Migraciones/propiedad/defaults separados de secretos. Se conserva head 0003, sin revisión vacía de ACL. HBA F01 sin trust, SCRAM-SHA-256; PostgreSQL local sigue sin TLS y sólo en loopback. Production exige verify-full.

Regresión: **214 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias; incluye las 134 anteriores. A.1/A.2/A.3 reales conservan 6/18/20 comprobaciones. A.4 valida HTTP restringido, asignación/revocación, ataques de auditoría, worker real y rotación con renovación de conexiones. Gitleaks sin hallazgos en candidatos a Git.

La copia privada se restauró sólo en una base descartable. Los siete registros históricos y tres jobs persistentes se conservaron. F00 mantiene cinco contenedores detenidos y dieciséis volúmenes presentes. UTF-8 original A.3 correcto, sin conversión masiva. main continúa activa sobre a173125; cambios A.4 sin commit, push ni merge.

[Informe](F01-A4_REPORT.md) · [Aceptación](F01-A4_ACCEPTANCE.md) · [Permisos](evidence/DATABASE_PERMISSIONS.md) · [Auditoría](evidence/AUDIT_PROTECTION.md) · [Runbook](../../runbooks/F01/DATABASE_RUNBOOK.md)

## F01-A.4 · Revalidación del 4 de diciembre de 2026

**GO técnico confirmado, 25/25 PASSED.** Se conserva la implementación A.4 existente, sin correcciones funcionales adicionales. main sobre a173125, cambios sin commit, push ni merge.

La comprobación preliminar con servicios apagados dio 64 PASSED y 150 SKIPPED. Tras iniciar únicamente PostgreSQL y Keycloak F01, regresión completa: **214 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias, 120,342 s JUnit. A.1 6/6, A.2 18/18, A.3 20/20 y escenarios A.4 satisfactorios con API/worker/bootstrap restringidos.

Nueva copia privada y restauración descartable verificadas; política idempotente y migraciones sin drift. UPDATE/DELETE/TRUNCATE de auditoría rechazados; rotación del worker comprobada. Se conservan siete registros históricos, tres trabajos persistentes y los dieciséis volúmenes F00 con sus cinco servicios apagados. Los dos contenedores F01 quedan saludables; los procesos HTTP/worker de ensayo terminaron.

Las evidencias anteriores se preservan en history/2026-12-03. [Registro actual](evidence/F01-A4_REVALIDATION.json) · [Informe](F01-A4_REPORT.md) · [Aceptación](F01-A4_ACCEPTANCE.md). F01/F01-A siguen IN_PROGRESS; A.5, otras fases y TLS productivo PostgreSQL permanecen pendientes.


## F01-A.5 · Consolidación del 5 de diciembre de 2026

**F01-A.5 GO técnico (15/15). F01-A integral GO técnico, preparada para cierre formal. F01 general IN_PROGRESS.** Se mantienen los 15 originales y los 74 complementarios aprobados, sin sustituir requisitos.

Revalidación: **230 PASSED, 0 FAILED, 0 SKIPPED**, 146,682 s JUnit (146,69 s en la salida de pytest); se preservan las 214 pruebas previas y las 13 regresiones de errores, con tres nuevos casos HTTP. Harness OIDC/seguridad separados: A1 seis observaciones, A2 dieciocho, A3 veinte y A4 quince campos de base/proceso (no quince escenarios independientes); el recorrido integrado A3/A4/A5 pasó y sus resultados repetidos no se suman. Inventario actualizado: 26 operaciones API, 34 método/ruta, 18 protegidas, cero sin clasificar; cada ruta incluye Origin, exposición pública, justificación y restricción de producción. Swagger/OpenAPI/ReDoc permanecen públicos por defecto en la configuración actual y deben restringirse antes de producción.

Corregidos 503/correlación de identidad, MFA humano obligatorio, dos dependencias con avisos, pool de limpieza tras reinicio e inventario. Las pruebas dirigidas demuestran que un bearer humano no sustituye sesión BFF, cursores entre actores son rechazados, filtros SQL adversariales no amplían resultados y proyecciones de identidad omiten credenciales. El intento inicial integral FAILED y el fallo offline por caché incompleta se conservan; sus repeticiones pasan. Cero hallazgos bloqueantes abiertos. Docker Scout de imágenes BLOCKED por sesión Docker Hub; no se presenta como un resultado satisfactorio. Python y secretos sí se analizan; CI remoto no se ejecutó.

F00 conserva CONDITIONAL GO 17/20, cinco contenedores apagados y dieciséis volúmenes. Siete registros históricos y tres trabajos persistentes intactos; fixtures limpios y servicios F01 saludables. TLS PG productivo va a F02 según V14; permanecen límites de laboratorio y otros bloques F01.

La aceptación se ejecutó antes del commit `d33ad625` sobre `a173125`; al iniciar la reconciliación, `main` estaba en ese commit con árbol limpio y huellas válidas. Gitleaks volvió a escanear los cinco commits y pasó. La actualización documental posterior tiene ocho rutas sin stage. No se inició F01-B. [Informe A5](F01-A5_REPORT.md) · [Aceptación original](F01-A_ACCEPTANCE.md) · [Validación](evidence/SECURITY_VALIDATION.md) · [Runbook](../../runbooks/F01/SECURITY_RUNBOOK.md).

## Remediación sobre `fc236d7`

F01 continúa **IN_PROGRESS**. El workflow ya invoca el E2E real y aplica el gate de imágenes también a la aplicación y al análisis Java de Keycloak. La regresión de backend, frontend y los controles estáticos locales pasaron. Persisten hallazgos críticos/altos y GitHub Actions remoto queda **NOT RUN** para la revisión de remediación. [Informe integral](F01_REPORT.md) · [Seguimiento de CI](evidence/F01_CI_VALIDATION.md).

## Resultado local del 14 de diciembre de 2026

El runner E2E aislado pasa localmente. F01 sigue IN_PROGRESS y NO-GO por los hallazgos de imagen y la ejecución remota pendiente. [E2E local del 14 de diciembre](evidence/F01_REMEDIATION_E2E.json).

## Remediación de F01 · seguimiento

PostgreSQL endurecido para CI pasó la suite de 251 pruebas, sin fallos ni omisiones, sobre el artefacto Linux exacto registrado en la evidencia Trivy. El workflow se validó con actionlint 1.7.12 y el gate agregado se verificó con un caso positivo y 15 negativos. GitHub Actions remoto sigue pendiente para esta revisión. El estado integral permanece NO-GO por los hallazgos altos de aplicación y Keycloak. [Imágenes](evidence/F01_IMAGE_REMEDIATION.json) · [CI](evidence/F01_CI_VALIDATION.md).

## Resultado final de la revisión a 320 px

Revisión puntual a 320 px aprobada. PostgreSQL de CI aprobado en regresión y E2E local. F01 continúa IN_PROGRESS y NO-GO por los altos de la aplicación y de Keycloak y por CI remoto pendiente. [Evidencia del navegador](evidence/F01_320PX_ACCESSIBILITY.json).

## Estado tras la revalidación de imágenes

Keycloak en CI pasó de 8 a **2 altos** con la revisión oficial `26.8.2-5` y aprobó el E2E local. La aplicación conserva **47 altos** sin versión corregida indicada por Trivy. Se consultaron candidatos Debian y se simuló retirar paquetes; se conserva la imagen validada para mantener sus dependencias y capacidades. El gate D-013 sigue fallido y D-015 sigue pendiente de ejecución remota. F01 permanece **NO-GO / IN_PROGRESS**.

[Escaneo de Keycloak](evidence/F01_KEYCLOAK_REFRESH_TRIVY.json) · [Revisión de la aplicación](evidence/F01_APP_IMAGE_REFRESH_VALIDATION.json).
