# Validación de CI F01

Actualización local del 6 de diciembre de 2026. El workflow F01 está configurado para GitHub Actions con permisos contents:read y acciones fijadas por SHA. Un servicio PostgreSQL exclusivo de CI usa credenciales efímeras y el provisionador rechaza runtimes existentes. El workflow no despliega ni usa secretos productivos.

| Comprobación | Estado | Observación |
|---|---|---|
| uv lock --check | PASSED | uv 0.9.30; 40 paquetes resueltos |
| Instalación herramientas Python | PASSED | Entorno aislado y quality-tools.lock con hashes |
| Ruff lint | FAILED | 98 diagnósticos iniciales: F811 47, F401 42, E702 7 y F841 2; hay fixtures de Pytest que requieren revisión manual |
| Ruff formato | FAILED | 45 archivos requieren formato, 6 ya cumplen |
| mypy dominio | PASSED | Cuatro módulos; imports externos ignorados, no verifica toda la API |
| Sintaxis shell / Python del helper | PASSED | bash -n y compileall |
| Gitleaks candidatos local | PASSED | 334 candidatos durante la ejecución; no se encontraron secretos |
| Instalación frontend / build / tests | NOT RUN | A cargo de integración frontend; ver resultado final |
| Workflow remoto | NOT RUN | No se hizo push ni se invocó Actions |
| CI completo local | FAILED | El gate se detiene ante los fallos reales de Ruff |
| SAST local | PASSED con alcance limitado | Semgrep 1.136.0, 3 reglas locales, 38 archivos analizados, cero hallazgos |
| Trivy PostgreSQL | FAILED: hallazgos | Trivy 0.69.3: 4 CRITICAL, 123 HIGH, 265 MEDIUM, 215 LOW, 16 UNKNOWN; imagen Debian 12.15 con 155 paquetes; ver informe sanitizado |
| SBOM PostgreSQL | PASSED | CycloneDX de la imagen de laboratorio analizada |
| Imagen de aplicación | NOT RUN | No se ha construido ni escaneado una imagen de aplicación |
| Sintaxis YAML | PASSED | Parser YAML del sistema; no equivale a ejecución de GitHub Actions |

## Revalidación local del 7 de diciembre de 2026

Ruff check y Ruff format --check sobre 51 archivos API pasan tras las correcciones. Mypy pasa en cuatro módulos de dominio y uv 0.9.30 valida el lock de 40 paquetes. Esto no constituye ejecución del pipeline completo ni corrige retroactivamente el fallo anterior.

Trivy 0.69.3 examinó los paquetes OS de la imagen local Keycloak 26.8.2 por el digest fijado. Resultado: 0 CRITICAL, 4 HIGH, 32 MEDIUM y 32 LOW. Tres HIGH en sqlite-libs tienen versión corregida identificada por Trivy (3.34.1-12.el9_9); CVE-2026-91403 en java-21-openjdk-headless figura como will_not_fix, sin versión corregida. [Reporte OS](F01_KEYCLOAK_OS_SCAN.json). La inspección no incluyó paquetes Java y no demuestra que la imagen completa esté libre de vulnerabilidades.

El análisis Java completo se intentó y se interrumpió al requerir la descarga de una base adicional de aproximadamente 965 MiB; estado NOT RUN. Docker Desktop respondió mediante su cliente Windows, pero el comando docker no estaba disponible dentro de WSL en la revalidación. No se alteró la configuración global ni se instaló otro daemon.

El workflow incorpora un gate para Keycloak OS y un gate E2E que falla deliberadamente hasta conectar el harness real de navegador y MFA. Por tanto, el workflow actual no puede presentarse como pipeline completo aprobado. Su YAML parsea localmente; GitHub Actions sigue NOT RUN.

La suite PostgreSQL se ejecuta mediante checks.py sobre base de prueba aislada; quality_checks.sh rechaza resultados vacíos, fallidos o con omisiones. El helper ci_database.py está restringido a CI, exige una base vacía y no sobrescribe runtime existente.

El reporte [Trivy](F01_POSTGRES_IMAGE_SCAN.json) elimina el valor de un hallazgo de tipo clave privada. El hallazgo corresponde a la ruta de certificado snakeoil predeterminada de la imagen, pendiente de revisión; no se expone su contenido. Los cuatro críticos corresponden a CVE-2025-7458 (sqlite), CVE-2026-6653 (libxml2), CVE-2023-45853 (zlib) y CVE-2025-68121 (Go stdlib); los tres primeros no muestran versión corregida en el reporte y el último sí. El [SBOM](F01_POSTGRES_SBOM.json) describe la misma imagen.

El workflow incluye gates de SAST y de imagen PostgreSQL, pero es una base parcial: requiere ejecución E2E real y análisis/generación de artefactos adicionales antes de considerarse suficiente para RNF-MAINT-001. No confundir esta configuración con un pipeline remoto ejecutado.

## Revalidación integral local del 7 de diciembre de 2026

