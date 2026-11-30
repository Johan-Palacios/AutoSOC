# V14 · Plan de implementación F00–F18
Versión 0.1.0 · Diseño propuesto · V01/V13

Estimación para una persona con experiencia técnica, horas de trabajo efectivo orientativas, no calendario comprometido. Validar disponibilidad/hardware. Seguridad, auditoría, observabilidad y pruebas mínimas son transversales desde F01; F15/F16 profundizan, no posponen controles esenciales. Casos mínimos se adelantan a F04/F07 para cumplir MVP; F08 amplía DFIR. Cada fase requiere Definition of Done de V13, matriz de trazabilidad actualizada y demo verificable. Exclusión por fase: todo dominio que no figure en alcance y no sea dependencia de seguridad básica.

| Fase | Dependencias | Alcance, historia y entregable | Gate específico / riesgo | Horas orientativas |
|---|---|---|---|---:|
| F00 | ninguna | DSS, ADR, benchmark de hardware, matriz licencias; como mantenedor decidir MVP | revisión de alcance y PoC Wazuh/Ollama; riesgo subdimensionamiento | 30–60 |
| F01 | F00 | repo, CI, contratos, identidad/RBAC básico, pruebas; como dev reproducir build | PR gates, secrets y authz negativos | 24–48 |
| F02 | F01 | Compose, redes, volúmenes, TLS, instalador básico, backup inicial | preflight, instalación limpia y restore; sin defaults inseguros | 32–64 |
| F03 | F02 | Wazuh, agente Windows/Linux, inventario, alta | primer evento y revocación, estado desconectado | 32–64 |
| F04 | F03 | Core, inbox/outbox, correlación, caso mínimo, auditoría | duplicate/replay sin doble efecto, crítico sin IA | 48–96 |
| F05 | F04 | Model Gateway, Ollama, schema y dataset | inferencia local, timeout, validación y no nube | 32–64 |
| F06 | F05 | L1/L2/MGR, DAG, herramientas read-only | referencias válidas y límite tareas, suite adversarial | 40–80 |
| F07 | F04/F06 | dashboard básico, Telegram opcional, health y operación | E2E endpoint→caso→aviso, modo degradado y restore | 40–80 |
| F08 | F07 | incidentes avanzados, evidencias y timeline | legal hold, hash, transición válida | 32–64 |
| F09 | F03/F07 | firewall existente/OPNsense read-only, Suricata | recibir alerta y mostrar visibilidad sin afectar tráfico | 32–64 |
| F10 | F05/F08 | RAG/CTI, vulnerabilidades y roles expertos | citas, ACL y fuentes fechadas, pruebas poisoning | 48–96 |
| F11 | F08/F09/V10 controles | playbooks, approval, executor y rollback | 0 acción no autorizada; laboratorio reversible | 56–112 |
| F12 | F06/F11 | Agent Builder, SDK, manifiestos/plugins | publicar agente sin tocar núcleo, revocar y revertir | 48–96 |
| F13 | F08/F10/F12 | UI empresarial, reportes, accesibilidad | tareas piloto y pruebas roles por pantalla | 56–112 |
| F14 | F04/F05/F12 | workers y nodos externos, sucursales, migraciones | prueba carga, pérdida enlace, identidad y replay | 64–128 |
| F15 | F02/F14 | recuperación avanzada, backups externos, redundancia | RPO/RTO demostrados por perfil | 40–80 |
| F16 | F11/F14/F15 | hardening, pruebas adversariales y carga | riesgos bloqueantes cerrados, reporte reproducible | 48–96 |
| F17 | F13/F16 | instalador release, manuales, soporte y licencias | instalación de tercero, restore, SBOM y aprobación | 40–80 |
| F18 | F17 | evaluación multi-tenancy/MSSP, topología avanzada | pruebas aislamiento completo y costo; no activar por defecto | 80–160 |

Hitos: H1 F03 visibilidad; H2 F04 detección→caso sin IA; H3 F07 MVP empresarial piloto (con controles y backup mínimo), H4 F11 respuesta supervisada solo si gates, H5 F14 escalamiento demostrado, H6 F17 release estable tras revisión, H7 F18 futuro. F07 no equivale a producción sin evaluación del responsable. Cada fase tiene dependencia explícita; si falla gate, corregir o registrar excepción aceptable que no viole seguridad. Trabajo paralelo solo cuando contratos se estabilicen. Total se recalcula por estimaciones y riesgos; no comprometer fecha de lanzamiento.
