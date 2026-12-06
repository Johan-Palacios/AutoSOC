# Perfil verificado de seguridad F01-A

Fecha: 2026-12-05. Complementa el modelo de amenazas histórico sin modificar F00.

Límites de confianza: Keycloak firma identidad y exige MFA humano; PostgreSQL resuelve identidad/estado/roles locales; la API aplica permisos y organización; los workers tienen otra conexión restringida; bootstrap/migraciones son administración local separada. Claims externos y headers de usuario/rol/org no otorgan autoridad operacional.

Cookies host-only Secure/HttpOnly/SameSite=Lax para sesión/intento; CSRF vinculado y Origin exacto para mutaciones con cookie. Tokens del proveedor no se persisten ni se devuelven por el BFF. Las sesiones opacas se almacenan por hash y expiran por tiempo absoluto/inactividad. Logout/revocación local son efectivos tras commit; no terminan por sí solos todo el SSO externo.

OIDC valida firma, algoritmo, issuer/audience/exp, cliente, perfiles de ID/access token, discovery/JWKS y CA. Fuente de confianza configurada; no claves arbitrarias del token. IA y Telegram no son dependencias de autenticación, casos ni procesamiento durable.

Auditoría append-only frente a credenciales operativas; DBA/owner siguen dentro de la confianza. No hay WORM ni firma criptográfica del actor. Operación/auditoría obligatoria son atómicas; durante caída total PG no se garantiza registro durable de rechazos.

Las rutas sensibles se verifican desde dependencias y OpenAPI; salud y ciclo OIDC tienen excepciones explícitas. /auth/me sólo verifica identidad externa: no concede permisos ni acceso a datos locales. Documentación pública corresponde al laboratorio y no contiene secretos.

TLS PG y separación productiva se aceptarán en F02. Deben probarse CA/certificados, hostname, rechazo de texto plano, todos los procesos y rotación. Persisten H2/start-dev, usuario OS compartido, cuotas/rate limiting global y retención periódica del entorno operacional. La defensa contra intentos repetidos de contraseña/OTP se verifica en el IdP.

[Validación](../phases/F01/evidence/SECURITY_VALIDATION.md) · [Rutas](../phases/F01/evidence/F01-A5_ROUTE_INVENTORY.json) · [Riesgos/hallazgos](../phases/F01/evidence/SECURITY_FINDINGS.json) · [ADR-018](../adr/ADR-018-security-acceptance-and-required-human-mfa.md).
