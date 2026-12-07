# F01-B · Informe de implementación y verificación

**Fecha:** 6 de diciembre de 2026  
**Rama:** main  
**Estado general F01:** IN_PROGRESS  
**Veredicto F01-B:** GO técnico dentro del alcance validado

## Resultado

Se implementó una ruta operacional para alertas sintéticas. La API valida el evento, acepta sólo una identidad de servicio OIDC activa, con permiso y fuente registrados, verifica organización, persiste alerta/caso/outbox/job/auditoría en una transacción y confirma después del commit. Un worker PostgreSQL restringido procesa el trabajo con lease, fencing, reintentos y ledger idempotente. Un usuario BFF consulta el caso con RBAC y ámbito organizacional.

El flujo no requiere Wazuh, Ollama ni Telegram. No se implementaron frontend, correlación empresarial, ingesta definitiva de Wazuh ni SOAR. El resultado no declara preparación para producción.

## Verificaciones ejecutadas

- PostgreSQL F01 avanzó aditivamente de revisión 0003 a 0004. Una copia privada previa se verificó mediante restauración en una base descartable. La migración preservó los datos históricos de auditoría/jobs. Alembic check no detectó drift.
- Regresión completa con el runner versionado: **239 PASSED, 0 FAILED, 0 SKIPPED**, 134.56 s, sobre base PostgreSQL descartable con roles operativos. La línea base previa de 230 pruebas permanece preservada.
- Pruebas focalizadas: 48 PASSED en una base PostgreSQL temporal.
- Recorrido real: Keycloak → OIDC Client Credentials y sesión BFF → identidad/RBAC → API como autosoc_f01_api → PostgreSQL → worker autosoc_f01_worker → auditoría protegida → consulta BFF.
- Ingesta: primera petición 202, replay idéntico 202 y conflicto 409. Anónimo, bearer humano y audience incorrecta rechazados. Organización cruzada 404; fuente inválida/revocada 403; servicio desactivado 401.
- Reinicios de FastAPI y PostgreSQL conservaron sesión BFF/trabajo pendiente. La caída tras claim se recuperó al expirar el lease.
- El caso CRITICAL se creó antes del worker; severidad original/efectiva CRITICAL, prioridad P0 y sugerencia de IA vacía.
- UPDATE, DELETE, TRUNCATE y SET OWNER sobre objetos protegidos de auditoría se rechazaron para API y worker.
- Carga pequeña: 100 eventos concurrentes, 100 aceptados, 0 fallos, 37.18 eventos/s; p50 257.06 ms, p95 331.27 ms y p99 394.35 ms.
- Inventario de seguridad: 27 operaciones API, 35 combinaciones de método/ruta, 19 operaciones protegidas y 0 sin clasificar.
- Gitleaks offline: 317 candidatos Git, 2,224,326 bytes, sin hallazgos. pip-audit 2.10.1 no reporta vulnerabilidades Python conocidas.
- Al cierre, Keycloak del ensayo B se detuvo con Compose stop conservando su volumen; PostgreSQL F01 quedó saludable. Wazuh y Ollama permanecieron apagados. Los servicios CLV preexistentes no se modificaron.
- Ruff no está instalado en el entorno virtual backend; no se declara un resultado de lint. Compilación Python y pruebas sí se ejecutaron. El pipeline integral pertenece a F01-D.

## Diseño y decisiones

La migración 0004 agrega registros de fuentes/recibos y ledger de efectos, y conserva el sobre de origen como JSON. POST /api/v1/events usa la variante estricta alert.created del sobre V06. La transacción crea alerta y caso antes de cualquier tarea opcional. Se mantiene severidad crítica como P0.

Se reutilizan ADR-011 y ADR-012. No se creó un ADR adicional porque no se incorporó patrón durable nuevo ni formato de evento incompatible: DSS v0.2.0 conserva el sobre de eventos v0.1.0. El contrato OpenAPI real está versionado en la evidencia.

