# Validación del frontend F01

Fecha: 7 de diciembre de 2026. Entorno Linux/WSL con Node 22.23.5 y npm 10.9.9 del runtime local fijado; `npm ci` usa `package-lock.json`.

| Comprobación | Resultado | Observación |
|---|---|---|
| OpenAPI contract check | PASSED | `openapi-typescript --check` sin drift contra `F01-C_OPENAPI.json` |
| TypeScript | PASSED | `tsc --noEmit` |
| ESLint | PASSED | Sin diagnósticos |
| Prettier | PASSED | Todos los archivos del dashboard cumplen formato |
| Vitest | PASSED | 9 pruebas en 2 archivos; API same-origin, CSRF, errores, expiración y límites de sesión/RBAC |
| Build | PASSED | Vite produjo `dist/`, 107 módulos transformados |
| npm audit producción | PASSED | 0 vulnerabilidades en 18 dependencias de producción |
| npm audit total | PASSED | 0 vulnerabilidades; 336 dependencias reportadas, incluyendo dev/optional |
| Chrome E2E con MFA | PASSED | Recorrido local con OIDC/BFF, API, PostgreSQL y worker; resultados sanitizados en `F01_FINAL_REAL_RESULTS.json` |
| Axe y teclado | CONDITIONAL | 0 violaciones serias/críticas en overview y foco de teclado en entrada; sin auditoría manual/global |

El E2E produjo capturas sanitizadas de login, overview, alertas y detalle, casos y detalle, procesamiento, roles, salud, usuarios, servicios, configuración, perfil y acceso denegado a auditoría. La identidad SOC Analyst no dispone de `audit:read`; el rechazo en esa vista es intencional. No se capturan contraseñas, códigos MFA, cookies ni tokens. El caso y la alerta son sintéticos.

Limitaciones: una ejecución local no valida GitHub Actions; el escaneo de producción npm no cubre la imagen OS/runtime; responsive y accesibilidad requieren prueba manual en varios tamaños/tecnologías asistivas.
