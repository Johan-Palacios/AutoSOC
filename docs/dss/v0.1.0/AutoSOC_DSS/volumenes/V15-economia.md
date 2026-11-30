# V15 · Factibilidad económica, selección tecnológica y sostenibilidad
Versión 0.1.0 · Diseño propuesto · V03/V11

## Stack y criterios
Selección por costo total, licencia, capacidad, soporte, instalación y mantenimiento. El núcleo es software local de código abierto, pero no todos los servicios/modelos son open source. Etiquetas: O obligatorio en MVP, R recomendado/opcional, F futuro. Licencias indicadas son candidatas del proyecto upstream, no dictamen legal; las marcadas PV deben comprobarse en versión/artefacto exacto. Cada imagen y sus dependencias requieren SBOM y registro SPDX antes de release. No incluir servicios no justificados.

| Tecnología / estado | Licencia upstream orientativa | Motivo, costo operativo, alternativa y límites |
|---|---|---|
| Ubuntu Server / Debian O | múltiples licencias por paquete | Linux libre de cuota obligatoria; soporte opcional; mantener parches; Ubuntu 24.04 LTS candidato |
| Docker Engine + Compose O | componentes Apache-2.0 (PV) | despliegue local Linux; no exigir Docker Desktop ni asumir misma licencia; redes/volúmenes y seguridad |
| Wazuh O | GPL-2.0 y Apache-2.0 según componente [R01] | SIEM/XDR y agente; indexación RAM/disco; no escribir SIEM propio |
| PostgreSQL O | PostgreSQL License (PV) | estado/outbox ACID, backup y migración; escalar vertical primero |
| Python/FastAPI/React/TypeScript O | PSF, MIT, MIT, Apache-2.0 respectivamente (PV) | desarrollo accesible; runtime, dependencias y mantenimiento |
| OIDC/Keycloak R/O capacidad | Apache-2.0 (Keycloak, PV) | usar IdP existente si disponible; MFA, no inventar auth; RAM adicional |
| Caddy R | Apache-2.0 (PV) | proxy TLS; Nginx/Traefik alternativas; validar certificados y licencias edición |
| Ollama R | MIT motor (PV) | local CPU/GPU, esquema [R05]; modelos con licencias separadas |
| Qwen3-4B R | Apache-2.0 original [R06] | pesos descargables, cuantización verificar; benchmark antes de elegir 8B u otros |
| Gemma/Llama/Mistral F | varía por modelo; no asumir OSI | evaluar uso comercial/redistribución y restricciones; no obligación |
| llama.cpp/vLLM F | MIT/Apache-2.0 (PV) | alternativa ligera/alta concurrencia; validar GPU y API |
| OPNsense R | BSD-2-Clause núcleo (PV) | firewall FreeBSD [R07], VM/appliance, NIC y throughput; comunidad sin cuota obligatoria; plugins aparte |
| nftables R | GPL-2.0 upstream (PV) | firewall host Linux; revisar Docker; no firewall adicional obligatorio |
| Suricata R | GPL-2.0 (PV) | IDS/IPS, reglas comunitarias con términos propios, CPU/NIC; medir pérdida |
| Zeek/Coraza F | BSD-3-Clause/Apache-2.0 (PV) | metadatos/red y WAF opcionales; carga adicional |
| pgvector R/F | PostgreSQL License (PV) | RAG con menos servicio; Qdrant Apache-2.0 (PV) si escala |
| Valkey Streams F | BSD-3-Clause (PV) | alternativa a cola, no requerido en MVP; persistencia configurar |
| NATS JetStream F | Apache-2.0 (PV) | bus durable, consumidores y réplicas [R09]; no exactamente una vez global |
| LangGraph F | MIT edición open source (PV) | orquestación si complejidad justifica; DAG propio mínimo inicialmente |
| DFIR-IRIS/Shuffle F | revisar repositorio/edición exacta (PV) | integrar sin duplicar casos/ejecución; servicios adicionales |
| MISP F | AGPL-3.0 (PV) | CTI y sharing, costo de feeds y DB; fuentes locales primero |
| Telegram R | servicio propietario/API externa | notificación ordinaria, conectividad y privacidad; alternativa interna/correo |
| Prometheus/Grafana/OpenTelemetry R | Apache-2.0/AGPL-3.0/Apache-2.0 (PV) | métricas/visualización/trazas; Lite básico propio; plugins/edición varían |
| KVM/Proxmox/K3s/Kubernetes F | KVM GPL-2.0, Proxmox AGPL-3.0, K3s/K8s Apache-2.0 (PV) | virtualización y orquestación avanzada; soporte y costo humano |
| Archivos/S3 compatible R | protocolo, producto a seleccionar | evidencia local primero; evaluar licencia/HA del servidor de objetos |
| Trivy/Gitleaks/Semgrep R | Apache-2.0/MIT/licencia por componente y reglas (PV) | CI, secretos y SAST; ofertas comerciales separadas |
| Ansible R | GPL-3.0-or-later ansible-core (PV) | aprovisionamiento autorizado; colecciones por licencia |
| GitHub Actions R | servicio propietario con cuotas | CI opcional; runner local/alternativa autohospedada |
| Pytest/Playwright R | MIT/Apache-2.0 (PV) | pruebas; carga k6/Locust evaluar según licencia y entorno |