- API/PostgreSQL: 251 PASSED, 0 FAILED, 0 SKIPPED; XML en [regresión final](F01_FINAL_TEST_RESULTS.xml).
- Frontend: OpenAPI contract check, TypeScript, ESLint, Prettier, 9 pruebas Vitest, build y `npm audit` total/producción PASSED. Npm audit notificó cero vulnerabilidades; detalle en [auditoría completa](F01_NPM_AUDIT_ALL.json) y [producción](F01_NPM_AUDIT.json).
- Recorrido real Chrome/Keycloak MFA/API/PostgreSQL/worker pasó con 202, caso procesado, pantallas y denegaciones; [resultado](F01_FINAL_REAL_RESULTS.json).
- Gitleaks fijado por digest escaneó 382 archivos Git candidatos en copia temporal read-only. Reportó dos patrones `generic-api-key` en el informe Trivy, ambos el `GPG_KEY` público upstream. No se detectaron credenciales reales. Escaneo separado del historial actual de seis commits `bbf9704..8564b97`: 0 hallazgos. Un escaneo amplio de directorio incluye material `.runtime` local ignorado y no debe confundirse con candidatos a Git. [Consolidado de seguridad](F01_SECURITY_RESULTS.json).
- Trivy app: 5 CRITICAL/96 HIGH/179 MEDIUM/138 LOW OS y 5 MEDIUM/1 LOW Python. PostgreSQL: 4 CRITICAL/123 HIGH. Keycloak OS: 4 HIGH; Java completo NOT RUN por tamaño de descarga. Los gates críticos permanecen fallidos.
- GitHub Actions remoto: NOT RUN. El job E2E workflow aún falla intencionalmente hasta cablear el harness a CI. Workflow parseado y revisión estática no equivalen a pipeline aprobado.

## Revalidación de remediación del 7 de diciembre de 2026

La evidencia nueva de esta revalidación está en [F01_REMEDIATION_SECURITY.json](F01_REMEDIATION_SECURITY.json), [F01_REMEDIATION_TEST_RESULTS.xml](F01_REMEDIATION_TEST_RESULTS.xml), [auditoría npm](F01_REMEDIATION_NPM_AUDIT.json) y [auditoría Python](F01_REMEDIATION_PIP_AUDIT.json). Se preservan los resultados anteriores como registro histórico; esta sección informa el estado posterior a la remediación.

- Backend/PostgreSQL: 251 PASSED, 0 FAILED, 0 SKIPPED. Ruff lint, Ruff format, mypy, verificación de tipos, lint, contratos y Prettier pasan. Frontend: 9 pruebas Vitest pasan; `npm audit` reporta 0 vulnerabilidades y pip-audit reporta 0.
- La imagen de aplicación se construyó y pasó la importación de smoke test como usuario no root; el dashboard pasó su smoke test. actionlint 1.7.12 se verificó con checksum y el workflow pasa la revisión estática. Quince estados sintéticos negativos confirmaron que el gate rechaza etapas fallidas o incompletas.
- El análisis de imágenes mejoró, pero el gate de imagen permanece fallido: aplicación 0 CRITICAL/47 HIGH, PostgreSQL actual 4 CRITICAL/123 HIGH, candidato Alpine 1 CRITICAL/39 HIGH y Keycloak 5 HIGH. El candidato Alpine se inspeccionó sin cambiar el servicio ni los volúmenes existentes.
- El runner E2E real ya está integrado al workflow, pero todavía no ha completado una ejecución exitosa: una corrección temporal de readiness fue seguida por un fallo al iniciar Compose y la investigación continúa. Por ello, D-008 no se considera aprobado para el runner nuevo.
- GitHub Actions remoto: NOT RUN. La revisión estática y las pruebas sintéticas del gate no equivalen a una ejecución remota.

El estado global continúa **NO-GO** hasta resolver los hallazgos de imágenes, obtener una ejecución E2E satisfactoria con el runner integrado y ejecutar el workflow remoto.

Veredicto F01-D: **NO-GO**. Requiere corregir/reconstruir las imágenes vulnerables, completar el gate E2E, ejecutar el pipeline y volver a analizar antes de reconsiderar el estado. No se hizo push.

## Revisión del workflow y accesibilidad, 14 de diciembre de 2026

El workflow `.github/workflows/f01.yml` ejecuta las verificaciones en `pull_request`, `push` a `main` y `workflow_dispatch`. Se añadió el disparador de `push` para que la rama principal conserve una señal de CI después de integrar cambios. Las acciones de terceros siguen fijadas por SHA; los permisos globales son de solo lectura y el gate final exige éxito de backend, frontend, SAST, análisis de imágenes y E2E.

