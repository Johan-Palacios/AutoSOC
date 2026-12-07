# Runbook F01-B · Ingesta y worker

Usar servicios F01 aislados. No iniciar Wazuh/Ollama para pruebas ordinarias. No ejecutar down -v, prune ni eliminar volúmenes. Los secretos permanecen en infrastructure/f01/.runtime, fuera de Git.

## Dependencias

Si el PostgreSQL F01 existente está detenido, iniciar únicamente su contenedor:

    docker start autosoc-f01-postgres-1

Keycloak B tiene proyecto y volumen aislados. Para iniciar o pausar conservando el volumen:

    docker compose -p autosoc-f01-b-oidc -f infrastructure/f01/.runtime/f01-b-oidc/compose.json up -d --wait
    docker compose -p autosoc-f01-b-oidc -f infrastructure/f01/.runtime/f01-b-oidc/compose.json stop --timeout 60

Es Keycloak de laboratorio; no publicar su puerto. Preparación de certificados y clientes: [oidc/README.md](oidc/README.md). El aprovisionamiento local de identidades se describe en [oidc/SESSION_RUNBOOK.md](oidc/SESSION_RUNBOOK.md).

## Migración

Usar migrator y ACL después de upgrade, nunca la identidad API/worker:

    cd apps/api
    AUTOSOC_MIGRATION_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/migrator.url .venv/bin/python -m alembic upgrade head
    cd ../..
    apps/api/.venv/bin/python infrastructure/f01/database.py apply

Revisión esperada: 0004. Validar drift:

    cd apps/api
    AUTOSOC_MIGRATION_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/migrator.url .venv/bin/python -m alembic check

## Servicio y fuente

La ruta necesita cliente OIDC de servicio, identidad interna activa con alerts:ingest y fuente registrada activa para esa organización. No existe aprovisionamiento público de fuentes. El CLI administrativo usa el rol bootstrap separado y deja auditoría. Con variables OIDC configuradas según SESSION_RUNBOOK.md y un token de servicio aprobado enviado sólo por stdin, registrar el cliente:

    AUTOSOC_BOOTSTRAP_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/bootstrap.url apps/api/.venv/bin/python -m autosoc.security.cli register-service --organization <org-uuid> --permission alerts:ingest

Con autoridad OS local, registrar una fuente asociada al servicio y organización:

    AUTOSOC_BOOTSTRAP_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/bootstrap.url apps/api/.venv/bin/python -m autosoc.security.cli register-source --organization <org-uuid> --service <service-uuid> --source <source-uuid> --kind synthetic

Revocarla cuando corresponda:

    AUTOSOC_BOOTSTRAP_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/bootstrap.url apps/api/.venv/bin/python -m autosoc.security.cli revoke-source --organization <org-uuid> --source <source-uuid>

No poner tokens en argumentos o historial; entregarlos por stdin con entrada protegida. Los harness usan clientes Keycloak y fixtures controlados en su esquema temporal.

Para otra instalación, seguir el procedimiento administrativo de identidad aprobado. No copiar secretos de laboratorio ni usar alta de roles como sustituto de concesión de fuente.

## Enviar y consultar evento

Fixture versionada: infrastructure/f01/fixtures/alert_created_v1.json. Enviar POST /api/v1/events con Content-Type application/json, Authorization Bearer de servicio y encabezado Idempotency-Key. Leer el token desde un almacén privado; no pasarlo como argumento visible ni dejarlo en history.

El contrato exige alert.created versión 1.0, UUID, fechas con zona, sin campos extra, cuerpo máximo 64 KiB y organización/fuente autorizadas. 202 significa commit durable. Replay idéntico retorna el recibo; la misma clave con otro contenido da 409. CRITICAL fija prioridad P0.

La consulta requiere sesión OIDC/BFF y cases:read:

    GET /api/v1/organizations/{org_id}/cases
    GET /api/v1/organizations/{org_id}/cases/{case_id}

La organización se valida del lado servidor.

## Worker

El worker lee el archivo privado worker.url:

    AUTOSOC_WORKER_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/worker.url apps/api/.venv/bin/python -m autosoc.worker --health
    AUTOSOC_WORKER_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/worker.url apps/api/.venv/bin/python -m autosoc.worker --drain 100

Para continuo, quitar --drain. Ctrl+C lo detiene sin borrar trabajos. Un lease vencido habilita recuperación; la entrega puede repetirse y el efecto debe ser idempotente.

## Pruebas reproducibles

El runner versionado crea una base de prueba única, migra, aplica roles restringidos, ejecuta Pytest y elimina sólo esa base:

    apps/api/.venv/bin/python infrastructure/f01/run_f01b_tests.py --junit docs/phases/F01/evidence/F01-B_TEST_RESULTS.xml

Para pruebas dirigidas, añadir al final tests/test_ingestion_http.py tests/test_rbac_http.py. El harness real completo requiere PostgreSQL F01 y Keycloak B:

    apps/api/.venv/bin/python infrastructure/f01/oidc/verify_rbac.py infrastructure/f01/.runtime/f01-b-oidc --database-security --f01-b-ingestion

El harness crea y borra su esquema temporal y puede reiniciar PostgreSQL F01. No ejecutarlo junto a otros workers o validaciones.

## Diagnóstico y detención

- 401: revisar issuer, audience, cliente, estado interno; no crear fallback humano.
- 403: revisar permiso y concesión de fuente.
- 404: recurso inexistente o fuera de ámbito.
- 409: conflicto idempotente; resolver en el productor.
- 413/422: tamaño o contrato inválido.
- 429: respetar Retry-After; el limitador es local al proceso.
- 503: revisar readiness, PostgreSQL y revisión; indisponibilidad no es autorización.

Al terminar, detener sólo el proyecto Keycloak B con el comando anterior. Detener API/worker manuales con Ctrl+C. Mantener PostgreSQL F01 activo si el mantenedor lo usaba. Los stops preservan volúmenes. No tocar F00/CLV.
