# Informe de implementación F01-A.3

Fecha: 2026-12-03. **GO para F01-A.3, 20/20 criterios PASSED.** F01 y F01-A continúan IN_PROGRESS. El mantenedor conserva la decisión de cierre formal.

## Resultado implementado

Autorización central por acción/recurso, permisos resueltos desde PostgreSQL en cada solicitud, consultas SQL con ámbito organizacional y asignación/revocación transaccional de roles. Se reutilizaron OIDC, BFF, bootstrap, sesiones, servicios, matriz y auditoría de A.1/A.2.

La API exige una identidad interna activa. Humanos usan sesión BFF y servicios su token Client Credentials verificado/registro local. Los permisos de Keycloak o headers no conceden privilegios. La ausencia de rol/permiso se deniega y una resolución indisponible no habilita fallback.

Se conserva un rol por usuario/organización. Según decisión del mantenedor, Administrator puede delegar los siete roles a otro humano local; no editar su propio rol ni la matriz global. Revocar deja role=NULL sin eliminar la membresía y mantiene la sesión identificada, pero sin acceso operacional. No existe cache de permisos.

La unidad de trabajo protegida confirma operación/auditoría antes de éxito; rechazos se auditan tras rollback. El bloqueo administrativo existente se toma antes de sesiones/membresías y se reevalúa el actor después de adquirirlo. Se preserva el último administrador activo frente a revocación/desactivación concurrentes.

## API y matriz

18 operaciones nuevas: estado protegido, organizaciones propias, alertas/casos, usuarios, servicios, catálogo y asignaciones de roles, auditoría y configuración permitida de sólo lectura. [Inventario de 29 operaciones totales](evidence/F01-A3_ROUTE_INVENTORY.json) incluye ciclo de identidad, salud y documentación existente.

Colecciones responden items/total/next_cursor; limit 1–100, filtros permitidos y búsqueda literal acotada. Conteos/detalles/relaciones incorporan ámbito. Cursores autenticados con HKDF/Fernet, TTL 300 segundos, base64 canónico y vinculación al actor/organización/consulta. No se introdujeron dependencias nuevas.

401 identifica credenciales/sesión/identidad local inválidas; 403 permiso insuficiente; 404 objeto inexistente/no visible; 409 invariante; 422 entrada inválida sin reflejar valores; 503 dependencia indisponible. PUT/DELETE con cookies exigen CSRF y Origin exacto. /auth/me conserva íntegramente su contrato A.1.

Administrator añade users:read, services:read, roles:read y settings:read; Security Manager añade settings:read. Los demás roles conservan la matriz. Auditor mantiene audit:read, sin concederlo automáticamente a Administrator. Servicios sólo reciben permisos explícitos del catálogo limitado. [Matriz completa y validación](evidence/RBAC_VALIDATION.md).

No hay CRUD indiscriminado, edición de configuración, modificación de casos, ingesta HTTP completa, SOAR ni eliminación de evidencias. Settings es una vista global permitida de ai_enabled, no un nuevo almacén por organización.

## Migraciones y compatibilidad

Nueva 0003: rol nullable/FK al catálogo y metadatos de auditoría. No se reescribieron 0001/0002. Inicializa defaults sólo con catálogo vacío; conserva concesiones existentes y añade extensiones explícitas. No restablece grants retirados. Roles desconocidos bloquean la migración. Reversión con role=NULL se rechaza sin pérdida de estado.

Se aplicó upgrade en la base F01 exclusiva; alembic check no detectó drift. Migración ordenada, preservación de datos y downgrade/re-upgrade se probaron en esquemas descartables. La prueba anterior conserva todas sus aserciones y sólo actualiza la revisión esperada de head de 0002 a 0003.

Se conservan ocho puertos, trabajo durable, ingesta interna/fixtures, modelos de alertas/casos y todas las pruebas previas. No se reconstruyó autenticación ni se sustituyó el proveedor.

## Resultados reales de pruebas

Primera comprobación: 53 PASSED, 44 SKIPPED por Docker Desktop detenido/puertos no disponibles. Se inició el Docker Desktop existente y únicamente los dos servicios F01. No se cambió configuración global ni se instaló otro daemon.

Regresión completa conservada: 97 PASSED. Suite final: **134 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias, 35,43 segundos en el JUnit final. Son 53 pruebas sin PostgreSQL y 81 con PostgreSQL real. Las 37 nuevas corresponden a 36 pruebas HTTP/PostgreSQL y una de migraciones. Los intercambios simulados no se cuentan como integración real.

La regresión Keycloak real conservó seis escenarios A.1 y dieciocho A.2. A.3 completó veinte comprobaciones: casos propios 200, falta de permiso 403, objetos/rutas ajenos 404 en ambas direcciones, listados delimitados, escalamiento rechazado, delegación Administrator y repetición 200, revocación, misma sesión válida pero acceso 403, lectura de auditoría con Auditor y servicio limitado con administración/ámbito ajeno rechazados.

