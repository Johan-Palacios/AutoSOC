# Ejecución integral de F01

Inicio: 6 de diciembre de 2026. Rama main, HEAD 8564b97. Los cambios anteriores staged y no staged se preservan. La especificación autorizada se conserva en F01_COMPLETION_PLAN.md.

| ID | Objetivo y archivos | Dependencia | Responsable | Criterio de finalización | Estado | Evidencia |
|---|---|---|---|---|---|---|
| F01-I01 | Inspección y regresión inicial; evidencia de pruebas | PostgreSQL F01 | Principal | Línea base ejecutada con base descartable y sin omisiones | PASSED | 239 PASSED, 0 FAILED, 0 SKIPPED, 168.39 s; evidence/F01_COMPLETION_BASELINE_TEST_RESULTS.xml |
| F01-I02 | Frontend React/TypeScript en apps/dashboard | Contratos API B | Frontend | Vistas reales, RBAC, accesibilidad y build | PASSED (con condición de accesibilidad) | F01-C_ACCEPTANCE.md, F01_FRONTEND_VALIDATION.md |
| F01-I03 | Integración API/BFF, proyecciones y seguridad | F01-B | Backend | Rutas de lectura autorizadas, sesión y contratos verificados | PASSED | F01-C_ROUTE_INVENTORY.json, F01_FINAL_REAL_RESULTS.json |
| F01-I04 | Calidad, seguridad y CI en infrastructure/f01 y .github | F01-B | DevSecOps | Checks reproducibles, secretos y vulnerabilidades documentados | FAILED | F01-D_ACCEPTANCE.md, F01_SECURITY_RESULTS.json |
| F01-I05 | Navegador real, regresión integral y auditoría independiente | I02–I04 | Principal/auditor | Recorrido OIDC/MFA, pruebas negativas y evidencia reproducible | PASSED | F01_FINAL_REAL_RESULTS.json; auditoría evidencia bloqueos CI/imagen |
| F01-I06 | Matrices, informes y veredicto F01 | I01–I05 | Principal | Trazabilidad de requisitos originales y 25 criterios C/D; veredicto fundado | PASSED (veredicto NO-GO) | F01-C/D_ACCEPTANCE.md, F01_REPORT.md |

Node Linux 22.23.5 se instaló en runtime privado F01 desde nodejs.org con SHA-256 verificado. uv 0.9.30 se encontró en el entorno virtual; lock --check pasó en la inspección previa. CI remoto no se ejecutará sin push autorizado.

La inspección del 6 de diciembre confirma los 25 criterios B PASSED en la evidencia existente y el flujo real Keycloak/PostgreSQL/worker. El mantenedor autorizó expresamente el cierre formal de F01-B en la especificación de esta intervención; se registra **F01-B COMPLETED**, dentro del alcance sintético previamente validado. La base F01 conserva los siete registros de auditoría y tres trabajos históricos. F01 general sigue IN_PROGRESS.

Ruff identificó 98 diagnósticos al inicio de la configuración de calidad; el resultado es FAILED hasta corregirlos y repetir la comprobación. No se aplica corrección automática indiscriminada.

Actualización 7 de diciembre: regresión integral final **251 PASSED, 0 FAILED, 0 SKIPPED** en base PostgreSQL descartable. Ruff lint/formato, lock Python, mypy del dominio y controles frontend pasan; Vitest **9/9** y npm audit 0. El recorrido final Chrome/Keycloak MFA/API/PostgreSQL/worker pasó e incluyó vistas usuarios/servicios/settings, navegación de teclado, denegación de auditoría por rol, BOLA, revocación y logout. Axe: 0 serias/críticas en Overview. Gitleaks acotado a 379 candidatos, dos falsos positivos del GPG_KEY upstream en el reporte Trivy, sin credenciales reales. Trivy: app 5 CRITICAL/96 HIGH; PostgreSQL 4 CRITICAL/123 HIGH; Keycloak OS 4 HIGH; Keycloak Java NOT RUN. El workflow mantiene el gate E2E deliberadamente fallido hasta integrar IdP/browser en CI; CI remoto NOT RUN. Veredicto técnico integral F01 NO-GO; F01 general continúa IN_PROGRESS.
