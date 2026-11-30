# V11 · Escalabilidad, dimensionamiento y migraciones
Versión 0.1.0 · Diseño propuesto · V02/V03/V06/V12

## Requisitos oficiales vs hipótesis AutoSOC
Wazuh quickstart centralizado publica 4 vCPU/8 GiB/50 GB (1–25 agentes), 8 vCPU/8 GiB/100 GB (26–50), 8 vCPU/8 GiB/200 GB (51–100) para 90 días de alertas indexadas en sus escenarios [R01]. No son requisitos para todos los logs crudos ni para AutoSOC con IA. Docker oficial admite single-node y multinode [R02], pero contenedores en un mismo host no constituyen HA ante fallo físico.

| Hardware | Uso propuesto, no certificado |
|---|---|
| 8 GB RAM | Evaluación limitada: Core con SIEM remoto/existente o Wazuh solo. No recomendar stack completo en producción. |
| 16 GB RAM | Lite ajustado: Wazuh + Core + modelo pequeño bajo demanda si queda margen; reducir retención, un worker, identidad existente; medir swap/OOM. |
| 32 GB RAM | Lite recomendado para piloto de 5–25 activos; 8–12 vCPU, SSD 512 GB, modelo 4B/8B según medición; GPU opcional. |
| 64 GB RAM | Business piloto; separar IA si compite con indexación; SSD 1 TB+, 12–16 vCPU; GPU opcional 8–16 GB VRAM según contexto/modelo. |
| Multinodo | Enterprise/Distributed: recursos por servicio a partir de carga, no un único requisito de RAM; HA exige dominios de fallo independientes. |

## Fórmulas reproducibles
Sea N endpoints, e EPS por endpoint, b bytes por evento, r fracción que se indexa, f factor de expansión/compresión del índice medido, d días retención, c número de copias de índice (primaria+réplicas), h factor de reserva (1.30 ejemplo). EPS=N×e + EPS de red/servicios. Datos indexados GB = EPS×86400×b×r×f×d×c×h/10^9. Añadir SO, base operacional, evidencias, modelos y backups por separado. Red Mbps promedio = EPS×b×8/10^6; dimensionar pico, TLS y enlaces. Spool GB = EPS_sede×b×duración_seg×h/10^9, más overhead. No usar r=0.1 si se archivan todos los eventos. Calcular IOPS y throughput de disco mediante prueba representativa con indexación+búsqueda+backup. 

Escenario de comparación (solo supuesto): e=0.5 EPS, b=1000 B, r=0.10, f=1.5, d=30, c=1, h=1.3, sin EPS de red; pico 5× promedio. Resultado es almacenamiento de índice estimado únicamente. Si indexa todo, multiplicar por 10; réplica adicional duplica. 

| Endpoints | EPS prom/pico | Índice 30 días GB aprox. | Perfil piloto |
|---:|---:|---:|---|
| 5 | 2.5 / 12.5 | 1.3 | Lite |
| 10 | 5 / 25 | 2.5 | Lite |
| 25 | 12.5 / 62.5 | 6.3 | Lite |
| 50 | 25 / 125 | 12.6 | Business |
| 100 | 50 / 250 | 25.3 | Business |
| 250 | 125 / 625 | 63.2 | Enterprise |
| 500 | 250 / 1250 | 126.4 | Enterprise/Distributed |
| 1,000 | 500 / 2500 | 252.7 | Distributed |
| 5,000 | 2500 / 12500 | 1263.6 | Distributed (requiere pruebas) |

El escenario no reemplaza referencia oficial: elegir máximo entre recomendación aplicable, datos medidos y reserva de componentes. Ejemplo 100 activos con e=5 y r=1 multiplica índice por 100. EPS de firewall/Suricata pueden dominar.

IA: tasa de tareas λ=APS×fracción_enviada×tareas_por_alerta; capacidad aproximada μ=concurrencia efectiva/tiempo medio tarea. Estabilidad λ<μ; objetivo λ/μ≤0.7 en pico sostenido. Ejemplo APS=0.1, fracción=0.2, 2 tareas por alerta: λ=0.04/s; si una inferencia tarda 30s y concurrencia=1, μ=0.033/s, cola crece. Reducir fracción, usar modelo más rápido o añadir nodo; concurrencia no escala linealmente y memoria aumenta. Estimar memoria pesos cuantizados + KV cache por contexto×concurrencia + runtime + margen; medir P95 real. Tokens/s no es igual a tiempo total por solicitud (prefill, tools, queue). 