PV = pendiente verificar LICENSE/SPDX en commit/digest seleccionado y obligaciones de notices/redistribución. Las licencias no verificadas no se presentan como definitivas. Versiones exactas no se eligen por actualidad sino por compatibilidad y parches, tras PoC. Wazuh documentación Docker consultada referencia v4.14.11 [R02]; candidato, no versión fijada ni probada. Modelos y reglas no heredan licencia del runtime.

## Costo total de propiedad
TCO anual = hardware amortizado + energía + conectividad incremental + UPS/backup + soporte + horas_personal×tarifa + capacitación + licencias opcionales + reposición/reserva. Energía kWh/año = potencia promedio W/1000×24×365. Estimar potencia con medidor, no TDP nominal. Costos ilustrativos en USD, no precios de mercado actuales: tarifa eléctrica $0.20/kWh, personal $10/h (supuestos), amortización 3 años, sin impuestos. No convertir a GTQ con tipo de cambio no verificado; usar cotización Banguat del día de presupuesto y multiplicar USD por GTQ/USD. Licencia obligatoria núcleo objetivo $0, no costo total cero.

| Escenario | CAPEX supuesto | Potencia/energía anual | Horas TI/mes | Otros anuales supuestos | TCO anual aprox. |
|---|---:|---:|---:|---:|---:|
| Reusar equipo Lite | $0 | 45 W / $79 | 4 | $100 backup/UPS reserva | $659 |
| Lite nuevo/reacondicionado | $500 | 50 W / $88 | 5 | $150 | $1,005 |
| Business dedicado | $1,200 | 90 W / $158 | 8 | $250 | $1,768 |
| Business con GPU | $2,000 | 160 W / $280 | 10 | $300 | $2,447 |
| Multisede (central + 2 colectores) | $3,600 | 220 W / $385 | 16 | $600 | $4,105 |
| HA avanzada | $7,500 | 400 W / $701 | 24 | $1,000 | $7,081 |

Ejemplos sin cotizaciones; incluyen amortización (CAPEX/3), no incluyen adquisición completa en año 1, Internet existente, impuestos ni soporte profesional adicional. Primer año de caja sustituye amortización por CAPEX. El costo humano domina en pequeñas instalaciones. Si no existe persona responsable, servicio gestionado o acuerdo de soporte es costo necesario. Registrar capacidad, cobertura, horas de respuesta y riesgo residual, no prometer ahorro frente a un SOC comercial sin comparación equivalente. Medir costo por endpoint y por incidente útil, considerando EPS y retención. No escalar hardware si cuello de botella es configuración/ruido.

## Licencia y sostenibilidad
MIT: permisiva simple; Apache-2.0: permisiva con concesión de patentes y avisos; GPLv3: copyleft al distribuir obras derivadas; AGPLv3: obligaciones también para interacción remota con software modificado según condiciones. Propuesta Apache-2.0 para código propio, sujeto a revisión legal de dependencias y límites de integración; no cambia licencias de Wazuh ni modelos. Distribuir notices, SBOM, licencias y fuentes requeridas por componente; Docker no elimina obligaciones. Para empresas: documentación, instalador y edición funcional gratuitos; sostenibilidad por soporte, capacitación, integraciones y despliegue gestionado opcionales, sin bloquear parches ni controles esenciales. Comunidad con CONTRIBUTING, Code of Conduct, SECURITY, política de versiones soportadas y gobernanza de plugins. Evaluar marca AutoSOC antes de publicar; no asumir disponibilidad legal del nombre.
