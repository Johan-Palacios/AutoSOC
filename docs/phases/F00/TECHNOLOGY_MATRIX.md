# Selección tecnológica de F00

Consulta y mediciones del 28 de noviembre de 2026. Se prefieren ramas mantenidas con compatibilidad verificable. Las versiones candidatas se volverán a fijar por digest o lockfile en su fase. El PoC fija sus artefactos probados. Grafana y Gitleaks quedan a nivel de rama hasta verificar el parche de la imagen y sus permisos en CI.

| Tecnología | Versión o rama | Estado en F00 | Alternativa | Fuente oficial |
| --- | --- | --- | --- | --- |
| Ubuntu Server | 24.04.5 LTS | WSL verificado, Linux nativo candidato | Debian estable | [Documentación](https://documentation.ubuntu.com/release-notes/24.04/) |
| Docker Engine | 29.9.2 | Backend Desktop verificado, Engine nativo candidato | Podman | [Documentación](https://docs.docker.com/engine/release-notes/29/) |
| Docker Compose | 5.6.1 | Verificado | Manifiestos manuales para diagnóstico | [Documentación](https://github.com/docker/compose/releases) |
| Wazuh | 4.14.11 | Single-node experimental | Osquery y OpenSearch con mayor integración propia | [Documentación](https://documentation.wazuh.com/current/deployment-options/docker/wazuh-container.html) |
| PostgreSQL | 17.12 | Ejecutado y verificado | MariaDB con cambios de cola | [Documentación](https://www.postgresql.org/support/versioning/) |
| Python | 3.12 con parches Ubuntu | PoC en 3.12.3 y 3.14.3 auxiliar | Python 3.14 con suite de compatibilidad | [Documentación](https://devguide.python.org/versions/) |
| FastAPI | 0.165.0 | Candidato F01 | Starlette directo | [Documentación](https://fastapi.tiangolo.com/release-notes/) |
| React | 19.3 | Candidato F01 | Preact | [Documentación](https://react.dev/versions) |
| TypeScript | 6.0 estable | Candidato F01 | JavaScript con comprobación de tipos | [Documentación](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/) |
| Ollama | 0.40.4 ejecutado, 0.40.19 candidato de actualización | Contenedor CPU verificado | llama.cpp o vLLM en nodo dedicado | [Documentación](https://github.com/ollama/ollama/releases) |
| Modelos locales | Qwen3 1.7B, 4B Instruct 2507, 8B Q4_K_M | 4B ejecutado. Ver informe de benchmark por artefacto | Gemma 4 o Mistral 7B Instruct v0.3 | [Documentación](https://ollama.com/library/qwen3/tags) |
| OPNsense | 26.7.10 CE | Candidato F09 | Firewall existente o pfSense CE bajo revisión | [Documentación](https://docs.opnsense.org/releases/CE_26.7.html) |
| Suricata | 8.0.8 estable | Candidato F09 | Zeek para metadatos y análisis | [Documentación](https://suricata.io/download/) |
| Telegram Bot API | 10.5 administrada | Simulador probado, envío real pendiente | Correo interno o aviso en dashboard | [Documentación](https://core.telegram.org/bots/api) |
| pgvector | 0.8.7 | Candidato F10 | Qdrant separado | [Documentación](https://github.com/pgvector/pgvector/blob/master/CHANGELOG.md) |
| Valkey | 9.0.8 | Candidato opcional | PostgreSQL o JetStream | [Documentación](https://valkey.io/download/9.0/) |
| NATS JetStream | 2.15.3 | Candidato F14 | Cola PostgreSQL en Lite | [Documentación](https://github.com/nats-io/nats-server/releases) |
| Prometheus | 3.13.5 LTS | Candidato producción | Métricas locales de Lite | [Documentación](https://prometheus.io/download/) |
| Grafana | 13.x OSS | Candidato producción | Dashboard propio y Prometheus UI | [Documentación](https://grafana.com/grafana/download) |
| Keycloak | 26.8.1 | Candidato OIDC para F01 | IdP OIDC empresarial existente | [Documentación](https://www.keycloak.org/downloads.html) |
| Trivy | 0.76.0 | Candidato CI F01 | Grype con base local | [Documentación](https://github.com/aquasecurity/trivy/blob/main/CHANGELOG.md) |
| Gitleaks | 8.x estable | Candidato CI F01 | Detect Secrets | [Documentación](https://github.com/gitleaks/gitleaks/releases) |
