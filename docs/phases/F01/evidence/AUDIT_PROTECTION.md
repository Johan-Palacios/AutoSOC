# Protección de auditoría · F01-A.4

Revalidado: 2026-12-04. Implementación inicial: 2026-12-03. Resultado: PASSED. Protección append-only frente a roles operacionales, sin promesa de inmutabilidad absoluta.

## Controles

audit_log pertenece a autosoc_f01_owner NOLOGIN. API tiene SELECT/INSERT; worker y bootstrap sólo INSERT. No hay UPDATE/DELETE/TRUNCATE/REFERENCES/TRIGGER/MAINTAIN, propiedad ni opciones de concesión. No hay membresía operacional que permita asumir owner/migrator/superusuario.

No se incorporan funciones SECURITY DEFINER ni triggers. El inventario confirmó ausencia de rutinas propias y de FK/cascadas sobre auditoría. Roles operacionales tampoco pueden crear funciones, desactivar triggers/protecciones ni cambiar session_replication_role para eludir controles.

La inserción central no pide RETURNING, evitando conceder SELECT de históricos al worker por los defaults del ORM. El lector empresarial Auditor usa la conexión API y RBAC/scope A.3; Administrator no adquiere audit:read.

## Evidencia de rechazo

Con conexiones autenticadas reales de API y worker se ejecutaron:

- UPDATE, DELETE y TRUNCATE sobre auditoría.
- DROP/ALTER, cambio de propietario y desactivación de triggers.
- INSERT ON CONFLICT DO UPDATE.
- SET ROLE owner/migrator/bootstrap/superusuario y SET SESSION AUTHORIZATION.
- Creación de objetos/roles/bases, SECURITY DEFINER y cambios de default privileges.
- Lectura de archivos del servidor y uso de secuencias no concedidas.

Los ataques fallaron por privilegios. En las pruebas con sentencia SQL válida se comprobaron los códigos de rechazo y la conservación de filas. GRANT sin grant option se comprobó mediante igualdad de ACL, no sólo por retorno del comando. Worker no pudo SELECT de auditoría.

[JUnit](F01-A4_TEST_RESULTS.xml) · [Resultados SQL](F01-A4_DATABASE_RESULTS.json) · [Recorrido real A.4](F01-A4_REAL_RESULTS.json).

## Atomicidad y persistencia

La prueba de fallo de INSERT de auditoría retiró ese permiso sólo en un esquema descartable. Una asignación administrativa devolvió 503 y no cambió el rol: se conservó rollback, sin éxito sin trazabilidad. La prueba anterior de rollback conjunto de cambio/auditoría sigue pasando mediante API restringida.

Bootstrap/registro/revocación usan credencial bootstrap y auditoría autorizada; workers usan su propia credencial y correlación del outbox. A.1/A.2/A.3 se repitieron con la API restringida; el intento de escalamiento conserva actor, recurso, permiso y Correlation ID.

Se compararon los siete registros históricos y los tres trabajos de la instalación contra la copia previa: sin cambios. Sus fingerprints son comprobaciones de conservación, no cadenas criptográficas de evidencias. Las acciones de pruebas se realizaron en bases/esquemas sintéticos descartables.

## Límites

El DBA y owner/migrator autorizados pueden mantener o modificar objetos; siguen dentro de la frontera de confianza. INSERT permitido no autentica criptográficamente el contenido frente a un escritor comprometido. No hay WORM, firma, cadena de hashes o retención definitiva.

Sin PostgreSQL no puede prometerse persistencia de auditoría. La API deniega la operación cuando falta la escritura obligatoria; un diagnóstico sanitizado no equivale a evidencia persistida durante una caída total. A.5 y otros bloques F01 permanecen pendientes.

## Revalidación actual

PostgreSQL real, roles restringidos, restauración descartable y recorridos OIDC/BFF repetidos satisfactoriamente. Suite completa: 214 PASSED, 0 FAILED, 0 SKIPPED; históricos y jobs persistentes conservados. [Registro fechado](F01-A4_REVALIDATION.json). Los tamaños y el estado previo descritos arriba corresponden a la implementación original.
