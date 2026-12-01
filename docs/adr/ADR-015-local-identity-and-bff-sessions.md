# ADR-015 · Identidad interna y sesiones BFF

**Estado:** aceptado para F01-A.2. Fecha: 2026-11-30.

## Decisión

Conservar el adaptador Keycloak/JWKS y el contrato bearer externo de ADR-014. La identidad externa verificada no concede acceso operacional. Los humanos requieren registro interno activo y una sesión local; los servicios requieren registro local activo con coincidencia de issuer, subject y cliente verificado.

Reutilizar users(issuer, subject), UNIQUE, como asociación ExternalIdentity de un usuario humano; no duplicar tablas. Membership delimita organización y rol. La columna active existente representa ACTIVE/DISABLED, expuestos mediante IdentityState; una identidad externa desconocida carece de registro y acceso. PENDING no se implementa porque no existe autorregistro. No se almacena ni se compara correo para vincular cuentas. En A.2 un humano debe tener una única membresía; múltiples membresías fallan de forma cerrada hasta definir selección de ámbito en A.3.

Bootstrap es un CLI local con credenciales administrativas de base de datos, manifiesto privado aprobado por el operador y access token humano verificado recibido por stdin. Un advisory lock transaccional PostgreSQL serializa bootstrap y administración local. Estado singleton lógico, organización, usuario, membresía, catálogo de los siete roles, permisos y auditoría se confirman juntos. Repetición idéntica devuelve el mismo usuario sin reactivar cuentas ni reasignar roles. Parámetros diferentes se rechazan. No hay bootstrap HTTP ni asignación al primer login.

Adoptar BFF con cliente confidencial autosoc-bff: Authorization Code, PKCE S256, state y nonce. Discovery, intercambio, firma RS256, issuer, audience, expiración, azp, nonce y at_hash cuando existe se verifican. El perfil ID token está separado del perfil de access token. El código se intercambia únicamente desde el servidor y se comprueba que ambos tokens describen el mismo subject y cliente.

Los tokens OIDC sólo existen durante el callback y se descartan, incluido cualquier refresh token recibido. PostgreSQL guarda hashes SHA-256 de identificadores aleatorios de 256 bits, sin tokens del proveedor. El verifier PKCE temporal se cifra con Fernet de cryptography; clave fuera de la base y Git. State, nonce y vínculo de navegador se almacenan como hashes. Intentos de cinco minutos y un solo uso, consumidos antes del intercambio, incluso si éste falla.

Cookies host-only __Host-, Secure, SameSite=Lax, Path=/; sesión e intento HttpOnly. Cookie CSRF separada legible por el futuro frontend; logout exige header X-CSRF-Token vinculado por hash a la sesión y Origin exacto. Sin CORS abierto. Respuestas de autenticación no-store y no-referrer. El identificador secreto de sesión sólo se transporta como cookie HttpOnly, nunca en JSON ni auditoría. Su UUID administrativo, distinto, se usa únicamente en CLI y auditoría.

Sesiones de 15 minutos absolutos y cinco minutos de inactividad por defecto, con límites validados. Cada login genera un identificador nuevo y revoca la sesión anterior presentada. No existe renovación ni refresh: se vuelve a OIDC al vencer. Cada petición interna consulta estado local y membresía; revocación/desactivación es efectiva en la siguiente petición después del commit. Un reinicio de FastAPI conserva sesiones. Cambiar la clave Fernet invalida intentos pendientes; no cifra tokens de sesión, que no se guardan.

Servicios usan Client Credentials, nunca sesiones humanas. El CLI admite sólo status:read, alerts:ingest y cases:read para este bloque; no concede rol administrativo. Su contexto incluye permisos preparados, sin declarar implementado RBAC sobre recursos. Cambios de ámbito por repetición se rechazan.

## Consecuencias y límites

Logout cierra la sesión AutoSOC; no termina el SSO de Keycloak ni revoca todos sus JWT. No se usa refresh, no se promete revocar refresh tokens del proveedor, y /auth/me sigue acreditando identidad externa mientras su access token sea válido. Sin back-channel logout ni sincronización inmediata de una desactivación hecha únicamente en Keycloak: una sesión local puede durar hasta su expiración absoluta. Desactivar localmente y revocar sesiones proporciona el control inmediato de AutoSOC.

La autoridad de los CLI depende del acceso OS a las credenciales/manifestos. A.4 deberá limitar roles PostgreSQL y proteger auditoría contra operaciones privilegiadas; A.3 completará RBAC por recurso. Se impide desactivar el último administrador activo de una organización. Recuperación: provisionar un segundo humano previamente verificado, mediante CLI y aprobación local, después desactivar el anterior. No se modifica issuer/subject del primer usuario ni se admite recuperación por email. La recuperación del propio IdP es una operación local separada.

H2/start-dev y las CA de laboratorio no se promueven a producción. Retención/limpieza periódica de intentos y sesiones expirados, rate limiting operativo y despliegue productivo del proveedor siguen pendientes de los bloques de endurecimiento; los registros expirados son rechazados aunque permanezcan almacenados.

## Fuentes oficiales

[OIDC Core: validación de ID token](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation) · [Endpoints Keycloak](https://www.keycloak.org/securing-apps/oidc-layers) · [Administración temporal y recuperación Keycloak](https://www.keycloak.org/server/bootstrap-admin-recovery) · [Fernet](https://cryptography.io/en/latest/fernet/)
