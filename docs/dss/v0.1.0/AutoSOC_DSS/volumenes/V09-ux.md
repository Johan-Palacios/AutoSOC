# V09 · UX/UI empresarial
Versión 0.1.0 · Diseño propuesto · V01/V08

## Diseño y navegación
Interfaz sobria, español/inglés, claro/oscuro, tipografía legible, contraste AA como objetivo, teclado, foco visible, etiquetas accesibles y estados que no dependen solo del color. Desktop: barra lateral por dominio, cabecera con organización/sede, búsqueda limitada, salud y usuario. Móvil: menú plegable, tablas convertidas en tarjetas, filtros y acciones críticas con revisión de parámetros; sin scroll horizontal salvo tabla técnica con alternativa. Separar hechos (fuente y hora), hipótesis IA (etiqueta y citas), acciones (estado/aprobación), y ausencia de telemetría. No mostrar verde cuando la fuente está stale. Dashboard ejecutivo agrega riesgo, cobertura y tendencia; no reemplaza pantalla de evidencia.

Navegación: Inicio → Operaciones (alertas, incidentes, cacería, aprobaciones) → Activos (inventario, endpoints, topología, vulnerabilidades) → Inteligencia (agentes, modelos, conocimiento, CTI) → Automatización (playbooks) → Administración (org/sedes, usuarios, integraciones, infraestructura, backups, logs, actualizaciones). Barra de búsqueda respeta ACL.

## Catálogo de pantallas
Roles: A admin, O operador, S responsable seguridad, P aprobador, U auditor, E ejecutivo. Ruta y API se proponen; los contratos del MVP tienen prioridad. Cada fila indica acción y criterio verificable. Patrones comunes se aplican a todas: skeleton y cancelación de fetch; vacío explícito y CTA según permiso; error con request_id, reintento seguro y datos stale etiquetados; formulario valida servidor además de cliente; éxito muestra recibo; 403 oculta acción y API la deniega. La pantalla nunca ofrece una acción no soportada por el conector o nivel de autonomía. Navegación responsive, foco y lectores de pantalla para toda fila.

