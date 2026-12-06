# Informe de implementación F01-A.4

Implementación: 2026-12-03. Revalidación: 2026-12-04. **Veredicto técnico: GO para F01-A.4; 25/25 criterios PASSED.** Se entrega al mantenedor para cierre formal. F01-A y F01 continúan IN_PROGRESS; A.5 y fases posteriores no se implementaron.

## Revalidación del 4 de diciembre de 2026

**GO técnico confirmado, 25/25 criterios PASSED.** La implementación existente no requirió correcciones de código ni cambios de contratos, dependencias o ADR. Se conserva el diff A.4 y main sobre a173125, sin commit, push ni merge.

Al comenzar, PostgreSQL y Keycloak estaban detenidos: la comprobación sin servicios dio 64 PASSED y 150 SKIPPED. Se iniciaron únicamente los dos contenedores F01 existentes. La ejecución completa posterior dio **214 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias; JUnit: **120,342 segundos**. Las 150 omisiones preliminares no se presentan como aprobaciones.

Se repitieron restauración en base descartable, aplicación doble de política, migraciones y drift, SQL directo con roles restringidos, A.1 6/6, A.2 18/18 y A.3 20/20. A.4 repitió sus escenarios A–F: API como autosoc_f01_api, worker como autosoc_f01_worker, bootstrap separado, ataques de auditoría rechazados, revocación y rotación controlada con rechazo de la contraseña anterior. Los siete históricos y tres trabajos persistentes se conservaron.

Se creó otra copia privada sin sobrescribir la original. Los seis artefactos anteriores se archivaron byte por byte en [history/2026-12-03](evidence/history/2026-12-03/F01-A4_TEST_RESULTS.xml). Los artefactos principales corresponden ahora a esta revalidación. [Registro de ejecución, recursos, conservación y controles](evidence/F01-A4_REVALIDATION.json).

Gitleaks 8.30.0 se ejecutó sin red ni descargas sobre los 219 candidatos a Git y terminó sin hallazgos; el resultado está registrado en el JSON de revalidación. Los dos servicios F01 quedan saludables, sin listeners API de ensayo en 58001/58002. F00 conserva cinco contenedores apagados y dieciséis volúmenes. F01 y F01-A permanecen IN_PROGRESS.

Las secciones siguientes conservan el informe de la implementación original del 3 de diciembre; sus tiempos y muestras de recursos son históricos.

## Estado inicial y preservación

main, HEAD a1731250a370026759c28657af4aa2bd672ef427, árbol limpio y ramas históricas disponibles. A.3 ya estaba confirmada; no había cambios A.3 pendientes que mezclar con esta intervención. Todo el diff actual corresponde a A.4 sobre esa base. No se realizó commit, push, merge, borrado de ramas ni reescritura de historial.

Regresión inicial 134 PASSED, sin omisiones. A.1/A.2/A.3 conservaron sus 6/18/20 comprobaciones. PostgreSQL 17.12 y Keycloak existentes saludables; Docker Desktop ya estaba activo. Se preservaron F00 y sus volúmenes.

La identidad autosoc_f01 era superusuario, propietaria de tablas y compartida por todos los procesos. HBA tenía trust local/loopback y SCRAM general; ssl=off. Sin rutinas propias, default ACL o cascadas sobre auditoría. La base contenía siete registros históricos y tres trabajos pendientes que no se usaron como fixtures.

Antes de modificar propiedad/ACL se guardaron dump custom privado de 34 224 bytes, configuración HBA e inventario. Se restauró en una base descartable y se compararon datos antes de endurecer la instalación; se comprobó también aplicación repetida de la política.

## Roles y conexiones efectivas

| Rol | Uso y propiedad |
|---|---|
| autosoc_f01_owner | NOLOGIN; dueño de base, esquema public y objetos AutoSOC |
| autosoc_f01_migrator | LOGIN independiente; SET ROLE owner sólo para migraciones |
| autosoc_f01_api | LOGIN de FastAPI; lectura operacional, sesiones, rol de membresía y auditoría |
| autosoc_f01_worker | LOGIN de trabajos/outbox; updates de ejecución y append de auditoría |
| autosoc_f01_bootstrap | LOGIN local de aprovisionamiento/desactivación/revocación |

Los nuevos LOGIN no tienen SUPERUSER, CREATEDB, CREATEROLE, REPLICATION o BYPASSRLS. Runtime no posee objetos ni membresías. Migrator puede SET owner con INHERIT FALSE y ADMIN FALSE. El superusuario anterior se conserva fuera de procesos ordinarios para mantenimiento/recuperación.

