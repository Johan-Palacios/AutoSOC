# F01 · Aceptación integral

Estado final técnico: **NO-GO**. Los criterios originales conservan sus identificadores; C/D complementan y no sustituyen los requisitos. Los resultados históricos A/B se mantienen.

| Requisito original | Verificación | Estado actual | Evidencia y limitación |
|---|---|---|---|
| RF-ORG-001 | Bootstrap único, transaccional y rechazo de reutilización | PASSED | [F01-A](F01-A_ACCEPTANCE.md), [regresión](evidence/F01_FINAL_TEST_RESULTS.xml) |
| RF-SEC-001 | OIDC y autorización por rol, organización y recurso | PASSED en alcance validado | [F01-A](F01-A_ACCEPTANCE.md), [recorrido real](evidence/F01_FINAL_REAL_RESULTS.json); no certifica multi-tenancy empresarial |
| RNF-SEC-001 | MFA, TLS aplicable, mínimo privilegio, protección de secretos | FAILED | MFA/CA lab, mínimos roles y escaneo candidatos verificados; escaneos de imagen críticos/altos no resueltos. TLS PostgreSQL productivo asignado a F02 por ADR-018 |
| RNF-MAINT-001 | Build versionado, SBOM, pruebas, secrets y gate de CI | FAILED | Locks, regresiones, build, SBOM y análisis local disponibles; CI remoto NOT RUN, gate E2E configurado para fallar y gates de imagen con hallazgos. [CI](evidence/F01_CI_VALIDATION.md) |

Componentes: [F01-A](F01-A_ACCEPTANCE.md) GO formal previo; [F01-B](F01-B_ACCEPTANCE.md) GO técnico y cierre autorizado; [F01-C](F01-C_ACCEPTANCE.md) CONDITIONAL GO técnico; [F01-D](F01-D_ACCEPTANCE.md) NO-GO. F01 permanece **IN_PROGRESS**. No se inicia F02 ni se declara preparación productiva. [Informe integral](F01_REPORT.md) · [runbook](F01_RUNBOOK.md).
