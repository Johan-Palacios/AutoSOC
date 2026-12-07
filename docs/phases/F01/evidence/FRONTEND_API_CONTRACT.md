# Contrato verificado para la interfaz futura

Resumen del OpenAPI real de F01-B: [F01-B_OPENAPI.json](F01-B_OPENAPI.json). Inventario de controles: [F01-B_ROUTE_INVENTORY.json](F01-B_ROUTE_INVENTORY.json). Todas las rutas usan el prefijo /api/v1.

## Sesión e identidad

| Método y ruta | Acceso | Resultado |
|---|---|---|
| GET /api/v1/auth/login | Navegador antes de autenticar | Inicia OIDC Authorization Code/PKCE y MFA requerido por el IdP |
| GET /api/v1/auth/callback | Retorno OIDC | Valida state/nonce/PKCE y establece cookie BFF para identidad local aprovisionada |
| GET /api/v1/auth/session | Cookie BFF | Devuelve sesión e identidad activa |
| GET /api/v1/auth/context | BFF o servicio registrado | Contexto interno, organización y permisos efectivos |
| GET /api/v1/auth/me | Access token verificado | Claims externos verificados; no otorga autoridad local |
| POST /api/v1/auth/logout | Cookie BFF, CSRF y Origin | Revoca la sesión actual |

El cliente web debe usar redirección BFF. No guardar tokens persistentes en almacenamiento del navegador ni confiar en permisos enviados por la interfaz. Producción requiere HTTPS y cookies Secure.

## Consultas protegidas

| Método y ruta | Permiso | Comportamiento |
|---|---|---|
| GET /api/v1/organizations | organization:read | Organización actual del actor |
| GET /api/v1/organizations/{org_id} | organization:read | Organización actual dentro del ámbito |
| GET /api/v1/organizations/{org_id}/alerts | alerts:read | Alertas paginadas y filtradas |
| GET /api/v1/organizations/{org_id}/alerts/{resource_id} | alerts:read | Detalle autorizado |
| GET /api/v1/organizations/{org_id}/cases | cases:read | Casos y estado de procesamiento |
| GET /api/v1/organizations/{org_id}/cases/{resource_id} | cases:read | Detalle autorizado con comprobación SQL de organización |
| GET /api/v1/organizations/{org_id}/audit | audit:read | Auditoría autorizada y paginada |
| GET /api/v1/organizations/{org_id}/audit/{resource_id} | audit:read | Registro autorizado |
| GET /api/v1/system/status | status:read | Estado protegido con sólo datos disponibles |
| GET /api/v1/health/live | Público | Liveness mínimo |
| GET /api/v1/health/ready | Público | API, PostgreSQL y revisión de esquema |

Las colecciones usan cursor opaco, límite acotado y next_cursor opcional. El cursor está ligado al actor, ámbito y consulta. Consultar parámetros exactos en OpenAPI antes de generar clientes.

## Lecturas y cambios administrativos

| Método y ruta | Permiso | Condición |
|---|---|---|
| GET /api/v1/organizations/{org_id}/users y /{resource_id} | users:read | Sólo lectura humana dentro de la organización |
| GET /api/v1/organizations/{org_id}/services y /{resource_id} | services:read | Sólo lectura humana dentro de la organización |
| GET /api/v1/organizations/{org_id}/roles | roles:read | Catálogo y permisos efectivos de cada rol |
| GET /api/v1/organizations/{org_id}/users/{user_id}/role | roles:read | Asignación visible dentro de la organización |
| PUT o DELETE /api/v1/organizations/{org_id}/users/{user_id}/role | roles:manage | Sólo humano, permiso administrativo, CSRF/Origin y protección del último administrador |
| GET /api/v1/organizations/{org_id}/settings | settings:read | Sólo lectura; la respuesta indica editable=false |

## Operaciones administrativas disponibles

El backend expone las rutas anteriores de usuarios, servicios, roles y configuración. No existe alta pública de fuentes ni de usuarios.

## Ingesta de servicio a servicio

POST /api/v1/events requiere Bearer OIDC de servicio, permiso alerts:ingest, registro activo del servicio y de la fuente, organización autorizada e Idempotency-Key. El cuerpo es EventEnvelope, versión 1.0, type alert.created, máximo 64 KiB. Aceptación durable: 202. Replay idéntico: 202 e Idempotent-Replay. Conflicto: 409. La interfaz humana no llama esta ruta.

## Errores

Errores en application/problem+json con type, title, status, detail y request_id/correlation cuando corresponda. Estados esperables: 400/401/403/404, 409, 413, 422, 429 y 503. Tratar 401 con flujo OIDC, 403 como falta de permiso, 404 como no visible, 409 como conflicto, 429 respetando Retry-After y 503 como temporal. No mostrar diagnósticos internos ni guardar tokens en logs del cliente.

## No disponible en F01-B

No existen frontend React, dashboard empresarial, ingesta Wazuh productiva, correlación avanzada, Model Gateway, Telegram, notificaciones productivas, SOAR, enrolamiento real de endpoints ni multi-tenancy empresarial. Un caso sintético no es una métrica real del SOC.
