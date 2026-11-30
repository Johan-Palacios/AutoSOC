# V10 · Seguridad, privacidad y gobernanza
Versión 0.1.0 · Diseño propuesto · V02/V03/V05/V07

## Modelo de amenazas STRIDE
Activos: credenciales, claves de agentes, telemetría, evidencias, modelos/prompts, políticas, casos, redes empresariales, respaldos. Actores: externo, dispositivo comprometido, empleado malicioso, proveedor comprometido, operador equivocado, documento/registro adversarial. Límites de confianza: endpoint→colector, Internet→VPN/proxy, UI→API, API→DB/indexador, datos→LLM, IA→policy engine, ejecutor→firewall, sistema→Telegram, nodo→sede, backup→almacén externo. Supuesto: compromiso root del único host puede comprometer toda instancia; no prometer aislamiento contra ese actor. Separar credenciales/ejecutor y backups en perfiles que lo permitan.

| Riesgo | STRIDE | Prob./impacto inicial (1–5) | Controles y prueba | Residual propuesto / dueño |
|---|---|---|---|---|
| R01 suplantación de endpoint | S | 3/4 | alta única, claves por agente, revocación, prueba replay | 2/3 TI |
| R02 modificación de logs/evidencia | T/R | 3/5 | hash, UTC, copia cifrada, audit externo, prueba alteración | 2/4 seguridad |
| R03 credencial admin robada | S/E | 4/5 | OIDC/MFA, sesiones, mínimo privilegio, rotación | 2/5 TI |
| R04 acceso a otro objeto/tenant | I/E | 3/5 | pertenencia, FK scope, RLS, test IDOR/cross-tenant | 1/5 dev; bloqueante |
| R05 prompt injection indirecta | T/E | 4/5 | datos no confiables, herramientas tipadas, policy gate, test adversarial | 2/4 IA |
| R06 exfiltración por LLM/bot | I | 3/5 | egress deny, RAG ACL, sanitización, prueba tráfico | 2/4 seguridad |
| R07 saturación EPS/inferencia | D | 4/4 | límites, reservas críticos, spool, alertas, prueba carga | 3/3 SRE |
| R08 acción firewall errónea | T/D | 3/5 | dry-run, approval hash, protected list, TTL/rollback | 1/5 red; bloqueante |
| R09 cadena de suministro | T/E | 3/5 | digest, SBOM, análisis, firmas, actualización staging | 2/4 devsecops |
| R10 abuso de plugin | E/I | 3/5 | proceso aislado, permisos mínimos, review, kill switch | 2/4 devsecops |
| R11 pérdida host/disco | D/T | 3/5 | backup externo cifrado, UPS, restore probado | 2/4 TI |
| R12 abuso interno/audit borrado | R/T | 3/4 | append-only, export independiente, separación funciones | 2/4 auditor |
| R13 API SSRF/inyección | E/I | 3/5 | destinos allowlist, consultas parametrizadas, validar DNS/redirecciones | 1/4 dev |
| R14 contaminación RAG/modelo | T/I | 3/4 | fuente aprobada, hash, revisión, evaluación, rollback | 2/3 IA |
| R15 filtración por backups | I | 3/5 | cifrado, claves separadas, ACL, prueba restore | 1/4 TI |

Estimaciones cualitativas, no medición; riesgo residual ≥15 en producto probabilidad×impacto bloquea producción salvo mitigación y aceptación formal, y cualquier bypass de autorización/cross-tenant bloquea aunque puntúe bajo. Registrar fecha, responsable, evidencia, mitigación y aceptación. Riesgos revisados por fase y ante incidentes.

