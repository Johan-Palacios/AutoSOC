# Reproducción de seguridad F01-A.5

Ejecutar desde la raíz del repositorio con el Docker Desktop existente. Usar sólo los contenedores y volúmenes F01. No ejecutar otro daemon, prune ni down -v.

```bash
export F01_RUNTIME="$(apps/api/.venv/bin/python infrastructure/runtime_path.py f01)"
export AUTOSOC_F01_PRIVATE_DIR="$F01_RUNTIME"
export OIDC_RUNTIME="${AUTOSOC_OIDC_RUNTIME:-$F01_RUNTIME/oidc-lab}"
```

## Preparación

El runtime OIDC existente se encuentra fuera de Git. Si tiene otra ubicación, define `AUTOSOC_OIDC_RUNTIME` localmente antes de resolver `OIDC_RUNTIME`; nunca copies secretos a ejemplos ni a argumentos. El runtime PostgreSQL lo selecciona `runtime_path.py`, con directorio 0700 y archivos de rol 0600. Las semillas de pruebas no son credenciales productivas.

Verificar recursos, copiar PG con backup_database.py y comprobar restauración descartable. Antes de activar MFA, configure_bff.py detiene el nodo, copia H2 a runtime privado y usa administración temporal oficial que elimina al terminar. Conservar también configuración y credenciales privadas para recuperación autorizada. No restaurar H2/PG sobre datos existentes automáticamente.

```bash
docker start autosoc-f01-postgres-1 autosoc-f01-oidc-keycloak-1
apps/api/.venv/bin/uv sync --project apps/api --locked --extra test
apps/api/.venv/bin/python infrastructure/oidc/configure_bff.py "$OIDC_RUNTIME" --security
```

El comando --security exige MFA a humanos y cierra SSO del realm; ejecutarlo en ventana de mantenimiento del laboratorio. Antes de adoptarlo, revisar/revocar cualquier sesión local anterior por CLI autorizado; en esta instalación se comprobaron cero sesiones locales previas. No usar este procedimiento de pruebas para enrolar cuentas reales sin aprobación del operador.

El enrolamiento real de laboratorio usa formularios Keycloak y PyOTP como autenticador cliente. Semillas/último intervalo viven sólo en mfa.json privado. Los harness esperan el siguiente intervalo cuando corresponde: no habilitar códigos reutilizables para acelerar pruebas. La cuenta autosoc-a5-negative se reserva al ensayo de bloqueo, no tiene registro local y puede quedar temporalmente bloqueada; esperar su desbloqueo antes de repetir.

## Validación

Los comandos reales usan los puertos 58001/58002; ejecutarlos secuencialmente. --security-consolidation ya incluye A3 y A4: sus resultados se comparten y se registran así.

```bash
apps/api/.venv/bin/python infrastructure/checks.py --lab --junit docs/phases/F01/evidence/F01-A5_TEST_RESULTS.xml
apps/api/.venv/bin/python infrastructure/oidc/verify.py "$OIDC_RUNTIME"
apps/api/.venv/bin/python infrastructure/oidc/verify_sessions.py "$OIDC_RUNTIME"
apps/api/.venv/bin/python infrastructure/oidc/verify_rbac.py "$OIDC_RUNTIME" --security-consolidation
apps/api/.venv/bin/python infrastructure/security_inventory.py "$OIDC_RUNTIME"
```

Archivar resultados previos antes de renovar evidencias; no sobrescribir A1–A4. El último comando de integración detiene/reinicia únicamente PG y Keycloak F01, prueba credencial API incorrecta y rota el secreto worker por mantenimiento tras terminar sus procesos. Las comprobaciones esperan a que no haya otra base descartable F01 activa. No lanzar workers reales ni otras pruebas durante las caídas. finally recupera servicios y dispone pools para limpiar el esquema propio.

## Analizadores

pip-audit 2.10.1 usa un entorno de herramientas separado y security-tools.lock con hashes. El export de aplicación incluye extra test y hashes; excluir sólo el propio proyecto editable, no dependencias. No deshabilitar TLS ni usar --fix indiscriminadamente.

```bash
apps/api/.venv/bin/uv venv "$F01_RUNTIME/security-audit"
apps/api/.venv/bin/uv pip sync --python "$F01_RUNTIME/security-audit/bin/python" infrastructure/security-tools.lock
apps/api/.venv/bin/uv export --project apps/api --locked --extra test --no-emit-project --format requirements-txt --output-file "$F01_RUNTIME/security-requirements.txt"
"$F01_RUNTIME/security-audit/bin/pip-audit" --require-hashes --disable-pip -r "$F01_RUNTIME/security-requirements.txt" --format json
apps/api/.venv/bin/python infrastructure/scan_candidates.py
```

Gitleaks del historial usa la imagen existente sin red, mount Git read-only, --log-opts=--all y --redact=100; registrar cobertura de los commits locales sin fetch ni reescritura. Docker Scout actual requiere sesión Docker Hub y quedó BLOCKED; el informe registra esa limitación, no un escaneo limpio de imágenes. El pipeline automatizado completo conserva F01-D.

## Recuperación y cierre

Ante un fallo, conservar logs privados y resultado FAILED; corregir y repetir sin rebajar aserciones. Verificar después siete históricos/tres jobs, ausencia de esquemas/bases temporales y listeners de prueba, y servicios saludables. Reiniciar/disponer pools después de rotar credenciales; cambiar contraseña no invalida conexiones ya abiertas.

Recuperación de administrador humano: segundo humano verificado, enrolamiento MFA y CLI local autorizado; no otorgar administrador al primer login ni recuperar por email. Recuperar factores/IdP requiere autoridad local separada. Nunca convertir el acceso técnico de laboratorio a un mecanismo web de bypass.

Parar servicios con docker stop conserva volúmenes. No hacer commits, push ni merge como parte de esta validación. [Aceptación](../../phases/F01/F01-A5_ACCEPTANCE.md) · [Base de datos](DATABASE_RUNBOOK.md).