## Seguridad e identidad

La ruta de ingesta exige token OIDC de servicio, permiso local alerts:ingest, registro activo de servicio/fuente y organización coincidente. El frontend no es autoridad de permisos ni organización. Las consultas de caso se filtran por actor y organización en SQL. El worker no obtiene permisos administrativos.

Los roles operativos de PostgreSQL no pueden modificar estructura, roles ni auditoría append-only. Esto es protección contra cuentas operativas, no inmutabilidad frente a owner/DBA.

## Límites y riesgos residuales

- Keycloak de laboratorio y TLS de prueba; PostgreSQL F01 permanece en loopback sin TLS. TLS productivo con CA e identidad del servidor se conserva como condición de F02 según la documentación vigente.
- Rate limiting en memoria por proceso; para múltiples réplicas necesita coordinación compartida.
- OpenAPI, Swagger y ReDoc continúan públicos por defecto en FastAPI; restringir antes de producción.
- Rendimiento medido en una muestra Docker Desktop/WSL, sin SLO ni capacidad empresarial.
- El worker ofrece entrega al menos una vez. No se promete exactamente una vez a proveedores externos.
- Alta de fuentes queda en el CLI administrativo local; no existe API pública de autoservicio.
- No se ejecutaron CI remoto, Docker Scout de imágenes ni análisis OS de contenedores.
- El entorno local carece de Ruff; la lint/CI integral sigue pendiente en su bloque correspondiente.
- F00 mantiene CONDITIONAL GO 17/20 y excepciones documentadas.

## Dependencias y reproducción

uv.lock no se modificó. uv lock --check se había ejecutado con éxito antes de la validación final; el binario uv no estaba disponible en PATH al repetirlo en esta sesión. El reporte pip-audit está en [F01-B_DEPENDENCY_AUDIT.json](evidence/F01-B_DEPENDENCY_AUDIT.json).

Comandos de pruebas y operación: [INGESTION_RUNBOOK.md](../../../infrastructure/f01/INGESTION_RUNBOOK.md). Aceptación individual: [F01-B_ACCEPTANCE.md](F01-B_ACCEPTANCE.md).

## Estado de Git y veredicto

Rama local main sobre el commit 8564b97 al iniciar la implementación, adelantada dos commits respecto de origin/main. El cierre documental histórico de F01-A ya estaba staged y se preservó. Los cambios de F01-B permanecen sin commit; no se hizo push ni merge.

## Inventario de cambios

- API existente ampliada: config.py, database_policy.py, main.py, persistence/models.py, persistence/resources.py, persistence/work.py, resource_routes.py, security/cli.py, security/internal.py, security/operational.py y worker.py.
- Contrato y persistencia nuevos: migrations/versions/0004_operational_ingestion.py, domain/events.py, ingestion_routes.py, persistence/ingestion.py, persistence/schema_revision.py, request_limits.py y security/limits.py.
- Pruebas: test_ingestion_http.py y ajustes a pruebas de RBAC/migraciones; runner reproducible infrastructure/f01/run_f01b_tests.py.
- Harness/herramientas: F01-B scenarios, recuperación de worker abandonado, exportación OpenAPI, validación de migración y actualización del inventario de rutas/backup de laboratorio.
- Documentación/evidencia: STATUS.md, F01-B plan/aceptación/informe, runbook, plan/adenda originales preservados, JUnit base/final, JSON real/dependencias/migración/recursos/OpenAPI/rutas y guías de ingesta, procesamiento, reinicio, flujo, rendimiento, seguridad y contrato web.
- Permanecen staged únicamente F01-A_ACCEPTANCE.md, F01-A_REPORT.md y su cambio histórico en STATUS.md; la porción F01-B está unstaged.

**F01-B: GO técnico dentro del alcance sintético/local verificado, recomendado para aceptación del mantenedor. F01 general: IN_PROGRESS.** No se inicia F01-C automáticamente y no se declara AutoSOC listo para producción.
