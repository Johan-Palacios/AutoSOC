# AutoSOC — Local AI-Powered Security Operations Center
## Documento maestro de diseño del sistema (DSS)
**Versión:** 0.1.0 | **Fecha:** 2026-11-26 | **Estado:** propuesta de línea base F00, no validada en producción

**Lema:** Detect, Investigate, Respond, Learn.

### Control documental
Propietario propuesto: mantenedor del proyecto. Aprobadores antes de producción: responsable de TI, seguridad y propietario de los datos de cada organización. Toda modificación de requisitos, contratos o límites de confianza requiere PR, ADR cuando corresponda, revisión y actualización de trazabilidad. Los ejemplos son especificaciones, no un producto instalado. Los objetivos numéricos son hipótesis de aceptación, no benchmarks. El documento fuente del alcance es el prompt maestro de 47 apartados entregado por el usuario.

## Índice maestro y estado
Los archivos siguientes contienen una primera especificación de todos los dominios solicitados. No equivalen todavía a un diseño certificado o exhaustivo de cada operación CRUD, pantalla y proveedor. Los catálogos de requisitos, pruebas y contratos son una base implementable del camino crítico; las ampliaciones requieren validación F00 y refinamiento por fase.

| Volumen | Contenido | Estado |
|---|---|---|
| [V00](#visión-del-producto) | Visión, alcance, objetivos y decisiones | Línea base |
| [V01](volumenes/V01-requisitos.md) | Requisitos, casos de uso y aceptación | Línea base + matriz CSV |
| [V02](volumenes/V02-arquitectura.md) | Arquitectura 4+1, componentes y ADR | Diseño inicial |
| [V03](volumenes/V03-infraestructura.md) | Infraestructura, red, Docker, firewall | Diseño inicial |
| [V04](volumenes/V04-endpoints.md) | Activos, agentes de endpoints y Wazuh | Diseño inicial |
| [V05](volumenes/V05-ia.md) | Model Gateway, agentes, Agent Builder, RAG | Diseño inicial |
| [V06](volumenes/V06-eventos.md) | Eventos, correlación e ingesta | Diseño inicial |
| [V07](volumenes/V07-incidentes.md) | Casos, SOAR, Telegram | Diseño inicial |
| [V08](volumenes/V08-datos-api.md) | Datos, API, extensiones | Diseño inicial + contratos |
| [V09](volumenes/V09-ux.md) | UX/UI y catálogo de 40 pantallas | Diseño inicial |
| [V10](volumenes/V10-seguridad.md) | STRIDE, IA, privacidad y controles | Diseño inicial |
| [V11](volumenes/V11-escalamiento.md) | Capacidad, perfiles y migraciones | Diseño inicial |
| [V12](volumenes/V12-operaciones.md) | Operación, resiliencia y recuperación | Diseño inicial |
| [V13](volumenes/V13-pruebas.md) | Pruebas y DevSecOps | Diseño inicial |
| [V14](volumenes/V14-fases.md) | F00–F18 y criterios de salida | Plan inicial |
| [V15](volumenes/V15-economia.md) | TCO, licencias y sostenibilidad | Estimación paramétrica |
| [Referencias](REFERENCIAS.md) | Fuentes oficiales y comprobaciones pendientes | Parcialmente verificadas |

Anexos: `contratos/` (OpenAPI, esquemas JSON, AsyncAPI inicial); `diagramas/` (Mermaid editable); `matrices/` (requisitos, pruebas, trazabilidad, riesgos, cobertura del prompt); `ejemplos/` (manifiestos y configuración ilustrativa). Consultar el README de cada conjunto y las limitaciones al final del documento. 

## Resumen ejecutivo
AutoSOC ofrece capacidades de monitorización, detección e investigación a microempresas, pymes, centros educativos y organizaciones sin un SOC dedicado. El SIEM conserva la autoridad sobre la detección basada en reglas; la IA clasifica y explica evidencias, no sustituye el criterio humano ni adquiere autoridad administrativa. La gestión del incidente, inventario y configuración reside en un núcleo propio. El sistema sigue siendo útil si la IA o Telegram están fuera de servicio. El firewall existente puede mantenerse; el sistema no se sitúa obligatoriamente en la ruta del tráfico empresarial. El modelo económico evita suscripciones obligatorias para la edición básica y aprovecha hardware existente cuando resulte apto.

## Visión del producto
Un administrador de TI puede instalar AutoSOC, crear su organización, incorporar un endpoint Windows/Linux, comprobar telemetría, recibir una alerta y consultar un caso comprensible en español. En una segunda etapa añade agentes virtuales, dispositivos de red, políticas de seguridad y conectores sin editar el código de dominio. En una tercera etapa separa servicios intensivos, añade nodos de inferencia o colectores por sede y adopta redundancia según objetivos de recuperación.

| Segmento | Necesidad principal | Riesgo/restricción | Oferta inicial |
|---|---|---|---|
| Microempresa | Visibilidad, aviso y guía | Un administrador, equipo reutilizado | Lite, sin GPU obligatoria |
| Pyme | Inventario, vulnerabilidades y casos | Poco personal, redes heterogéneas | Business, integración de firewall |
| Mediana | Continuidad y separación de responsabilidades | Volumen alto, auditoría | Enterprise, nodos separados |
| Educación/ONG | Costos y capacitación | Recursos compartidos, privacidad | Lite/Business, políticas conservadoras |
| Multisede | Visibilidad remota | Enlaces intermitentes | Distributed, buffer por sede |
| MSSP futuro | Aislamiento y administración delegada | Riesgo entre clientes | Instancias separadas hasta demostrar aislamiento |

## Alcance y límites
MVP: una organización, una sede inicial, grupos de activos, Wazuh, ingesta persistente, deduplicación, caso básico, IA L1/L2 y supervisor acotado, dashboard, Telegram opcional, identidad, RBAC, auditoría, respaldo y restauración. Sin SOAR destructivo, sin multi-tenancy compartido ni promesa de HA. El producto estable añade red, RAG, vulnerabilidades, plugins, constructor de agentes, playbooks y escalamiento por servicio. No se incluyen pentesting autónomo, reemplazo de firewall obligatorio, recolección no autorizada, vigilancia personal sin base legítima ni cumplimiento certificado. Los activos no instrumentados se muestran como brechas de cobertura, no como protegidos.

## Objetivos y KPI
| ID | Objetivo | Indicador propuesto y verificación |
|---|---|---|
| OBJ-01 | Acceso asequible | TCO anual y tiempo de instalación por perfil, piloto documentado |
| OBJ-02 | Visibilidad | ≥95% de activos autorizados del inventario con telemetría fresca en piloto |
| OBJ-03 | Detección | Recall ≥95% de incidentes críticos del conjunto etiquetado de prueba |
| OBJ-04 | Reducir ruido | ≥50% de duplicados sintéticos agrupados sin fusionar incidentes independientes |
| OBJ-05 | Triage útil | F1 macro ≥0.85 y recall crítico ≥0.95; abstenciones reportadas aparte |
| OBJ-06 | Soberanía | 0 envíos de registros crudos a proveedores IA externos en pruebas de red |
| OBJ-07 | Operación | P95 alerta→caso ≤30 s sin IA en carga de diseño; IA diferida |
| OBJ-08 | Seguridad | 0 acciones de alto impacto sin aprobación y 100% de intentos auditados en suite |
| OBJ-09 | Crecimiento | Duplicar workers bajo carga saturada, medir throughput y preservar integridad |
| OBJ-10 | Resiliencia | Restauración probada conforme a RPO/RTO del perfil |
| OBJ-11 | Usabilidad | Operador autorizado incorpora endpoint con guía y confirmación de telemetría |
| OBJ-12 | Evidencia | 100% de afirmaciones fácticas de la IA del conjunto evaluado enlazan evidencia o abstención |

## Supuestos y restricciones
Linux x86_64 como plataforma inicial; ARM se certificará aparte. Hay acceso administrativo autorizado a activos, una persona responsable, red y almacenamiento adecuados. No se conoce la carga real ni el hardware del usuario; todos los tamaños son escenarios. GPU, firewall nuevo y conectividad externa son opcionales. La actualización de feeds y Telegram requieren salida a Internet (o procedimientos offline). No se envían datos a modelos remotos por defecto. Un servidor único tiene punto único de fallo. Las funciones de detección independientes dependen de su propia salud. Versiones exactas de componentes se fijarán con digest, SBOM y pruebas de compatibilidad; no se usa `latest` en producción.

## Decisiones de arquitectura principales
ADR-001 monolito modular Python/FastAPI con workers separados; ADR-002 Wazuh como sistema fuente de detección; ADR-003 PostgreSQL para estado y outbox durable, NATS JetStream opcional en escala; ADR-004 Ollama detrás de Model Gateway; ADR-005 aprobación fuera de IA y acción tipada; ADR-006 instancias por organización antes de multi-tenancy; ADR-007 Docker Compose inicialmente; ADR-008 firewall separado o existente; ADR-009 evidencias por referencia con copia selectiva; ADR-010 identidad OIDC con proveedor soportado, no criptografía propia. V02 desarrolla las decisiones.

## Perfiles de despliegue
| Perfil | Topología | Capacidad orientativa (no garantía) |
|---|---|---|
| Lite | 1 host, Wazuh y núcleo, IA pequeña opcional | 5–25 endpoints; 16 GB ajustados, 32 GB preferibles |
| Business | 1–3 hosts, inferencia separable, sensores opcionales | 25–100 endpoints |
| Enterprise | Nodos SIEM/indexador, API/workers y DB dedicados | 100–500+ según EPS |
| Distributed | Colectores regionales, enlaces seguros, gestión central | 500–5,000 como escenarios de ingeniería |
| Multi-tenant | Instancias aisladas inicialmente; compartido solo tras evaluación | Sin capacidad certificada |

## Diagrama de contexto
```mermaid
flowchart LR
  E[Endpoints autorizados] --> W[Wazuh]
  F[Firewall / IDS] --> C[Colector]
  C --> W
  W --> A[AutoSOC Core]
  A --> D[(PostgreSQL)]
  A --> Q[Workers y Model Gateway]
  Q --> L[Inferencia local]
  A --> P[Políticas y aprobación]
  P --> X[Ejecutor restringido]
  A --> U[Dashboard interno]
  A --> T[Telegram: resumen sanitizado]
  H[Operador humano] --> U
  U --> P
```

## Estrategia de documentación
Los requisitos tienen IDs RF/RNF y una única matriz canónica. La especificación de API y eventos se versiona junto al código. Las decisiones se registran en ADR; los diagramas fuente Mermaid son editables. Las pruebas referencian los mismos IDs. Cada fase modifica solo el dominio necesario y actualiza el índice y trazabilidad. Se recomienda documentación Markdown en Git (decisión de formato por portabilidad y revisión). El paquete no contiene una instalación funcional; la siguiente puerta es aprobar la línea base F00 y realizar pruebas de concepto de integración, capacidad, licencias y amenazas.

## Glosario
SIEM: correlación y gestión de eventos de seguridad. XDR: detección y respuesta ampliada. IDS/IPS: detección/prevención de intrusiones. SOAR: orquestación, automatización y respuesta. EPS: eventos por segundo; APS: alertas por segundo. RAG: generación aumentada por recuperación. LLM: modelo de lenguaje. CTI: inteligencia de amenazas. IOC: indicador de compromiso. RPO: pérdida de datos tolerable en tiempo. RTO: tiempo objetivo de restauración. SLI/SLO: indicador/objetivo de nivel de servicio. RBAC: control por roles. OIDC: OpenID Connect. DLQ: cola de mensajes fallidos. Tenant: límite de administración y datos de una organización. Endpoint agent: software de telemetría instalado; AI agent: rol lógico ejecutado sobre un modelo. ADR: registro de decisión de arquitectura. SBOM: inventario de componentes de software.
