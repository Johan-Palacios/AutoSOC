# ADR-014 · OIDC de referencia para F01-A.1

**Estado** Aceptado para el laboratorio de integración. Fecha 2026-11-30.

## Contexto

El DSS propone OIDC y proveedor autohospedado. El verificador existente valida RS256, issuer y audiencia, pero faltaba conectarlo a FastAPI y demostrar la interoperabilidad con un emisor real.

## Decisión

Usar Keycloak 26.8.2 fijado por digest en un proyecto Compose independiente. El laboratorio usa un realm exclusivo, un cliente recurso para la API, clientes separados para humano y servicio, y un cliente negativo con audiencia distinta. El recurso se autentica por access token. La identidad estable es issuer y subject. El tipo humano o servicio proviene del cliente verificado y una lista local disjunta. Las funciones de autorización de dominio y sesiones de AutoSOC se completarán en sus bloques correspondientes.

Keycloak utiliza Apache-2.0. Se seleccionó por sus flujos Authorization Code con PKCE, Client Credentials, JWKS, MFA disponible y compatibilidad futura con React. Authentik es una alternativa OIDC madura con su propia topología y operación. Un proveedor propio elevaría la carga de mantenimiento y validación de seguridad. La configuración del issuer, audiencia, CA y clientes permite cambiar la instancia emisora. El perfil de access tokens de este adaptador exige el marcador verificado `typ=Bearer` de Keycloak. Sustituir la familia de proveedor requiere probar y configurar su perfil de tokens. [Licencia](https://github.com/keycloak/keycloak/blob/main/LICENSE.txt) · [OIDC](https://www.keycloak.org/securing-apps/oidc-layers) · [Alternativa](https://docs.goauthentik.io/install-config/install/docker-compose/)

## Consecuencias

El laboratorio tiene HTTPS con CA explícita y puertos en loopback. H2 persistente y `start-dev` son elecciones del laboratorio. Un despliegue productivo exige base soportada, operación, recuperación y hardening propios del proveedor. El listener HTTP interno del modo dev y la gestión HTTP interna no se publican. No se modifica la confianza global del host. Los secretos generados permanecen fuera del repositorio.

La autenticación HTTP valida firma y claims y devuelve datos sanitizados. La política local determina qué clientes son admitidos. La revocación de usuarios, las sesiones BFF y los permisos empresariales requieren sus implementaciones posteriores. Reabrir la decisión si el proveedor cambia el perfil de tokens, los requisitos operativos o el presupuesto de recursos. [Configuración TLS](https://www.keycloak.org/server/enabletls)
