# Ejecución integral de F01

Inicio: 6 de diciembre de 2026. Rama main, HEAD 8564b97. Los cambios anteriores staged y no staged se preservan. La especificación autorizada se conserva en F01_COMPLETION_PLAN.md.

| ID | Objetivo y archivos | Dependencia | Responsable | Criterio de finalización | Estado | Evidencia |
|---|---|---|---|---|---|---|
| F01-I01 | Inspección y regresión inicial; evidencia de pruebas | PostgreSQL F01 | Principal | Línea base ejecutada con base descartable y sin omisiones | PASSED | 239 PASSED, 0 FAILED, 0 SKIPPED, 168.39 s; evidence/F01_COMPLETION_BASELINE_TEST_RESULTS.xml |
| F01-I02 | Frontend React/TypeScript en apps/dashboard | Contratos API B | Frontend | Vistas reales, RBAC, accesibilidad y build | PASSED (con condición de accesibilidad) | F01-C_ACCEPTANCE.md, F01_FRONTEND_VALIDATION.md |
| F01-I03 | Integración API/BFF, proyecciones y seguridad | F01-B | Backend | Rutas de lectura autorizadas, sesión y contratos verificados | PASSED | F01-C_ROUTE_INVENTORY.json, F01_FINAL_REAL_RESULTS.json |
| F01-I04 | Calidad, seguridad y CI en infrastructure y .github | F01-B | DevSecOps | Checks reproducibles, secretos y vulnerabilidades documentados | FAILED | F01-D_ACCEPTANCE.md, F01_SECURITY_RESULTS.json |
| F01-I05 | Navegador real, regresión integral y auditoría independiente | I02–I04 | Principal/auditor | Recorrido OIDC/MFA, pruebas negativas y evidencia reproducible | PASSED | F01_FINAL_REAL_RESULTS.json; auditoría evidencia bloqueos CI/imagen |
| F01-I06 | Matrices, informes y veredicto F01 | I01–I05 | Principal | Trazabilidad de requisitos originales y 25 criterios C/D; veredicto fundado | PASSED (veredicto NO-GO) | F01-C/D_ACCEPTANCE.md, F01_REPORT.md |

Node Linux 22.23.5 se instaló en runtime privado F01 desde nodejs.org con SHA-256 verificado. uv 0.9.30 se encontró en el entorno virtual; lock --check pasó en la inspección previa. CI remoto no se ejecutará sin push autorizado.

La inspección del 6 de diciembre confirma los 25 criterios B PASSED en la evidencia existente y el flujo real Keycloak/PostgreSQL/worker. El mantenedor autorizó expresamente el cierre formal de F01-B en la especificación de esta intervención; se registra **F01-B COMPLETED**, dentro del alcance sintético previamente validado. La base F01 conserva los siete registros de auditoría y tres trabajos históricos. F01 general sigue IN_PROGRESS.

Ruff identificó 98 diagnósticos al inicio de la configuración de calidad; el resultado es FAILED hasta corregirlos y repetir la comprobación. No se aplica corrección automática indiscriminada.

Actualización 7 de diciembre: regresión integral final **251 PASSED, 0 FAILED, 0 SKIPPED** en base PostgreSQL descartable. Ruff lint/formato, lock Python, mypy del dominio y controles frontend pasan; Vitest **9/9** y npm audit 0. El recorrido final Chrome/Keycloak MFA/API/PostgreSQL/worker pasó e incluyó vistas usuarios/servicios/settings, navegación de teclado, denegación de auditoría por rol, BOLA, revocación y logout. Axe: 0 serias/críticas en Overview. Gitleaks acotado a 379 candidatos, dos falsos positivos del GPG_KEY upstream en el reporte Trivy, sin credenciales reales. Trivy: app 5 CRITICAL/96 HIGH; PostgreSQL 4 CRITICAL/123 HIGH; Keycloak OS 4 HIGH; Keycloak Java NOT RUN. El workflow mantiene el gate E2E deliberadamente fallido hasta integrar IdP/browser en CI; CI remoto NOT RUN. Veredicto técnico integral F01 NO-GO; F01 general continúa IN_PROGRESS.

