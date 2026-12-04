# ADR-016 · Autorización persistente por acción y recurso

Estado: aceptado para F01-A.3. Fecha: 2026-12-03. Complementa ADR-014/015.

## Decisión

Mantener OIDC, BFF y registro local. Los humanos operan mediante sesión local; los servicios mediante access token y registro activo. PostgreSQL es autoridad operacional: Membership → RoleDefinition → RoleGrant → PermissionDefinition. La matriz Python inicializa instalaciones nuevas y sirve de contrato, sin fallback de permisos durante solicitudes.

Se conserva un único rol por usuario/organización y el rechazo de múltiples membresías ambiguas. Revocar significa role=NULL, conservando la membresía y su FK desde UserSession. No se exige nuevo login: estado, membresía y permisos se consultan en cada solicitud. Se garantiza efecto en solicitudes iniciadas después del commit; no se promete cancelar solicitudes ya autorizadas en curso.

Los servicios usan sus permisos persistidos, limitados al catálogo status:read, alerts:ingest y cases:read. No adquieren roles humanos. Claims externos de rol/organización y headers arbitrarios no conceden autoridad. alerts:ingest permanece preparado sin exponer ingesta HTTP.

## Matriz y delegación

Conservar permisos anteriores. Administrator añade users:read, services:read, roles:read, settings:read. Security Manager añade settings:read. Ningún rol obtiene privilegios SOAR. Auditor conserva audit:read; Administrator no lo recibe implícitamente. Executive Viewer sigue sin acceso a casos/alertas individuales.

Decisión confirmada por el mantenedor: Administrator humano con roles:manage puede asignar cualquiera de los siete roles a otro humano de su organización. Ese permiso expresa autoridad de delegación, distinta de poder ejecutar personalmente todas las acciones delegadas. Cambios propios siempre rechazados; tampoco hay asignaciones a servicios, entre organizaciones ni edición de la matriz global mediante API.

El bloqueo transaccional administrativo existente se adquiere antes de bloquear sesiones/membresías para evitar invertir el orden usado por desactivación CLI. Tras adquirirlo se releen actor, estado y rol. Cambio y auditoría son una transacción. Último administrador activo protegido también frente a desactivaciones concurrentes. Duplicados son idempotentes y auditados.

## Recursos y API

Permiso antes de buscar recursos sensibles; consultas SQL incluyen el ámbito validado. Listados, filtros, conteos, detalles y relaciones caso–alerta se restringen por organización. No se recuperan datos de todas las organizaciones para filtrarlos después.

401: credencial/sesión/identidad local inválida. 403: identidad reconocida sin permiso o delegación prohibida. 404: objeto inexistente o no visible, con respuesta equivalente. 409: conflicto con invariantes. 422: entrada/cursor inválido, sin reflejar valores. 503: dependencia/resolución indisponible; nunca acceso por fallback.

Unidad de trabajo por operación protegida: autenticación local, resolución, lectura/cambio y auditoría. Se confirma antes de responder éxito. Rechazos se auditan en otra transacción tras rollback. Si la dependencia impide auditar, no se sirve la operación; se registra diagnóstico sanitizado cuando sea posible.

Cursores Fernet con clave derivada HKDF de la clave privada existente y propósito distinto. Se vinculan a actor, organización, recurso, permiso, límite y filtros; TTL 300 segundos y base64 canónico. AUTOSOC_PAGINATION_KEY_FILE permite una clave independiente para despliegues sólo de servicios; por defecto usa session_key_file. Sin clave no se habilitan listados con una clave temporal insegura. Orden UUID ascendente estable, sin promesa de snapshot global ante altas concurrentes.

Escrituras con cookies requieren Origin exacto y X-CSRF-Token de A.2. OpenAPI documenta permiso, tipo de autenticación y CSRF. Las rutas de identidad propia no acreditan acceso a recursos operacionales.

## Migración y límites

0003 añade role nullable/FK y metadatos de auditoría. Catálogo vacío recibe defaults; catálogos existentes conservan concesiones y sólo reciben extensiones explícitas. Bootstrap repetido no restaura grants retirados. Roles desconocidos bloquean la migración; downgrade con role=NULL se rechaza para no perder revocaciones.

La lectura settings es una vista permitida de ai_enabled global; no se introduce un almacén de configuración por organización ni edición remota. No hay CRUD general, ingesta operacional ni eliminación de evidencia.

Sin RLS empresarial, nuevos roles PostgreSQL ni auditoría inmutable: A.4 conserva esos controles. El worker de procesamiento existente sigue usando PostgreSQL; este bloque restringe identidades de servicio en API, sin declarar validado mínimo privilegio de su conexión de base de datos. A.5 y el resto de F01 siguen pendientes. No constituye certificación multi-tenant ni preparación productiva.

[Dependencias FastAPI](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/) · [Transacciones SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html) · [Bloqueos PostgreSQL 17](https://www.postgresql.org/docs/17/explicit-locking.html) · [Autorización OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
