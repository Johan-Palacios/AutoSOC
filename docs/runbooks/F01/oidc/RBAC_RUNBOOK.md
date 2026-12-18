# Runbook F01-A.3 · RBAC y recursos

Desde F01-A.4 las credenciales y migraciones se separan por proceso. Aplicar primero [DATABASE_RUNBOOK.md](../DATABASE_RUNBOOK.md); estas instrucciones de identidad conservan su alcance funcional.
Reutiliza el [laboratorio de sesiones](SESSION_RUNBOOK.md), Docker Desktop y los volúmenes F01 existentes. Ejecutar desde la raíz del repo y resolver las rutas privadas:

```bash
export F01_RUNTIME="$(apps/api/.venv/bin/python infrastructure/runtime_path.py f01)"
export AUTOSOC_F01_PRIVATE_DIR="$F01_RUNTIME"
export OIDC_RUNTIME="${AUTOSOC_OIDC_RUNTIME:-$F01_RUNTIME/oidc-lab}"
```

No iniciar Wazuh/Ollama ni instalar otro daemon.

## Preparar y ejecutar

Desde la raíz del repositorio en WSL:

```bash
apps/api/.venv/bin/python infrastructure/oidc/configure_bff.py \
  "$OIDC_RUNTIME" --rbac
apps/api/.venv/bin/python infrastructure/checks.py --lab \
  --junit docs/phases/F01/evidence/F01-A3_TEST_RESULTS.xml
apps/api/.venv/bin/python infrastructure/oidc/verify.py \
  "$OIDC_RUNTIME"
apps/api/.venv/bin/python infrastructure/oidc/verify_sessions.py \
  "$OIDC_RUNTIME"
apps/api/.venv/bin/python infrastructure/oidc/verify_rbac.py \
  "$OIDC_RUNTIME"
```

--rbac añade únicamente un humano sintético para organización B, con contraseña aleatoria en el runtime privado, mediante administración temporal oficial eliminada al terminar. Se conservan realm, usuarios y secretos existentes. Este paso detiene y reinicia sólo Keycloak. No es necesario repetirlo si esa identidad ya existe.

checks aplica 0003 no destructiva, comprueba drift y ejecuta PostgreSQL real. Las pruebas destructivas/downgrade usan sus propios esquemas aleatorios. No ejecutar downgrade sobre datos de instalación; 0003 rechaza revertir si existen membresías sin rol.

El harness real inicia HTTPS FastAPI, usa tres identidades humanas reales y un servicio, crea dos organizaciones claramente sintéticas en a3_test_*, y ejecuta lecturas y cambios por API. Elimina únicamente su esquema y manifiesto temporal; detiene su API al terminar. No deja una organización productiva aprovisionada. Los tokens permanecen en memoria; stdout sólo presenta resultados sanitizados.

## Usar las rutas

Todas las rutas de recursos están bajo /api/v1/organizations/{org_id}. El parámetro se comprueba contra el ámbito del servidor. Los humanos necesitan cookie BFF; no pueden sustituirla por claims de rol de un bearer. Los servicios necesitan un token Client Credentials verificado y registro local.

- Alertas/casos: GET colección y GET /{resource_id}; permisos alerts:read/cases:read.
- Usuarios/servicios: GET colección y detalle; users:read/services:read y humano.
- Roles: GET /roles y GET /users/{user_id}/role; roles:read.
- PUT /users/{user_id}/role con JSON {"role":"Auditor"}; roles:manage y Administrator humano.
- DELETE de esa misma ruta revoca el rol y conserva membresía/sesión; devuelve el estado con role null.
- Auditoría: GET /audit y detalle; audit:read y humano.
- Configuración: GET /settings; settings:read, humano, sólo ai_enabled y editable=false.
- GET /api/v1/system/status requiere status:read.
- GET /api/v1/organizations devuelve sólo la organización propia; requiere organization:read.
- /auth/context muestra permisos efectivos actuales; /auth/me conserva la identidad externa A.1.

PUT/DELETE requieren Origin idéntico al origen del callback configurado y X-CSRF-Token de la cookie CSRF separada. No exponer tokens o cookie HttpOnly en herramientas de trazado, capturas, historial o archivos. No suministrar permisos u organización en el cuerpo de asignación.

No se permite editar el propio rol, asignar a otra organización ni convertir un servicio en Administrator. Un administrador puede delegar Administrator a otro humano local, como autorizó el mantenedor. Para recuperación restringida se conserva el CLI A.2 y la protección del último administrador.

Los listados aceptan limit 1–100, cursor, q y los filtros compatibles (status para casos, severity para alertas). q es búsqueda literal acotada; no SQL/DSL. Respuesta items/total/next_cursor. El cursor está ligado al actor y a la consulta y vence a los cinco minutos. No modificarlo ni reutilizarlo con otra consulta. La clave de paginación usa derivación de la clave BFF existente; AUTOSOC_PAGINATION_KEY_FILE puede señalar otra clave Fernet privada para API sólo de servicios.

## Revocación y auditoría

Sin caché: la siguiente solicitud posterior al commit relee rol y grants. Una sesión puede seguir válida y /auth/session devolver 200 mientras el acceso a casos devuelve 403. El cierre y la desactivación A.2 siguen funcionando y no equivalen a revocar todos los JWT del IdP.

Los cambios, rechazos, accesos ajenos y decisiones sensibles registran actor, ámbito, recurso, permiso, resultado y Correlation ID. Las modificaciones se confirman con su auditoría; los rechazos se registran después del rollback. No se afirma protección contra UPDATE/DELETE/TRUNCATE por roles de PostgreSQL: A.4 sigue pendiente.

## Git y publicación posterior

Se crea y deja activa main local, partiendo de d9621b4; las ramas feature existentes se conservan. No hay configuración remota de “rama predeterminada” hasta publicar el repositorio en un servidor.

Los cambios A.3 permanecen sin commit para revisión del mantenedor. Antes de subirlos, revisar git diff y git status, crear personalmente el commit firmado si corresponde, configurar el remoto elegido y publicar main. No incluir runtimes privados. Ningún commit, push o merge se ejecuta en esta intervención.

## Detener

Los harness detienen FastAPI automáticamente. Para parar PostgreSQL/Keycloak conservando datos, usar los comandos stop del runbook A.2 o docker stop sobre los dos contenedores F01. Nunca down -v ni prune. Otros proyectos y los dieciséis volúmenes F00 se conservan.


F01-A.5 exige MFA en ambos clientes humanos y añade fallos reales; seguir [SECURITY_RUNBOOK](../SECURITY_RUNBOOK.md). Los harness conservan sus aserciones y manejan los formularios OTP del proveedor.
