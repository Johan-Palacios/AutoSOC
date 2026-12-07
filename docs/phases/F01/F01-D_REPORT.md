# F01-D · Informe DevSecOps y aceptación

Fecha: 7 de diciembre de 2026. **Veredicto: NO-GO para F01-D.** Hay controles locales y workflow configurado, pero el gate de integración continua no está completo ni aprobado.

## Comprobaciones locales

- Backend: **251 PASSED, 0 FAILED, 0 SKIPPED** sobre PostgreSQL real descartable; Ruff lint/formato y mypy del dominio pasan.
- Frontend: OpenAPI contract check, TypeScript, ESLint, Prettier, 9 Vitest, build y `npm audit` total/producción pasan. npm audit registra cero vulnerabilidades.
- El E2E real final pasó con Chrome, Keycloak/MFA, PostgreSQL, API, worker restringido y pruebas negativas. Evidencia: `F01_FINAL_REAL_RESULTS.json`.
- Se conservan JUnit, SBOM y escaneos. La imagen local de aplicación reporta 5 CRITICAL y 96 HIGH OS, además de 5 MEDIUM Python; la imagen PostgreSQL reporta 4 CRITICAL; Keycloak OS reporta 4 HIGH. Java de Keycloak no fue analizado por su requerimiento de descarga de base adicional. Los conteos son los de artefactos/digests reportados y no se agregan entre imágenes.
- Workflow `.github/workflows/f01.yml` usa acciones fijadas y permisos reducidos, pero su job E2E aún falla de forma deliberada hasta integrar el aprovisionamiento IdP/browser. Los gates de imágenes fallan con hallazgos críticos. GitHub Actions remoto no se ejecutó: no hubo push.
- Gitleaks de directorio completo encontró 28 coincidencias incluyendo secretos de laboratorio ignorados/locales, por lo que ese alcance se descartó para aceptación. En la copia de solo lectura de 382 archivos Git candidatos detectó dos coincidencias `generic-api-key`, ambas `GPG_KEY` público upstream incrustado por la imagen/base Python en el reporte Trivy. Hallazgos redactados, revisados y sin credenciales reales. El historial completo de seis commits `bbf9704..8564b97` pasó sin hallazgos. El material local/F00 no se alteró.

Consulte [aceptación D](F01-D_ACCEPTANCE.md), [validación CI](evidence/F01_CI_VALIDATION.md), [frontend](evidence/F01_FRONTEND_VALIDATION.md), [auditoría npm](evidence/F01_NPM_AUDIT_ALL.json) e informes Trivy. No se declara preparación productiva. TLS PostgreSQL productivo se mantiene en F02 según ADR-018; excepciones F00 siguen vigentes.
