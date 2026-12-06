# Informe F01-A.5 · consolidación de seguridad

Fecha de cierre técnico: 2026-12-05, America/Guatemala.

**F01-A.5: GO técnico, 15/15. F01-A integral: GO técnico, preparada para cierre formal. F01 general: IN_PROGRESS.** No se inició F01-B ni se realizaron commits, push o merge.

## Resultado verificable

La revalidación completa obtuvo **230 PASSED, 0 FAILED, 0 SKIPPED**, en **146,682 s JUnit** (146,69 s en la salida de pytest). Conserva las 214 pruebas A.4 y 13 regresiones de errores, y añade tres casos de seguridad HTTP: bearer humano sin autoridad BFF, cursor entre actores e inyección SQL literal/sin expansión. También verifica que un cuerpo de asignación de rol inválido no altere la membresía existente. [JUnit](evidence/F01-A5_TEST_RESULTS.xml) · [Clasificación](evidence/F01-A5_TEST_CLASSIFICATION.json).

Se reejecutaron por separado los harness reales: A1 6 observaciones en 6,365 s; A2 18 en 43,443 s; A3 20 en 44,187 s; A4 15 campos observados de base/proceso en 55,846 s. Los 15 campos A4 describen resultados de permisos y worker, no 15 escenarios independientes. Después, el harness integrado A3/A4/A5 pasó en 135,595 s; su revalidación cruzada no se suma a los conteos independientes. MFA TOTP requerido, ausencia/error/replay rechazados, bloqueo temporal tras fallos repetidos, caídas reales de Keycloak/PostgreSQL y worker restringido fueron verificados. [Resultados y semántica de conteo](evidence/F01-A5_REAL_RESULTS.json).

Paradas reales controladas: Keycloak impide nuevo login y verificación con JWKS en frío, pero una sesión local vigente sigue operativa. PostgreSQL caído devuelve 503 sanitizado/correlacionado en identidad/autorización, readiness 503 y liveness 200. Reinicios de API y PG conservan la sesión; credencial PG incorrecta no habilita fallback. Ambos servicios se recuperan en finally. Worker y API usan autosoc_f01_worker/autosoc_f01_api, nunca mantenimiento.

## Correcciones mínimas

- Manejo común de fallos SQL y validación tipada de conexión; errores 503 del proveedor usan el mismo contrato. Se conserva el tratamiento 401/403 y no se ocultan errores generales de programación.
- MFA humano obligatorio mediante flujo soportado de Keycloak, sin replicar roles locales ni crear proveedor propio. PyOTP es sólo autenticador de pruebas.
- pydantic-settings 2.13.1 → 2.14.2 y pytest 9.0.2 → 9.0.3 por avisos concretos; no actualización general de dependencias. El uso vulnerable de NestedSecretsSettingsSource no está habilitado en AutoSOC, pero se aplicó el parche.
- Pool del coordinador con pre-ping/disposal para limpiar tras reiniciar PG. El intento anterior quedó FAILED por limpieza, aunque sus aserciones de seguridad finalizaron; se conservó y se exigió una repetición completa satisfactoria.
- Inventario reconciliado con routers diferidos, documentación y OpenAPI: 26 operaciones API, 34 combinaciones método/ruta, 18 protegidas y cero sin clasificar. Cada ruta documenta Origin, exposición pública, justificación y restricción de producción. Los endpoints de documentación (`/openapi.json`, `/docs`, `/docs/oauth2-redirect`, `/redoc`, incluidos sus métodos HEAD) siguen públicos por defecto en todos los ambientes; deben deshabilitarse o restringirse antes de producción. No se descubrió un endpoint operacional sin autenticación.
- Pruebas HTTP adversariales agregadas: un bearer humano válido autentica `/auth/me` pero no autoriza recursos BFF; un cursor no se reutiliza con otro actor de la misma organización; filtros `q`/`status` con payload SQL se tratan como valores literales y no amplían el ámbito; listados/detalles con usuarios y servicios reales de fixture exponen sólo campos permitidos; entradas extra de asignación no cambian el rol.

