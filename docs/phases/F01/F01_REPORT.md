# F01 · Informe integral de implementación y aceptación

Actualizado: 7 de diciembre de 2026. **Veredicto técnico integral: NO-GO.** F01-A y F01-B conservan sus GO dentro de sus alcances aprobados; F01-C obtiene CONDITIONAL GO técnico; F01-D NO-GO por hallazgos de imagen y workflow no ejecutable/aprobado. F01 permanece **IN_PROGRESS**. No se inició F02 y no se declara preparación productiva.

## Componentes y decisiones

- F01-A mantiene su cierre formal anterior y evidencia histórica intacta.
- F01-B queda completado dentro del alcance sintético/local autorizado: ingesta OIDC, alerta/caso/outbox/job/auditoría transaccionales, trabajador PostgreSQL restringido, recuperación, idempotencia y consulta RBAC. No es Wazuh productivo.
- F01-C incorpora React/TypeScript servido en mismo origen, cliente API BFF, navegación por permisos y vistas operacionales conectadas a API. Chrome E2E probó Keycloak MFA, alertas/casos, usuarios/servicios/configuración, rechazos por rol/organización, revocación y logout. Capturas sanitizadas.
- F01-D incluye locks, lint, pruebas, SAST local, escaneo de dependencias/secretos, SBOM, workflow GitHub con acciones fijadas y gates explícitos. El workflow no está ejecutado remotamente.

## Resultados de validación

- Backend PostgreSQL: **251 PASSED, 0 FAILED, 0 SKIPPED**, base descartable; [JUnit](evidence/F01_FINAL_TEST_RESULTS.xml).
- Frontend: 9 tests; contract check, TypeScript, ESLint, Prettier y build PASSED. npm audit completo y producción: cero vulnerabilidades; [detalle](evidence/F01_FRONTEND_VALIDATION.md).
- OIDC real con CA verificada y MFA; servicio recibió HTTP 202; worker operó como `autosoc_f01_worker`; caso visible/procesado; contenido XSS quedó escapado. Denegación de acceso directo/entre organizaciones/escalamiento, revocación y logout pasaron; [JSON sanitizado](evidence/F01_FINAL_REAL_RESULTS.json).
- Migración 0004 validada en esquema efímero. Auditoría y jobs persistentes históricos verificados en evidencia previa, sin modificar F00.
- Gitleaks examinó 379 candidatos Git en copia temporal de solo lectura. Dos patrones genéricos se atribuyen al `GPG_KEY` público upstream en el informe Trivy, sin secretos reales. El recorrido de directorio completo encontró material local ignorado; se distingue de los archivos candidatos.

## Bloqueos de aceptación integral

- Escaneo de imagen app: 5 CRITICAL / 96 HIGH OS; 5 MEDIUM Python. PostgreSQL: 4 CRITICAL / 123 HIGH. Keycloak OS: 4 HIGH; el análisis Java está NOT RUN. [Resultados de seguridad](evidence/F01_SECURITY_RESULTS.json), [CI y escaneos](evidence/F01_CI_VALIDATION.md).
- GitHub Actions remoto: NOT RUN (sin push autorizado). El job E2E falla deliberadamente mientras el harness real no se conecte a CI; los gates de imagen fallan ante los críticos existentes.
- Accesibilidad: Axe encontró 0 violaciones serias/críticas sólo en Overview; queda revisión manual y multi-dispositivo.
- Rate limiting es por proceso. TLS PostgreSQL productivo sigue diferido a F02 según ADR-018; Keycloak/PostgreSQL de laboratorio no implican producción.

La aceptación integral se registra en [F01_ACCEPTANCE.md](F01_ACCEPTANCE.md); C/D en sus matrices individuales. F00 sigue CONDITIONAL GO 17/20 y sus excepciones documentadas. La decisión formal de cierre corresponde al mantenedor después de resolver los criterios fallidos/bloqueados.

## Estado de Git y reproducción

Rama `main`, HEAD de referencia `8564b97`, localmente ahead 2 según última inspección. Se conservaron las modificaciones staged históricas de F01-A y los cambios nuevos quedan sin commit. No hubo push ni merge. Reproducir con [FOUNDATION_RUNBOOK.md](../../runbooks/F01/FOUNDATION_RUNBOOK.md). El estado preciso al terminar se registra en el mensaje de entrega; no se ha creado commit.

## Remediación sobre `fc236d7`

La regresión PostgreSQL registró 251 pruebas aprobadas, sin fallos u omisiones. Las nueve pruebas frontend, los controles de contrato, tipado, lint y formato y las auditorías de Python y npm también pasaron. El nuevo job E2E llama al runner aislado. `actionlint` y las 15 combinaciones negativas del gate agregado pasaron. La ejecución remota sigue pendiente de una revisión publicada.

