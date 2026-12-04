# Aceptación F01-A.3

Fecha: 2026-12-03. Veredicto técnico: **GO para F01-A.3**, 20/20 criterios PASSED. F01 y F01-A permanecen **IN_PROGRESS**. A.4 y A.5 no se declaran aprobadas.

Resultado final: **134 PASSED, 0 FAILED, 0 SKIPPED**, sin advertencias; incluye las 97 anteriores. Integración real: A.1 6/6, A.2 18/18 y A.3 20/20 comprobaciones distribuidas entre los seis escenarios requeridos.

| ID | Criterio | Método | Esperado | Observado | Estado | Evidencia | Limitación / riesgo |
|---|---|---|---|---|---|---|---|
| A3-001 | Regresión 97 pruebas | Pytest completo | Conservar las 97 | 134 PASSED; 37 nuevas | PASSED | [Registro](evidence/F01-A3_TEST_RESULTS.xml) | Sin ejecución remota CI. |
| A3-002 | Seis escenarios reales A.1 | Harness Keycloak A.1 | Mismos códigos/tipos | 6/6 PASSED | PASSED | [Registro](evidence/F01-A3_REAL_RESULTS.json) | HTTP user-agent, no UI gráfica. |
| A3-003 | 18 comprobaciones reales A.2 | Harness Keycloak A.2 | Sesiones/servicios conservados | 18/18 PASSED | PASSED | [Registro](evidence/F01-A3_REAL_RESULTS.json) | Límites de revocación IdP se conservan. |
| A3-004 | Matriz integrada | Roles contra API y PG | Decisión efectiva por rol | Siete roles y rol nulo comprobados | PASSED | [Registro](evidence/RBAC_VALIDATION.md) | Permisos futuros reservados sin endpoints nuevos. |
| A3-005 | Autoridad PostgreSQL | Retirada de RoleGrant | Sin fallback ni cache | Misma sesión pierde cases:read | PASSED | [Registro](evidence/RBAC_VALIDATION.md) | Solicitudes ya autorizadas en curso no se cancelan. |
| A3-006 | Autorización central FastAPI | Dependencias y OpenAPI | Todas las rutas nuevas protegidas | 18 operaciones con permiso explícito | PASSED | [Registro](evidence/F01-A3_ROUTE_INVENTORY.json) | No sustituye controles DB de A.4. |
| A3-007 | Denegación por defecto | Negativos HTTP/PG | Rechazar ausencia/errores | 401/403; 503 en resolución caída | PASSED | [Registro](evidence/RBAC_VALIDATION.md) | Sin disponibilidad DB no se garantiza auditoría persistente. |
| A3-008 | Recursos propios | Consultas HTTP/Keycloak | 200 y ámbito correcto | Alertas/casos propios autorizados | PASSED | [Registro](evidence/RESOURCE_AUTHORIZATION.md) | Datos sintéticos exclusivamente. |
| A3-009 | Aislamiento entre organizaciones | Dos organizaciones | No datos ajenos | 404 para objetos/rutas ajenos | PASSED | [Registro](evidence/RESOURCE_AUTHORIZATION.md) | No certificación multi-tenant. |
| A3-010 | Listados, filtros, conteos | SQL y cursores | Todo filtrado por ámbito | Conteos, búsqueda, páginas y relaciones sin fuga | PASSED | [Registro](evidence/RESOURCE_AUTHORIZATION.md) | Sin snapshot global de inserciones concurrentes. |
| A3-011 | Asignaciones protegidas | PUT/DELETE y CSRF | Sólo Administrator local y otro usuario | Asignación, duplicados, revocación y scope verificados | PASSED | [Registro](evidence/RBAC_VALIDATION.md) | Matriz global no editable por API. |
| A3-012 | Escalamiento rechazado | Humano limitado/servicios | 403 y auditoría | Rechazo real y simulado; claims externos ignorados | PASSED | [Registro](evidence/RBAC_VALIDATION.md) | CLI conserva autoridad OS local. |
| A3-013 | Revocación con misma sesión | API real + cookie existente | Sesión válida, caso denegado | 200 de sesión y 403 de caso sin nuevo login | PASSED | [Registro](evidence/F01-A3_REAL_RESULTS.json) | No revoca JWT del proveedor. |
| A3-014 | Servicios limitados | Client Credentials real | Sólo permisos/ámbito asignados | Caso propio 200; administración 403; ajeno 404 | PASSED | [Registro](evidence/F01-A3_REAL_RESULTS.json) | Ingesta HTTP y mínimo privilegio DB worker pendientes. |
| A3-015 | Último administrador | Concurrencia PG real | Al menos uno activo | Doble revocación y desactivación concurrente preservan uno | PASSED | [Registro](evidence/RBAC_VALIDATION.md) | Validación de un laboratorio, no HA. |
| A3-016 | Auditoría de decisiones | Consultas PG/correlación | Actor, recurso, permiso, resultado | Éxitos, rechazos, roles y rollback comprobados | PASSED | [Registro](evidence/RBAC_VALIDATION.md) | Sin protección UPDATE/DELETE/TRUNCATE de A.4. |
| A3-017 | Recorridos reales A–F | Keycloak y PostgreSQL | Seis escenarios obligatorios | 20 comprobaciones A.3 PASSED | PASSED | [Registro](evidence/F01-A3_REAL_RESULTS.json) | Esquemas de prueba descartados al cerrar. |
| A3-018 | Secretos y Gitleaks | Escaneo candidatos + harness | Sin secretos ni valores reflejados | Sin hallazgos; runtime fuera de Git | PASSED | [Registro](evidence/RBAC_VALIDATION.md) | No es auditoría productiva completa. |
| A3-019 | Inventario de rutas | OpenAPI + prueba estructural | Método, auth, permiso, scope y política | 29 operaciones inventariadas | PASSED | [Registro](evidence/F01-A3_ROUTE_INVENTORY.json) | Documentación pública existente sólo de laboratorio. |
| A3-020 | Trazabilidad y cierre | Docs/ADR/runbook/artefactos | Evidencias reproducibles | Informe, aceptación, JUnit, JSON y runbook disponibles | PASSED | [Registro](evidence/RESOURCE_AUTHORIZATION.md) | Aprobación formal corresponde al mantenedor. |

Al inicio, con Docker Desktop detenido, se observaron 53 PASSED y 44 SKIPPED; tras iniciar únicamente los servicios F01 se resolvió esa limitación. No se presentan esas omisiones como éxitos. La ejecución final no tuvo criterios FAILED, BLOCKED ni pruebas SKIPPED. No se usó NOT_APPLICABLE para eludir requisitos.

[Informe](F01-A3_REPORT.md) · [ADR-016](../../adr/ADR-016-effective-scoped-authorization.md) · [Runbook](../../../infrastructure/f01/oidc/RBAC_RUNBOOK.md).
