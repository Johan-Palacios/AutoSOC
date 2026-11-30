# Licencias y redistribución

Consulta del 28 de noviembre de 2026. Esta matriz identifica las licencias upstream y las condiciones que se deben contrastar para cada digest. Las imágenes incluyen capas con licencias adicionales. Registrar SBOM, avisos, fuentes aplicables y evidencia de licencia antes de distribuir. El PoC utiliza los pesos como descarga separada. [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) · [Qwen3 8B](https://huggingface.co/Qwen/Qwen3-8B) · [Gemma](https://ai.google.dev/gemma/terms) · [Mistral 7B Instruct v0.3](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3)

| Tecnología | Licencia o condición comercial | Redistribución y revisión | Fuente oficial |
| --- | --- | --- | --- |
| Ubuntu Server | Licencias por paquete | Distribución comercial posible con obligaciones por paquete y política de marcas | [Licencia y términos](https://ubuntu.com/legal/intellectual-property-policy) |
| Docker Engine | Apache-2.0 en Moby. Docker Desktop tiene términos propios | Conservar LICENSE y avisos por componente. Revisar elegibilidad comercial de Desktop por separado | [Licencia y términos](https://docs.docker.com/subscription-billing/desktop-license/) |
| Docker Compose | Apache-2.0 | Permite uso comercial y distribución con avisos y condiciones | [Licencia y términos](https://github.com/docker/compose/blob/main/LICENSE) |
| Wazuh | GPL-2.0/Apache-2.0 según componente | Uso comercial. Cumplir fuentes y avisos de cada artefacto cuando se distribuya | [Licencia y términos](https://wazuh.com/about/) |
| PostgreSQL | PostgreSQL License | Conservar aviso y texto al redistribuir | [Licencia y términos](https://www.postgresql.org/about/licence/) |
| Python | PSF License y avisos por componente | Conservar licencia y avisos. Revisar binarios y paquetes redistribuidos | [Licencia y términos](https://docs.python.org/3/license.html) |
| FastAPI | MIT | Conservar licencia y aviso | [Licencia y términos](https://github.com/fastapi/fastapi/blob/master/LICENSE) |
| React | MIT | Conservar licencia y aviso | [Licencia y términos](https://github.com/facebook/react/blob/main/LICENSE) |
| TypeScript | Apache-2.0 | Conservar licencia y avisos aplicables | [Licencia y términos](https://github.com/microsoft/TypeScript/blob/main/LICENSE.txt) |
| Ollama | MIT del runtime | Conservar avisos del runtime. Verificar licencias de cada peso y terceros | [Licencia y términos](https://github.com/ollama/ollama/blob/main/LICENSE) |
| Modelos locales | Pesos Qwen Apache-2.0. Otros por artefacto | Verificar notice y licencia del GGUF exacto. No incluir pesos en entregables por defecto | [Licencia y términos](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) |
| OPNsense | BSD-2-Clause en núcleo | Complementos, reglas y ediciones con términos propios | [Licencia y términos](https://github.com/opnsense/core/blob/master/LICENSE) |
| Suricata | GPL-2.0 del código | Fuente aplicable al distribuir y términos de rulesets por separado | [Licencia y términos](https://docs.suricata.io/en/latest/licenses/) |
| Telegram Bot API | Servicio propietario. Código API local con licencia propia | Sujeto a términos de servicio, revisar privacidad y avisos antes de activar | [Licencia y términos](https://telegram.org/tos/bot-developers) |
| pgvector | PostgreSQL License | Aviso y licencia al redistribuir | [Licencia y términos](https://github.com/pgvector/pgvector/blob/master/LICENSE) |
| Valkey | BSD-3-Clause | Mantener atribución y condiciones de uso del nombre | [Licencia y términos](https://github.com/valkey-io/valkey/blob/unstable/COPYING) |
| NATS JetStream | Apache-2.0 | Conservar licencia y avisos | [Licencia y términos](https://github.com/nats-io/nats-server/blob/main/LICENSE) |
| Prometheus | Apache-2.0 | Conservar licencia y avisos de módulos | [Licencia y términos](https://github.com/prometheus/prometheus/blob/main/LICENSE) |
| Grafana | AGPL-3.0 en OSS | Distribución y uso de versiones modificadas en red tienen obligaciones de fuente. Plugins y Enterprise se revisan aparte | [Licencia y términos](https://grafana.com/licensing/) |
| Keycloak | Apache-2.0 | Conservar licencia y avisos | [Licencia y términos](https://github.com/keycloak/keycloak/blob/main/LICENSE.txt) |
| Trivy | Apache-2.0 | Verificar paquetes, base de datos y avisos de distribución | [Licencia y términos](https://github.com/aquasecurity/trivy/blob/main/LICENSE) |
| Gitleaks | MIT del motor | Conservar avisos. Revisar licencia y condiciones de integraciones separadas | [Licencia y términos](https://github.com/gitleaks/gitleaks/blob/master/LICENSE) |
