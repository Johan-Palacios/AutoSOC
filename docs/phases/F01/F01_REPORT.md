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

Rama `main`, HEAD de referencia `8564b97`, localmente ahead 2 según última inspección. Se conservaron las modificaciones staged históricas de F01-A y los cambios nuevos quedan sin commit. No hubo push ni merge. Reproducir con [F01_RUNBOOK.md](F01_RUNBOOK.md). El estado preciso al terminar se registra en el mensaje de entrega; no se ha creado commit.
