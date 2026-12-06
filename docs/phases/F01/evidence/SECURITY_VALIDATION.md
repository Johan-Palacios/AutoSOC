# Validación integral de seguridad F01-A

Fecha: 2026-12-05. Veredicto técnico: F01-A.5 GO (15/15), F01-A GO (15 originales satisfechos); F01 IN_PROGRESS. Los 74 criterios complementarios se conservan con su trazabilidad, sin convertirlos en 74 pruebas nuevas.

## Resultados ejecutados

| Comprobación | Estado | Resultado y evidencia |
|---|---|---|
| Suite local | PASSED | 230 pruebas, 0 fallos, 0 omisiones, 146,682 s JUnit (146,69 s en pytest) con PostgreSQL descartable. [XML](F01-A5_TEST_RESULTS.xml) |
| Clasificación | PASSED | 77 sin PostgreSQL y 153 en scope PostgreSQL. HTTP, OIDC simulado, concurrencia, privilegios y negativos se solapan; Keycloak real se registra por separado. [Detalle](F01-A5_TEST_CLASSIFICATION.json) |
| Integración real | PASSED | Harness separados: A1 6, A2 18, A3 20 y A4 15 observaciones de base/proceso; recorrido integrado A3/A4/A5 también pasó. Los campos A4 y la repetición integrada no se cuentan como escenarios independientes. [Resultados](F01-A5_REAL_RESULTS.json) |
| MFA | PASSED | Password + TOTP requerido, OTP ausente/incorrecto/reutilizado rechazado y bloqueo temporal en cuenta sintética. [Política](F01-A5_IDP_POLICY.json) |
| Fallos | PASSED | Parada real de PG/Keycloak, reinicio API y credencial incorrecta; 503 sanitizados/correlacionados y sin fallback. |
| Identidades SQL | PASSED | API/worker/bootstrap restringidos, migrator independiente, defaults privados y DDL/escalamiento rechazados. [SQL directo](F01-A5_PRIVILEGES.json) |
| Auditoría/atomicidad | PASSED | Mutaciones históricas rechazadas y rollback cuando falta INSERT obligatorio. Siete históricos/tres jobs persistentes conservados. |
| Rutas | PASSED | 26 operaciones API, 34 método/ruta incluyendo documentación; 18 protegidas, cero sin clasificar. Cada entrada declara política Origin, exposición pública, motivo y restricción de producción. Las cuatro rutas de documentación siguen públicas por defecto y deben restringirse antes de producción. [Inventario](F01-A5_ROUTE_INVENTORY.json) |
| Reproducibilidad | PASSED | Lock validado, instalación limpia y segunda limpia offline; compatibilidad satisfactoria. [Registro](F01-A5_REPRODUCIBILITY.json) |
| Dependencias Python | PASSED | pip-audit 2.10.1, cero vulnerabilidades conocidas después de dos parches dirigidos. [Antes](F01-A5_DEPENDENCY_AUDIT_BEFORE.json) · [Después](F01-A5_DEPENDENCY_AUDIT.json) |
| Gitleaks historial | PASSED | Cinco commits locales hasta `d33ad625` escaneados con red deshabilitada y redacción total; sin hallazgos. |
| Gitleaks candidatos finales | PASSED | Reescaneo final de 282 archivos, cero hallazgos; red deshabilitada y 100% de redacción. [Recibo](F01-A5_SECRET_SCAN.json) |
| Docker Scout imágenes | BLOCKED | Ambas imágenes locales requieren login Docker Hub. Sin SARIF ni conclusión de ausencia de CVE OS. [Intentos](F01-A5_IMAGE_ANALYSIS.json) |
| CI remoto/pipeline completo | No ejecutado en A5 | Conserva F01-D; no se presenta como PASSED. |

## Confianza, aislamiento y fallos

El proveedor autentica; PostgreSQL determina identidad interna activa y permisos; la API aplica ámbito organizacional. No se aceptan headers arbitrarios de usuario/rol/org ni claims externos como permisos locales. Las cookies BFF y servicios bearer siguen canales separados, sin administración implícita de servicios.

Las regresiones adicionales confirman que un bearer humano validado puede consultar `/auth/me`, pero no reemplaza una sesión BFF en rutas operacionales; un cursor de otro actor de la misma organización se rechaza; filtros `q` y `status` con contenido SQL no amplían resultados; los listados/detalles de usuarios y servicios omiten issuer, subject, client_id, secretos y tokens; un cuerpo de asignación inválido conserva el rol previo.

El proveedor no tiene que estar online para cada consulta de una sesión BFF local vigente. Nuevo login o JWKS en frío falla sin Keycloak. No se usa una dependencia caída como autorización ni se prolongan claves caducadas. /auth/me acredita únicamente identidad externa, sin acceso a datos operacionales.

La API usa autosoc_f01_api y el worker autosoc_f01_worker; bootstrap y migraciones tienen otras credenciales. SQL de preparación/inspección pertenece exclusivamente al coordinador. App y worker no reciben el secreto de mantenimiento ni propiedad. La auditoría es append-only frente a esos roles, no frente a DBA.

No hay sesión local previa a la activación MFA que haya quedado sin revocar; se invalidó SSO del realm. Tokens ya emitidos conservan su expiración: no se promete revocación global inmediata. OTP y semillas de pruebas permanecen en runtime privado y no son parte del código productivo.

## Hallazgos y límites

Seis hallazgos resueltos, cero bloqueantes abiertos. Se conserva el primer intento de integración FAILED por pool de limpieza y el fallo de instalación offline por caché incompleta; las repeticiones pasan. [Hallazgos/riesgos](SECURITY_FINDINGS.json).

La revisión selectiva de avisos oficiales complementa el análisis, sin reemplazar un escaneo OS: PostgreSQL 17.12 incorpora los parches publicados para esa rama; Keycloak 26.8.2 queda fuera de los rangos de los dos avisos recientes revisados. [PostgreSQL](https://www.postgresql.org/support/security/17/), [Keycloak reset credentials](https://github.com/keycloak/keycloak/security/advisories/GHSA-6qm4-x97f-55fh), [Keycloak replay](https://github.com/keycloak/keycloak/security/advisories/GHSA-xpwp-2pcm-8xq3).

TLS PostgreSQL productivo permanece trazado a F02 por V14: CA/certificados, identidad, rechazo de conexiones no cifradas, configuración de todos los procesos y rotación. Ahora production exige verify-full. No se declara producción: siguen H2/start-dev, OS compartido, confianza DBA, retención y controles de despliegue. El análisis de imágenes bloqueado se mantiene visible; no se exige ni configura una cuenta externa durante esta tarea.

[15 originales](../F01-A_ACCEPTANCE.md) · [15 A5](../F01-A5_ACCEPTANCE.md) · [Trazabilidad de 74 complementarios](F01-A_TRACEABILITY.json) · [Entorno y preservación](F01-A5_ENVIRONMENT.json) · [Código exacto validado](F01-A5_EXECUTION.json).

El escaneo final inicial detectó cuatro hashes de código como generic-api-key. Se comprobaron contra sus archivos y se cambió sólo su representación a registros sha256/path, conservando valores y cobertura. No se excluyeron archivos ni reglas. [Prueba](F01-A5_SECRET_SCAN_FALSE_POSITIVES.json) · [Intento inicial](F01-A5_SECRET_SCAN_INITIAL_FAILED.json).