Se verificaron también: roles nulos, JWT con claims administrativos ignorados, dependencia fallida 503, validación de filtros, cursores alterados/expirados, CSRF/Origin, rollback de cambio y auditoría, dos administradores revocándose y desactivación concurrente. Los esquemas y datos synthetic-a3-* son exclusivos del laboratorio y se retiran al finalizar.

Un negativo detectó que la decodificación base64 tolerante aceptaba sufijos tras padding del cursor. Se corrigió mediante validación estricta/canónica, conservando la exigencia de rechazo. La prueba de inventario se adaptó a los routers incluidos de la versión fijada FastAPI y contrasta sus rutas con OpenAPI, sin omitir endpoints.

[JUnit](evidence/F01-A3_TEST_RESULTS.xml) · [Resultados reales](evidence/F01-A3_REAL_RESULTS.json) · [Aceptación](F01-A3_ACCEPTANCE.md) · [Recursos](evidence/RESOURCE_AUTHORIZATION.md).

## Auditoría y secretos

Eventos permitidos/denegados, errores de dependencia cuando la base está disponible, asignaciones, revocaciones y metadatos anterior/nuevo conservan actor, tipo, organización, recurso, permiso, motivo y Correlation ID. La prueba real comprobó correlación del intento de escalamiento y ausencia de tokens/cookies/contraseñas en auditoría. Los harness imprimen sólo resultados sanitizados; se conserva caplog A.2.

Gitleaks 8.30.0 se ejecutó sobre candidatos a Git con red deshabilitada e imagen existente: sin hallazgos. Runtime privado, certificados, secretos y manifiestos temporales no se copiaron al escaneo ni a Git. No se afirma auditoría inmutable ni protección PostgreSQL contra UPDATE/DELETE/TRUNCATE.

## Recursos y estado de servicios

PostgreSQL F01 y Keycloak saludables. API de los harness detenida al terminar. Muestra tras las pruebas: PostgreSQL 97,62 MiB/768 MiB y 10,78 % CPU; Keycloak 768,7 MiB/2 GiB y 0,36 % CPU. Son muestras puntuales, no benchmark.

C: aproximadamente 138,6 GiB libres al inicio y 138,3 GiB en la muestra posterior; WSL reportó 193 GiB virtuales libres y 19 GiB RAM. No confundir disco virtual con disponibilidad física. Se reutilizaron imágenes/volúmenes, sin nuevas descargas, prune ni modelos IA.

Los cinco contenedores F00 permanecen detenidos y se confirmaron sus dieciséis volúmenes. No se modificaron datos F00 ni proyectos ajenos.

## Git y archivos

Se partió de feature/f01-engineering-foundation, HEAD d9621b4, con árbol limpio. bbf9704 sigue siendo antecesor histórico. Por petición explícita se creó **main** y se dejó activa; las ramas feature se conservan. Las tres referencias conservan sus commits originales: no se realizó commit, push ni merge. Los cambios A.3 quedan sin commit sobre main para revisión del mantenedor.

[Inventario exacto de archivos](evidence/F01-A3_FILE_INVENTORY.json). Componentes afectados: configuración/matriz/API, modelos y migración, motor/dependencias de autorización, repositorios de recursos y cursores; pruebas; preparación/harness del laboratorio; ADR-016, runbook, seguimiento, aceptación y evidencias. No se añadieron librerías ni pipeline.

Antes de subir el repositorio, el mantenedor debe revisar y crear su commit sobre main y configurar/publicar el remoto elegido. Crear main local no configura la rama predeterminada de un servidor todavía no publicado.

## Riesgos y pendientes

A.4 mantiene roles mínimos PostgreSQL, protección de escritura de auditoría y credenciales operativas del worker. A.5 y el resto de F01 siguen pendientes. Sin RLS empresarial, certificación multi-tenant, alta disponibilidad ni preparación productiva.

Se mantiene H2/start-dev, CA privada de laboratorio, documentación/esquema públicos de laboratorio, limpieza/retención y rate limiting operativo pendientes. Auditoría por lectura incrementa el volumen y necesita política de retención posterior. La paginación no promete snapshot frente a nuevas inserciones concurrentes.

Revocación es local y efectiva en solicitudes posteriores al commit; no cancela las que ya se autorizaron ni revoca todos los JWT/SSO del IdP. Las limitaciones A.2 siguen documentadas. No hubo CI remoto.

F00 conserva CONDITIONAL GO 17/20 y [sus excepciones](EXCEPCIONES_F00.md), sin reescribir historia ni inventar aprobaciones nuevas. No se avanzó a A.4/F01-B/F02 ni se implementó frontend, Wazuh, Ollama, Telegram, RAG o SOAR.

[ADR-016](../../adr/ADR-016-effective-scoped-authorization.md) · [Reproducción](../../../infrastructure/f01/oidc/RBAC_RUNBOOK.md).
