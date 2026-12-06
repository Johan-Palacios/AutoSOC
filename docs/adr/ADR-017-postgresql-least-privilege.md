# ADR-017 · Propiedad, credenciales y mínimo privilegio PostgreSQL

Estado: aceptado para F01-A.4. Fecha: 2026-12-03. Complementa ADR-014/015/016.

## Decisión

Mantener la base exclusiva autosoc_f01 y su esquema public; transferir su propiedad y los objetos AutoSOC a autosoc_f01_owner NOLOGIN. Usar LOGIN separados autosoc_f01_api, autosoc_f01_worker, autosoc_f01_migrator y autosoc_f01_bootstrap. Ninguno tiene SUPERUSER, CREATEDB, CREATEROLE, REPLICATION o BYPASSRLS. Sólo migrator puede SET ROLE owner, con INHERIT FALSE, SET TRUE y ADMIN FALSE. El superusuario histórico autosoc_f01 se conserva exclusivamente para mantenimiento y recuperación local.

Los roles de servidor se aprovisionan fuera de Alembic, con nombres delimitados y rechazo de colisiones no administradas. El manifiesto database_policy.py versión 1 establece ACL por tabla/columna, propiedad y defaults. Las migraciones estructurales siguen en 0001–0003 y se autentican como migrator, creando como owner con SET LOCAL ROLE transaccional. No se añade una revisión vacía 0004 por cambiar únicamente ACL/configuración.

API: SELECT operacional necesario; INSERT de intentos, sesiones y auditoría; UPDATE sólo de rol de membresía, consumo de intento y actividad/revocación de sesión. Sin aprovisionamiento de usuarios ni edición del catálogo global. Worker: SELECT outbox/jobs, UPDATE campos de ejecución/leases y sólo INSERT de auditoría. Bootstrap: aprovisionamiento de identidades/catálogo inicial/estado y desactivación/revocación delimitada, sin DDL ni lectura de históricos de auditoría. No hay DELETE/TRUNCATE/REFERENCES/TRIGGER/MAINTAIN, opciones de concesión o permisos de secuencias para roles operacionales.

Decisión del mantenedor: API conserva SELECT e INSERT de auditoría en la misma conexión, con RBAC y scope de A.3; no se añade un pool audit_reader. Administrator no recibe audit:read por compartir esa conexión. Los permisos de conexión no sustituyen los permisos del usuario final.

## Auditoría y transacciones

La auditoría es append-only frente a las identidades operativas mediante ACL y propiedad separada. No hay funciones SECURITY DEFINER ni triggers nuevos. Los registros no tienen FK con cascadas que borren históricos. Los administradores privilegiados siguen dentro de la frontera de confianza; INSERT autorizado tampoco constituye firma criptográfica del actor ni almacenamiento WORM.

La inserción central de auditoría usa Core sin RETURNING de defaults, para que worker/bootstrap no necesiten SELECT. A.3 conserva operación+auditoría en una transacción y rechazos después de rollback. Denegar INSERT de auditoría provoca 503 y rollback de la asignación de rol. Una caída total de PostgreSQL no permite prometer auditoría persistente.

Se elimina el FOR UPDATE redundante de users al crear sesión: permanece el bloqueo administrativo compartido con desactivación. Esto evita conceder UPDATE de usuarios a la API únicamente para satisfacer el bloqueo. Las pruebas de concurrencia/último administrador siguen vigentes.

## Resolución de nombres y defaults

search_path explícito public, sin $user; pg_catalog permanece implícitamente delante para resolución. public sólo es escribible por owner. Poner pg_catalog como primer esquema explícito intentaba crear tablas Alembic dentro de pg_catalog; se corrigió usando el esquema operacional confiable como destino de DDL, sin permitir escritura a los roles runtime.

REVOKE de PUBLIC en base/esquema/objetos F01; CONNECT explícito y sin TEMPORARY/CREATE para runtime. Defaults del creador real owner privados para tablas, secuencias, tipos, esquemas y rutinas. Nuevos objetos no reciben grants amplios. Concesiones futuras necesitan manifiesto explícito. Rutinas existentes de usuario tampoco quedan ejecutables por PUBLIC/runtime. Se comprobaron función, procedimiento, secuencia y tabla descartables.

## Conexiones y secretos

API usa AUTOSOC_DATABASE_URL o AUTOSOC_DATABASE_URL_FILE. Worker, migraciones y CLI usan sus variables WORKER_DATABASE, MIGRATION_DATABASE y BOOTSTRAP_DATABASE equivalentes, sin fallback. Los procesos no cargan secretos de los otros roles. Archivos privados 0600 en directorio 0700 ignorado por Git.

Cada conexión física API/worker/bootstrap valida session_user/current_user, atributos, membresías, propiedad, permisos DDL y ausencia de mutación de auditoría. Se rechaza directamente una URL de identidad distinta; disponibilidad se refleja en readiness y no impide liveness. Sólo pruebas unitarias env=test utilizan SQLite; las comprobaciones PostgreSQL nunca se sustituyen por ese backend.

Se sustituyen las reglas trust del contenedor F01 por SCRAM-SHA-256, verificando reconexión con copia y conexión administrativa abierta para recuperación. PostgreSQL sigue sin TLS y sólo publicado en loopback: no se declara transporte productivo validado. Configuración production exige sslmode=verify-full en todos los cargadores; TLS del despliegue definitivo queda en F02.

Rotación mediante mantenimiento, prueba de conexión nueva y reemplazo atómico del archivo. Se detiene/drena el proceso y se renueva su pool: cambiar la contraseña no invalida sesiones PostgreSQL ya abiertas. El proceso ordinario no recibe privilegios administrativos para rotarse.

## Límites

Un DBA puede cambiar ACL o históricos. Los procesos del laboratorio comparten usuario OS; secretos separados y no cargados no equivalen a aislamiento ante ejecución arbitraria con ese usuario. Persisten H2/start-dev, TLS PostgreSQL local pendiente de F02 y otros controles A.5. No hay RLS empresarial, multi-tenancy certificado, HA, retención definitiva ni nueva ingesta HTTP.

[Privilegios PostgreSQL 17](https://www.postgresql.org/docs/17/ddl-priv.html) · [Membresías](https://www.postgresql.org/docs/17/role-membership.html) · [Defaults](https://www.postgresql.org/docs/17/sql-alterdefaultprivileges.html) · [RETURNING y SELECT](https://www.postgresql.org/docs/17/sql-insert.html).
