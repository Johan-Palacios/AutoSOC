# V08 · Modelo de datos, APIs y extensibilidad
Versión 0.1.0 · Diseño propuesto · V02/V06/V07/V10

## Persistencia y modelo lógico
PostgreSQL conserva configuración, inventario, casos, ledger, outbox, tareas, ACL y auditoría. Wazuh Indexer conserva alertas y eventos indexados; no duplicar logs masivamente. Evidencias selectivas se almacenan en repositorio cifrado de archivos en Lite o almacenamiento compatible S3 evaluado en escala; PG guarda referencia y hash. RAG usa índice textual y pgvector posterior. Cada entidad de negocio incluye `id UUID`, `organization_id UUID NOT NULL`, `created_at timestamptz`, `updated_at`, `version bigint` (si mutable); para filas globales (catálogo modelo/proveedor/nodo), separar tablas o scope explícito, nunca org nula como wildcard. PK y FK compuestas `(organization_id,id)` cuando corresponda para impedir enlaces cruzados. UUID no equivale a autorización. RLS como defensa adicional, no reemplazo de checks de aplicación; no usar rol propietario/superusuario para runtime, probar conexión pooling con tenant transaction-local.

Diccionario inicial: todos los campos indicados son obligatorios salvo `?`. `ref` es FK UUID en el mismo scope; `enum` se valida mediante catálogo; `jsonb` exige esquema versionado; textos tienen tamaño máximo por API. Índice general org+fecha para listas, unique org+clave externa cuando corresponda, índices de FKs. Datos `I` internos, `C` confidenciales, `S` secretos (solo referencia), `R` restringidos por evidencia/identidad. Retención: P=vida activa más política de baja; E=retención de fuente/caso y legal hold; A=auditoría 365 días propuestos; T=30 días operativos propuestos. Los plazos dependen de contrato/legislación.

| Entidad | Campos específicos (tipo) / claves y restricciones | Clase / retención |
|---|---|---|
| Organization | slug text unique, name text, status enum, locale, timezone | I/P |
| Tenant | organization ref unique, isolation_mode enum; solo futuro compartido | C/P |
| Branch | code text unique/org, name, cidr? text, timezone | C/P |
| User | oidc_issuer, oidc_subject unique par, status, locale, email? | R/P |
| Role | key unique/org, label, immutable_system bool | I/P |
| Permission | key unique, description; RolePermission y UserRole N:M | I/P |
| Asset | branch ref, name, os?, criticality enum, owner?, ip? inet, tags jsonb, status | R/P |
| AssetGroup | name unique/org, policy ref?; AssetGroupMember N:M | I/P |
| EndpointAgent | asset ref, connector ref, external_id unique por conector, version, last_seen?, status | C/P |
| EndpointAgentPolicy | name, revision int, settings jsonb, approval ref? | C/P |
| Enrollment | branch ref, token_hash unique, expires_at, used_at?, actor ref, status | R/T |
| SecurityEventReference | connector ref, source_index, source_id, event_time, sha256, uri?; unique fuente | R/E |
| Alert | source_ref, rule_id, source_level, severity, priority, asset ref?, status, fingerprint | R/E |
| Incident | title, severity, priority, state, owner?, summary, resolution?; optimistic version | R/E |
| IncidentAlert | incident ref, alert ref, unique par; N:M | R/E |
| IncidentTimeline | incident ref, occurred_at, actor_type, actor_id, type, detail jsonb; append | R/E |
| Evidence | incident ref, object_key, source_ref?, sha256, size, mime, acquired_at, hold bool | R/E |
| Indicator | type enum, normalized_value, source, observed_at, expires_at? | R/E |
| Vulnerability | asset ref, cve, source, observed_at, cvss?, epss?, kev?, status; unique asset/cve/source | C/E |
| ThreatTechnique | external_id unique, dataset_version, name, reference | I/P |
| Connector | type, manifest_version, config jsonb, secret_ref?, capabilities, state | S/P |
| Integration | connector ref, enabled, health, cursor?, policy ref? | C/P |
| AIAgent | key unique/org, active_version ref?, status | C/P |
| AIAgentVersion | agent ref, semver, prompt_hash, manifest jsonb, model ref, evaluation ref?; immutable unique agent/version | C/P |
| AIModel | provider ref, name, digest, quantization, license_ref, limits jsonb, status | I/P |
| AIProvider | type, node ref?, endpoint_ref, capabilities; no secret inline | C/P |
| InferenceTask | agent_version ref, incident ref?, priority, deadline, status, lease_until?, fence bigint | R/T |
| AgentExecution | task ref, model_digest, inputs_hash, output jsonb?, duration_ms, token_count?, error_code? | R/E |
| AgentEvaluation | agent_version ref?, dataset_hash, metrics jsonb, approved_by?, status | C/P |
| KnowledgeBase | name, ACL, embedding_model, status | C/P |
| KnowledgeDocument | kb ref, uri, sha256, source, retrieved_at, expires_at?, version, classification | R/E |
| KnowledgeChunk | document ref, ordinal, text, vector?, acl, unique document/ordinal | R/E |
| Playbook | key unique/org, active_version ref?, state | C/P |
| PlaybookVersion | playbook ref, semver, manifest jsonb, hash, immutable | C/P |
| PlaybookExecution | version ref, incident ref, trigger_event, state, deadline, cursor | R/E |
| Action | execution ref?, incident ref, type, parameters jsonb, hash, policy_version, state, expires_at | R/E |
| Approval | action ref, approver ref, decision, action_hash, expires_at, reason; append | R/E |
| Notification | channel ref, incident ref?, dedup_key unique/org/channel, sanitized_body, state, attempts | C/T |
| NotificationChannel | type, secret_ref?, allowed_subjects, preferences, enabled | S/P |
| AuditLog | actor, event_type, target_id, outcome, correlation_id, timestamp, metadata_redacted; append | R/A |
| SystemNode | node_type, identity, capacity jsonb, last_seen, state | C/P |
| ResourceMetric | node ref, observed_at, metric, value numeric, unit, labels | I/T |
| Backup | manifest_hash, object_ref, encrypted, verified_at?, status, recovery_scope | R/P |
| Configuration | key, revision, value jsonb, author, approved_at? | C/P |
| SecurityPolicy | policy_key, version, rules jsonb, state, author; immutable published | R/P |
| RetentionPolicy | data_class, days, archive_mode, hold_behavior, revision | C/P |
| EventInbox / EventOutbox | event_id, source_key, envelope jsonb, status, attempts, lease/fence; unique event_id/org | R/T |
| EffectLedger | handler, event_id, result_ref?, unique org/handler/event | C/T |

