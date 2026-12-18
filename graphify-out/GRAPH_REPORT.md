# Graph Report - autosoc  (2026-12-18)

## Corpus Check
- 338 files · ~540,911 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 45 file(s) not represented in the graph (top: .xml 12, .mmd 9, (none) 6)

## Summary
- 2085 nodes · 4451 edges · 156 communities (132 shown, 24 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 391 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fc236d7f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- models.py
- routes.py
- resource_routes.py
- package.json
- AutoSOC — F01: Finalización integral de la fundación de ingeniería
- domain/contracts.py
- authorization.py
- oidc.py
- test_rbac_http.py
- properties
- internal.py
- F01-B_ACCEPTANCE.md
- ACCEPTANCE.md
- ollama
- argparse
- wazuh/prepare.py
- main.tsx
- RemoteError
- sqlalchemy
- verify_dashboard.py
- json
- os
- F01-A2_REPORT.md
- AutoSOC_DSS/README.md
- ProviderUnavailable
- real.mjs
- F01-A3_REPORT.md
- spec
- SECURITY_VALIDATION.md
- spec
- RESILIENCE_REPORT.md
- create_app
- Estado F01
- f00/cli.py
- spec
- F01_APP_SBOM.json
- test_lab.py
- postgres
- config.py
- main.py
- pytest
- 0001_initial.py
- test_bff_validation.py
- dependencies
- compilerOptions
- v0.2.0/README.md
- F01/STATUS.md
- test_auth_http.py
- V10 · Seguridad, privacidad y gobernanza
- Estado F01
- human_token
- AutoSOC — Local AI-Powered Security Operations Center
- AutoSOC — Local AI-Powered Security Operations Center
- F01_CI_VALIDATION.md
- f01.yml
- env
- source
- F01_POSTGRES_SBOM.json
- Database
- steps
- test_identity_postgres.py
- properties
- CAPACITY_PLANNING.md
- F01 · Informe integral de implementación y aceptación
- Store
- jobs
- rules
- access.py
- request_limits.py
- Runbook de validación local F01
- run_e2e_ci.py
- limits.py
- images.lock.yaml
- Informe de implementación F01-A.3
- Informe de implementación F01-A.4
- F01-B · Informe de implementación y verificación
- DatabaseSecurityError
- scripts
- AutoSOC_DSS_v0.1.0.md
- V02 · Arquitectura 4+1 y C4
- V03 · Infraestructura, redes y despliegue
- V05 · Inteligencia artificial local y sistema multiagente
- FRONTEND_API_CONTRACT.md
- Contrato verificado para la interfaz futura
- Informe de implementación F01-A.2
- with
- Runbook F01-A.4 · PostgreSQL y secretos por proceso
- Runbook F01-B · Ingesta y worker
- re
- V02 · Arquitectura 4+1 y C4
- V05 · Inteligencia artificial local y sistema multiagente
- V03 · Infraestructura, redes y despliegue
- V06 · Arquitectura de eventos, ingesta y correlación
- V11 · Escalabilidad, dimensionamiento y migraciones
- Validación de CI F01
- 3. Contexto actual del proyecto
- i18n.ts
- openapi.generated.ts
- ADR-017 · Propiedad, credenciales y mínimo privilegio PostgreSQL
- event-envelope.schema.json
- evidence_refs
- V11 · Escalabilidad, dimensionamiento y migraciones
- V06 · Arquitectura de eventos, ingesta y correlación
- V01 · Especificación de requisitos y casos de uso
- AutoSOC · Informe de cierre técnico F00
- Protección de auditoría · F01-A.4
- Permisos PostgreSQL · F01-A.4
- component
- F01-D · Aceptación DevSecOps
- Ejecución integral de F01
- frontend
- Runbook F01-A.3 · RBAC y recursos
- OIDC de laboratorio para F01-A.1
- Runbook F01-A.2 · Identidad y sesiones
- ADR-014 · OIDC de referencia para F01-A.1
- V01 · Especificación de requisitos y casos de uso
- V07 · Gestión de incidentes, SOAR, firewall y notificaciones
- V12 · Operación, observabilidad y recuperación
- V10 · Seguridad, privacidad y gobernanza
- V04 · Activos, agentes de endpoints y Wazuh
- Integración real OIDC · F01-A.1
- 35. Regresión integral de F01
- security_inventory.py
- required-gate
- Reproducción de seguridad F01-A.5
- AGENT_ORCHESTRATION.md
- MockTelegram
- V04 · Activos, agentes de endpoints y Wazuh
- V09 · UX/UI empresarial
- V15 · Factibilidad económica, selección tecnológica y sostenibilidad
- 14. Navegación y layout
- 28. Recuperación de herramientas pendientes
- 42. Veredicto integral
- causation_id
- correlation_id
- event_id
- occurred_at
- organization_id
- 2026-12-05-A5-pre-R1/F01-A5_DEPENDENCY_AUDIT.json
- 2026-12-05-A5-pre-R1/F01-A5_DEPENDENCY_AUDIT_BEFORE.json
- F01 · Aceptación integral
- walk
- contratos/README.md
- diagramas/README.md
- ejemplos/README.md
- matrices/README.md
- COMPATIBILITY_MATRIX.md
- POSTGRESQL_PROGRESS.md
- 5. Orquestación multiagente
- wsl.sh
- autosoc-core

## God Nodes (most connected - your core abstractions)
1. `AutoSOC — F01: Finalización integral de la fundación de ingeniería` - 47 edges
2. `create_app()` - 36 edges
3. `LocalAccessDenied` - 36 edges
4. `AuthorizationDenied` - 32 edges
5. `Role` - 29 edges
6. `login()` - 28 edges
7. `Incident` - 27 edges
8. `ProviderUnavailable` - 27 edges
9. `Membership` - 26 edges
10. `ingest()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `Plugins y SDK` --references--> `Connector`  [INFERRED]
  docs/dss/v0.1.0/AutoSOC_DSS_v0.1.0.md → apps/api/src/autosoc/domain/contracts.py
- `Plugins y SDK` --references--> `Connector`  [INFERRED]
  docs/dss/v0.1.0/AutoSOC_DSS/volumenes/V08-datos-api.md → apps/api/src/autosoc/domain/contracts.py
- `test_failed_audit_insert_rolls_back_role_change()` --indirect_call--> `http()`  [INFERRED]
  apps/api/tests/test_database_security.py → infrastructure/f01/oidc/a5_scenarios.py
- `inventory()` --uses--> `Settings`  [INFERRED]
  infrastructure/f01/security_inventory.py → apps/api/src/autosoc/config.py
- `restart_api()` --indirect_call--> `ready()`  [INFERRED]
  infrastructure/f01/oidc/verify_rbac.py → apps/api/src/autosoc/main.py

## Import Cycles
- 2-file cycle: `apps/api/src/autosoc/persistence/identity_models.py -> apps/api/src/autosoc/persistence/models.py -> apps/api/src/autosoc/persistence/identity_models.py`

## Communities (156 total, 24 thin omitted)

### Community 0 - "models.py"
Cohesion: 0.06
Nodes (65): EventEnvelope, _canonical_hash(), ingest_event(), IngestResult, AuditLog, Base, Branch, DurableEffect (+57 more)

### Community 1 - "routes.py"
Cohesion: 0.10
Nodes (30): LoginAttempt, UserSession, AuthenticationError, audit_rejection(), callback(), context_payload(), cookie(), current_session() (+22 more)

### Community 2 - "resource_routes.py"
Cohesion: 0.08
Nodes (25): AlertPayload, ContractModel, EventSource, AlertView, assign_role(), AuditView, CaseView, organization() (+17 more)

### Community 3 - "package.json"
Cohesion: 0.07
Nodes (39): devDependencies, @axe-core/playwright@4.10.2, eslint@9.34.0, @eslint/js@9.34.0, eslint-plugin-react-hooks@5.2.0, globals@16.3.0, jsdom@26.1.0, openapi-typescript@7.10.1 (+31 more)

### Community 4 - "AutoSOC — F01: Finalización integral de la fundación de ingeniería"
Cohesion: 0.05
Nodes (41): 10. Preservación documental, 11. Cierre de F01-B, 12. Interfaz gráfica de AutoSOC, 13. Identidad visual, 15. Autenticación real, 16. Autorización frontend, 17. Dashboard operacional, 18. Centro de alertas (+33 more)

### Community 5 - "domain/contracts.py"
Cohesion: 0.08
Nodes (24): AgentRegistry, Alert, Analysis, Connector, EventBus, IncidentEngine, KnowledgeProvider, ModelGateway (+16 more)

### Community 6 - "authorization.py"
Cohesion: 0.11
Nodes (17): ingest(), IngestReceiptResponse, PermissionDefinition, RoleDefinition, RoleGrant, AuthorizationDenied, change_role(), decision() (+9 more)

### Community 7 - "oidc.py"
Cohesion: 0.11
Nodes (4): mfa_checks(), scenarios(), http(), configure()

### Community 8 - "test_rbac_http.py"
Cohesion: 0.13
Nodes (31): Role, Membership, IdentityContext, IdentityState, db(), headers(), set_role(), test_admin_assignment_revocation_and_scope() (+23 more)

### Community 9 - "properties"
Cohesion: 0.05
Nodes (39): type, additionalProperties, enum, type, items, maxItems, minItems, type (+31 more)

### Community 10 - "internal.py"
Cohesion: 0.16
Nodes (24): BootstrapSettings, Organization, User, main(), internal_identity(), bootstrap(), disable_identity(), identity_audit() (+16 more)

### Community 11 - "F01-B_ACCEPTANCE.md"
Cohesion: 0.06
Nodes (27): Procesamiento durable F01-B, dependencies, fixes, Autenticación y autorización, Errores, límites y secretos, Escaneo y dependencias, Persistencia y auditoría, Riesgos pendientes (+19 more)

### Community 12 - "ACCEPTANCE.md"
Cohesion: 0.09
Nodes (17): Fronteras de dominio y contratos, Aceptación de F00, Benchmark inicial de IA para SOC, Método, Selección, Diagnóstico del entorno, Diagnóstico de hardware, Propuesta para WSL (+9 more)

### Community 13 - "ollama"
Cohesion: 0.07
Nodes (31): OLLAMA_HOST, OLLAMA_MAX_LOADED_MODELS, OLLAMA_NO_CLOUD, OLLAMA_NUM_PARALLEL, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval (+23 more)

### Community 14 - "argparse"
Cohesion: 0.24
Nodes (14): stream(), backup(), snapshots(), verify(), main(), admin_url(), create_test_database(), drop_test_database() (+6 more)

### Community 15 - "wazuh/prepare.py"
Cohesion: 0.13
Nodes (13): configure(), issue(), locked_images(), main(), make_certificates(), prepare(), put(), subject() (+5 more)

### Community 16 - "main.tsx"
Cohesion: 0.18
Nodes (23): api(), ApiError, OverviewResponse, Page, Row, Session, App(), logout() (+15 more)

### Community 17 - "RemoteError"
Cohesion: 0.16
Nodes (13): exchange(), RejectRedirects, RemoteError, basic(), normalize(), utc(), Wazuh, authenticate() (+5 more)

### Community 18 - "sqlalchemy"
Cohesion: 0.11
Nodes (9): upgrade(), downgrade(), upgrade(), downgrade(), upgrade(), apply_policy(), test_migrations_order_downgrade_and_schema_drift(), test_catalog_withdrawals_and_null_role_rollback_guard() (+1 more)

### Community 19 - "verify_dashboard.py"
Cohesion: 0.13
Nodes (18): ready(), role_url(), child_environment(), grant_schema(), scoped_environment(), run(), cli(), verify_rbac() (+10 more)

### Community 20 - "json"
Cohesion: 0.13
Nodes (12): client(), baseline(), dataset(), main(), probe(), rate(), read_rows(), summarize() (+4 more)

### Community 21 - "os"
Cohesion: 0.11
Nodes (8): runtime_engine(), init_env(), main(), provision_roles(), rotate(), write_secret(), scenarios(), enqueue_fixture()

### Community 22 - "F01-A2_REPORT.md"
Cohesion: 0.10
Nodes (18): ADR-015 · Identidad interna y sesiones BFF, Consecuencias y límites, Decisión, Fuentes oficiales, Evidencia y límites, Migraciones, Método y resultados, Validación de bootstrap · F01-A.2 (+10 more)

### Community 23 - "AutoSOC_DSS/README.md"
Cohesion: 0.08
Nodes (19): Fuentes y validación documental, Autonomía, Máquina de estados de incidentes, Notificaciones, Playbooks y política de ejecución, V07 · Gestión de incidentes, SOAR, firewall y notificaciones, Catálogo de pantallas, Diseño y navegación (+11 more)

### Community 24 - "ProviderUnavailable"
Cohesion: 0.15
Nodes (8): BFFClient, NoRedirects, OIDCVerifier, ProviderUnavailable, unavailable(), test_discovery_is_a_trust_boundary(), test_malformed_jwks_rejected(), unavailable()

### Community 25 - "real.mjs"
Cohesion: 0.09
Nodes (11): accessibilityChecks, credentials, decodeBase32(), defaultEvidenceDir, evidence, login(), mfa, nextOtp() (+3 more)

### Community 26 - "F01-A3_REPORT.md"
Cohesion: 0.10
Nodes (17): ADR-016 · Autorización persistente por acción y recurso, Decisión, Matriz y delegación, Migración y límites, Recursos y API, Auditoría y límites, Autoridad y matriz, Pruebas verificadas (+9 more)

### Community 27 - "spec"
Cohesion: 0.09
Nodes (22): apiVersion, category, kind, metadata, key, status, version, spec (+14 more)

### Community 28 - "SECURITY_VALIDATION.md"
Cohesion: 0.12
Nodes (16): dependencies, fixes, dependencies, fixes, Confianza, aislamiento y fallos, Hallazgos y límites, Resultados ejecutados, Validación integral de seguridad F01-A (+8 more)

### Community 29 - "spec"
Cohesion: 0.09
Nodes (21): apiVersion, kind, metadata, key, status, version, spec, approvalRequiredForPublish (+13 more)

### Community 30 - "RESILIENCE_REPORT.md"
Cohesion: 0.10
Nodes (14): Segunda prueba con Ollama detenido, Validación integral del PoC, Endpoints Windows y Linux, Ensayo reproducible en las VMs, Validación de PostgreSQL, Resiliencia del laboratorio F00, Validación de Wazuh 4.14.11, Factibilidad de red (+6 more)

### Community 31 - "create_app"
Cohesion: 0.14
Nodes (10): Settings, openapi_security(), create_app(), secured_openapi(), test_dashboard_fallback_never_masks_api_or_missing_assets(), test_health_and_request_id(), test_production_disables_openapi(), test_readiness_failure_is_sanitized() (+2 more)

### Community 32 - "Estado F01"
Cohesion: 0.11
Nodes (16): Aceptación F01-A.5, Correcciones mínimas, Informe F01-A.5 · consolidación de seguridad, Resultado verificable, Secretos y reproducibilidad, Trazabilidad, límites y estado, Aceptación integral F01-A, Cierre técnico integral F01-A (+8 more)

### Community 33 - "f00/cli.py"
Cohesion: 0.22
Nodes (10): db(), env(), file_env(), main(), model(), run(), wazuh(), Telegram (+2 more)

### Community 34 - "spec"
Cohesion: 0.11
Nodes (18): apiVersion, kind, metadata, author, id, license, version, maxConcurrency (+10 more)

### Community 35 - "F01_APP_SBOM.json"
Cohesion: 0.11
Nodes (18): bomFormat, bom-ref, name, properties, purl, type, components, dependencies (+10 more)

### Community 36 - "test_lab.py"
Cohesion: 0.19
Nodes (5): validate_triage(), endpoint(), Ollama, Adapters, valid_output()

### Community 37 - "postgres"
Cohesion: 0.11
Nodes (18): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, name (+10 more)

### Community 38 - "config.py"
Cohesion: 0.18
Nodes (8): load_url(), database_url(), test_ambiguous_sources_rejected(), test_explicit_private_file_and_repr(), test_other_process_never_falls_back_to_api(), test_production_requires_verified_database_tls(), test_production_tls_applies_to_every_process(), test_publicly_readable_secret_rejected()

### Community 39 - "main.py"
Cohesion: 0.12
Nodes (4): ProblemResponse, authenticated_identity(), AuthenticatedIdentity, Pagination

### Community 40 - "pytest"
Cohesion: 0.25
Nodes (12): test_api_cannot_provision_users_or_edit_global_matrix(), test_api_queue_projection_excludes_sensitive_columns(), test_append_insert_and_conflict_update_denied(), test_bootstrap_login_without_ddl_or_audit_read(), test_create_database_without_transaction_mask(), test_effective_user_and_flags(), test_grant_without_option_does_not_change_acl(), test_missing_worker_credential_has_no_api_fallback() (+4 more)

### Community 41 - "0001_initial.py"
Cohesion: 0.21
Nodes (11): AuditLog, Base, Branch, DurableJob, Incident, Membership, Organization, OutboxEvent (+3 more)

### Community 42 - "test_bff_validation.py"
Cohesion: 0.23
Nodes (10): test_bff_configuration_rejects_unsafe_values(), test_bff_success_path_rejects_external_or_ambiguous_urls(), test_id_token_rejections(), issuer(), test_invalid_claims_are_rejected(), test_signature_is_checked(), test_unapproved_algorithm_is_rejected(), test_unknown_key_refreshes_after_rotation() (+2 more)

### Community 43 - "dependencies"
Cohesion: 0.16
Nodes (14): dependencies, i18next@26.3.4, react@19.1.1, react-dom@19.1.1, react-router-dom@7.18.7, @tanstack/react-query@5.85.5, vitest@5.1.2, renderApp() (+6 more)

### Community 44 - "compilerOptions"
Cohesion: 0.12
Nodes (15): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+7 more)

### Community 45 - "v0.2.0/README.md"
Cohesion: 0.12
Nodes (8): ADR-011 · Lectura de alertas Wazuh en F00, ADR-012 · Procesamiento durable y creación temprana de casos, ADR-013 · Contrato experimental de triage y aislamiento de inferencia, AutoSOC · Revisión DSS v0.2.0, Validación de cola durable, Validación del conector experimental, Licencias y redistribución, Selección tecnológica de F00

### Community 47 - "test_auth_http.py"
Cohesion: 0.22
Nodes (10): signed(), test_http_invalid_claims(), test_http_provider_failure(), test_http_signature_and_algorithm(), test_http_unauthenticated(), test_http_valid_identity(), test_production_rejects_missing_and_overlapping_clients(), app() (+2 more)

### Community 48 - "V10 · Seguridad, privacidad y gobernanza"
Cohesion: 0.13
Nodes (11): ADR-018 · MFA humano obligatorio y aceptación integral de seguridad, Alcance de aceptación, Decisión y fundamento, Fallos y garantías, Identidad y controles de aplicación, Modelo de amenazas STRIDE, Privacidad y cumplimiento, Seguridad IA (+3 more)

### Community 49 - "Estado F01"
Cohesion: 0.13
Nodes (15): Estado F01, Estado tras la revalidación de imágenes, F01-A.1 · Integración OIDC verificada, F01-A.2 · Identidad interna y sesiones verificadas, F01-A · 30 de noviembre de 2026, F01-A.3 · RBAC efectivo y recursos, F01-A.4 · PostgreSQL y auditoría protegida, F01-A.4 · Revalidación del 4 de diciembre de 2026 (+7 more)

### Community 50 - "human_token"
Cohesion: 0.16
Nodes (7): complete_login(), configure_mfa(), human_token(), LoginForm, mfa_code(), request(), verify()

### Community 51 - "AutoSOC — Local AI-Powered Security Operations Center"
Cohesion: 0.14
Nodes (14): Alcance y límites, AutoSOC — Local AI-Powered Security Operations Center, Control documental, Decisiones de arquitectura principales, Diagrama de contexto, Documento maestro de diseño del sistema (DSS), Estrategia de documentación, Glosario (+6 more)

### Community 52 - "AutoSOC — Local AI-Powered Security Operations Center"
Cohesion: 0.14
Nodes (14): Alcance y límites, AutoSOC — Local AI-Powered Security Operations Center, Control documental, Decisiones de arquitectura principales, Diagrama de contexto, Documento maestro de diseño del sistema (DSS), Estrategia de documentación, Glosario (+6 more)

### Community 53 - "F01_CI_VALIDATION.md"
Cohesion: 0.21
Nodes (5): Validación del frontend F01, dependencies, fixes, Comprobaciones locales, F01-D · Informe DevSecOps y aceptación

### Community 54 - "f01.yml"
Cohesion: 0.14
Nodes (12): env, F01_KEYCLOAK_IMAGE, F01_POSTGRES_IMAGE, name, on, pull_request, push, workflow_dispatch (+4 more)

### Community 55 - "env"
Cohesion: 0.14
Nodes (14): AUTOSOC_CI_POSTGRES_PASSWORD, AUTOSOC_JUNIT_PATH, AUTOSOC_UV_BIN, BACKEND_RESULT, CI_POSTGRES_PASSWORD, E2E_RESULT, F01_E2E_EVIDENCE, F01_E2E_KEYCLOAK_IMAGE (+6 more)

### Community 56 - "source"
Cohesion: 0.15
Nodes (13): maxLength, type, format, type, type, external_id, id, kind (+5 more)

### Community 57 - "F01_POSTGRES_SBOM.json"
Cohesion: 0.15
Nodes (12): bomFormat, components, dependencies, metadata, timestamp, tools, $schema, serialNumber (+4 more)

### Community 58 - "Database"
Cohesion: 0.22
Nodes (3): Database, connect(), simulator()

### Community 59 - "steps"
Cohesion: 0.26
Nodes (13): runs-on, steps, timeout-minutes, steps, steps, steps, backend, steps (+5 more)

### Community 60 - "test_identity_postgres.py"
Cohesion: 0.29
Nodes (9): BootstrapState, boot(), test_bootstrap_cannot_replace_and_rolls_back(), test_bootstrap_concurrent(), run(), test_bootstrap_persisted_replay_and_catalog(), test_bootstrap_unapproved(), test_last_administrator_protected() (+1 more)

### Community 61 - "properties"
Cohesion: 0.17
Nodes (12): type, enum, properties, payload, priority, received_at, schema_version, type (+4 more)

### Community 62 - "CAPACITY_PLANNING.md"
Cohesion: 0.18
Nodes (9): Costo total de propiedad, Licencia y sostenibilidad, Stack y criterios, V15 · Factibilidad económica, selección tecnológica y sostenibilidad, Costos, Dimensionamiento de AutoSOC, Escenarios por volumen, Perfiles orientativos (+1 more)

### Community 63 - "F01 · Informe integral de implementación y aceptación"
Cohesion: 0.18
Nodes (11): Bloqueos de aceptación integral, Componentes y decisiones, Estado de Git y reproducción, F01 · Informe integral de implementación y aceptación, Remediación adicional de imágenes, Remediación de F01 · seguimiento, Remediación sobre `fc236d7`, Resultado final de la revisión a 320 px (+3 more)

### Community 65 - "jobs"
Cohesion: 0.18
Nodes (11): runs-on, timeout-minutes, runs-on, timeout-minutes, jobs, e2e, image-security, sast (+3 more)

### Community 66 - "rules"
Cohesion: 0.18
Nodes (10): pattern, pattern-either, rules, id, languages, message, pattern, pattern-regex (+2 more)

### Community 67 - "access.py"
Cohesion: 0.38
Nodes (5): permitted(), Principal, test_role_separation(), test_scope_and_default_denial(), test_service_identity_does_not_inherit_administration()

### Community 68 - "request_limits.py"
Cohesion: 0.24
Nodes (3): IngestionBodyLimitMiddleware, bounded_receive(), _RequestBodyTooLarge

### Community 69 - "Runbook de validación local F01"
Cohesion: 0.20
Nodes (10): Alcance, Comprobar GitHub Actions en la revisión publicada, Diagnóstico y detención, Ejecutar el gate E2E aislado en WSL, Frontend, PostgreSQL endurecido para la verificación de CI, Recorrido real completo, Regresión backend y migraciones (+2 more)

### Community 70 - "run_e2e_ci.py"
Cohesion: 0.27
Nodes (3): compose(), free_ports(), main()

### Community 72 - "images.lock.yaml"
Cohesion: 0.22
Nodes (7): Validación de Docker y Compose, ollama, postgres, wazuh, wazuh.dashboard, wazuh.indexer, wazuh.manager

### Community 73 - "Informe de implementación F01-A.3"
Cohesion: 0.22
Nodes (9): API y matriz, Auditoría y secretos, Git y archivos, Informe de implementación F01-A.3, Migraciones y compatibilidad, Recursos y estado de servicios, Resultado implementado, Resultados reales de pruebas (+1 more)

### Community 74 - "Informe de implementación F01-A.4"
Cohesion: 0.22
Nodes (9): Archivos, reproducción y pendientes, Estado inicial y preservación, Informe de implementación F01-A.4, Migraciones, defaults y autenticación, Modelo de privilegios y auditoría, Pruebas reales y automatizadas, Recursos y codificación, Revalidación del 4 de diciembre de 2026 (+1 more)

### Community 75 - "F01-B · Informe de implementación y verificación"
Cohesion: 0.22
Nodes (9): Dependencias y reproducción, Diseño y decisiones, Estado de Git y veredicto, F01-B · Informe de implementación y verificación, Inventario de cambios, Límites y riesgos residuales, Resultado, Seguridad e identidad (+1 more)

### Community 76 - "DatabaseSecurityError"
Cohesion: 0.32
Nodes (5): DatabaseSecurityError, check(), verify_connection(), test_identity_persistence_failure_is_sanitized(), unavailable()

### Community 77 - "scripts"
Cohesion: 0.25
Nodes (8): scripts, build, contract:check, dev, format:check, lint, test, typecheck

### Community 78 - "AutoSOC_DSS_v0.1.0.md"
Cohesion: 0.25
Nodes (7): Anexo · Catálogo de requisitos y aceptación, Definition of Done común, Desarrollo seguro, Estrategia de pruebas, Fuentes y validación documental, V13 · Calidad, evaluación y DevSecOps, V14 · Plan de implementación F00–F18

### Community 79 - "V02 · Arquitectura 4+1 y C4"
Cohesion: 0.25
Nodes (7): ADR iniciales, V02 · Arquitectura 4+1 y C4, Vista de desarrollo, Vista de escenarios (+1), Vista de procesos, Vista física, Vista lógica

### Community 80 - "V03 · Infraestructura, redes y despliegue"
Cohesion: 0.25
Nodes (7): Evolución a K3s/Kubernetes, Firewall e IDS/IPS, Instalación (runbook de diseño, no ejecutable aún), Matriz de comunicaciones, Perfiles Compose y responsabilidades, Topologías y zonas, V03 · Infraestructura, redes y despliegue

### Community 81 - "V05 · Inteligencia artificial local y sistema multiagente"
Cohesion: 0.25
Nodes (7): Agent Builder, Catálogo de agentes y permisos, Evaluación y promoción, Model Gateway y router, Operación degradada, RAG y CTI, V05 · Inteligencia artificial local y sistema multiagente

### Community 82 - "FRONTEND_API_CONTRACT.md"
Cohesion: 0.25
Nodes (5): F01-C · Aceptación del frontend operacional, Resultado final de la revisión a 320 px, Resultado local del 14 de diciembre de 2026, Veredicto F01-C, F01-C · Informe del frontend operacional

### Community 83 - "Contrato verificado para la interfaz futura"
Cohesion: 0.25
Nodes (8): Consultas protegidas, Contrato verificado para la interfaz futura, Errores, Ingesta de servicio a servicio, Lecturas y cambios administrativos, No disponible en F01-B, Operaciones administrativas disponibles, Sesión e identidad

### Community 84 - "Informe de implementación F01-A.2"
Cohesion: 0.25
Nodes (8): Componentes preservados y dependencias, Evidencias de pruebas, Informe de implementación F01-A.2, Infraestructura y consumo, Inventario de archivos de este bloque, Reproducción y límites pendientes, Resultado funcional, Rutas

### Community 85 - "with"
Cohesion: 0.25
Nodes (8): with, fetch-depth, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 86 - "Runbook F01-A.4 · PostgreSQL y secretos por proceso"
Cohesion: 0.25
Nodes (8): API, worker y CLI, Detener conservando datos, Escaneo de candidatos, Instalación y endurecimiento, Pruebas reproducibles, Revalidar una instalación ya endurecida, Rotación y recuperación, Runbook F01-A.4 · PostgreSQL y secretos por proceso

### Community 87 - "Runbook F01-B · Ingesta y worker"
Cohesion: 0.25
Nodes (8): Dependencias, Diagnóstico y detención, Enviar y consultar evento, Migración, Pruebas reproducibles, Runbook F01-B · Ingesta y worker, Servicio y fuente, Worker

### Community 89 - "V02 · Arquitectura 4+1 y C4"
Cohesion: 0.29
Nodes (7): ADR iniciales, V02 · Arquitectura 4+1 y C4, Vista de desarrollo, Vista de escenarios (+1), Vista de procesos, Vista física, Vista lógica

### Community 90 - "V05 · Inteligencia artificial local y sistema multiagente"
Cohesion: 0.29
Nodes (7): Agent Builder, Catálogo de agentes y permisos, Evaluación y promoción, Model Gateway y router, Operación degradada, RAG y CTI, V05 · Inteligencia artificial local y sistema multiagente

### Community 91 - "V03 · Infraestructura, redes y despliegue"
Cohesion: 0.29
Nodes (7): Evolución a K3s/Kubernetes, Firewall e IDS/IPS, Instalación (runbook de diseño, no ejecutable aún), Matriz de comunicaciones, Perfiles Compose y responsabilidades, Topologías y zonas, V03 · Infraestructura, redes y despliegue

### Community 92 - "V06 · Arquitectura de eventos, ingesta y correlación"
Cohesion: 0.29
Nodes (6): Correlación y severidad, Entrega y control de carga, Fallos y retención, Flujo transaccional, Sobre de eventos canónico, V06 · Arquitectura de eventos, ingesta y correlación

### Community 93 - "V11 · Escalabilidad, dimensionamiento y migraciones"
Cohesion: 0.29
Nodes (6): Capacity Planner y autoscaling, Fórmulas reproducibles, Migración por etapas, Requisitos oficiales vs hipótesis AutoSOC, Ruta real de crecimiento, V11 · Escalabilidad, dimensionamiento y migraciones

### Community 94 - "Validación de CI F01"
Cohesion: 0.29
Nodes (7): Candidato PostgreSQL endurecido y pipeline, Revalidación de Keycloak en CI, Revalidación de remediación del 7 de diciembre de 2026, Revalidación integral local del 7 de diciembre de 2026, Revalidación local del 7 de diciembre de 2026, Revisión del workflow y accesibilidad, 14 de diciembre de 2026, Validación de CI F01

### Community 95 - "3. Contexto actual del proyecto"
Cohesion: 0.29
Nodes (7): 3. Contexto actual del proyecto, Estado de Git, Estado de infraestructura, F00, F01-A, F01-B, Pendientes conocidos

### Community 96 - "i18n.ts"
Cohesion: 0.33
Nodes (5): react-i18next@15.7.3, en, es, i18next, react-i18next

### Community 97 - "openapi.generated.ts"
Cohesion: 0.33
Nodes (5): components, $defs, operations, paths, webhooks

### Community 98 - "ADR-017 · Propiedad, credenciales y mínimo privilegio PostgreSQL"
Cohesion: 0.33
Nodes (6): ADR-017 · Propiedad, credenciales y mínimo privilegio PostgreSQL, Auditoría y transacciones, Conexiones y secretos, Decisión, Límites, Resolución de nombres y defaults

### Community 99 - "event-envelope.schema.json"
Cohesion: 0.33
Nodes (5): additionalProperties, allOf, required, $schema, type

### Community 100 - "evidence_refs"
Cohesion: 0.33
Nodes (6): items, maxItems, type, format, type, evidence_refs

### Community 101 - "V11 · Escalabilidad, dimensionamiento y migraciones"
Cohesion: 0.33
Nodes (6): Capacity Planner y autoscaling, Fórmulas reproducibles, Migración por etapas, Requisitos oficiales vs hipótesis AutoSOC, Ruta real de crecimiento, V11 · Escalabilidad, dimensionamiento y migraciones

### Community 102 - "V06 · Arquitectura de eventos, ingesta y correlación"
Cohesion: 0.33
Nodes (6): Correlación y severidad, Entrega y control de carga, Fallos y retención, Flujo transaccional, Sobre de eventos canónico, V06 · Arquitectura de eventos, ingesta y correlación

### Community 103 - "V01 · Especificación de requisitos y casos de uso"
Cohesion: 0.33
Nodes (5): Aceptación del MVP, Actores y reglas transversales, Casos de uso iniciales, Convenciones, V01 · Especificación de requisitos y casos de uso

### Community 104 - "AutoSOC · Informe de cierre técnico F00"
Cohesion: 0.33
Nodes (6): AutoSOC · Informe de cierre técnico F00, Decisiones, DSS y aceptación, Estado inicial y trabajo realizado, Hardware, versiones y pruebas, Inventario entregado, Rendimiento, incidencias y riesgos

### Community 105 - "Protección de auditoría · F01-A.4"
Cohesion: 0.33
Nodes (6): Atomicidad y persistencia, Controles, Evidencia de rechazo, Límites, Protección de auditoría · F01-A.4, Revalidación actual

### Community 106 - "Permisos PostgreSQL · F01-A.4"
Cohesion: 0.33
Nodes (6): Antes, Después, Permisos PostgreSQL · F01-A.4, Recuperación, autenticación y límites, Revalidación actual, Verificación real

### Community 107 - "component"
Cohesion: 0.33
Nodes (6): bom-ref, name, properties, purl, type, component

### Community 108 - "F01-D · Aceptación DevSecOps"
Cohesion: 0.33
Nodes (6): Addendum de remediación · 7 de diciembre de 2026, Estado tras la revalidación de imágenes, F01-D · Aceptación DevSecOps, Resultado final de la revisión a 320 px, Resultado local del 14 de diciembre de 2026, Veredicto F01-D

### Community 109 - "Ejecución integral de F01"
Cohesion: 0.33
Nodes (6): Ejecución integral de F01, Reanudación del 14 de diciembre de 2026, Remediación aprobada · línea base `fc236d7`, Remediación de F01 · seguimiento, Resultado final de la revisión a 320 px, Resultado local del 14 de diciembre de 2026

### Community 110 - "frontend"
Cohesion: 0.33
Nodes (6): run, defaults, runs-on, timeout-minutes, frontend, working-directory

### Community 111 - "Runbook F01-A.3 · RBAC y recursos"
Cohesion: 0.33
Nodes (6): Detener, Git y publicación posterior, Preparar y ejecutar, Revocación y auditoría, Runbook F01-A.3 · RBAC y recursos, Usar las rutas

### Community 112 - "OIDC de laboratorio para F01-A.1"
Cohesion: 0.33
Nodes (6): Ensayo real, F01-A.2 · Sesiones e identidad interna, F01-A.3 · Autorización, OIDC de laboratorio para F01-A.1, Preparación, Pruebas y configuración

### Community 113 - "Runbook F01-A.2 · Identidad y sesiones"
Cohesion: 0.33
Nodes (6): API HTTPS de laboratorio, Bootstrap y aprovisionamiento local, Detener conservando datos, Preparación y validación reproducible, Revocación, desactivación y recuperación, Runbook F01-A.2 · Identidad y sesiones

### Community 114 - "ADR-014 · OIDC de referencia para F01-A.1"
Cohesion: 0.40
Nodes (4): ADR-014 · OIDC de referencia para F01-A.1, Consecuencias, Contexto, Decisión

### Community 115 - "V01 · Especificación de requisitos y casos de uso"
Cohesion: 0.40
Nodes (5): Aceptación del MVP, Actores y reglas transversales, Casos de uso iniciales, Convenciones, V01 · Especificación de requisitos y casos de uso

### Community 116 - "V07 · Gestión de incidentes, SOAR, firewall y notificaciones"
Cohesion: 0.40
Nodes (5): Autonomía, Máquina de estados de incidentes, Notificaciones, Playbooks y política de ejecución, V07 · Gestión de incidentes, SOAR, firewall y notificaciones

### Community 117 - "V12 · Operación, observabilidad y recuperación"
Cohesion: 0.40
Nodes (5): Backups y recuperación, Matriz de fallos y runbooks, Modelo operativo mínimo, Observabilidad, V12 · Operación, observabilidad y recuperación

### Community 118 - "V10 · Seguridad, privacidad y gobernanza"
Cohesion: 0.40
Nodes (5): Identidad y controles de aplicación, Modelo de amenazas STRIDE, Privacidad y cumplimiento, Seguridad IA, V10 · Seguridad, privacidad y gobernanza

### Community 119 - "V04 · Activos, agentes de endpoints y Wazuh"
Cohesion: 0.40
Nodes (4): Alta y reconciliación, Cobertura y fuentes, Integración con Wazuh, V04 · Activos, agentes de endpoints y Wazuh

### Community 120 - "Integración real OIDC · F01-A.1"
Cohesion: 0.40
Nodes (5): Integración real OIDC · F01-A.1, Pruebas automatizadas y recursos, Reproducción y limitaciones, Resultados reales, Revisión de entrega

### Community 121 - "35. Regresión integral de F01"
Cohesion: 0.40
Nodes (5): 35. Regresión integral de F01, Backend operacional, DevSecOps, Frontend, Fundación de seguridad

### Community 123 - "required-gate"
Cohesion: 0.40
Nodes (5): required-gate, if, needs, permissions, runs-on

### Community 124 - "Reproducción de seguridad F01-A.5"
Cohesion: 0.40
Nodes (5): Analizadores, Preparación, Recuperación y cierre, Reproducción de seguridad F01-A.5, Validación

### Community 127 - "V04 · Activos, agentes de endpoints y Wazuh"
Cohesion: 0.50
Nodes (4): Alta y reconciliación, Cobertura y fuentes, Integración con Wazuh, V04 · Activos, agentes de endpoints y Wazuh

### Community 128 - "V09 · UX/UI empresarial"
Cohesion: 0.50
Nodes (4): Catálogo de pantallas, Diseño y navegación, V09 · UX/UI empresarial, Wireframes textuales

### Community 129 - "V15 · Factibilidad económica, selección tecnológica y sostenibilidad"
Cohesion: 0.50
Nodes (4): Costo total de propiedad, Licencia y sostenibilidad, Stack y criterios, V15 · Factibilidad económica, selección tecnológica y sostenibilidad

### Community 130 - "14. Navegación y layout"
Cohesion: 0.50
Nodes (4): 14. Navegación y layout, Administración, Barra superior, Operaciones

### Community 131 - "28. Recuperación de herramientas pendientes"
Cohesion: 0.50
Nodes (4): 28. Recuperación de herramientas pendientes, Frontend, Ruff, uv

### Community 132 - "42. Veredicto integral"
Cohesion: 0.50
Nodes (4): 42. Veredicto integral, CONDITIONAL GO, GO, NO-GO

### Community 133 - "causation_id"
Cohesion: 0.67
Nodes (3): format, type, causation_id

### Community 134 - "correlation_id"
Cohesion: 0.67
Nodes (3): format, type, correlation_id

### Community 135 - "event_id"
Cohesion: 0.67
Nodes (3): format, type, event_id

### Community 136 - "occurred_at"
Cohesion: 0.67
Nodes (3): format, type, occurred_at

### Community 137 - "organization_id"
Cohesion: 0.67
Nodes (3): format, type, organization_id

### Community 140 - "F01 · Aceptación integral"
Cohesion: 0.67
Nodes (3): F01 · Aceptación integral, Remediación de F01 · seguimiento, Revalidación sobre `fc236d7`

## Knowledge Gaps
- **1 isolated node(s):** `autosoc-core`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1007 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `V08 · Modelo de datos, APIs y extensibilidad` connect `domain/contracts.py` to `AutoSOC_DSS_v0.1.0.md`?**
  _High betweenness centrality (0.072) - this node is a cross-community bridge._
- **What connects `autosoc-core` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `models.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0597778169634985 - nodes in this community are weakly interconnected._
- **Should `routes.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10202020202020202 - nodes in this community are weakly interconnected._
- **Should `resource_routes.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08478513356562137 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.07200929152148665 - nodes in this community are weakly interconnected._
- **Should `AutoSOC — F01: Finalización integral de la fundación de ingeniería` be split into smaller, more focused modules?**
  _Cohesion score 0.047619047619047616 - nodes in this community are weakly interconnected._