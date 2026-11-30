# V02 · Arquitectura 4+1 y C4
Versión 0.1.0 · 2026-11-26 · Diseño propuesto · Depende de V00/V01

## Vista lógica
Separar el plano de datos (telemetría, detección, evidencias) del plano de control (inventario, usuarios, permisos, casos, configuración) y del plano de acción (ejecutor). El dashboard nunca se comunica directamente con el modelo ni con el indexador. Las reglas de negocio no importan bibliotecas de proveedores; las interfaces se implementan en adaptadores. La aplicación central conserva transacciones locales; los procesos pesados y la comunicación con terceros son asíncronos. El diseño usa puertos y adaptadores; un repositorio modular no obliga a desplegar un contenedor por módulo.

| Componente | Entrada / salida | Estado y permiso | Evolución |
|---|---|---|---|
| Configuration Service | Configuración validada → revisión versionada | PG; administración | API estable |
| Asset Registry | Inventario/heartbeats → activos | PG; org/sede | Particionar por org |
| Agent Registry | Manifiestos y versiones → asignaciones | PG; publish restringido | Catálogo independiente |
| Connector Registry | Credencial referenciada y capacidades → adaptador | PG, almacén secretos | SDK y runners aislados |
| Ingestion Service | Alertas → recibo durable | PG inbox; escritura por identidad conector | Réplicas por fuente |
| Normalization | Evento externo → canónico | Worker sin estado | N workers |
| Correlation Engine | Alertas → grupos/candidatos | PG con locks/versionado | Partición por org/activo |
| Incident Engine | Hallazgos, decisiones → caso | PG; versionado optimista | API replicable |
| AI Orchestrator | Tarea autorizada → resultado validado | PG, cola, límites | Worker pool por rol |
| Model Gateway | InferenceRequest → inferencia | Metadatos PG, nodos registrados | Pool CPU/GPU |
| Knowledge Service | Consulta autorizada → fragmentos/versiones | pgvector opcional | Motor dedicado |
| Policy Engine | Solicitud tipada → decisión allow/deny | Política versionada, deny default | Evaluador replicable |
| Playbook Engine | Evento + workflow → pasos | PG ejecuciones | Workers particionados |
| Action Executor | Acción aprobada → recibo/verificación | Credenciales aisladas, journal | Servicio dedicado por sede |
| Notification Service | Resumen → entregas | Outbox, dedupe | Adaptadores opcionales |
| Audit Service | Decisión/acción → evento auditoría | Append-only lógico; copia externa | Exportación independiente |
| Reporting Service | Snapshot autorizado → informe | Worker, artefacto | Cola baja prioridad |
| Health Monitoring | Probes → estados | Métricas y PG mínimo | Prometheus opcional |
| Capacity Management | Métricas → recomendación | Lectura, no compra automática | Histórico distribuido |

## Vista de desarrollo
Monorepo: `apps/api`, `apps/dashboard`, `apps/cli`; `packages/domain`, `packages/contracts`, `packages/security`; `workers/ingestion`, `correlation`, `inference`, `notification`; `integrations/wazuh`, `ollama`, `firewall`; `agents/definitions`, `agents/prompts`, `agents/evaluations`; `playbooks/definitions`; `infrastructure/docker`, `ansible`, `kubernetes` (solo cuando exista implementación); `docs`, `tests`, `scripts`, `.github/workflows`. Dependencias unidireccionales: UI → API/contratos; API/worker → aplicación → dominio; infraestructura implementa puertos definidos por aplicación. Dominio no importa UI, DB ni proveedor. Migraciones Alembic; paquetes y API SemVer; lockfiles y revisiones de compatibilidad. Identidad humana OIDC, identidades de servicio distintas, secretos por entorno.