API usa su archivo/URL; worker, Alembic y CLI usan fuentes propias, sin fallback administrativo. El launcher API elimina credenciales de prueba/mantenimiento/otros procesos. El CLI no carga Settings de API; worker no necesita configuración OIDC. Los archivos son 0600 en runtime 0700 ignorado por Git.

Las conexiones físicas verifican session_user/current_user, atributos, membresías, propiedad y prohibiciones DDL/mutación de auditoría. URL con usuario administrativo se rechaza. Se conserva liveness independiente de disponibilidad; readiness no permite usar una conexión que incumpla los controles.

La prueba real observó autosoc_f01_api en pg_stat_activity del backend HTTP. Bootstrap devolvió su usuario efectivo real en JSON CLI. El worker como proceso independiente informó autosoc_f01_worker y completó trabajos sintéticos antes/después de rotación.

## Modelo de privilegios y auditoría

[La matriz JSON](evidence/F01-A4_PRIVILEGE_MATRIX.json) incluye inventario previo/posterior, flags, membresías, propietarios, tabla/columna, defaults, autenticación, secuencias, rutinas, TLS y conservación de datos.

Se concede sólo SELECT/INSERT necesarios y UPDATE por columnas. Ningún runtime recibe DELETE, TRUNCATE, REFERENCES, TRIGGER, MAINTAIN, opciones de concesión, CREATE/TEMPORARY o permisos generales de secuencias. Worker no puede leer/escribir identidad, roles o sesiones. API no puede aprovisionar usuarios ni modificar el catálogo global.

Decisión confirmada: una sola conexión API con SELECT/INSERT de auditoría, manteniendo RBAC. Auditor conserva audit:read; Administrator no lo adquiere automáticamente. Worker/bootstrap sólo añaden registros y no leen históricos.

La inserción central pasó a Core sin RETURNING, evitando ampliar SELECT por defaults del ORM. Se retiró FOR UPDATE redundante sobre users en la creación de sesión, conservando bloqueo administrativo y pruebas de concurrencia. API no recibe UPDATE de usuarios.

Propiedad y ACL hacen append-only la auditoría frente a procesos operativos. No se añadieron funciones SECURITY DEFINER ni triggers; se revisaron cascadas, ON CONFLICT, funciones, ACL y escalamiento. Un DBA sigue pudiendo administrar objetos: no se promete inmutabilidad absoluta, WORM ni autenticidad criptográfica de inserts.

## Migraciones, defaults y autenticación

Se mantienen intactas 0001/0002/0003; head sigue 0003. Las ACL/roles se versionan en database_policy.py y se aprovisionan fuera de Alembic. No hay una migración estructural vacía 0004.

Alembic se autentica como migrator y crea como owner dentro de SET LOCAL ROLE. Se comprobaron instalación limpia, migraciones ordenadas, conservación de datos, política repetida, procedimientos y drift vacío. Nuevos objetos permanecen privados; grants futuros necesitan revisión explícita.

search_path explícito public, sin $user; pg_catalog implícito se resuelve antes. El esquema está controlado por owner y no es escribible por runtime. El primer ensayo detectó que poner pg_catalog primero explícitamente dirigía CREATE de Alembic a ese esquema; se corrigió el destino de DDL sin conceder permisos adicionales.

Se sustituyeron todas las reglas trust del contenedor F01 por SCRAM-SHA-256, con validación y reconexión protegidas por copia/conexión de mantenimiento. No se alteraron bindings ni otros contenedores.

PostgreSQL permanece local sin TLS; no se declara TLS productivo validado. Configuración production exige verify-full en API, worker, bootstrap y migraciones. Keycloak conserva HTTPS con CA explícita.

Rotación: mantenimiento modifica el secreto, prueba nueva conexión y reemplaza atómicamente el archivo; procesos/pools se renuevan sin privilegios administrativos. En el recorrido real, la clave antigua falló por autenticación y el worker renovado completó el segundo job. libpq puede no proporcionar SQLSTATE en fallos de conexión; se validó el diagnóstico de autenticación y una conexión nueva válida. No se promete invalidar conexiones ya autenticadas sólo por cambiar la contraseña.

## Pruebas reales y automatizadas

**214 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias; tiempo JUnit 100,339 segundos. Incluye las 134 anteriores y 80 nuevas. 64 pruebas no requieren PostgreSQL; 150 usan PostgreSQL real.

Las operaciones ordinarias usan API/worker/bootstrap restringidos. Sólo preparación/inspección y migraciones utilizan sus identidades dedicadas. Se mantuvieron casos y aserciones originales; la lectura inspectora de auditoría se separó del bootstrap, sin concederle SELECT para satisfacer una prueba.

