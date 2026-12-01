# Informe de implementación F01-A.2

Fecha: 2026-11-30. Rama: feature/f01-engineering-foundation. Base F00 verificada: bbf97040341a90240e46e1632021bff1241978a6.

**Veredicto: GO para F01-A.2, 17/17 criterios PASSED.** Se entrega para revisión y cierre formal del mantenedor. F01 y F01-A permanecen **IN_PROGRESS**. No se avanzó a A.3, A.4 ni F02.

## Resultado funcional

Se implementó identidad interna sobre el Keycloak y verificador existentes. Un humano con identidad externa válida debe estar registrado y activo en AutoSOC para establecer una sesión operacional. Un servicio debe coincidir con su registro activo por issuer, subject y cliente verificado. No existe autorregistro administrativo.

El bootstrap local crea organización, usuario, membresía Administrator, catálogo de los siete roles/permisos y estado de inicialización en una transacción con auditoría. Advisory lock PostgreSQL evita múltiples administradores iniciales por concurrencia. Repetición idéntica conserva UUID; parámetros distintos no reemplazan al administrador ni la organización. El CLI verifica access tokens recibidos por stdin y exige manifiesto previamente autorizado para bootstrap.

Sesiones humanas BFF con Authorization Code, PKCE S256, state, nonce, cliente confidencial y callback HTTPS. Los tokens se validan y descartan; PostgreSQL conserva sesiones opacas mediante hash y estados temporales. El verifier temporal se cifra con Fernet y clave fuera del repositorio. Cookies host-only Secure/HttpOnly, SameSite=Lax, CSRF y Origin exacto para logout. Los valores de sesión no aparecen en JSON ni auditoría.

La sesión vence por tiempo absoluto e inactividad; se revoca individualmente o por usuario. Cada petición vuelve a consultar estado local y membresía, sin depender de permisos enviados por el cliente. Se impide desactivar al último administrador activo. Un nuevo login rota el identificador; un reinicio del proceso API conserva sesiones válidas. No se implementa renovación ni se guardan refresh tokens.

ServiceIdentity incorpora cliente verificado, permisos preparados y timestamps UTC. El CLI sólo admite status:read, alerts:ingest y cases:read. No otorga roles administrativos, no permite cambiar ámbito silenciosamente y no crea sesiones humanas. La dependencia FastAPI internal_identity devuelve IdentityContext tipado para su uso posterior.

Se amplió la auditoría existente para actor humano/servicio/operador, éxitos, rechazos, bootstrap, registro, sesiones, revocación y desactivación con Correlation ID. Esto no declara resuelta la protección de auditoría frente a UPDATE/DELETE/TRUNCATE, reservada a A.4.

## Componentes preservados y dependencias

Se conservaron los ocho puertos, matriz de dominio, servicios durables, ingesta/casos/outbox, pruebas anteriores, migración 0001, contrato externo /auth/me y laboratorio F00. No se reemplazó Keycloak ni PostgreSQL, y no se incorporaron dependencias obligatorias Redis/Valkey ni servicios externos.

cryptography 50.0.2, ya instalada como dependencia de PyJWT, pasa a declararse directamente porque el código utiliza Fernet. uv.lock actualizado y sincronizado offline. Se mantienen las versiones fijadas de FastAPI, PyJWT y httpx2. No reapareció la advertencia TestClient. Se corrigió una advertencia Alembic añadiendo path_separator=os, sin suprimir advertencias.

La migración nueva 0002 añade tablas y columnas sin reescribir 0001. Se aplicó en la base F01 exclusiva y alembic check no detectó drift. Creación en orden, conservación de datos, downgrade y re-upgrade se comprobaron en un esquema descartable.

## Rutas

| Ruta | Resultado disponible |
|---|---|
| GET /api/v1/auth/me | Contrato A.1: identidad externa por access token |
| GET /api/v1/auth/login | Inicio OIDC BFF |
| GET /api/v1/auth/callback | Validación y establecimiento de sesión |
| GET /api/v1/auth/session | Usuario local activo y expiración |
| POST /api/v1/auth/logout | Revocación local con CSRF |
| GET /api/v1/auth/context | Contexto interno humano o servicio reconocido |

No se expusieron endpoints administrativos antes de completar RBAC. Los comandos locales permiten bootstrap, registro humano/servicio, revocación y desactivación.

## Evidencias de pruebas

Regresión inicial: 43 PASSED y seis escenarios reales A.1 conservados.

Regresión final: **97 PASSED, 0 FAILED, 0 SKIPPED, sin advertencias**, en 34,40 s en la ejecución JUnit registrada. Son 54 pruebas nuevas más las 43 conservadas. 53 no requieren PostgreSQL; 44 usan PostgreSQL real, incluidas pruebas HTTP cuyo intercambio OIDC se simula expresamente. Los mocks no sustituyen el recorrido real.

La integración real repitió los seis escenarios de A.1 y dieciocho comprobaciones A.2: usuario no registrado, bootstrap idempotente, sesión real, persistencia tras reiniciar API, revocación individual, logout y rechazo posterior, expiración, segundo administrador verificado, desactivación de usuario y nuevo login rechazado, servicio no registrado/registrado/desactivado, separación de sesión humana, rechazo de bootstrap con servicio, audiencia incorrecta y auditoría sanitizada.

