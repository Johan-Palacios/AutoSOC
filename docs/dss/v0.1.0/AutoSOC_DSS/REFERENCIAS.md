# Fuentes y validación documental
Consulta: 26 de noviembre de 2026. Las fuentes R01–R12 y R14–R17 se consultaron para esta línea base; otras se identifican como referencia para validación. Verificar vigencia antes de fijar dependencias. Los requisitos y estimaciones son decisiones de diseño, no afirmaciones de los proveedores.

- R01 Wazuh Quickstart: https://documentation.wazuh.com/current/quickstart.html — requisitos y licencia por componentes.
- R02 Wazuh Docker: https://documentation.wazuh.com/current/deployment-options/docker/wazuh-container.html — single/multi-node, versiones candidatas, limitaciones agente contenedor.
- R03 Wazuh Architecture: https://documentation.wazuh.com/current/getting-started/architecture.html — comunicación, componentes, puertos.
- R04 Wazuh Integrator y enrollment: https://documentation.wazuh.com/current/user-manual/manager/integration-with-external-apis.html y https://documentation.wazuh.com/current/user-manual/agent/agent-enrollment/enrollment-methods/via-manager-API/index.html — JSON alertas y alta soportada.
- R05 Ollama Docker, Structured Outputs y FAQ: https://docs.ollama.com/docker ; https://docs.ollama.com/capabilities/structured-outputs ; https://docs.ollama.com/faq — CPU/GPU, contexto y esquema.
- R06 Qwen3-4B model card: https://huggingface.co/Qwen/Qwen3-4B/tree/main — licencia original Apache-2.0.
- R07 OPNsense: https://docs.opnsense.org/ ; https://docs.opnsense.org/manual/ips.html ; https://docs.opnsense.org/development/api/core/firewall.html — FreeBSD, Suricata y alcance API.
- R08 Docker packet filtering: https://docs.docker.com/engine/network/packet-filtering-firewalls/ y https://docs.docker.com/compose/how-tos/networking/ — filtrado y redes.
- R09 NATS JetStream: https://docs.nats.io/concepts/jetstream — persistencia y entrega al menos una vez.
- R10 NIST SP 800-61r3: https://csrc.nist.gov/pubs/sp/800/61/r3/final — respuesta ante incidentes como perfil CSF 2.0, abril 2025.
- R11 Telegram Bot API: https://core.telegram.org/bots/api y https://core.telegram.org/bots/faq — métodos HTTPS, polling, offsets y límites.
- R12 OWASP LLM 2025: https://genai.owasp.org/resource/owasp-top-10-for-llm-applications-2025/ — riesgos de IA.
- R13 NIST AI RMF: https://www.nist.gov/itl/ai-risk-management-framework — referencia a verificar en revisión de gobernanza.
- R14 CIS Controls v8.1: https://www.cisecurity.org/controls/v8-1 — controles.
- R15 ISO/IEC 27001:2022 y 27002:2022: https://www.iso.org/standard/27001 ; https://www.iso.org/standard/75652.html — alcance de estándares, revisar texto normativo autorizado.
- R16 OWASP ASVS: https://owasp.org/projects/ASVS — 5.0.0 estable según consulta.
- R17 OWASP API Top 10 2023: https://api-security.owasp.org/editions/2023/en/0x00-header/.
- R18 MITRE ATT&CK https://attack.mitre.org/ ; D3FEND https://d3fend.mitre.org/ ; CISA KEV https://www.cisa.gov/known-exploited-vulnerabilities-catalog ; EPSS https://www.first.org/epss/ — fuentes candidatas, fijar versiones/licencias en F10.
- R19 OASIS STIX/TAXII https://www.oasis-open.org/ ; OCSF https://schema.ocsf.io/ ; OpenAPI https://spec.openapis.org/ — referencias para evaluación de contratos.

Pendientes F00/F01: fijar y verificar licencias exactas de imágenes/dependencias y modelos; matriz de versiones y OS; puertos/configuración de cada variante; pruebas Wazuh/Indexer/IdP/PG/Ollama y consumo real; validación legal por jurisdicción; precios reales y tipo de cambio si se cotiza. No se ejecutó despliegue ni benchmark, y ninguna certificación se afirma.