Cobertura: identidad efectiva, flags, writes de identidad/catalogo denegados, privilegios de esquemas/secuencias, archivos privados, ausencia de fallback, TLS productivo, DDL, SECURITY DEFINER, defaults, SET ROLE, SET SESSION AUTHORIZATION, session_replication_role y acceso a archivos del servidor.

UPDATE/DELETE/TRUNCATE de auditoría fallaron con API y worker. DROP/ALTER/cambio de owner/trigger y ON CONFLICT DO UPDATE también se rechazaron. GRANT sin opción se evaluó por ACL sin cambios; CREATE DATABASE se probó fuera de transacción, evitando falsos positivos por restricciones transaccionales.

La retirada temporal de INSERT de auditoría en un esquema descartable produjo 503 y rollback de la asignación de rol. Se mantuvieron Correlation ID, revocación de permisos con misma sesión, último administrador, fencing, leases, reintentos, recuperación e idempotencia.

Regresión Keycloak real: A.1 6/6, A.2 18/18, A.3 20/20. A.4 verifica los seis escenarios exigidos mediante los mismos recorridos A.3 más backend SQL real, ataques sobre históricos, worker como proceso y rotación. Ningún harness sirve HTTP con superusuario.

[JUnit](evidence/F01-A4_TEST_RESULTS.xml) · [Resultados reales](evidence/F01-A4_REAL_RESULTS.json) · [SQL directo](evidence/F01-A4_DATABASE_RESULTS.json) · [Permisos](evidence/DATABASE_PERMISSIONS.md) · [Auditoría](evidence/AUDIT_PROTECTION.md) · [25 criterios](F01-A4_ACCEPTANCE.md).

Gitleaks 8.30.0 sobre candidatos a Git, excluyendo runtimes privados: sin hallazgos. No se instaló ninguna dependencia o imagen adicional ni se ejecutó CI remoto.

## Recursos y codificación

Muestra posterior: PostgreSQL 140,3 MiB/768 MiB, 0,01 % CPU; Keycloak 881,5 MiB/2 GiB, 0,26 % CPU. C: 148 417 437 696 bytes libres al inicio y 145 693 638 656 en una muestra posterior; WSL 193 GiB virtuales libres. Son mediciones puntuales, no dimensionamiento productivo. Se usó el Docker Desktop existente, sin otro daemon, modelos nuevos ni prune.

Los dos servicios F01 permanecen saludables; API y workers de ensayo terminaron. Los cinco contenedores F00 permanecen detenidos y se confirmaron los dieciséis volúmenes. Los siete históricos y tres jobs persistentes se conservaron por comparación con la copia previa.

PowerShell 7.6.9, consola/pipeline UTF-8; Python/default/stdout UTF-8 y locale UTF-8. Archivos A.3 originales UTF-8 válido sin BOM, caracteres de reemplazo ni indicadores de mojibake. JSON/XML válidos. No se convirtió masivamente ni se corrigió contenido que ya era correcto. [Diagnóstico](evidence/F01-A4_ENCODING.json).

## Archivos, reproducción y pendientes

[Inventario de archivos A.4](evidence/F01-A4_FILE_INVENTORY.json). Cambios: política y conexiones, config/CLI/worker/Alembic, inserción de auditoría y bloqueo de sesión; fixtures y pruebas; herramientas de mantenimiento/backup/inventario; harness con separación de credenciales; ADR-017, runbooks, aceptación y evidencias.

main permanece activa sobre a173125; ramas históricas conservadas. Sin commits, push ni merge. La propiedad/ACL/HBA del laboratorio ya están aplicadas; los cambios de código/documentación quedan sin commit para revisión.

[Runbook](../../../infrastructure/f01/DATABASE_RUNBOOK.md) describe copia/restauración descartable, instalación, migraciones, aplicación de permisos, carga por proceso, rotación, recuperación y parada sin pérdida.

Limitaciones: usuario OS compartido; DBA/owner como frontera de confianza; backup local no equivale a respaldo externo/PITR; PostgreSQL local sin TLS; H2/start-dev de Keycloak; retención y controles restantes A.5 pendientes. No hay RLS empresarial, HA, WORM ni certificación multi-tenant. Una caída total de PostgreSQL no garantiza persistencia de auditoría. No se avanzó a A.5, F01-B o F02.

F00 conserva CONDITIONAL GO 17/20 y sus excepciones sin reescribir historia ni inventar aprobaciones. No se implementaron frontend, ingesta HTTP completa, Wazuh, Ollama, Telegram, RAG o SOAR.