[Hallazgos, impacto, condiciones, mitigaciones y riesgo residual](evidence/SECURITY_FINDINGS.json) · [Inventario de rutas y política Origin](evidence/F01-A5_ROUTE_INVENTORY.json) · [Intento integral fallido conservado](evidence/F01-A5_REAL_RESULTS_INITIAL_FAILED.json).

## Secretos y reproducibilidad

Gitleaks sobre candidatos finales y los cinco commits locales hasta `d33ad625`, con redacción y sin red; resultado detallado en [validación](evidence/SECURITY_VALIDATION.md). Se excluyen únicamente runtimes privados ignorados, nunca evidencia pública a conveniencia.

pip-audit 2.10.1 aislado, con herramientas fijadas por hashes, informa cero vulnerabilidades Python conocidas después de las dos correcciones. El reporte previo contiene dos avisos únicos y una entrada duplicada de pytest, no tres defectos distintos. [Antes](evidence/F01-A5_DEPENDENCY_AUDIT_BEFORE.json) · [Después](evidence/F01-A5_DEPENDENCY_AUDIT.json).

uv.lock y compatibilidad comprobados; instalación limpia desde versiones fijadas y otra limpia offline satisfactoria tras poblar la caché. El primer intento offline carecía de la rueda h11; se preserva su fallo y diagnóstico. [Reproducibilidad](evidence/F01-A5_REPRODUCIBILITY.json).

Docker Scout 1.27.0 disponible, pero ambos análisis de imágenes están **BLOCKED** porque requieren sesión Docker Hub. No se generaron reportes SARIF ni se declara ausencia de vulnerabilidades OS. Esta comprobación suplementaria se distingue del análisis Python y del gate de seguridad de aplicación; pipeline completo permanece en F01-D. [Intentos](evidence/F01-A5_IMAGE_ANALYSIS.json).

## Trazabilidad, límites y estado

Los 74 criterios A1–A4, los 15 originales y los 15 A5 permanecen identificados y enlazados. No se sobrescribieron las evidencias históricas. [Originales](F01-A_ACCEPTANCE.md) · [A5](F01-A5_ACCEPTANCE.md) · [Mapa](evidence/F01-A_TRACEABILITY.json).

TLS OIDC/BFF verificado con CA explícita; PostgreSQL local sigue sin TLS y en loopback. V14 asigna la infraestructura TLS a F02: certificados/CA, identidad del servidor, rechazo de texto plano, configuración de cada proceso y rotación serán su aceptación. La configuración production ya rechaza falta de verify-full. No se declara infraestructura lista para producción.

Persisten H2/start-dev, autoridad OS compartida, DBA/owner privilegiados, límites de tasa globales y retención/limpieza periódica pendientes del entorno operacional. La protección de contraseñas/OTP frente a intentos repetidos sí se verifica en Keycloak. No se implementaron frontend, ingesta HTTP completa, Wazuh, Ollama, Telegram, SOAR o RLS empresarial.

F00 mantiene CONDITIONAL GO 17/20, sus excepciones, cinco contenedores apagados y dieciséis volúmenes. Siete registros históricos y tres trabajos persistentes conservados; fixtures retirados. [Estado y recursos](evidence/F01-A5_ENVIRONMENT.json).

La aceptación y los harness se ejecutaron antes del commit `d33ad625` sobre `a173125`; las 69 huellas de código y herramientas siguen coincidiendo. Al iniciar esta reconciliación, `main` estaba en `d33ad625` con árbol limpio y el historial completo de cinco commits pasó Gitleaks. Esta actualización deja ocho rutas documentales/de evidencia modificadas y sin stage; HEAD no cambió. [Archivos y estados pre/postcommit](evidence/F01-A5_FILE_INVENTORY.json) · [Runbook](../../../infrastructure/f01/SECURITY_RUNBOOK.md). El mantenedor puede decidir el cierre formal y avanzar después a F01-B.
