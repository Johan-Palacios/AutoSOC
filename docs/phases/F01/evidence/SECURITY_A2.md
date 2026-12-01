# Seguridad y recursos · F01-A.2

Fecha: 2026-11-30. Ejecución local WSL 2, Docker Desktop. No se ejecutó CI remoto.

## Comprobaciones

- 97 pruebas pytest aprobadas, cero fallos, cero omisiones, sin advertencias. [JUnit](F01-A2_TEST_RESULTS.xml).
- Las 43 anteriores se conservaron; se añadieron 54 para este bloque.
- 53 pruebas sin PostgreSQL: dominio/contratos, salud, HTTP externo, perfiles OIDC, discovery y configuración.
- 44 pruebas con PostgreSQL real: siete anteriores, trece de identidad, veintitrés HTTP de sesiones/contexto con proveedor simulado y una de migraciones.
- La validación Keycloak real es separada: seis escenarios de A.1 más dieciocho comprobaciones de A.2. No se cuentan los intercambios simulados como integración real.
- HTTPS con CA explícita en discovery, JWKS, authorize y token exchange; nunca verify=False.
- Cookies de sesión Secure/HttpOnly/SameSite=Lax y host-only. CSRF y Origin en logout.
- Los endpoints de autenticación no devuelven tokens; no-store y no-referrer.
- Sólo hashes de secretos de sesión y estado en PostgreSQL; verifier temporal cifrado con Fernet.
- Validaciones de configuración rechazan callback HTTP, credenciales en URL, query de redirección, cliente incorrecto, configuración parcial y expiración fuera de límites. Errores de Settings ocultan valores de entrada y repr oculta database_url.
- La carpeta privada Windows permite acceso a la cuenta local del mantenedor, SYSTEM y Administrators; sin entradas generales de lectura observadas.
- Gitleaks 8.30.0, imagen existente y red deshabilitada, sobre copia exclusiva de archivos candidatos de git ls-files --cached --others --exclude-standard: sin secretos detectados. No se escaneó ni copió el runtime privado. El resultado final se registra en el informe de entrega.

La ausencia en logs se verifica en caplog de las rutas y en campos auditados; los harness reales imprimen sólo resultados sanitizados y deshabilitan access logs de uvicorn. No representa un análisis de todos los proxies o futuros sistemas de observabilidad.

## Recursos observados

C: 12.045.815.808 bytes libres al inicio (~11,22 GiB); 11.992.276.992 bytes (~11,17 GiB) en la muestra de cierre. WSL conserva 177 GiB virtuales libres; no confundir con disponibilidad física de C:. RAM WSL 19 GiB, aproximadamente 17 GiB disponibles en la muestra.

Keycloak: 808 MiB de 2 GiB, 0,36 % CPU. PostgreSQL F01: 80,03 MiB de 768 MiB, 0,00 % CPU. Muestras puntuales, no benchmark. Ambos servicios saludables; API de los harness detenida al terminar.

Docker informó al inicio 29,68 GB en imágenes, 11,43 GB en contenedores, 15,73 GB en volúmenes y 22,1 GB en build cache. No se ejecutó prune, no se descargaron imágenes/modelos ni se instaló otro daemon. Se reutilizaron las imágenes existentes. Los cinco contenedores F00 permanecen detenidos y sus dieciséis volúmenes presentes. El contenedor de otro proyecto existente no fue modificado.

## Riesgos y límites

Persisten H2/start-dev, CA temporal de laboratorio y poco espacio físico. No se afirma aptitud productiva. La cuenta administrativa temporal usada para añadir el cliente BFF fue eliminada y un nuevo intento Client Credentials con ella resultó rechazado.

Rate limiting operativo, limpieza periódica de intentos/sesiones expirados, RBAC por recurso y roles mínimos/protección de auditoría quedan para sus bloques pendientes. La expiración se exige aunque los registros sigan almacenados. La revocación local no revoca globalmente tokens del IdP. [ADR-015](../../../adr/ADR-015-local-identity-and-bff-sessions.md).
