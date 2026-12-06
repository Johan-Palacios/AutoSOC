# Runbook F01-A.2 · Identidad y sesiones

Desde F01-A.4 las credenciales y migraciones se separan por proceso. Aplicar primero [DATABASE_RUNBOOK.md](../DATABASE_RUNBOOK.md); estas instrucciones de identidad conservan su alcance funcional.
Requiere PostgreSQL F01, Keycloak del [runbook base](README.md), el runtime privado existente y dependencias de apps/api instaladas con uv sync --locked --extra test. Usar sólo el laboratorio F01. No iniciar el laboratorio F00.

## Preparación y validación reproducible

Desde /home/johan/workspace/autosoc en WSL, con Docker Desktop disponible:

```bash
apps/api/.venv/bin/python infrastructure/f01/oidc/configure_bff.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc
apps/api/.venv/bin/python infrastructure/f01/checks.py --lab \
  --junit docs/phases/F01/evidence/F01-A2_TEST_RESULTS.xml
apps/api/.venv/bin/python infrastructure/f01/oidc/verify.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc
apps/api/.venv/bin/python infrastructure/f01/oidc/verify_sessions.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc
```

En Linux nativo, sustituir el runtime por un directorio local privado y seguir la preparación base. No se requiere un segundo daemon ni nuevos servicios.

configure_bff reutiliza exactamente la imagen y el volumen del Compose existente. Detiene únicamente Keycloak, ejecuta bootstrap-admin service oficial con la misma base dev-file y vuelve a iniciarlo. Añade/actualiza autosoc-bff y una segunda identidad humana de laboratorio con contraseña aleatoria para probar recuperación. Conserva las credenciales existentes. Elimina la cuenta administrativa temporal y comprueba que ya no obtiene tokens. Si el proceso se interrumpe, no publicar sus secretos: recuperar administración mediante el procedimiento oficial local y retirar cualquier cliente autosoc-a2-provision residual antes de continuar. No usar este mecanismo de laboratorio como operación productiva.

Los secretos bff-secret y session-key se generan una sola vez fuera del repositorio. En Windows se conserva la ACL privada del runtime; en Linux usar directorio 0700 y archivos 0600. No guardar estos archivos en Git, documentación, argumentos del proceso o capturas. La clave es Fernet de cryptography, no una contraseña improvisada.

checks.py aplica sólo las migraciones pendientes de F01, comprueba drift y ejecuta pytest. --lab lee el archivo ignorado infrastructure/f01/.runtime/lab.env. Sin --lab exige AUTOSOC_DATABASE_URL de un entorno privado. No ejecutar downgrade sobre la instalación: la prueba de reversión usa su propio esquema descartable.

verify_sessions.py crea un esquema a2_test_* aleatorio, aplica migraciones y ejecuta el CLI y los flujos reales. Prueba reinicio de FastAPI manteniendo PostgreSQL, bootstrap repetido, segundo administrador, desactivación, revocación y servicios. Al finalizar detiene su API y elimina sólo ese esquema y su manifiesto temporal. No deja una organización del mantenedor aprovisionada ni altera las identidades del esquema normal.

## API HTTPS de laboratorio

```bash
apps/api/.venv/bin/python infrastructure/f01/oidc/run_api.py \
  /mnt/c/Users/Johan-Zephyrus/AppData/Local/Temp/autosoc-f01-oidc --bff
```

Escucha sólo 127.0.0.1:58001. Los harness la inician y detienen automáticamente; no ejecutar ambos a la vez. Para una sesión manual debe existir previamente el usuario local. Abrir /api/v1/auth/login desde un user-agent que confíe explícitamente en la CA del laboratorio, sin deshabilitar TLS ni instalar confianza global como atajo.

| Ruta | Función |
|---|---|
| GET /api/v1/auth/me | Access token verificado, identidad externa; contrato A.1 |
| GET /api/v1/auth/login | Inicio OIDC, state/nonce/PKCE y cookie de vínculo |
| GET /api/v1/auth/callback | Consumo único del intento, canje servidor y sesión local |
| GET /api/v1/auth/session | Usuario interno activo, sesión y vencimiento absoluto |
| POST /api/v1/auth/logout | Cookie + X-CSRF-Token + Origin exacto; cierre local |
| GET /api/v1/auth/context | Contexto interno tipado: cookie humana o bearer de servicio registrado |

El CSRF se obtiene de la cookie __Host-autosoc_csrf, distinta de la cookie HttpOnly de sesión. No hay access/refresh token en JSON ni almacenamiento de navegador. El UUID administrativo de sesión sólo figura en la base/auditoría, nunca el secreto reutilizable.

