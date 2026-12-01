# Validación de bootstrap · F01-A.2

Fecha: 2026-11-30. Resultado: **PASSED** en PostgreSQL F01 real.

## Método y resultados

[Suite PostgreSQL](../../../../apps/api/tests/test_identity_postgres.py) ejecuta cada prueba en un esquema aleatorio y elimina únicamente ese esquema al terminar. Los principales TokenIdentity de esta suite son fixtures simulados; la concurrencia, transacciones, restricciones y persistencia usan PostgreSQL real.

- Bootstrap autorizado crea Organization, User asociado por issuer/subject, Membership Administrator, siete RoleDefinition, PermissionDefinition/RoleGrant, BootstrapState y AuditLog en una transacción.
- Repetición idéntica conserva UUID y cantidad de filas.
- Cuatro ejecuciones concurrentes devuelven el mismo usuario; se observa un solo usuario y una sola membresía inicial.
- Subject, issuer o cliente no aprobado se rechazan.
- Repetición con organización, nombre o administrador distintos se rechaza sin reemplazar lo existente.
- Un fallo después de flush revierte organización, usuario, estado y auditoría de éxito.
- La protección del último administrador rechaza su desactivación.

El [recorrido real](../../../../infrastructure/f01/oidc/verify_sessions.py) recibe un access token humano por Authorization Code con PKCE desde Keycloak, lo verifica, crea un manifiesto local autorizado y ejecuta el CLI real dos veces mediante stdin. Ambas invocaciones devuelven el mismo UUID. Un token real de servicio no puede completar bootstrap y el rechazo queda auditado. Se registra además un segundo administrador con un token humano real distinto antes de desactivar el primero.

La autoridad de la aprobación procede del operador local con acceso OS al manifiesto y a la conexión administrativa; no de email, claims de rol ni del primer login. No existe endpoint público de bootstrap.

## Migraciones

[Prueba de migraciones](../../../../apps/api/tests/test_identity_migrations.py): esquema nuevo → 0001 → insertar organización de control → 0002 → comparar metadata sin diferencias → downgrade 0001 → upgrade 0002. La organización de control se conserva. El downgrade se ejecutó sólo en ese esquema descartable.

En el esquema normal de F01 se aplicó únicamente upgrade no destructivo a 0002. La migración 0001 se conserva. Los cambios son nuevas tablas y columnas, sin eliminación de datos. Alembic check no detectó operaciones pendientes.

## Evidencia y límites

[JUnit](F01-A2_TEST_RESULTS.xml) · [Resultados reales](F01-A2_REAL_RESULTS.json) · [ADR-015](../../../adr/ADR-015-local-identity-and-bff-sessions.md).

La integración real usa un esquema a2_test_* descartable para probar desactivación y repetición sin alterar identidades existentes. Su organización y cuentas internas se conservan durante el ensayo y el reinicio de FastAPI, y se retiran al finalizar. Esto valida el mecanismo; no afirma que una organización productiva del mantenedor esté aprovisionada.

Los roles definitivos PostgreSQL y la protección de auditoría se resolverán en A.4. El CLI requiere acceso local restringido; no equivale a autorización remota por RBAC.