## Ruta real de crecimiento
| Componente | Estado | Método y condición |
|---|---|---|
| API | stateless respecto a requests | réplica detrás LB; sesión central/IdP; readiness, versión compatible |
| Ingesta/normalización | stateless + inbox durable | replicar, rate limits por fuente, idempotencia |
| Correlación | stateful agregado | particionar por org/activo, lock/version; reequilibrar con drain |
| Workers | stateless con lease | añadir procesos/hosts, heartbeats y fencing; evitar doble efecto |
| Inferencia | estado de modelo/cache por nodo | nodos independientes CPU/GPU, router por capacidad y health |
| PostgreSQL | stateful | mover dedicado, backups/WAL, replicas y failover supervisado con fencing; no multiwriter simple |
| Wazuh Manager/Indexer | stateful, topología del proveedor | clúster oficial y pruebas de shards, quorum y capacidad [R01/R02] |
| Mensajería | stateful | migrar a JetStream y replicas en dominios separados; quorum, ACK |
| Evidencias | stateful | copiar objetos con hash, dual-read temporal, cambiar referencia tras verificación |
| Colectores | spool local | enrolar por sede con mTLS, buffer, cuotas, reenvío y métricas |
| Scheduler | coordinación | lease de liderazgo, no duplicar jobs |

## Capacity Planner y autoscaling
Muestreo 15–60 s; tendencias 15 min/24 h/7 días; alertar CPU >75% sostenida 15 min, RAM >80% con presión/OOM, disco >75% o proyección agotamiento <14 días, backlog crítico >60 s, P95 ingesta >30 s, inferencia >deadline o λ/μ>0.7. Umbrales propuestos, calibrar con piloto. Recomendaciones causales: backlog IA y CPU/GPU saturada → nodo/modelo; indexación lenta y IOPS saturadas → SSD/retención/índice; PG locks → optimizar partición/consulta antes de añadir API; pérdida de sede → spool/enlace. Nunca activar compra automáticamente. Elasticidad futura: HPA por antigüedad de cola, min/max workers, cooldown, reservar críticos, descargar modelos inactivos, batch reportes fuera de pico. Conservar capacidad para backups y recuperación. 

## Migración por etapas
Común: aprobar motivo y versión, inventariar IDs, hacer backup verificable, ensayar restauración en staging, medir origen y destino, congelar cambios sensibles cuando sea necesario, mantener cursor y ledger, verificar conteos/hashes y casos críticos; rollback documentado, no prometer cero downtime.

| Migración | Orden y validación | Rollback |
|---|---|---|
| Lite → Business | provisionar nodo IA privado → registrar identidad → importar modelo por digest → prueba benchmark → drenar y redirigir tareas; mantener Core/IDs | router vuelve a nodo local o no IA |
| Business → Enterprise | mover PG con dump/WAL compatible y prueba restore; ventana para detener escritores, validar esquema/IDs, actualizar DSN; añadir workers/API y luego clúster SIEM según guía | revertir DSN solo si se garantiza no perder nuevas escrituras; restaurar/reconciliar si ya hubo cambios |
| Compose → K3s | replicar secretos/redes/volúmenes en staging, migrar servicios stateless primero, después estado con backup y cutover; validar NetworkPolicy y métricas | conservar Compose apagado y snapshot; rollback con plan datos y cursor |
| PG cola → JetStream | outbox publica a bus, consumidores sombra sin efectos; validar lag/IDs; detener consumidores viejos, transferir cursor, activar nuevos con ledger común | parar nuevos, drenar/replay outbox por cursor; evitar doble ejecución |
| Archivos → S3 compatible | copiar objetos, verificar SHA-256, actualizar referencias por lotes, dual-read y retener origen hasta auditoría | revertir punteros, preservar objetos nuevos |
| Enterprise → Distributed | provisionar colector sede, certificados, VPN, política, spool; probar pérdida enlace y reenvío; añadir una sede por canary | deshabilitar colector nuevo, conservar spool y restaurar ruta anterior |
| Instancia → multi-org | preferir instancias independientes; si se comparte, export/import por scope, verificar FK/RLS/indexación/objetos/cache/colas/IA y pruebas de fuga | instancias anteriores aisladas, reconciliar cambios; no compartir hasta aprobación |

Criterio de escalamiento: prueba de 24h de carga de diseño, pico 5× durante 15 min (objetivos iniciales), sin pérdidas silenciosas dentro de capacidad, alertas críticas sin IA, no duplicar efectos, restauración y recuperación dentro de objetivo. Medir throughput antes/después, P95 y recursos; aceptar mejora solo si evidencia reproducible. Para nuevos nodos: alta con token único, certificado y allowlist, health, capacidad, prueba canary, estado Active, drain y revocación al retirar. Escala de 5,000 es escenario, no objetivo comprometido hasta pilotos.
