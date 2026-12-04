# Autorización de recursos · F01-A.3

Fecha: 2026-12-03. Resultado: PASSED. [Inventario completo de 29 operaciones](F01-A3_ROUTE_INVENTORY.json) · [JUnit](F01-A3_TEST_RESULTS.xml) · [Resultados reales](F01-A3_REAL_RESULTS.json).

## Política HTTP y ámbito

401: credencial/sesión o identidad local no válida. 403: identidad reconocida sin permiso. 404: recurso inexistente o no visible; la respuesta no distingue objeto ajeno. 409: conflicto de seguridad. 422: validación/cursor inválido sin reflejar entradas. 503: dependencia indisponible, sin fallback permisivo.

Toda operación nueva tiene permiso explícito y ámbito del servidor. La prueba de inventario recorre los routers incluidos de FastAPI 0.165.0, contrasta sus rutas con OpenAPI y verifica la dependencia de permiso de las 18 operaciones nuevas. El inventario también explica salud pública, ciclo OIDC, identidad propia y documentación de laboratorio.

## Superficie nueva

Bajo /api/v1:

| Método / ruta | Permiso | Restricción |
|---|---|---|
| GET /system/status | status:read | Identidad interna activa |
| GET /organizations y /organizations/{org_id} | organization:read | Sólo organización del actor |
| GET /organizations/{org_id}/alerts y /{resource_id} | alerts:read | SQL por organización |
| GET /organizations/{org_id}/cases y /{resource_id} | cases:read | SQL y relación alerta del mismo ámbito |
| GET /organizations/{org_id}/users y /{resource_id} | users:read | Humano y membresías locales |
| GET /organizations/{org_id}/services y /{resource_id} | services:read | Humano y servicios locales |
| GET /organizations/{org_id}/roles | roles:read | Humano; catálogo de sólo lectura |
| GET /organizations/{org_id}/users/{user_id}/role | roles:read | Humano y usuario local |
| PUT/DELETE /organizations/{org_id}/users/{user_id}/role | roles:manage | Administrator humano, CSRF, no cambios propios |
| GET /organizations/{org_id}/audit y /{resource_id} | audit:read | Humano; sólo eventos del ámbito |
| GET /organizations/{org_id}/settings | settings:read | Humano; vista permitida global, no edición |

Los endpoints existentes /auth/me, /auth/context y /auth/session conservan sus significados; contexto/sesión incorporan permisos vigentes. /auth/me sólo acredita identidad externa. Salud pública no revela configuración ni credenciales. Los tres endpoints existentes de documentación/esquema siguen públicos en laboratorio; su restricción de despliegue productivo permanece para endurecimiento.

## Listados y relaciones

Colecciones operacionales: limit 1–100, cursor, q acotada; status sólo para casos, severity sólo para alertas. Búsqueda literal parametrizada, sin SQL/DSL ni comodines introducidos por q. Campos de consulta desconocidos se rechazan. items, total y next_cursor usan el mismo ámbito y filtros.

Cursor autenticado con derivación HKDF y Fernet, base64 canónico y TTL de cinco minutos, ligado a actor, organización, recurso, permiso, límite y filtros. Se rechazaron alteraciones de cursor, cambio de consulta, límite, expiración y ámbito. La validación estricta corrigió la aceptación que permite el decodificador base64 tolerante al añadir bytes tras padding; no se redujo la prueba.

Orden UUID ascendente permite avanzar sin duplicar IDs existentes; no se promete snapshot estable frente a inserciones concurrentes. El total siempre permanece limitado al ámbito. Consultas de casos exigen organización coincidente en su alerta; un vínculo inconsistente queda invisible.

## Evidencia negativa

PostgreSQL real con dos organizaciones y fixtures synthetic-a3-* demuestra detalles propios, objetos ajenos/inexistentes equivalentes, manipulación de ruta org_id, campos organizacionales en query rechazados, búsquedas/conteos sin datos ajenos y paginación completa sin fuga.

Las modificaciones ajenas se prueban sobre las asignaciones de roles, única escritura operacional añadida. No hay endpoint de modificación de casos, configuración, ingesta completa ni eliminación de evidencias.

La auditoría registra actor, recurso solicitado y ámbito autorizado sin consultar/divulgar el propietario ajeno. Metadatos sólo incluyen permiso y cambios de rol, nunca payloads, tokens ni claves.

Este es aislamiento inicial por ámbito en aplicación; no certificación multi-tenant, RLS ni protección de roles PostgreSQL. A.4/A.5 y otros bloques F01 permanecen pendientes.
