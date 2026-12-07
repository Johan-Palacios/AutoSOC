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

Veredicto F01-D: **NO-GO**. Requiere corregir/reconstruir las imágenes vulnerables, completar el gate E2E, ejecutar el pipeline y volver a analizar antes de reconsiderar el estado. No se hizo push.
