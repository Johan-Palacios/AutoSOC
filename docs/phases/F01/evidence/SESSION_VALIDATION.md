# Validación de sesiones · F01-A.2

Fecha: 2026-11-30. Resultado: **PASSED**, incluyendo Keycloak real.

## Recorrido real

El harness HTTP inicia FastAPI HTTPS, mantiene cookies como user-agent, usa el formulario real del IdP y sigue Authorization Code con PKCE hasta el callback AutoSOC. No utiliza ROPC ni sustituye dependencias de autenticación.

| Comprobación | Observado |
|---|---|
| Humano externo válido antes de registro | 401 |
| Callback, resolución local y sesión tras bootstrap | 200, organización esperada |
| Consulta con la misma cookie después de reiniciar el proceso API | 200 |
| Revocación de una sesión por CLI y reutilización | 401 |
| Logout con CSRF y Origin correctos | 200 |
| Consulta después de logout | 401 |
| Expiración absoluta, persistida en PostgreSQL | 401 |
| Cuenta desactivada por CLI, sesión preexistente | 401 |
| Nuevo login del usuario desactivado | 401 |

[Resultados sanitizados](F01-A2_REAL_RESULTS.json) · [Harness](../../../../infrastructure/f01/oidc/verify_sessions.py).

## Pruebas HTTP y criptográficas

[Pruebas de sesiones](../../../../apps/api/tests/test_sessions_http.py) usan PostgreSQL real y un intercambio del proveedor explícitamente simulado. Cubren cookies, ausencia de tokens/IDs secretos en JSON, state incorrecto, falta de vínculo de navegador, intento expirado, callback repetido, código inválido, proveedor indisponible, usuario desconocido/desactivado y rechazo de un cliente de servicio en el callback humano.

Cubren expiración absoluta e inactividad, revocación individual/todas, rotación en nuevo login, logout, reutilización, solicitud sin sesión y CSRF ausente/incorrecto/origen distinto. El contexto relee el rol desde la base y rechaza membresías con ámbito ambiguo. La auditoría conserva actor y Correlation ID del logout; los valores secretos no aparecen en caplog ni auditoría.

[Pruebas de perfil ID token](../../../../apps/api/tests/test_bff_validation.py) usan firmas RSA y JWKS simulados: nonce correcto/incorrecto/ausente, issuer, audience, azp, expiración, tipo de token y at_hash. El ID token sigue rechazado como access token. La suite heredada conserva pruebas de firma, algoritmo, discovery, caída del proveedor y rotación de claves.

## Garantías y límites

Sesiones opacas: 15 minutos absolutos y cinco de inactividad por defecto; se pueden acortar dentro de los límites de configuración. No hay renovación ni persistencia de tokens OIDC. Clave Fernet fuera de PostgreSQL/Git para verifier temporal; cookies Secure, HttpOnly para sesión/intento, SameSite=Lax y prefijo __Host-. CSRF separado vinculado por hash y comprobación de Origin en logout.

El cierre es local. Keycloak puede conservar SSO y sus access/refresh tokens emitidos no se invalidan globalmente. Un usuario desactivado sólo en el proveedor puede conservar una sesión local hasta el límite absoluto; para revocación inmediata se debe desactivar localmente y revocar. No hay back-channel logout en A.2.

La API de prueba deshabilita access logs para no registrar códigos en URLs del callback. Un futuro proxy también deberá omitir queries de autenticación. Las pruebas reales son HTTP, no de interfaz gráfica. No se afirma aptitud productiva.
