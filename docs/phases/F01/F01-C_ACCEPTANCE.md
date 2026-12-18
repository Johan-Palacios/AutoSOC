# F01-C · Aceptación del frontend operacional

Fecha de verificación: 7 de diciembre de 2026. La matriz complementa los criterios originales de F01 y conserva su alcance: interfaz de operaciones sintéticas conectada a la API F01; no representa un SOC productivo.

| ID | Comprobación | Método / resultado observado | Estado | Evidencia y limitación |
|---|---|---|---|---|
| C-001 | Arquitectura frontend compatible | React, TypeScript, Vite; mismo origen y cliente API BFF | PASSED | `apps/dashboard/`; no despliegue empresarial |
| C-002 | Instalación reproducible | `npm ci`; lockfile presente; Node 22.23.5 fijado | PASSED | `package-lock.json`, `F01_FRONTEND_VALIDATION.md` |
| C-003 | Layout e identidad visual | Layout sobrio, navegación, encabezado, perfil y tema | PASSED | Capturas de navegador en `evidence/screenshots/` |
| C-004 | Autenticación OIDC real | Chrome → Keycloak real → BFF y sesión | PASSED | `F01_FINAL_REAL_RESULTS.json`; laboratorio aislado |
| C-005 | MFA humano obligatorio | Login de prueba completado con TOTP Keycloak | PASSED | Resultado E2E; no captura ni registra semilla/código |
| C-006 | Sesiones BFF seguras | Cookies de sesión, CSRF y logout comprobados | PASSED | Harness real; no se guardan tokens en navegador persistente |
| C-007 | Navegación por permisos | Menú se filtra por permisos de la sesión | PASSED | `apps/dashboard/src/main.tsx`; suite y E2E |
| C-008 | Protección de rutas | Navegación directa no autorizada denegada por API | PASSED | `F01_FINAL_REAL_RESULTS.json`; servidor sigue siendo autoridad |
| C-009 | Restricciones organizacionales | Recurso de otra organización retorna 404 | PASSED | Harness real con dos organizaciones sintéticas |
| C-010 | Dashboard con datos reales | Vista general obtiene estado desde API | PASSED | Captura `02-overview.png`; datos del laboratorio |
| C-011 | Listado de alertas | Alerta sintética visible en la lista | PASSED | Captura `03-alerts.png` |
| C-012 | Detalle de alertas | Detalle muestra severidad crítica y texto no confiable escapado | PASSED | Captura `04-alert-detail.png`; sin ejecución de HTML |
| C-013 | Filtros y paginación | Cliente usa filtros y cursores de la API; backend tiene cobertura | CONDITIONAL | No se completó recorrido interactivo de páginas siguientes en el E2E |
| C-014 | Listado de casos | Caso de la alerta sintética visible | PASSED | Captura `05-cases.png` |
| C-015 | Detalle y trazabilidad de casos | Caso muestra estado procesado y datos vinculados | PASSED | Captura `06-case-detail.png` |
| C-016 | Estado de procesamiento | Trabajo/caso consultable desde vista de procesamiento | PASSED | Captura `07-processing.png` |
| C-017 | Consulta de identidades y servicios | Rutas de usuarios y servicios renderizadas por API | PASSED | Capturas `10-users.png`, `11-services.png`; datos sintéticos |
| C-018 | Roles y operaciones autorizadas | Vista de roles; usuario sin permiso no puede elevar rol | PASSED | Captura `08-roles.png`, harness real |
| C-019 | Consulta de auditoría protegida | Acceso denegado a rol sin permiso; lectura autorizada cuenta con cobertura backend previa | CONDITIONAL | E2E actual no aprovisionó un auditor para comprobar lectura UI; captura `12-audit-denied.png` |
| C-020 | Configuración y salud operacional | Vistas de configuración/salud obtienen respuesta de la API | PASSED | Capturas `09-health.png`, `13-settings.png` |
| C-021 | Estados de carga y errores | Estados de carga, error y reintento tipados | PASSED | Tests de componentes y código; no cubre toda combinación de fallos |
| C-022 | Accesibilidad y diseño adaptable | Axe WCAG A/AA: 0 serias/críticas en vista general; foco teclado inicial verificado | CONDITIONAL | No es auditoría manual ni revisión axe de todas las pantallas/dispositivos |
| C-023 | TypeScript, lint y build | Typecheck, ESLint, Prettier y build exitosos | PASSED | `F01_FRONTEND_VALIDATION.md` |
| C-024 | E2E con navegador real | Chrome, Keycloak MFA, BFF, API, PostgreSQL y worker | PASSED | `F01_FINAL_REAL_RESULTS.json`; laboratorio local |
| C-025 | Contratos, seguridad y documentación | OpenAPI generado/verificado; rutas y permisos inventariados | PASSED | `F01-C_OPENAPI.json`, `F01-C_ROUTE_INVENTORY.json` |

## Veredicto F01-C

**CONDITIONAL GO técnico** para el frontend operacional sintético. C-013, C-019 y C-022 conservan limitaciones de verificación explícitas. No implica preparación productiva ni sustituye la aceptación integral F01, que permanece NO-GO mientras los gates de imagen/CI sigan fallando o sin ejecución.

## Resultado local del 14 de diciembre de 2026

C-013 pasa en el recorrido local con avance y retroceso real. C-019 verifica lectura de la lista con Auditor, rechazo con Analista y revocación. C-022 conserva una limitación: axe registró cero hallazgos serios/críticos en 16 comprobaciones y se verificaron teclado, contraste automatizado, movimiento reducido y 390 px. Quedan la revisión manual completa y la cobertura a 320 px. [E2E local del 14 de diciembre](evidence/F01_REMEDIATION_E2E.json).

## Resultado final de la revisión a 320 px

La revisión de reflujo a 320 px pasó para el inicio de sesión y las 12 vistas principales sobre PostgreSQL de CI. La navegación cabe y las etiquetas se ven completas. Las tablas conservan desplazamiento local y el teclado lo opera en ambos sentidos desde el foco visible. Axe: 29 comprobaciones, cero hallazgos serios o críticos. Se revisaron visualmente Entrada y Procesamiento. El alcance es esta revisión puntual de F01. [Evidencia del navegador](evidence/F01_320PX_ACCESSIBILITY.json).
