# Runbook F01-A.4 · PostgreSQL y secretos por proceso

Usar únicamente Docker Desktop existente, PostgreSQL autosoc-f01-postgres-1 y la base autosoc_f01. No iniciar F00, ejecutar prune ni eliminar volúmenes. Los comandos siguientes parten de /home/johan/workspace/autosoc.

## Instalación y endurecimiento

La conexión de mantenimiento original se lee únicamente desde el archivo privado ignorado infrastructure/f01/.runtime/lab.env. No se comparte con API/worker. Directorio 0700, archivos 0600. No imprimir URLs ni secretos ni usar shell con trazado.

Para una instalación nueva, crear una copia privada antes de modificar la base:

```bash
apps/api/.venv/bin/python infrastructure/f01/backup_database.py
apps/api/.venv/bin/python infrastructure/f01/database.py provision
apps/api/.venv/bin/python infrastructure/f01/backup_database.py --verify
```

La copia inicial A.4 ya existe en .runtime/a4-backup y se conserva. backup_database.py se niega a sobrescribirla. Para una copia posterior usar --directory con otra ruta dentro del runtime privado y pasar esa misma ruta a --verify. La verificación crea/restaura/elimina sólo una base autosoc_f01_test_<UUID>; nunca restaura sobre la instalación.

provision crea owner NOLOGIN y cuatro LOGIN separados; claves aleatorias fuera de Git. Respeta secretos existentes y rechaza nombres preexistentes sin la marca de administración F01. La escritura de secretos nuevos ocurre después de confirmar los roles. Sólo migrator recibe capacidad explícita SET ROLE owner.

Para migraciones, ejecutar desde apps/api y configurar únicamente su archivo privado:

```bash
cd apps/api
AUTOSOC_MIGRATION_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/migrator.url \
  .venv/bin/python -m alembic upgrade head
cd ../..
apps/api/.venv/bin/python infrastructure/f01/database.py apply
apps/api/.venv/bin/python infrastructure/f01/database.py harden-hba
apps/api/.venv/bin/python infrastructure/f01/inventory_database.py
```

Alembic usa migrator y SET LOCAL ROLE owner; no acepta fallback a AUTOSOC_DATABASE_URL. apply ejecuta el manifiesto versionado de propiedad/ACL/defaults, sin borrar filas ni conceder acceso amplio a objetos futuros. Se mantiene head 0003; no hay migración vacía por ACL.

harden-hba reemplaza trust por SCRAM en el contenedor F01, valida reglas y reconexión, y conserva una conexión administrativa para restaurar el archivo previo si falla. No cambia binding: PostgreSQL continúa en 127.0.0.1:55433. El health check sigue operativo.

## API, worker y CLI

API: configurar AUTOSOC_DATABASE_URL_FILE apuntando sólo a api.url; no establecer simultáneamente URL y FILE. Para HTTPS de laboratorio, el lanzador existente carga api.url por defecto y elimina variables de mantenimiento/otros roles antes de iniciar la aplicación:

```bash
apps/api/.venv/bin/python infrastructure/f01/oidc/run_api.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc --bff
```

OIDC/BFF requiere su configuración ya documentada. El worker no necesita issuer ni secretos OIDC:

```bash
AUTOSOC_WORKER_DATABASE_URL_FILE=/home/johan/workspace/autosoc/infrastructure/f01/.runtime/worker.url \
  apps/api/.venv/bin/python -m autosoc.worker
```

Ese comando procesa trabajos reales de la instalación. Para validación usar los harness aislados, no los trabajos persistentes existentes. --once permite ejecución acotada y muestra sólo processed/database_role, sin credenciales.

Los comandos de identidad A.2 requieren AUTOSOC_BOOTSTRAP_DATABASE_URL_FILE=.../bootstrap.url y parámetros OIDC. Su stdin recibe el token verificado; no ponerlo en argumentos ni historial. El JSON exitoso añade database_role, obtenido de session_user real. Ningún endpoint ordinario carga ese secreto.

Production exige sslmode=verify-full, también en worker, bootstrap y migraciones. El laboratorio actual no tiene TLS PostgreSQL: loopback y SCRAM no constituyen TLS. No deshabilitar verificaciones para conectar un despliegue remoto.

