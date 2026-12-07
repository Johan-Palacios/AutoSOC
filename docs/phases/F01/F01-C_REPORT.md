# F01-C · Informe del frontend operacional

Fecha de cierre técnico: 7 de diciembre de 2026. **Veredicto: CONDITIONAL GO técnico** dentro del alcance sintético. F01 permanece IN_PROGRESS.

Se implementó un dashboard React/TypeScript servido en mismo origen por FastAPI, con sesión BFF, OIDC/MFA del proveedor existente, navegación sensible a permisos, y vistas de overview, alertas, detalle, casos, procesamiento, identidades, servicios, roles, auditoría, configuración, salud y perfil. Las lecturas consumen endpoints reales; autorización y ámbito permanecen en backend. La UI no presenta métricas de producción inventadas y marca el laboratorio/datos sintéticos.

Validación: 9 pruebas unitarias/de componente, contrato OpenAPI, typecheck, ESLint, Prettier y build pasan. `npm audit` informó cero vulnerabilidades en dependencias productivas y desarrollo. El recorrido Chrome con Keycloak MFA, TLS validado contra CA de laboratorio, API con roles PostgreSQL restringidos y worker completó login, consulta de alerta/caso, rechazo organizacional y de privilegios, revocación, logout y salida segura del texto no confiable. Capturas sanitizadas están en `evidence/screenshots/`.

Una comprobación E2E ampliada se corrigió después de que sus primeras ejecuciones detectaran expectativas de etiquetas incorrectas en el harness y un rol administrador sin permiso de auditoría. La última ejecución aprobada debe consultarse en `F01_FINAL_REAL_RESULTS.json`; los intentos anteriores no se cuentan como aprobados. Axe se ejecutó únicamente en Overview y encontró cero violaciones serias/críticas. La accesibilidad completa, revisión manual y validación en varios dispositivos quedan condicionadas.

No se implementó el frontend empresarial completo. No se validaron Wazuh, Telegram, Ollama, carga, HA ni producción. [Aceptación C](F01-C_ACCEPTANCE.md) · [validación frontend](evidence/F01_FRONTEND_VALIDATION.md) · [contrato API](evidence/FRONTEND_API_CONTRACT.md).