## Remediación aprobada · línea base `fc236d7`

La inspección inicial de Git confirmó `main` en `fc236d7fa27f6db03a2e49e9507703ee6ee3fb7d`, coincidente con la referencia local `origin/main`. El índice estaba vacío. La configuración de proyecto `.codex/config.toml` apareció como archivo local sin rastrear al iniciar esta intervención. Se comprobó que contiene los defaults aprobados y que el TOML es válido.

| Trabajo | Responsable | Estado | Comprobación de salida |
|---|---|---|---|
| Imágenes, cobertura Java y Gitleaks | Luna SEC | IN_PROGRESS | Comparación por digest, SBOM, clasificación, reescaneo y verificación de secretos |
| Gate E2E y entorno aislado | Luna CI | IN_PROGRESS | Comando local/CI común, validación de workflow y fallo efectivo del gate |
| Paginación, auditoría y accesibilidad | Luna QA | IN_PROGRESS | Evidencias reales para C-013, C-019 y C-022 |
| Integración y aceptación | Sol | IN_PROGRESS | Evidencias integradas, regresión, actualización de matrices y veredicto |

Se solicitó `gpt-6-luna` con razonamiento medio para las tres líneas. Se registrará el modelo efectivo cuando el entorno lo exponga.

Comprobaciones preliminares en WSL sobre la línea base y el código de aplicación sin cambios Python: `uv lock --check` resolvió 40 paquetes, Ruff aprobó lint y 51 archivos ya formateados, mypy aprobó los cuatro módulos del dominio y `pip-audit` con hashes no reportó vulnerabilidades conocidas. La regresión PostgreSQL se reserva para la integración de los tres frentes.

La regresión backend de remediación terminó con **251 aprobadas, 0 fallos y 0 omisiones** en PostgreSQL descartable. Evidencias nuevas: [JUnit](evidence/F01_REMEDIATION_TEST_RESULTS.xml) y [auditoría Python](evidence/F01_REMEDIATION_PIP_AUDIT.json). La comprobación frontend obtuvo 9/9, lint, formato, tipos, contrato y auditoría npm aprobados. La prueba del nuevo recorrido aislado sigue separada de esos resultados.

### Reanudación del 14 de diciembre de 2026

El runner aislado llegó a Chrome con TLS, sesión autenticada, paginación de alertas y un caso procesado. El intento terminó con un timeout al buscar ese caso en la primera página de Procesamiento. La URL del navegador ahora toma el puerto asignado por el runner y la comprobación de Casos y Procesamiento sigue el cursor cuando el registro está en la segunda página. Sintaxis JavaScript y Prettier pasan. La repetición completa sigue pendiente de resultado.

## Resultado local del 14 de diciembre de 2026

La repetición integrada finalizó con código 0 y se guardó el JSON sanitizado. Continúan pendientes el cierre de hallazgos de imagen, GitHub Actions sobre la revisión nueva y la revisión manual de accesibilidad. [E2E local del 14 de diciembre](evidence/F01_REMEDIATION_E2E.json).

## Remediación de F01 · seguimiento

PostgreSQL endurecido para CI pasó la suite de 251 pruebas, sin fallos ni omisiones, sobre el artefacto Linux exacto registrado en la evidencia Trivy. El workflow se validó con actionlint 1.7.12 y el gate agregado se verificó con un caso positivo y 15 negativos. GitHub Actions remoto sigue pendiente para esta revisión. El estado integral permanece NO-GO por los hallazgos altos de aplicación y Keycloak. [Imágenes](evidence/F01_IMAGE_REMEDIATION.json) · [CI](evidence/F01_CI_VALIDATION.md).

## Resultado final de la revisión a 320 px

Verificación final: E2E local con PostgreSQL endurecido y reflujo a 320 px aprobado, 29 comprobaciones axe sin hallazgos serios/críticos. GitHub Actions configurado y validado localmente. El gate de imágenes sigue bloqueado por los resultados de la aplicación y Keycloak. Pendiente la ejecución remota sobre la revisión publicada. [Evidencia del navegador](evidence/F01_320PX_ACCESSIBILITY.json).
