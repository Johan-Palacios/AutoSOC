# OIDC de laboratorio para F01-A.1

Keycloak 26.8.2, realm `autosoc-lab`, issuer `https://localhost:58443/realms/autosoc-lab` y audiencia `autosoc-api`. El cliente humano usa Authorization Code con PKCE S256. Los dos clientes de servicio usan Client Credentials. La API responde en `https://localhost:58001/api/v1/auth/me` durante el ensayo.

El laboratorio usa Keycloak en modo de desarrollo con H2 persistente y volumen propio. La administración inicial no se habilita con una contraseña predeterminada. La interfaz de gestión para health checks permanece dentro de la red Docker. El listener HTTP interno del modo de desarrollo no se publica. El tráfico usado por el ensayo de identidad y API valida HTTPS con CA explícita.

## Preparación

Requiere Docker Desktop, Ubuntu WSL y el backend instalado en su entorno virtual. Desde Ubuntu, dentro de `apps/api`, ejecutar `uv sync --locked --extra test`. Ejecutar los comandos siguientes desde la raíz del repositorio. El runtime se guarda fuera de Git y puede seleccionarse con `AUTOSOC_OIDC_RUNTIME`.

```bash
export F01_RUNTIME="$(apps/api/.venv/bin/python infrastructure/runtime_path.py f01)"
export AUTOSOC_F01_PRIVATE_DIR="$F01_RUNTIME"
export OIDC_RUNTIME="${AUTOSOC_OIDC_RUNTIME:-$F01_RUNTIME/oidc-lab}"
apps/api/.venv/bin/python infrastructure/oidc/prepare.py \
  "$OIDC_RUNTIME" \
  --image quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3
```

El generador rechaza sobrescribir un runtime con secretos existentes. Genera CA, certificado con SAN localhost y loopback, una clave TLS y credenciales aleatorias. El realm importado no asigna roles administrativos a los clientes de prueba. Mantener todos los archivos generados fuera de Git.

Iniciar el laboratorio con Docker Compose:

```powershell
docker compose -f "$OIDC_RUNTIME/compose.json" up -d --wait --wait-timeout 240
```

En Linux nativo se puede utilizar un runtime local privado y el mismo archivo Compose generado. El generador produce JSON válido que Compose acepta directamente.

## Ensayo real

Con PostgreSQL F01 activo y el laboratorio saludable:

```bash
apps/api/.venv/bin/python infrastructure/oidc/verify.py \
  "$OIDC_RUNTIME"
```

El ejecutor inicia una instancia HTTPS de FastAPI, verifica Client Credentials, completa el formulario de login de Keycloak mediante un user-agent HTTP con cookies y redirecciones, recibe el código en un callback de loopback, valida state e intercambia el código con el verifier PKCE. Envía ambos access tokens a FastAPI y comprueba rechazos. Los tokens y las credenciales permanecen en memoria. La API de ensayo se detiene al terminar.

El harness humano no crea sesiones de AutoSOC. Su callback HTTP de loopback recibe únicamente el código de un solo uso, con PKCE y state. El IdP y el intercambio de tokens usan HTTPS. El ensayo no representa una validación de interfaz gráfica.

## Pruebas y configuración

`apps/api/.venv/bin/python -m pytest -q apps/api/tests` ejecuta pruebas unitarias y HTTP con issuer simulado. Para incluir PostgreSQL, proporcionar `AUTOSOC_TEST_DATABASE_URL` mediante un entorno local protegido. Las pruebas PostgreSQL crean y retiran esquemas temporales exclusivos.

Para ejecutar la API fuera del harness se requieren `AUTOSOC_DATABASE_URL`, `AUTOSOC_OIDC_ISSUER`, `AUTOSOC_OIDC_AUDIENCE`, `AUTOSOC_OIDC_CA_FILE`, `AUTOSOC_OIDC_HUMAN_CLIENTS` y `AUTOSOC_OIDC_SERVICE_CLIENTS`. Las listas de clientes se codifican como arrays JSON disjuntos. Producción exige HTTPS y clientes configurados. El contexto devuelto por `/auth/me` expresa autenticación, y la autorización empresarial se integrará en el bloque posterior.

Para pausar conservando datos:

```powershell
docker compose -f "$OIDC_RUNTIME/compose.json" stop --timeout 60
```

El generador y los scripts comprueban errores sin imprimir tokens. Evitar sesiones de shell con trazado o capturas de red que incluyan credenciales.

## F01-A.2 · Sesiones e identidad interna

El ensayo anterior corresponde a A.1. El cliente BFF, el CLI administrativo, las sesiones locales persistentes y el recorrido real de A.2 se documentan en [SESSION_RUNBOOK.md](SESSION_RUNBOOK.md). Su implementación conserva /auth/me y separa identidad externa de reconocimiento operacional local.

## F01-A.3 · Autorización

[RBAC_RUNBOOK.md](RBAC_RUNBOOK.md) documenta permisos persistentes, recursos por organización, asignaciones, revocación, validación real y preparación de main local.