## Modelo físico y ciclo de datos
Migraciones versionadas, primero expansión compatible (columnas nullable, índices concurrentes donde proceda), backfill con lotes y validación, después contrato; no borrar columna hasta retirar consumidores. Prueba en copia sanitizada, snapshot consistente y rollback por aplicación anterior si esquema compatible; si destructivo, restaurar y reconciliar. Particionar AuditLog, ResourceMetric e inbox por fecha solo al medir volumen; índices compuestos y consultas acotadas. Retención por job determinista con legal hold, auditoría de eliminación y purga de vector/cache; backup y WAL con políticas V12. SecretRef apunta a archivos/secret store, nunca valor. Diagrama ER en `diagramas/er.mmd`; esquema SQL completo aún no materializado, se detalla en F01/F04.

## API
REST `/api/v1`; especificación inicial en `contratos/openapi.json`. Autenticación OIDC bearer de usuario o identidad de servicio, scopes RBAC y autorización a nivel de objeto en cada operación. Org se deriva de contexto validado; nunca confiar en header enviado por cliente sin pertenencia. Para UI usar sesión protegida (cookie HttpOnly/Secure/SameSite y CSRF si aplica); tokens no en localStorage. Cursor opaco firmado y ligado a consulta/org, `limit` 1–100; filtros allowlist y rangos máximos; no SQL/DSL arbitrario. Error estándar RFC 9457 con `type,title,status,detail,request_id`, sin stacktrace. 401 sin identidad, 403 permiso insuficiente, 404 para objeto ajeno/no visible, 409 conflicto/idempotencia, 422 validación, 429 cuota, 503 dependencia no disponible. `Idempotency-Key` en POST crítico; `If-Match` para actualización de estado. Logs de decisiones sensibles, no secretos ni payload crudo. Rate inicial propuesto: lecturas 60/min/usuario, escrituras 20/min, ingesta 100/s/conector con burst configurable; medir antes de producción. La API no expone tokens del proveedor al navegador.

## Plugins y SDK
Contrato `Connector`: describe_capabilities(), validate_config(), health(), ingest(cursor), query_evidence(request), propose(action_type, params); `ExecutorAdapter` separado con apply/verify/revert. `ModelProvider`: capabilities, health, infer, cancel (si soportada); `NotificationAdapter`: send/status; `KnowledgeSource`: fetch/validate; `Collector`: spool/forward. Interfaces versionadas, error tipado (transient, invalid, forbidden, unsupported, unknown effect), timeout/cancelación, límites y test de contrato. Manifiesto JSON/YAML define id, autor, licencia, versión, API compat, digest, dependencias, permisos, recursos, config schema, health y upgrade. Plugins declarativos primero; código tercero en proceso/contenedor separado con egress y credenciales mínimos, revisión de firma/artefacto, aprobación admin y sandbox según capacidades. Deshabilitar plugin corta nuevos trabajos, drena/cancela pendientes, conserva registros; rollback de versión con compatibilidad. Catálogo comunitario solo futuro, sin autoejecución de código descargado. Ejemplo en `ejemplos/connector.yaml`.