| ID · pantalla / ruta | Roles | Datos, acción, criterio de aceptación |
|---|---|---|
| UI01 Login `/login` | público | OIDC; error genérico; MFA según política; no filtra existencia de cuenta |
| UI02 Setup `/setup` | A bootstrap | idioma, organización, admin; token único revocado al completar |
| UI03 Installer `/setup/install` | A | preflight, perfil, progreso; bloquea recursos insuficientes, no ejecuta shell web |
| UI04 SOC Overview `/overview` | A/O/S/U | métricas y estado; tarjeta crítico enlaza caso autorizado |
| UI05 Executive `/executive` | E/S | riesgo agregado, cobertura y tendencia; sin payload de logs |
| UI06 Monitoring `/monitoring` | O/S | estado fuentes, latencia, alertas; stale visible |
| UI07 Alerts `/alerts` | O/S/U | tabla, filtros, severidad original/normalizada; paginación estable |
| UI08 Incidents `/incidents` | O/S/U | casos, prioridad, propietario; filtros por sede |
| UI09 Incident detail `/incidents/:id` | O/S/P/U | timeline, evidencias, IA, aprobaciones; versión y conflicto visibles |
| UI10 Assets `/assets` | O/A/S | inventario, criticidad; cobertura diferenciada |
| UI11 Endpoint agents `/endpoint-agents` | O/A | salud, versión, última comunicación; no confundir AI agents |
| UI12 Add endpoint `/endpoint-agents/new` | A/O autorizado | wizard de alta, token una vez, verifica primer evento |
| UI13 Organizations `/organizations` | A | configuración; no cambiar org sin pertenencia |
| UI14 Branches `/branches` | A | CIDR/estado colector, políticas; detectar solapamientos |
| UI15 Network topology `/network` | O/S | nodos conocidos y enlaces; distinguir inferido de confirmado |
| UI16 Firewall `/firewalls` | S/O/P | estado, capacidades, propuesta; no editar si read-only |
| UI17 Vulnerabilities `/vulnerabilities` | O/S | CVE, activo, exposición, fuente; priorización explicada |
| UI18 Threat hunting `/hunting` | S/O autorizado | plantillas, límites, resultados; bloquear consulta no permitida |
| UI19 Threat intelligence `/threat-intelligence` | O/S | IOC, fuente, caducidad; búsqueda local |
| UI20 AI agents `/ai/agents` | O/A/S | roles, estado, versión, tareas; distinguir nodos/modelos |
| UI21 Agent Builder `/ai/agents/new` | A/S | manifiesto, permisos, sandbox, publicación tras evaluación |
| UI22 Agent details `/ai/agents/:id` | A/S/O | runs, citas, métricas, pausa, rollback autorizado |
| UI23 Models `/ai/models` | A/S | digest, licencia, RAM, nodos; asignar solo aprobado |
| UI24 Model evaluation `/ai/evaluations` | S/A | dataset, métricas, resultados; no promociona sin gate |
| UI25 Knowledge `/knowledge` | S/A | fuentes, ACL, fecha, indexación; revocación efectiva |
| UI26 Playbooks `/playbooks` | S/A/O | catálogo, versiones y nivel; dry-run |
| UI27 Playbook Builder `/playbooks/new` | S/A | DAG tipado, riesgo, rollback, pruebas; no código libre |
| UI28 Approval center `/approvals` | P/S | hash/alcance/TTL y evidencia; MFA y confirmación |
| UI29 Reports `/reports` | E/O/S/U | periodo y alcance; artefacto filtrado por rol |
| UI30 Notifications `/notifications` | todos autenticados | bandeja y preferencias; prueba canal sanitizada |
| UI31 Audit `/audit` | U/S | filtros, exportación firmada/hash; sin edición |
| UI32 Integrations `/integrations` | A/S | estado, permisos, test; secretos enmascarados |
| UI33 Users `/users` | A | altas, bajas, sesiones; revocación inmediata |
| UI34 Roles `/roles` | A/S | matriz y diff; sin autoescalamiento de rol |
| UI35 Infrastructure `/infrastructure` | A/O | nodos, salud, recursos; enrolamiento autorizado |
| UI36 Capacity `/capacity` | A/E/S | EPS, backlog, uso, estimación; recomienda no ejecuta compra |
| UI37 Backup `/backups` | A/U | última copia y prueba; restore requiere confirmación |
| UI38 Health `/health` | A/O | dependencias, degradación, antigüedad; alerta independiente |
| UI39 Updates `/updates` | A/S | compatibilidad, staging, plan rollback; no auto-upgrade destructivo |
| UI40 Settings `/settings` | A | políticas versionadas, idioma, retención; revisión de cambios sensibles |

## Wireframes textuales
```
[AutoSOC] [Organización / sede] [Salud: degradada] [Usuario]
[Operaciones] | Cobertura  [Alertas altas] [Casos] [Cola IA]
[Activos]     | Tendencia de eventos y frescura de fuentes
[IA]          | Incidentes prioritarios: ID | impacto | estado | dueño
[Admin]       | Avisos de infraestructura y acciones pendientes
```
```
INC-0042 | ALTA | Investigando | Responsable | v3
Hechos verificados     | Hipótesis IA (modelo/versión/citas)
Cronología y evidencia | Faltantes y recomendaciones
Acciones propuestas    | Riesgo / alcance / expiración / reversión
[Revisar] [Solicitar aprobación] (según rol y política)
```
Flujo onboarding: preflight → identidad → Wazuh → primer activo → prueba de telemetría → IA opcional → canal → resumen de cobertura. El wizard guarda progreso, permite reintentar sin duplicar organización, y no marca protección hasta primer evento verificable. Usabilidad: 5 participantes piloto como inicio, medir tareas, errores y tiempo; prueba teclado y lector de pantalla; revisar traducciones y unidades. Prototipos visuales de alta fidelidad y mapeo de todas las operaciones API se refinan en F07/F13.
