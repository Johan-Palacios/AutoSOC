# Recuperación ante reinicios F01-B

La revalidación usó el harness OIDC/RBAC en un esquema PostgreSQL descartable y reinició sólo autosoc-f01-postgres-1. No se reiniciaron contenedores F00 o CLV.

| Escenario | Resultado observado |
|---|---|
| Reinicio FastAPI | Sesión BFF persistida respondió 200 después del reinicio |
| Reinicio PostgreSQL | API recuperó readiness; sesión BFF y trabajo pending se conservaron |
| Terminación worker después del claim | Tras expirar el lease, el worker restringido recuperó y completó el trabajo |
| Rotación de credencial worker | La contraseña anterior fue rechazada; una conexión nueva con secreto vigente procesó un job |

Resultados completos: [F01-B_REAL_RESULTS.json](F01-B_REAL_RESULTS.json). Son pruebas locales controladas, no HA, pérdida de nodo ni restauración PITR.

Reproducción: [INGESTION_RUNBOOK.md](../../../../infrastructure/f01/INGESTION_RUNBOOK.md). El harness crea y elimina sólo su esquema temporal a3_test_*. No ejecutar en paralelo con otros workers o validaciones.
