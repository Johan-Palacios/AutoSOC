# F01 · Aceptación integral

Estado final técnico: **NO-GO**. Los criterios originales conservan sus identificadores; C/D complementan y no sustituyen los requisitos. Los resultados históricos A/B se mantienen.

| Requisito original | Verificación | Estado actual | Evidencia y limitación |
|---|---|---|---|
| RF-ORG-001 | Bootstrap único, transaccional y rechazo de reutilización | PASSED | [F01-A](F01-A_ACCEPTANCE.md), [regresión](evidence/F01_FINAL_TEST_RESULTS.xml) |
| RF-SEC-001 | OIDC y autorización por rol, organización y recurso | PASSED en alcance validado | [F01-A](F01-A_ACCEPTANCE.md), [recorrido real](evidence/F01_FINAL_REAL_RESULTS.json); no certifica multi-tenancy empresarial |
| RNF-SEC-001 | MFA, TLS aplicable, mínimo privilegio, protección de secretos | FAILED | MFA/CA lab, mínimos roles y escaneo candidatos verificados; escaneos de imagen críticos/altos no resueltos. TLS PostgreSQL productivo asignado a F02 por ADR-018 |
| RNF-MAINT-001 | Build versionado, SBOM, pruebas, secrets y gate de CI | FAILED | Locks, regresiones, build, SBOM y análisis local disponibles; CI remoto NOT RUN, gate E2E configurado para fallar y gates de imagen con hallazgos. [CI](evidence/F01_CI_VALIDATION.md) |

Componentes: [F01-A](F01-A_ACCEPTANCE.md) GO formal previo; [F01-B](F01-B_ACCEPTANCE.md) GO técnico y cierre autorizado; [F01-C](F01-C_ACCEPTANCE.md) CONDITIONAL GO técnico; [F01-D](F01-D_ACCEPTANCE.md) NO-GO. F01 permanece **IN_PROGRESS**. No se inicia F02 ni se declara preparación productiva. [Informe integral](F01_REPORT.md) · [runbook](../../runbooks/F01/FOUNDATION_RUNBOOK.md).

## Revalidación sobre `fc236d7`

RF-ORG-001 y RF-SEC-001 conservan la evidencia histórica y la regresión backend de 251 pruebas. RNF-SEC-001 sigue fallido por los hallazgos de imagen pendientes. RNF-MAINT-001 sigue fallido hasta verificar la ejecución remota sobre la revisión que contiene el gate real y resolver el gate de imágenes. Los nuevos resultados de F01-C y F01-D se registran en sus matrices. [Regresión](evidence/F01_REMEDIATION_TEST_RESULTS.xml) · [Seguridad](evidence/F01_REMEDIATION_SECURITY.json).

## Remediación de F01 · seguimiento

PostgreSQL endurecido para CI pasó la suite de 251 pruebas, sin fallos ni omisiones, sobre el artefacto Linux exacto registrado en la evidencia Trivy. El workflow se validó con actionlint 1.7.12 y el gate agregado se verificó con un caso positivo y 15 negativos. GitHub Actions remoto sigue pendiente para esta revisión. El estado integral permanece NO-GO por los hallazgos altos de aplicación y Keycloak. [Imágenes](evidence/F01_IMAGE_REMEDIATION.json) · [CI](evidence/F01_CI_VALIDATION.md).
