# F01-D · Aceptación DevSecOps

Fecha: 7 de diciembre de 2026. Las comprobaciones D complementan los requisitos originales y no ocultan escaneos fallidos, dependencias no analizadas ni CI remoto no ejecutado.

| ID | Comprobación | Resultado observado | Estado | Evidencia / limitación |
|---|---|---|---|---|
| D-001 | Dependencias Python reproducibles | `uv.lock` y ejecución backend bloqueada reproducible; lock previamente validado | PASSED | `apps/api/uv.lock`; evidencia histórica de `uv lock --check` |
| D-002 | Dependencias frontend reproducibles | `npm ci` y `package-lock.json` | PASSED | `F01_FRONTEND_VALIDATION.md` |
| D-003 | Lint y formato Python | Ruff check y format revalidados sin hallazgos | PASSED | Registro de calidad local; alcance `apps/api` |
| D-004 | Lint y formato frontend | ESLint y Prettier pasan | PASSED | `F01_FRONTEND_VALIDATION.md` |
| D-005 | Type checking y build | TypeScript y Vite build pasan | PASSED | `F01_FRONTEND_VALIDATION.md` |
| D-006 | Regresión backend completa | 251 passed, 0 failed, 0 skipped, PostgreSQL real descartable | PASSED | `F01_FINAL_TEST_RESULTS.xml` |
| D-007 | Regresión frontend | 9 passed | PASSED | Salida Vitest; `F01_FRONTEND_VALIDATION.md` |
| D-008 | E2E integrado | Chrome + Keycloak MFA + API + PostgreSQL + worker | PASSED | `F01_FINAL_REAL_RESULTS.json`; lab local |
| D-009 | Migraciones verificadas | Migración 0004 aplicada en schema aislado; revisión previa preservada | PASSED | `F01-B_DATABASE_MIGRATION.json`; no se tocó DB persistente |
| D-010 | Contratos consistentes | OpenAPI exportado, cliente tipado generado y `contract:check` | PASSED | `F01-C_OPENAPI.json` |
| D-011 | Escaneo de secretos | Gitleaks revisó 382 candidatos y seis commits; dos coincidencias de archivo son el GPG_KEY público upstream y el historial no tuvo hallazgos | PASSED | `F01_SECURITY_RESULTS.json`; redacción total, sin credenciales reales |
| D-012 | Auditoría de dependencias | `npm audit` all y prod: 0 vulnerabilidades; pip-audit previo limpio | PASSED | `F01_NPM_AUDIT_ALL.json`, `F01_NPM_AUDIT.json`; Python usa evidencia previa |
| D-013 | Escaneo de imágenes | Imagen app: 5 CRITICAL/96 HIGH OS, 5 MEDIUM Python; PostgreSQL mantiene 4 CRITICAL; Keycloak OS 4 HIGH | FAILED | Informes Trivy. Java de Keycloak completo no analizado; hay CVE sin versión corregida |
| D-014 | Workflows CI configurados | GitHub Actions con jobs backend, frontend, SAST, imagen y gate agregado | PASSED | `.github/workflows/f01.yml`; configuración no equivale a ejecución |
| D-015 | Ejecución del pipeline | CI remoto NOT RUN; workflow contiene gate E2E que falla intencionalmente y gates de imagen con hallazgos | FAILED | No se hizo push ni se reporta Actions como ejecutado |
| D-016 | Permisos mínimos de CI | `contents: read`, checkout sin credenciales persistentes, secretos efímeros de prueba | PASSED | Workflow revisado estáticamente |
| D-017 | Configuración segura por entorno | Validación de configuración y checks de producción existentes | PASSED | Suite backend; la imagen no obtiene preparación productiva |
| D-018 | OpenAPI y rate limiting | OpenAPI deshabilitado en producción; límites son por proceso y requieren escalado para réplicas | CONDITIONAL | Riesgo de rate limiting distribuido documentado |
| D-019 | Runbooks reproducibles | Runbooks de identidad, DB, ingesta y aceptación integral disponibles | PASSED | `F01_RUNBOOK.md`, `infrastructure/f01/` |
| D-020 | Inventario y evidencias | Inventario de 29 operaciones API; 21 protegidas, 0 sin clasificar; JUnit/OpenAPI/JSON | PASSED | `F01-C_ROUTE_INVENTORY.json` |
| D-021 | Revisión integral de seguridad | Recorrido real incluye MFA, RBAC, BOLA, revocación, XSS escapado y auditoría | PASSED | No equivale a auditoría de penetración independiente |
| D-022 | Preservación de datos y recursos | Schema de pruebas aislado; evidencia previa de 7 filas AuditLog/3 DurableJob; recursos F00 no modificados | PASSED | No se ejecutó limpieza de volúmenes |
| D-023 | Riesgos y excepciones trazados | Riesgos de laboratorio, TLS y F00 mantenidos | PASSED | STATUS.md, F01_REPORT.md |
| D-024 | Aceptación integral DSS | Requisitos técnicos base probados, pero gates de seguridad/CI sin satisfacer | FAILED | La aceptación integral no puede elevarse a GO |
| D-025 | Veredicto y reproducción | Estado NO-GO explicado y comandos locales backend/frontend/E2E reproducibles | PASSED | `F01_RUNBOOK.md`; no incluye ejecución remota de CI |

## Veredicto F01-D

**NO-GO**. Hay un workflow localizable y varias comprobaciones pasan, pero el pipeline no es aceptable como verificado: falta ejecución remota, su gate E2E está deliberadamente fallando y los escaneos de imagen detectan vulnerabilidades críticas/altas. Ninguna de estas condiciones se marca como omitida satisfactoria.