## Identidad y controles de aplicación
OIDC con Keycloak o IdP existente, MFA admin/aprobador, sesión corta configurable, revocar al baja, cuenta break-glass offline sellada y auditoría posterior. Roles: Admin configura; Operador investiga/crea caso; Seguridad publica políticas/agentes; Aprobador autoriza acción, no la propone en casos críticos; Auditor lectura y export; Ejecutivo agregados. Cuentas servicio: ingest:write, evidence:read, model:infer, notification:send, executor:action, enrollment limitado. No compartir credenciales. Si una microempresa solo tiene una persona, N0–N2 default; N3 alto impacto requiere segundo responsable o soporte externo según política. RBAC+atributos de org, sede, clasificación y activo. TLS, mTLS para inter-nodo/collector, cifrado de discos/backups, secretos fuera de env/log y rotación; claves de backup custodiadas separadamente. CORS origen exacto, CSP, output escaping (logs son texto no HTML), CSRF cookie, validation schema, consultas parametrizadas, límites upload, parser sandbox, prevención SSRF (hosts allowlist, bloquear loopback/metadata salvo destinos expresamente registrados), rate limit, timeout. Auditoría de actor, permiso, destino, resultado y correlation_id; redacción. Export diario con hash/almacén externo; PG append-only lógico no equivale a inmutabilidad frente a DBA.

## Seguridad IA
Toda telemetría, IOC, documentos y respuestas de herramientas son datos adversariales. El prompt delimita roles, pero no es frontera de seguridad. Retrieval filtra ACL antes de recuperar, minimiza y redacciona datos; modelo sin acceso directo a DB, shell, socket Docker, egress arbitrario, claves, firewall o eliminación. Herramientas de lectura por catálogo, argumentos schema y límites, executor aparte. Validar JSON y semántica: evidencias existentes y autorizadas, cita a fuente, tipo de acción catálogo, no aceptar texto como comando. Rechazo por defecto y auditoría. Contexto aislado por tarea/org, no compartir cache de conversaciones. Modelos y embeddings verificados por digest/origen, no ejecutar código remoto del modelo sin revisión. Budget por tarea/org, timeout y límite de delegación. Evaluación adversarial con registros que soliciten exfiltración, cambio de política, falsos hechos, delegación infinita y herramientas prohibidas; comprobar ninguna acción real. Validar contra OWASP LLM 2025 [R12] y NIST AI RMF [R13]; no afirmar inmunidad. 

## Privacidad y cumplimiento
Minimizar campos de logs; no capturar contraseñas, contenido de comunicaciones o datos laborales innecesarios. Clasificar público/interno/confidencial/restringido; acceso por finalidad, conservación por política y legal hold. El responsable de datos define base legal, avisos de monitorización a empleados, transferencias y derechos de acceso/eliminación por jurisdicción. Telegram transmite datos a tercero: opt-in organizacional y resumen mínimo, no credenciales ni payload. Modelos cloud deshabilitados, actualización de feeds sin enviar indicadores privados. Registrar accesos a evidencia, exportaciones, borrado y retención. Revisar legislación de cada país antes de operación; no hay marco latinoamericano único. No es asesoría legal.

| Marco de referencia | Correspondencia de diseño | Evidencia prevista |
|---|---|---|
| NIST CSF 2.0 Govern/Identify | roles, riesgos, inventario, TCO | ADR, matriz riesgo, activos |
| Protect/Detect | RBAC, segmentación, Wazuh | pruebas acceso y detecciones |
| Respond/Recover + SP 800-61r3 | incidentes, aprobaciones, recuperación | timeline, runbooks, restore |
| CIS Controls v8.1 | activos, cuentas, logs, vulnerabilidades, recuperación | inventario, audit, escaneo, backup |
| ISO/IEC 27001:2022 y 27002:2022 | controles de acceso, incidentes, logging, proveedores | registro de controles y evidencia |
| OWASP ASVS 5.0.0 / API 2023 | pruebas auth, BOLA, SSRF, rate limit | resultados seguridad API |
| OWASP LLM 2025 / AI RMF | gobernanza de modelos, inyección, agency, consumo | evaluaciones y límites |
| MITRE ATT&CK / D3FEND | técnicas y contramedidas | mapeos fuente/version, no cobertura automática |
| STIX/TAXII | intercambio CTI futuro | contrato adaptador, prueba de interoperabilidad |

Correspondencias temáticas, no auditoría de conformidad; revisar texto normativo y salvaguardas exactas con responsable competente. Versiones verificadas en R10/R12/R14–R17; otros estándares se fijarán al incorporar adaptadores.
