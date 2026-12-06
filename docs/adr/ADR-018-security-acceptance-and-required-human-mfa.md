# ADR-018 · MFA humano obligatorio y aceptación integral de seguridad

Estado: aceptado técnicamente para F01-A.5. Fecha: 2026-12-05. Complementa ADR-014–017; no sustituye el DSS.

## Decisión y fundamento

El mantenedor eligió MFA para todos los humanos, evitando duplicar roles Administrator/Approver de PostgreSQL en el IdP. Ambos clientes humanos usan el flujo de Keycloak con cookie SSO o formulario de contraseña y OTP REQUIRED. La cookie sólo conserva un SSO previamente establecido; se invalidó el SSO anterior al cambio y se verificó que no quedaban sesiones locales previas sin revocar. Client Credentials queda exclusivo de servicios y los clientes humanos no tienen password grant ni service account.

TOTP HmacSHA256, seis dígitos y periodo 30 segundos, con reutilización deshabilitada. Keycloak valida los factores; PyOTP 2.12.4 es cliente de laboratorio exclusivamente en el extra test. Las semillas se enrolan en formularios soportados y quedan en runtime privado, nunca en Core/Git/evidencias. El aprovisionamiento usa administración temporal oficial del proveedor, con copia H2 detenido, configuración previa privada y eliminación de la administración temporal.

Se evita editar las ramas condicionales de organización del flujo predeterminado: un flujo propio explícito hace reproducible el requisito OTP. Un IdP diferente debe demostrar un perfil equivalente antes de sustituirlo. [Administración oficial](https://www.keycloak.org/docs/latest/server_admin/index.html) · [Código de enrolamiento de la versión usada](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/forms/login/freemarker/model/TotpBean.java).

## Fallos y garantías

Los fallos SQL y de validación de seguridad de la conexión se traducen en 503 problem+json con Correlation ID, no-store y diagnóstico genérico. Los 503 del proveedor usan ese contrato; no se convierten errores generales de programación en errores de dependencia. Se conserva rollback y no se retorna éxito si falla auditoría obligatoria.

Sesiones BFF locales válidas no dependen de disponibilidad continua de Keycloak. Nuevo login o JWKS en frío sí fallan sin proveedor. JWT firmados ya emitidos conservan su expiración; logout local y desactivación local no equivalen a revocación global de todos los tokens/SSO del IdP.

## Alcance de aceptación

Se mantienen los 15 originales de F01-A y 74 complementarios, con 15 comprobaciones A5 de consolidación. No se acepta una prueba omitida como satisfactoria. Trivy/pipeline completo siguen F01-D; el intento suplementario Scout sin sesión Docker Hub se registra BLOCKED. El análisis Python y secretos sí se ejecuta y no se extrapola a todo el sistema operativo.

V14 asigna infraestructura TLS a F02; V10 conserva el requisito transversal. F01-A rechaza configuración productiva sin verify-full, mientras el laboratorio PG permanece sólo loopback sin TLS. F02 debe verificar certificados válidos, CA confiable, identidad del servidor, rechazo de conexiones sin cifrado, API/worker/migrator/bootstrap y rotación. [V14](../dss/v0.1.0/AutoSOC_DSS/volumenes/V14-fases.md) · [V10](../dss/v0.1.0/AutoSOC_DSS/volumenes/V10-seguridad.md).

GO técnico F01-A no declara producción, aislamiento empresarial ni cierre de F01. El mantenedor decide cierre formal; F01-B no se inicia automáticamente.