- **Validación local del workflow:** actionlint 1.7.12, descargado del release oficial y verificado mediante su checksum publicado, pasó sobre el workflow actual después del cambio del trigger `push`. PyYAML 6.0.1 parseó la estructura, enumeró los seis jobs (`backend`, `frontend`, `sast`, `image-security`, `e2e`, `required-gate`) y confirmó que el gate requiere los cinco jobs. `git diff --check` también pasó. GitHub Actions remoto: **NOT RUN**; no se hizo push ni despacho remoto.
- **E2E y accesibilidad:** el recorrido final real con el candidato PostgreSQL pasó con Keycloak, OIDC/MFA, API y worker. Chrome ejecutó 29 análisis Axe sin violaciones serious/critical; login y las 12 rutas principales caben a 320 px, las tarjetas de permisos caben y el usuario pudo enfocar la región de tabla, desplazarla con ArrowRight y activar Cases con Tab+Enter. Evidencia sanitizada y capturas en [F01_320PX_ACCESSIBILITY.json](F01_320PX_ACCESSIBILITY.json), [login a 320 px](F01_320PX_LOGIN.png) y [Processing a 320 px](F01_320PX_PROCESSING.png). Hubo corridas anteriores fallidas antes de navegador y un defecto de accesibilidad en `/processing`; el recorrido final pasó después de corregir la inicialización y el foco de la tabla.
- **Seguridad de imágenes:** `image-security` compila la imagen de aplicación y escanea aplicación, PostgreSQL y Keycloak completos; sube JSON de Trivy y SBOM CycloneDX. El umbral no se reduce: cualquier CRITICAL o HIGH hace fallar el scanner y el gate requerido. El rescan actual deja bloqueado ese job por hallazgos críticos/altos en las imágenes fijadas; véase [F01_REMEDIATION_SECURITY.json](F01_REMEDIATION_SECURITY.json). No se declara verde ni que las imágenes estén libres de vulnerabilidades.
- **Ejecución real de CI:** la configuración está conectada, pero el pipeline remoto no se ha ejecutado. Mientras el análisis de imágenes no pase y Actions no ejecute este workflow en el commit publicado, la aceptación CI de F01-D permanece bloqueada. La evidencia local de E2E y los análisis estáticos no sustituyen esa ejecución.

### Candidato PostgreSQL endurecido y pipeline

El Dockerfile `infrastructure/postgres.Dockerfile` produce la imagen efímera `autosoc-f01-postgres:17.12-alpine-gosu-go1.27.5`; su digest local revisado fue `sha256:53593ec4699200c7386d1994e3be0c6283870377a77e30146e38dabe2724ce08`. El escaneo de esa imagen reportó 0 CRITICAL, 0 HIGH, 0 MEDIUM, 0 LOW y 1 UNKNOWN (paquete de plataforma Windows, sin impacto en esta imagen Linux). El workflow ahora construye el mismo candidato desde ese Dockerfile en backend, image-security y E2E; el backend lo ejecuta en un contenedor desechable enlazado solo a loopback, y el runner permite selección por `F01_E2E_POSTGRES_IMAGE`, conservando como fallback local la referencia bookworm fijada.

La regresión real sobre el digest candidato pasó el 14 de diciembre de 2026: `ci_database.py` aprovisionó roles, Alembic `upgrade head` y `check` pasaron, Ruff lint/formato y mypy pasaron, y Pytest reportó 251 PASSED, 0 FAILED, 0 SKIPPED (352.297 s). El servicio utilizó un puerto loopback temporal y se eliminó el contenedor y su volumen anónimo al terminar; no tocó el laboratorio persistente ni los volúmenes F00.

El E2E integrado en CI espera disponibilidad TCP de PostgreSQL (`pg_isready -h 127.0.0.1`) para no aceptar el servidor Unix socket temporal de la inicialización. La imagen de aplicación y Keycloak siguen bajo el gate estricto CRITICAL/HIGH, que no se redujo; mientras esas imágenes mantengan hallazgos sobre el umbral, `image-security` y `required-gate` fallarán correctamente. GitHub Actions remoto permanece **NOT RUN**.

El E2E unificado contra el candidato de digest `53593ec4…2724ce08` pasó después de las correcciones responsive y de accesibilidad. La evidencia completa de viewport está en los archivos `F01_320PX_*` citados arriba; esta comprobación local no se atribuye como ejecución remota de GitHub Actions.

## Revalidación de Keycloak en CI

CI usa la revisión oficial `26.8.2-5` fijada al digest Linux amd64 `sha256:0b4b4b816b16e81ffaac5d1db0860e8ec41a490e8d28b1a0a8493d8dd34e8ab4` en el escaneo y en el E2E descartable. Trivy registró **8 → 5 → 2 altos** al comparar el artefacto original con las revisiones `-4` y `-5`. SQLite se corrigió en `-4` y glibc en `-5`. Persisten dos altos en OpenJDK y Guava. El E2E pasó con ambos candidatos; la revisión `-5` aprobó MFA, RBAC, worker y 29 comprobaciones de accesibilidad. GitHub Actions remoto sigue pendiente para esta revisión local.

[Evidencia Trivy](F01_KEYCLOAK_REFRESH_TRIVY.json) · [E2E de la imagen fijada](F01_KEYCLOAK_REFRESH_5_E2E.json).