El harness usó formularios y cookies de Keycloak mediante HTTP user-agent; no un navegador gráfico ni ROPC. El segundo administrador también se verificó con un token humano real distinto, sin eludir el control del último administrador. Las pruebas destructivas se ejecutaron en esquemas temporales. No se dejan cuentas internas de prueba desactivadas en el esquema normal ni se afirma haber inicializado una organización productiva.

[JUnit](evidence/F01-A2_TEST_RESULTS.xml) · [Resultados reales sanitizados](evidence/F01-A2_REAL_RESULTS.json) · [Bootstrap](evidence/BOOTSTRAP_VALIDATION.md) · [Sesiones](evidence/SESSION_VALIDATION.md) · [Servicios](evidence/SERVICE_IDENTITY_VALIDATION.md) · [Seguridad y recursos](evidence/SECURITY_A2.md) · [17 criterios](F01-A2_ACCEPTANCE.md).

Gitleaks 8.30.0 sobre candidatos a Git, sin copiar runtimes privados: sin hallazgos. No se ejecutó CI remoto ni se implementó un pipeline en este bloque.

## Infraestructura y consumo

Keycloak 26.8.2 y PostgreSQL 17.12 F01 saludables, puertos de laboratorio en loopback. Cliente confidencial autosoc-bff añadido mediante administración temporal oficial; cuenta temporal eliminada y acceso posterior rechazado. H2 y realm existentes conservados. No se mantuvo un segundo proveedor.

Muestra: Keycloak 808 MiB/2 GiB, 0,36 % CPU; PostgreSQL 80,03 MiB/768 MiB, 0,00 % CPU. WSL 19 GiB de RAM y unos 17 GiB disponibles; 177 GiB virtuales libres en disco WSL. C: alrededor de 11,22 GiB libres al inicio y 11,17 GiB en la muestra final. Son mediciones puntuales, sin afirmar capacidad productiva.

No se descargaron imágenes/modelos ni se instaló un daemon Docker. No se ejecutó prune. API de los harness detenida al finalizar. Los cinco contenedores F00 siguen detenidos; se verificaron los dieciséis volúmenes F00. Otros proyectos no se modificaron.

## Inventario de archivos de este bloque

Ampliados:

- apps/api/pyproject.toml y uv.lock: dependencia criptográfica directa reproducible.
- apps/api/alembic.ini: configuración soportada de separación de paths.
- apps/api/src/autosoc/config.py y main.py: configuración BFF, ciclo de vida/rutas, headers y readiness 0002.
- apps/api/src/autosoc/persistence/models.py y work.py: servicio/timestamps y actor de auditoría extensible.
- apps/api/src/autosoc/security/oidc.py y dependencies.py: perfil ID token y dependencia interna tipada.
- infrastructure/f01/oidc/run_api.py y README.md: ejecución BFF y documentación.
- docs/phases/F01/STATUS.md: estado incremental; histórico conservado.

Nuevos:

- apps/api/.env.example.
- apps/api/migrations/versions/0002_identity_sessions.py.
- apps/api/src/autosoc/persistence/identity_models.py.
- apps/api/src/autosoc/security/internal.py, bff.py, sessions.py, routes.py y cli.py.
- apps/api/tests/test_identity_postgres.py, test_identity_migrations.py, test_sessions_http.py y test_bff_validation.py.
- infrastructure/f01/checks.py.
- infrastructure/f01/oidc/configure_bff.py, verify_sessions.py y SESSION_RUNBOOK.md.
- docs/adr/ADR-015-local-identity-and-bff-sessions.md.
- Este informe, F01-A2_ACCEPTANCE.md y las seis evidencias A.2 enlazadas arriba.

Se conserva .gitignore previamente modificado y todo el trabajo no confirmado de A.1/F01. No se realizaron commits, push ni merge. Git muestra .gitignore modificado y las carpetas/archivos de F01 no rastreados, sobre la misma rama y base verificadas.

## Reproducción y límites pendientes

[Runbook completo](../../../infrastructure/f01/oidc/SESSION_RUNBOOK.md) y [ADR-015](../../adr/ADR-015-local-identity-and-bff-sessions.md) describen preparación, aprobación, secretos, bootstrap, sesiones, servicios, revocación y recuperación.

F01-A.3 conserva RBAC por recurso y endpoints operacionales. F01-A.4 conserva roles mínimos PostgreSQL y protección avanzada de auditoría. Las credenciales actuales de laboratorio siguen teniendo autoridad administrativa; no se declara mínimo privilegio PostgreSQL ya validado.

Logout AutoSOC no termina SSO de Keycloak ni invalida todos sus JWT. Sin back-channel logout: una desactivación sólo en Keycloak no corta inmediatamente una sesión local; desactivar/revocar localmente sí. La sesión limita esa ventana por expiración absoluta. No hay renovación/almacenamiento de refresh tokens.

H2/start-dev, CA temporal, almacenamiento físico reducido, limpieza periódica de registros expirados y rate limiting operativo permanecen como riesgos para endurecimiento y operación. La expiración sí se exige durante cada consulta. No se afirma preparación para producción ni multi-tenancy empresarial.

F00 mantiene CONDITIONAL GO, 17/20 y [sus excepciones documentadas](EXCEPCIONES_F00.md); no se reescribió su historia ni se atribuyeron nuevas aprobaciones. Frontend, Wazuh, Ollama, Telegram, SOAR y CI/CD completo permanecen fuera de este bloque.