## Vista de procesos
API valida identidad y tenant efectivo, escribe inbox y outbox en transacción, devuelve 202 después de commit. Worker reclama tareas con lease y fencing token; normaliza y aplica correlación determinista; commits y acknowledge se ordenan para tolerar redelivery. Notificación crítica se origina sin esperar IA. Orquestador crea trabajo de inferencia si hay capacidad, clasifica salida y guarda referencias; si vence plazo, caso sigue con estado `analysis_pending` o `degraded`. El ejecutor solo acepta intención autorizada vinculada a parámetros, versión y expiración; verifica el resultado y emite recibo. Los módulos con estado compartido tienen concurrencia explícita; no ejecutar varios schedulers sin lease de liderazgo.

## Vista física
Lite: host Linux con redes Docker separadas y volúmenes persistentes; endpoint fuera del contenedor; firewall no depende del host SOC. Business: mover inferencia a host con CPU/GPU, redes VPN y TLS. Enterprise: API replicas detrás de proxy, PG dedicado, pool de workers, mensajería durable opcional y clúster Wazuh soportado. Distributed: colector con spool persistente por sede, credenciales específicas, recepción autenticada. No se comparte una red bridge entre hosts; se usa red privada autenticada, VPN o CNI documentado.

## Vista de escenarios (+1)
UC-01 instalación y onboarding, UC-02 recepción de alerta y caso, UC-03 incorporación de agente virtual, UC-04 respuesta supervisada, UC-05 nuevo nodo, UC-06 restauración. Ver V01 y diagramas fuente. La correlación y gestión de casos conservan IDs internos al migrar el proveedor.

## ADR iniciales
| ADR | Decisión / alternativa | Motivo | Consecuencia y condición de revisión |
|---|---|---|---|
| 001 | Monolito modular vs microservicios | Menor costo de operación y consistencia transaccional | Separar workers si cola o despliegues independientes lo justifican |
| 002 | Wazuh vs SIEM propio | Detecciones, agentes e indexación existentes | Acoplamiento solo en conector; certificar versión y fuente |
| 003 | PG inbox/outbox vs bus obligatorio | Menos servicios para Lite; transacciones ACID | NATS JetStream en escala si carga de cola afecta DB; mantener idempotencia |
| 004 | Ollama vs inferencia acoplada | CPU/GPU, salida estructurada; fácil inicio [R05] | Gateway oculta API; evaluar llama.cpp/vLLM |
| 005 | Motor determinista vs agente con shell | Limitar impacto de errores/inyección | Acciones tipadas y aprobadas; mayor esfuerzo de catálogo |
| 006 | Instancia separada vs tenant compartido | Menor riesgo de fuga y operación simple | Mayor costo por cliente; exigir pruebas end-to-end antes de compartir |
| 007 | Compose vs K3s obligatorio | Infraestructura accesible y reproducible | HA manual/limitada; K3s solo con equipo y carga suficientes |
| 008 | Firewall existente/VM vs firewall en contenedor | Preservar tráfico independiente de SOC | Integración por capacidades; no se promete control universal |
| 009 | Referencias + copia de evidencias vs duplicar logs | Control de disco | Preservar evidencias de casos antes de rotación fuente |
| 010 | OIDC/Keycloak vs autenticación propia | Reducir errores en autenticación, MFA | Costo de servicio adicional; medir Lite, usar IdP existente si disponible |
| 011 | pgvector vs Qdrant obligatorio | Aprovechar PG, menos servicios | RAG posterior; aislar por ACL, revisar IOPS |
| 012 | Motor de casos propio vs IRIS obligatorio | MVP único inventario/caso/auditoría | No duplicar estados; IRIS integración opcional con propietario definido |
| 013 | Playbooks limitados vs Shuffle obligatorio | Menor superficie de acción | Integrar Shuffle por adaptador después de controles |
| 014 | Telegram saliente vs exposición pública | Menor superficie | Solo avisos sanitizados; canal local siempre disponible |

Todos los ADR se consideran propuestos. Revisar tras piloto con datos de carga y amenazas; cambios mayores llevan migración, compatibilidad y rollback.
