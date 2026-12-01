# Integración real OIDC · F01-A.1

Fecha de ejecución 2026-11-30. El laboratorio utilizó Keycloak 26.8.2 con la imagen `quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3`. El realm `autosoc-lab` se importó desde configuración generada. Su almacenamiento es un volumen exclusivo del proyecto `autosoc-f01-oidc`.

FastAPI se ejecutó como proceso real con HTTPS y el verificador existente. El endpoint `GET /api/v1/auth/me` utiliza la dependencia bearer centralizada. La respuesta contiene únicamente authenticated, subject, issuer e identity_type. Los access tokens se validan mediante discovery y JWKS del proveedor real con la CA del laboratorio, algoritmo RS256, firma, issuer, audiencia, expiración, iat, nbf cuando está presente, azp permitido y tipo Bearer.

## Resultados reales

| Escenario | HTTP observado | Resultado |
|---|---|---|
| Access token de autosoc-service por Client Credentials | 200, identity_type service | PASSED |
| Solicitud sin Authorization | 401 | PASSED |
| Firma del token real alterada | 401 | PASSED |
| Token real con audiencia distinta, cliente admitido en la configuración de prueba | 401 | PASSED |
| Access token humano por Authorization Code con PKCE S256 | 200, identity_type human | PASSED |
| ID token humano presentado como access token | 401 | PASSED |

El token de servicio y el humano se obtuvieron por flujos distintos. Para el humano, un harness HTTP actuó como user-agent: mantuvo cookies, recibió el formulario de Keycloak, envió credenciales de laboratorio, siguió la redirección al callback de loopback, validó state e intercambió el código con su verifier PKCE. No se utilizó Resource Owner Password Credentials. El recorrido no incluye una interfaz gráfica ni sesiones persistentes de AutoSOC.

El script imprimió únicamente códigos HTTP y tipos de identidad. Los tokens y claves no se incluyeron en resultados. La prueba real se repitió satisfactoriamente después de recrear Keycloak para corregir el health check. El realm persistido se conservó.

## Pruebas automatizadas y recursos

La regresión inicial dio 23 PASSED. La suite ampliada cubre autenticación HTTP con JWT firmados y proveedor simulado, tokens inválidos, ID tokens, tipo de actor, indisponibilidad, configuración y discovery/JWKS malformados, además de los contratos y PostgreSQL existentes. La regresión final registró 43 PASSED, 0 FAILED y 0 SKIPPED en 6,25 s. Los resultados se resumen en la aceptación. Las siete pruebas de PostgreSQL utilizan esquemas temporales en la base de F01.

En una muestra, Keycloak usó 699,6 MiB de un límite de 2 GiB y 0,53 % CPU. PostgreSQL F01 usó 54,59 MiB de 768 MiB y 1,55 % CPU. La unidad física C tenía 12 GiB libres. Keycloak alcanzó el estado healthy. Se confirmaron los dieciséis volúmenes F00 y sus cinco servicios detenidos.

## Reproducción y limitaciones

[Runbook del laboratorio](../../../../infrastructure/f01/oidc/README.md) · [ADR-014](../../../adr/ADR-014-oidc-laboratory.md)

El generador conserva secretos y certificados en un runtime privado fuera de Git. La CA y el perfil TLS son exclusivos del ensayo. Keycloak usa modo de desarrollo y H2 con persistencia propia. Producción exige HTTPS y clientes configurados, mientras la topología productiva y las garantías de sesiones, revocación, bootstrap y RBAC pertenecen a bloques posteriores. Se mantiene el requisito de comprobar compatibilidad de otro proveedor antes de sustituir su perfil de access tokens.

## Revisión de entrega

Gitleaks 8.30.0 examinó 785 692 bytes de los archivos candidatos a Git, excluyendo los runtimes ignorados, y no detectó secretos. Se verificaron sintaxis Python y enlaces locales de aceptación. La rama sigue siendo feature/f01-engineering-foundation y los cambios permanecen sin commit.

Los archivos afectados por F01-A.1 son configuración y entrypoint de la API, verificador y dependencia de seguridad, pruebas HTTP y de discovery, generador y harness del laboratorio, ADR-014, aceptación y estado de F01. La revisión de dependencias conserva el lock del backend con PyJWT criptográfico ya incorporado.

El estado final es Keycloak y PostgreSQL F01 saludables. El puerto HTTPS publicado de Keycloak está limitado a 127.0.0.1:58443. El servidor FastAPI del harness fue detenido al finalizar. Los dieciséis volúmenes del PoC F00 permanecen disponibles y sus servicios siguen detenidos.