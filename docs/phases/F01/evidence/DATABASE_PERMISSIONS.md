# Permisos PostgreSQL · F01-A.4

Revalidado: 2026-12-04. Implementación inicial: 2026-12-03. Resultado: PASSED. [Matriz efectiva anterior/posterior](F01-A4_PRIVILEGE_MATRIX.json) · [JUnit](F01-A4_TEST_RESULTS.xml) · [Validaciones directas](F01-A4_DATABASE_RESULTS.json) · [Recorridos reales](F01-A4_REAL_RESULTS.json).

## Antes

PostgreSQL 17.12; base autosoc_f01. La única identidad de aplicación era autosoc_f01, superusuario con CREATEDB/CREATEROLE/REPLICATION/BYPASSRLS, propietaria de tablas. Base propiedad de ese usuario; public pertenecía a pg_database_owner. Sin default ACL ni rutinas propias. API, worker, migraciones y CLI compartían la credencial administrativa.

HBA contenía trust local/loopback y SCRAM para acceso TCP general; la conexión del ensayo usaba SCRAM. ssl=off. search_path administrativo predeterminado con $user/public. El inventario anterior se capturó antes de cambiar permisos, sin consultar ni exportar hashes de contraseñas.

## Después

| Rol PostgreSQL | LOGIN | Propiedad / membresía | Acceso |
|---|---|---|---|
| autosoc_f01_owner | No | Base, public y objetos AutoSOC | Propietario, frontera administrativa |
| autosoc_f01_migrator | Sí | Puede SET ROLE owner; sin herencia ni ADMIN OPTION | Migraciones; objetos creados como owner |
| autosoc_f01_api | Sí | Sin propiedad ni membresías | Lectura operacional, sesiones/intentos, actualización de rol, auditoría |
| autosoc_f01_worker | Sí | Sin propiedad ni membresías | SELECT jobs/outbox, UPDATE campos de ejecución, INSERT auditoría |
| autosoc_f01_bootstrap | Sí | Sin propiedad ni membresías | Aprovisionamiento/desactivación/revocación delimitados |

Los cuatro LOGIN nuevos no tienen SUPERUSER/CREATEDB/CREATEROLE/REPLICATION/BYPASSRLS. El superusuario anterior permanece separado para mantenimiento y recuperación, sin cargar su secreto en procesos ordinarios.

API conserva SELECT e INSERT de audit_log por decisión del mantenedor; no hay nueva conexión audit_reader. El permiso empresarial audit:read sigue limitado a Auditor. Un administrador de aplicación no adquiere lectura por compartir pool.

Los UPDATE son concesiones por columna: memberships.role; intentos consumed_at/verifier_ciphertext; sesiones last_seen_at/revoked_at; worker state/attempts/due_at/lease_until/lease_token/last_error; bootstrap active/updated_at y revocación de sesiones. La matriz JSON separa privilegio de tabla y columnas: un UPDATE de tabla false no implica que todas las columnas estén prohibidas.

No hay permisos operacionales sobre branches, ni API sobre outbox/jobs, ni secuencias de SERIAL; el singleton bootstrap usa ID explícito. Objetos futuros permanecen privados hasta concesión revisada. No se usan GRANT ALL operacionales.

## Verificación real

Las 134 pruebas anteriores se conservan; las conexiones ordinarias se sustituyeron por el rol correspondiente. El mantenimiento sólo prepara/inspecciona datos y crea/retira esquemas. TestClient usa un motor API real; no se reemplaza por el del fixture. Claim/finish/leases/reintentos usan worker; mutaciones de identidad usan bootstrap y cambios de rol API.

Las pruebas nuevas autentican API/worker/bootstrap directamente, comprueban usuarios efectivos y ejecutan intentos SQL. CREATE DATABASE se prueba con autocommit para evitar confundir una prohibición transaccional con falta de privilegio. GRANT sin opción de concesión se comprueba por ACL intacta, aunque PostgreSQL emita aviso y no error.

Se verificaron: ausencia de DDL y escalamiento, lectura/escritura de identidad negada al worker, imposibilidad de crear usuarios o editar catálogo desde API, rechazo de funciones SECURITY DEFINER/default ACL ajenas y acceso denegado a nuevas tablas/secuencias/funciones. Se comprobó también revocación sobre un procedimiento descartable y aplicación repetida de la política.

Migrator se autentica por su propio URL; session_user=migrator, current_user=owner sólo en la transacción DDL. Alembic sigue en 0003 y check no detecta drift. No se reescribieron migraciones ni se añadió una revisión vacía de ACL.

## Recuperación, autenticación y límites

Copia privada de 34 224 bytes en formato pg_dump custom, configuración e inventario previos; permisos privados. Se restauró en una base descartable, compararon datos y se reaplicó la política dos veces. No se restauró sobre la instalación.

Todas las reglas trust del contenedor F01 se sustituyeron por SCRAM y se probó reconexión. El binding sigue 127.0.0.1:55433. PostgreSQL continúa sin TLS: no se declara transporte productivo validado; production exige verify-full en todos los procesos.

La rotación real del worker rechazó el secreto anterior y el proceso renovado completó un segundo trabajo sintético. No se promete invalidar sesiones PostgreSQL ya abiertas: hay que detener/drenar y renovar pools. Los tres trabajos persistentes originales no se consumieron ni alteraron.

Los archivos de rol son 0600 y el runtime 0700, fuera de Git. Separar carga de secretos no aísla procesos frente al compromiso del usuario OS compartido. No hay RLS empresarial ni control absoluto frente a DBA. [ADR-017](../../../adr/ADR-017-postgresql-least-privilege.md) · [Runbook](../../../../infrastructure/f01/DATABASE_RUNBOOK.md).

## Revalidación actual

PostgreSQL real, roles restringidos, restauración descartable y recorridos OIDC/BFF repetidos satisfactoriamente. Suite completa: 214 PASSED, 0 FAILED, 0 SKIPPED; históricos y jobs persistentes conservados. [Registro fechado](F01-A4_REVALIDATION.json). Los tamaños y el estado previo descritos arriba corresponden a la implementación original.