El reescaneo del artefacto de aplicación bajó de 5 críticos y 96 altos a 0 críticos y 47 altos tras cambiar la base y fijar cuatro paquetes corregidos. Se verificó el mismo ID mediante una prueba de ejecución sin red. PostgreSQL vigente conserva 4 críticos y 123 altos. Alpine se evaluó como candidato y conserva 1 crítico y 39 altos. Keycloak se escaneó con cobertura Java y conserva 5 altos, uno de ellos en Java. El gate de imágenes sigue fallando. [Escaneos y SBOM](evidence/F01_REMEDIATION_SECURITY.json).

La rama de trabajo es `main` sobre `fc236d7`, con índice vacío al inicio. Se utilizaron Sol como coordinador y tres tareas concurrentes como máximo, solicitadas a Luna; el modelo efectivo de cada agente y sus tokens no están expuestos al coordinador. La política se conserva en [Orquestación de desarrollo](../../engineering/AGENT_ORCHESTRATION.md).

## Resultado local del 14 de diciembre de 2026

El E2E local integrado terminó con código 0. Pasaron paginación, auditoría por rol, revocación y logout. Axe realizó 16 comprobaciones de vistas y temas sin hallazgos serios/críticos. F01 sigue IN_PROGRESS con veredicto técnico NO-GO por el gate de imágenes y la ejecución remota pendiente. [E2E local del 14 de diciembre](evidence/F01_REMEDIATION_E2E.json).

## Remediación adicional de imágenes

La aplicación incorpora las versiones corregidas de `libc6` y `libc-bin`. La reconstrucción limpia y el escaneo actualizado registraron 0 críticos y 47 altos. Trivy no indicó versión corregida para los altos restantes. El escaneo actualizado de Keycloak 26.8.2 registró 8 altos, incluidos hallazgos del sistema operativo y de Java. Se conserva el artefacto oficial fijado mientras no exista una ruta compatible validada para actualizarlo.

La imagen PostgreSQL 17.12 para CI conserva el entrypoint oficial y recompila `gosu` desde la revisión upstream fijada con Go corregido. Trivy registró 0 críticos y 0 altos en el artefacto Linux, con un hallazgo `UNKNOWN` que el aviso oficial de Go limita a Windows. El cambio de imagen se circunscribe a CI y su laboratorio descartable. [Evidencia de imágenes](evidence/F01_IMAGE_REMEDIATION.json) · [Aviso de Go](https://pkg.go.dev/vuln/GO-2026-5024).

## Remediación de F01 · seguimiento

PostgreSQL endurecido para CI pasó la suite de 251 pruebas, sin fallos ni omisiones, sobre el artefacto Linux exacto registrado en la evidencia Trivy. El workflow se validó con actionlint 1.7.12 y el gate agregado se verificó con un caso positivo y 15 negativos. GitHub Actions remoto sigue pendiente para esta revisión. El estado integral permanece NO-GO por los hallazgos altos de aplicación y Keycloak. [Imágenes](evidence/F01_IMAGE_REMEDIATION.json) · [CI](evidence/F01_CI_VALIDATION.md).

## Resultado final de la revisión a 320 px

El E2E definitivo aprobó Entrada y 12 vistas a 320 px, reflujo de navegación, foco visible y desplazamiento de tablas con ambas flechas. Axe completó 29 comprobaciones sin hallazgos serios o críticos. La regresión PostgreSQL exacta aprobó 251 pruebas, y el frontend 9. F01 continúa NO-GO por los altos de aplicación y Keycloak y por GitHub Actions remoto pendiente. [Evidencia del navegador](evidence/F01_320PX_ACCESSIBILITY.json).

## Revalidación de Keycloak en CI

CI usa la revisión oficial `26.8.2-5` fijada al digest Linux amd64 `sha256:0b4b4b816b16e81ffaac5d1db0860e8ec41a490e8d28b1a0a8493d8dd34e8ab4` en el escaneo y en el E2E descartable. Trivy registró **8 → 5 → 2 altos** al comparar el artefacto original con las revisiones `-4` y `-5`. SQLite se corrigió en `-4` y glibc en `-5`. Persisten dos altos en OpenJDK y Guava. El E2E pasó con ambos candidatos; la revisión `-5` aprobó MFA, RBAC, worker y 29 comprobaciones de accesibilidad. GitHub Actions remoto sigue pendiente para esta revisión local.

[Evidencia Trivy](evidence/F01_KEYCLOAK_REFRESH_TRIVY.json) · [E2E de la imagen fijada](evidence/F01_KEYCLOAK_REFRESH_5_E2E.json).