## Pruebas reproducibles

```bash
apps/api/.venv/bin/python infrastructure/f01/checks.py --lab \
  --junit docs/phases/F01/evidence/F01-A4_TEST_RESULTS.xml
apps/api/.venv/bin/python infrastructure/f01/validate_database.py
apps/api/.venv/bin/python infrastructure/f01/oidc/verify.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc
apps/api/.venv/bin/python infrastructure/f01/oidc/verify_sessions.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc
apps/api/.venv/bin/python infrastructure/f01/oidc/verify_rbac.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc
apps/api/.venv/bin/python infrastructure/f01/oidc/verify_rbac.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc --database-security
```

checks usa una base descartable y separa mantenimiento/fixtures de API, bootstrap, migrator y worker. Mantiene todas las aserciones originales. validate_database autentica directamente cada rol y prueba privilegios; no simula runtime mediante SET ROLE administrativo.

A.4 real comprueba backend API en pg_stat_activity, funciones A.3, ataques de auditoría, worker como proceso independiente y rotación de su contraseña. No ejecutar ese escenario de rotación en paralelo con otros workers/pruebas. Los procesos de prueba terminan y sus pools se disponen antes de rotar. Los esquemas y datos sintéticos se retiran; los históricos persistentes no se alteran.

## Rotación y recuperación

Detener/drenar el proceso del rol elegido. Ejecutar mantenimiento local:

```bash
apps/api/.venv/bin/python infrastructure/f01/database.py rotate --kind worker
```

También se admiten api, bootstrap y migrator. Se prueba el secreto nuevo antes de reemplazar atómicamente el archivo; si falla, se recupera el anterior. Reiniciar el proceso o disponer/recrear su pool. Sesiones PostgreSQL ya abiertas no se invalidan automáticamente: renovar explícitamente conexiones. No hay fallback administrativo dentro del proceso.

Conservar la copia privada y la credencial original de mantenimiento. Ante fallo, parar procesos afectados, inspeccionar con mantenimiento, restaurar una copia en otra base y reaplicar el manifiesto correcto. No sobrescribir la instalación ni restaurar automáticamente ACL/trust antiguos. API/worker rechazan identidad administrativa aunque se configure por error. Cualquier intervención excepcional sobre auditoría pertenece al mantenimiento privilegiado y requiere un procedimiento autorizado; no es operación de usuario ordinario.

El backup local y su restauración no equivalen a respaldo externo/PITR/HA productivos. El usuario OS compartido del laboratorio sigue siendo frontera de confianza; los secretos no cargados por un proceso podrían ser accesibles ante compromiso de ese usuario. F02 definirá aislamiento de servicios y transporte definitivos.

## Detener conservando datos

Ctrl+C para API/worker manuales. Los harness los detienen automáticamente. docker stop sobre los dos contenedores F01 conserva datos. No usar down -v ni prune. A.5/F01-B/F02 continúan pendientes y no se realizan commits, push ni merge.

## Escaneo de candidatos

Ejecutar apps/api/.venv/bin/python infrastructure/f01/scan_candidates.py. Copia sólo archivos candidatos de Git, excluye runtimes ignorados y ejecuta Gitleaks 8.30.0 existente, sin red, sin descargas y con redacción completa. No escanear ni publicar backups/secretos privados.

## Revalidar una instalación ya endurecida

No repetir provision ni modificar HBA/propiedad si el inventario y las conexiones reales confirman la política vigente. Crear una copia nueva con --directory dentro del runtime privado, verificarla en una base descartable y conservar la copia original. Archivar las evidencias anteriores antes de renovar JUnit/JSON y registrar fecha, duración, roles efectivos y estados reales.

Ejecutar los comandos de pruebas anteriores de forma secuencial para la comprobación --database-security: ésta rota el secreto del worker mediante mantenimiento. No mantener otros workers activos durante ese escenario. Al terminar, verificar la conservación de auditoría/jobs persistentes, ausencia de listeners de ensayo y estado de F00. Un resultado SKIPPED por servicios detenidos no sustituye una ejecución de integración.


La consolidación A.5 y el procedimiento de caídas controladas se documentan en [SECURITY_RUNBOOK](SECURITY_RUNBOOK.md); se conserva la política de privilegios A.4.
