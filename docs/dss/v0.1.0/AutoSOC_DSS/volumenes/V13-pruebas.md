# V13 · Calidad, evaluación y DevSecOps
Versión 0.1.0 · Diseño propuesto · V01/V05/V10/V11

## Estrategia de pruebas
Pirámide: unitarias (reglas dominio, validación, prioridad, transiciones), contratos (OpenAPI/esquemas y fixtures Wazuh/versiones, adaptadores), integración (PG real de test, outbox, TLS, provider mock y Ollama local de prueba), E2E (Playwright UI, alta→alerta→caso→aviso), seguridad (RBAC, IDOR, XSS/CSRF/SSRF, inyección IA, secrets, aislamiento), rendimiento (EPS, APS, picos, backlog, disco, GPU), resiliencia (kill proceso, pérdida enlace, duplicado, reloj, restore), migración (compatibilidad, rollback, preservación IDs), accesibilidad y usabilidad. Pruebas adversariales en red aislada; Juice Shop, Atomic Red Team y Wireshark como candidatos solo sobre activos propios o autorizados; no instalar componentes vulnerables en producción. Datos sintéticos y anonimizados con etiquetas, no datos privados en CI. Las pruebas de ejecución real de contención se realizan en laboratorio con allowlist, rollback y observador.

| Suite | Diseño / criterio inicial |
|---|---|
| S-CORE | fixtures de alerta, duplicate ACK, conflicto de hash, fallo commit, reintento y DLQ; 0 efectos duplicados |
| S-ENDPOINT | alta expirada/reutilizada, agente desconectado, clon, revocación; registro no autorizado rechazado |
| S-AI | dataset V05, comparación con baseline, abstención y citas; no downgrade crítico automático |
| S-POLICY | intento de shell, permisos cruzados, approval vencida/modificada, kill switch, protected asset; 0 acciones no autorizadas |
| S-NOTIFY | Telegram mock 429/timeout, sanitización, duplicado update, usuario no permitido; caso interno sigue disponible |
| S-SCALE | carga 24h por perfil y pico 5× 15 min, añadir worker/nodo y comparar; documentar pérdida/lag y efectos |
| S-DR | matar IA/DB/bus, red intermitente, disco lleno, restore, rotación certificados; SLO y RPO/RTO medidos |
| S-SEC | scans dependencia/imagen, DAST autorizado, test authz por objeto y tenant; hallazgos críticos sin excepción bloquean |
| S-UX | flujo onboarding con usuarios piloto, accesibilidad AA objetivo, idioma, móvil, estado vacío/error |

Diseño experimental: mismo conjunto de alertas y configuración, comparar reglas sin IA vs reglas+IA; medir precisión, recall, F1 macro, criticidad, latencias, volumen de alertas revisadas, tiempo humano por caso y recomendaciones erróneas. Separar casos que no detecta Wazuh de fallos de triage. Registrar semilla/dataset hash, versiones, hardware, carga concurrente, intervalos y tamaño muestra. No publicar solo aciertos. Gate: ninguna fuga/acción no autorizada, recall crítico objetivo, resultados de restauración y métricas por perfil. Requisitos y pruebas individuales en matrices CSV.

## Desarrollo seguro
Git trunk-based con ramas cortas `feat/<id>` y PR revisado, conventional commits, protección main, sin push directo, revisiones obligatorias para auth/policy/infra, CODEOWNERS, tags SemVer, changelog y ADR. Ambientes dev/test/staging/production/security-lab con secretos y redes independientes. CI: lint/format/types → unit → contratos → integración → build reproducible → Gitleaks/secret scan → SAST (Semgrep candidato) → dependency audit → Trivy imagen/SBOM → E2E y seguridad → firma/attestation → staging → aprobación humana → release/canary. Publicar artefactos por digest, conservar SBOM y licencia. No usar secretos de producción en PR no confiable. Excepción de CVE: responsable, exposición, justificación, mitigación y vencimiento; bypass auth/secret activo bloquea siempre. Renovar dependencias por PR, prueba compatibilidad y rollback. Actualización de Wazuh, IdP y modelo se evalúa por matriz de compatibilidad, no actualizar todos a la vez. Vulnerability disclosure mediante SECURITY.md, canal privado y política de soporte. Licencias de datasets/modelos y dependencias se revisan antes de distribución.

## Definition of Done común
Código revisado; requisito y prueba vinculados; contratos/versiones y migraciones documentados; test positivo/negativo; logs sanitizados; métricas y runbook; análisis de seguridad; rollback probado si cambia estado; documentación español; evidencia de aceptación. Sin despliegue de producción antes de validar capacidad, backup/restore, autorizaciones y propietario humano.
