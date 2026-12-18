# Runbook de validación local F01

Este runbook opera sólo el laboratorio F01 con datos sintéticos. No inicia ni modifica F00. No ejecutar `down -v`, prune ni comandos de eliminación de volúmenes. Los secretos ya aprovisionados bajo `$F01_RUNTIME` no deben copiarse ni mostrarse.

## Requisitos y dependencias

- WSL 2/Linux con Docker Desktop disponible.
- Dependencias API sincronizadas por `uv.lock` y Node 22.23.5/npm lockeados por `package-lock.json`.
- PostgreSQL F01 y Keycloak B en sus proyectos/volúmenes aislados. No publicar sus puertos en interfaces públicas.

Ejecutar los comandos desde la raíz del repositorio. Resolver el runtime privado actual antes de operar; el helper selecciona el runtime anterior si contiene las credenciales existentes y falla si hay dos runtimes con datos:

```bash
export F01_RUNTIME="$(apps/api/.venv/bin/python infrastructure/runtime_path.py f01)"
export AUTOSOC_F01_PRIVATE_DIR="$F01_RUNTIME"
export OIDC_RUNTIME="${AUTOSOC_OIDC_RUNTIME:-$F01_RUNTIME/oidc-lab}"
```

Iniciar sólo los servicios F01 documentados en [INGESTION_RUNBOOK.md](INGESTION_RUNBOOK.md). Para Keycloak B, utilizar el proyecto/compose ya existente descrito allí; detenerlo al terminar con `docker compose ... stop --timeout 60`, sin eliminar el volumen. No reiniciar ni modificar contenedores F00/CLV.

## Regresión backend y migraciones

```bash
apps/api/.venv/bin/python infrastructure/run_f01b_tests.py \
  --junit docs/phases/F01/evidence/F01_FINAL_TEST_RESULTS.xml
```

El runner emplea PostgreSQL real, crea su base aislada y falla ante pruebas omitidas. Revisar la migración con el [runbook de ingesta](INGESTION_RUNBOOK.md); no aplicar downgrade a la base persistente.

## Frontend

El Node verificado está en `$F01_RUNTIME/node/node-v22.23.5-linux-x64/bin`. Añadir ese directorio al `PATH` de la sesión actual y ejecutar:

```bash
npm --prefix apps/dashboard ci
npm --prefix apps/dashboard run contract:check
npm --prefix apps/dashboard run typecheck
npm --prefix apps/dashboard run lint
npm --prefix apps/dashboard run format:check
npm --prefix apps/dashboard test
npm --prefix apps/dashboard run build
npm --prefix apps/dashboard audit
```

En el flujo real, la aplicación compilada se sirve desde FastAPI en mismo origen; el navegador es redirigido a Keycloak por OIDC/BFF. Acceder con identidad ya aprovisionada conforme al [runbook de sesiones](oidc/SESSION_RUNBOOK.md), completar MFA del IdP y consultar sólo recursos de la organización autorizada. No almacenar tokens en el navegador ni copiar cookies.

## Recorrido real completo

```bash
apps/api/.venv/bin/python infrastructure/oidc/verify_dashboard.py \
  "$OIDC_RUNTIME"
```

Este harness configura MFA de laboratorio, usa CA explícita, crea un esquema PostgreSQL aislado, aplica migraciones/ACL, registra las identidades aprobadas, ingesta una fixture sintética, procesa el trabajo con el rol worker, inicia FastAPI temporal, verifica UI/denegaciones y elimina sólo su esquema aleatorio. Keycloak debe estar saludable. La herramienta no imprime tokens. Las capturas se sanitizan y guardan en `docs/phases/F01/evidence/screenshots/`.

## Diagnóstico y detención

- 401/403: comprobar la sesión, estado local y permiso; nunca usar headers de usuario/rol como fallback.
- 404: el objeto no existe o está fuera del ámbito permitido.
- 503: revisar PostgreSQL/readiness; dependencia caída no equivale a permiso.
- Si el E2E falla, el helper detiene la API y elimina el esquema temporal en `finally`; inspeccionar errores sin imprimir secretos.
- Detener servicios con `docker compose ... stop --timeout 60` o `docker stop autosoc-f01-postgres-1` sólo si el operador inició ese contenedor para el ensayo. Los comandos stop conservan volúmenes.

## Alcance

La validación usa alertas sintéticas. No integra Wazuh, Ollama ni Telegram; no valida producción, HA, multi-tenancy empresarial, TLS PostgreSQL productivo ni GitHub Actions remoto. F01-D continúa NO-GO mientras los gates de imágenes/CI reporten hallazgos o queden sin ejecutar.

## Comprobar GitHub Actions en la revisión publicada

Cuando el mantenedor autorice y publique la revisión a validar, comprobar que `f01.yml` está en la rama predeterminada para habilitar `workflow_dispatch`. Desde un clon autenticado con permisos de escritura, ejecutar:

```bash
gh workflow run f01.yml --ref <rama-publicada>
gh run list --workflow f01.yml --branch <rama-publicada> --event workflow_dispatch
gh run watch <run-id> --exit-status
gh run view <run-id> --json headSha,conclusion,url,jobs
```

Verificar que `headSha` coincide con la revisión a aceptar y que `required-gate` terminó correctamente. Registrar URL, SHA, resultado y artefactos. Si el workflow se ejecuta mediante pull request, verificar el SHA y el gate de esa ejecución. La comprobación local y una ejecución previa sobre otro SHA se registran por separado.

## Ejecutar el gate E2E aislado en WSL

Con Docker Desktop, Node 22.23.5 y el entorno virtual de API instalados, preparar el frontend y un navegador Playwright:

```bash
npm --prefix apps/dashboard ci
npm --prefix apps/dashboard run build
cd apps/dashboard
npx playwright install chromium
cd ../..
export F01_E2E_SCREENSHOTS=/tmp/autosoc-f01-browser
export F01_E2E_EVIDENCE=/tmp/autosoc-f01-browser/result.json
apps/api/.venv/bin/python infrastructure/run_e2e_ci.py
```

El runner requiere `certutil` de NSS. Puede recibir `F01_E2E_CERTUTIL` con la ruta al binario local y `F01_E2E_CHROME` con una ruta a Chrome si se usa el navegador del equipo. Aprovisiona sus propios proyectos Compose de PostgreSQL y Keycloak en loopback. Los fallos de readiness, identidad o navegador devuelven un código distinto de cero.

## PostgreSQL endurecido para la verificación de CI

Desde la raíz del repositorio, construir la imagen de PostgreSQL que usan los jobs F01:

```bash
docker build --file infrastructure/postgres.Dockerfile \
  --tag autosoc-f01-postgres:17.12-alpine-gosu-go1.27.5 .
F01_E2E_POSTGRES_IMAGE=autosoc-f01-postgres:17.12-alpine-gosu-go1.27.5 \
  apps/api/.venv/bin/python infrastructure/run_e2e_ci.py
```

El runner crea una instancia descartable con puerto de loopback. El laboratorio persistente continúa con su propia configuración. GitHub Actions construye esta misma receta en los jobs de backend, escaneo y E2E. El gate agregado exige que todos sus jobs concluyan con éxito.