## Bootstrap y aprovisionamiento local

Preparar un entorno privado con la conexión exclusiva F01 y las variables OIDC indicadas en [apps/api/.env.example](../../../apps/api/.env.example). Para CLI se requieren issuer, audiencia, CA y listas disjuntas de clientes. Para API BFF se requieren además cliente confidencial, callback fijo HTTPS, secret file y Fernet key file. No copiar credenciales de F00.

El mantenedor aprueba un manifiesto privado, no por correo sino por issuer y subject obtenidos de una identidad OIDC verificada:

```json
{
  "issuer": "https://localhost:58443/realms/autosoc-lab",
  "subject": "<subject humano previamente verificado y aprobado>",
  "organization_id": "<UUID elegido por el mantenedor>",
  "organization_name": "<nombre aprobado>"
}
```

Con acceso OS restringido, ejecutar:

```bash
apps/api/.venv/bin/python -m autosoc.security.cli bootstrap --approval /private/approval.json
```

El CLI lee un access token humano válido en una sola línea por stdin. Entregarlo desde una herramienta administrativa confiable mediante entrada protegida; no escribirlo como argumento, variable exportada, literal de historial ni archivo candidato a Git. El harness demuestra esa entrega mediante subprocess input en memoria. No utilizar un ID token. El CLI imprime sólo estado, UUID no secreto y Correlation ID.

Para incorporar otro humano previamente verificado, recibir su token por el mismo stdin:

```bash
apps/api/.venv/bin/python -m autosoc.security.cli register-human \
  --organization <UUID> --role "SOC Analyst"
```

Para un servicio, habilitar un cliente Client Credentials en Keycloak y la lista local autorizada; luego entregar su access token real por stdin:

```bash
apps/api/.venv/bin/python -m autosoc.security.cli register-service \
  --organization <UUID> --permission alerts:ingest
```

El cliente se verifica criptográficamente; no se recibe un client_id sin verificar ni se guarda su secreto en ServiceIdentity. Los permisos iniciales admitidos son status:read, alerts:ingest y cases:read. No existe autorregistro, asignación administrativa implícita ni cambio silencioso de ámbito.

## Revocación, desactivación y recuperación

```bash
apps/api/.venv/bin/python -m autosoc.security.cli revoke --user <UUID>
apps/api/.venv/bin/python -m autosoc.security.cli revoke --user <UUID> --session <UUID administrativo>
apps/api/.venv/bin/python -m autosoc.security.cli disable --kind human --identity <UUID>
apps/api/.venv/bin/python -m autosoc.security.cli disable --kind service --identity <UUID>
```

Estos comandos usan autoridad administrativa local y producen auditoría. Revocar todas las sesiones impide reutilizarlas; el usuario activo aún puede autenticarse de nuevo. Desactivarlo impide también nuevas sesiones. Revocación/desactivación se comprueban en la siguiente petición después del commit. La desactivación del último administrador activo se rechaza.

Recuperación: un operador local autorizado verifica una segunda identidad humana y la provisiona con --role Administrator en la organización correcta antes de desactivar la anterior. Esto no cambia issuer/subject del usuario original. Si también se pierde acceso al IdP, seguir su recuperación oficial local. No existe recuperación por email ni un endpoint que omita verificaciones.

Logout es local; no cierra el SSO del IdP, no invalida todos sus JWT ni revoca refresh tokens del proveedor. No almacenamos/renovamos esos tokens. Una desactivación hecha sólo en Keycloak no es back-channel logout de AutoSOC; para efecto inmediato usar los comandos locales. Sesiones: 900 segundos absolutos, 300 de inactividad por defecto; reautenticación OIDC al vencer.

## Detener conservando datos

Ctrl+C detiene la API manual. El harness lo hace automáticamente.

```bash
docker compose -f /private/runtime/compose.json stop --timeout 60
docker compose -f infrastructure/f01/compose.yaml \
  --env-file infrastructure/f01/.runtime/lab.env stop --timeout 60
```

Sustituir /private/runtime por el runtime real usado para Keycloak. No usar down -v ni eliminar volúmenes. A.3 completará RBAC y A.4 los roles operativos PostgreSQL y protección avanzada de auditoría. H2/start-dev permanece exclusivamente de laboratorio.


F01-A.5 exige MFA en ambos clientes humanos y añade fallos reales; seguir [SECURITY_RUNBOOK](../SECURITY_RUNBOOK.md). Los harness conservan sus aserciones y manejan los formularios OTP del proveedor.
