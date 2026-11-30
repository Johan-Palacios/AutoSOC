# V12 · Operación, observabilidad y recuperación
Versión 0.1.0 · Diseño propuesto · V03/V07/V10/V11

## Modelo operativo mínimo
Microempresa: responsable de TI mantiene el sistema y revisa casos; dueño del negocio aprueba interrupciones; proveedor externo o contacto designado para incidentes complejos. No confundir detección 24/7 con analista humano 24/7. Si no existe guardia, acordar quién recibe incidentes críticos, tiempos realistas, contacto alternativo, canal telefónico fuera de la plataforma y plan de ausencia/vacaciones. N0–N2 inicialmente; si no hay aprobador disponible, acciones de impacto permanecen pendientes/expiran. Para pyme, separar operador, seguridad y aprobador; auditor independiente revisa muestras. Ejecutivo recibe agregados; acceso de soporte temporal, limitado y auditado.

| Cadencia | Procedimiento y evidencia |
|---|---|
| Continua | Ingesta, detección, dedupe, aviso crítico, health, reintentos, alertar pérdida de cobertura |
| Diaria (15–30 min objetivo) | Revisar críticos, casos, cola, fuentes stale, fallos, aprobaciones; registrar dueño y decisión |
| Semanal | Vulnerabilidades priorizadas, falsos positivos, cambios de reglas, capacidad, backups, prueba muestra |
| Mensual | Informe ejecutivo, permisos, versiones/modelos, cobertura, restauración según política, riesgos y costo |
| Trimestral o cambio mayor | Simulación controlada, revisión runbooks, prueba contingencia/escala y contacto externo |

Runbook incidente: confirmar alcance y fuente, preservar evidencia, asignar responsable, evaluar continuidad, contactar soporte si excede competencias, proponer contención, aprobar por canal autenticado, verificar efecto/rollback, recuperar, cerrar y revisar reglas. Si incidente crítico y no hay humano, emitir aviso inmediato y repetir según política; no conceder autorización por silencio. Definir contactos por sede y proveedor con simulacro de escalamiento.

## Observabilidad
Métricas por org/fuente/nodo con etiquetas de baja cardinalidad; logs JSON con request_id, correlation_id, actor pseudonimizado, componente, outcome, timestamp UTC. No meter payload crudo, prompts completos, tokens ni IP sensible en métricas. OpenTelemetry opcional, Prometheus/Grafana en Business. Lite: health y métricas básicas propias más supervisión externa de host; agente externo o comprobación independiente del bot detecta caída completa. `/health/live` solo proceso; `/health/ready` DB/migraciones; estado de dependencias separado para IA/Telegram opcionales; no sacar API de balanceador si solo falla IA. Métricas: EPS/APS por fuente, lag/cursor y eventos perdidos declarados, ingest P95, queue age, DLQ, inference tokens/s y P95, model failure, disconnected agents, disk forecast, backup age, cert expiry, cases open, audit failures, MTTD/MTTA/MTTR (definir inicio/fin y separar tiempo humano), precisión/recall solo con etiquetas. No mezclar latencia de detección con inferencia. Medir cobertura por inventario autorizado.

| SLI/SLO orientativo | Lite | Business | Enterprise/Distributed |
|---|---|---|---|
| Disponibilidad mensual Core (medición externa) | 99% objetivo, no HA | 99.5% | 99.9% solo con HA validada |
| P95 recibo→caso crítico sin IA, carga de diseño | ≤30 s | ≤20 s | ≤10 s |
| Aviso crítico interno | ≤60 s | ≤30 s | ≤30 s |
| RPO PG | ≤24 h | ≤4 h | ≤15 min si WAL y réplica probados |
| RTO del núcleo | ≤8 h | ≤4 h | ≤1 h si failover probado |
| RPO/RTO evidencia/indexador | Definir por política y volumen; no asumir igual a PG | idem | idem por sede y almacenamiento |

Objetivos propuestos; medir ventana, denominador, dependencias y mantenimientos. Alerta de presupuesto de error, no vender SLA sin capacidad demostrada. Telegram no tiene SLO end-to-end garantizado por AutoSOC.

## Matriz de fallos y runbooks
| Fallo / señal | Impacto / modo degradado | Recuperación y verificación |
|---|---|---|
| Manager caído / ausencia heartbeat | pérdida detección de esas fuentes; buffer limitado; marcar cobertura | restaurar servicio/config, verificar agentes y regla sintética, reconciliar gap |
| Indexer caído / errores indexación | evidencias no consultables, posible retraso; alerta original si ingesta directa disponible | recuperar índice según guía, verificar conteos/cursor, no asumir recuperación total |
| Ollama/GPU OOM / timeout | IA degradada, reglas y casos continúan | descargar modelo, reducir contexto/concurrencia, nodo respaldo, ejecutar prueba y reanudar cola válida |
| PG / error commit | no ACK ni respuesta de acción; spool upstream | restore/failover con fencing, validar esquema/ledger, replay sin doble efecto |
| Bus caído / lag | outbox durable si PG disponible; no perder efectos | recuperar quorum, verificar consumidores, replay por cursor |
| Internet/Telegram / 429 timeout | avisos locales, cola TTL | restablecer canal, resumen y reintentos; no duplicados de efecto garantizados |
| Sede aislada | estado stale, spool local hasta límite | restablecer VPN/mTLS, reenviar en lotes, reconciliar pérdida |
| Disco > umbral / ENOSPC | suspender batch, limitar ingesta según reserva; no borrar evidencia hold | ampliar/archivar autorizado, validar integridad y cola |
| Host/disco perdido | Lite fuera de servicio; firewall independiente | nuevo host, restore, claves, DNS, verificación agentes/casos; registrar RPO |
| Cert expirado/perdido | conexión bloqueada, no bypass TLS | renovar/revocar según CA, verificar identidad y rotación |
| Actualización fallida | mantener versión compatible o modo mantenimiento | revertir imagen/config si migración compatible, si no restore+reconciliación |
| Saturación de EPS | backpressure y prioridades, no prometer ausencia de pérdida | reducir ruido autorizado, agregar recursos, validar contador y huecos |
| Corrupción | bloquear escrituras afectadas, preservar evidencia | restaurar copia íntegra y reconciliar, análisis raíz |

## Backups y recuperación
Política 3-2-1 orientativa: original y dos copias, medios independientes, una fuera del host/offline; cifrado y claves separadas, cuentas sin permisos del modelo. Lite: backup PG diario, configuración/secretos/certificados y manifiestos tras cambio, evidencias incrementales diarias, snapshots indexador según necesidad/soporte. Business: WAL/backup incremental según RPO; Enterprise: réplica no reemplaza backup, WAL archivado y recuperación PITR probada. Snapshot de índice y PG en ventana coherente o registrar watermarks; restaurar referencias y objetos de evidencia antes de declarar casos completos. Backup de modelos por digest/manifiesto o copia offline; conocimiento se reindexa si se conservan fuente y versión. Verificar checksum, cifrado, tamaño, último éxito; alertar vencimiento. Retención propuesta 7 diarios, 4 semanales, 6 mensuales según espacio/contrato; legal hold separado. Prueba restore mensual piloto y tras migración mayor: entorno aislado, verificar identidad, migraciones, conteo por org, referencias, hash de muestras, caso y aviso sintético; medir RTO/RPO real y firmar reporte. Restaurar secretos requiere custodio, rotar si sospecha compromiso; no restablecer acción vencida ni aprobación antigua. Actualizaciones: inventario, notas, staging, backup, ventana, canary, health y rollback. No utilizar `docker compose down -v` en producción.
