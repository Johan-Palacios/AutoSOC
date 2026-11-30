# V07 · Gestión de incidentes, SOAR, firewall y notificaciones
Versión 0.1.0 · Diseño propuesto · V05/V06/V10

Evento es observación; alerta es coincidencia de detección; hallazgo es resultado investigativo; incidente es caso de gestión de actividad potencial o confirmada; evidencia es dato preservado con procedencia; IOC es observable relacionado, no prueba aislada. Un caso contiene org/sede, severidad, prioridad, propietario, activos, alertas, IOC, ATT&CK candidatos, timeline, hipótesis, evidencia, decisiones, aprobaciones y resultados. Guardar UTC y actor; evidencia: fuente, ubicación, hash SHA-256, fecha adquisición, operador/servicio, clasificación, cadena de transferencias; copia selectiva cifrada con integridad verificada antes de vencer retención del original. Hash demuestra integridad respecto a copia previa, no autenticidad por sí solo. Legal hold impide eliminación rutinaria.

## Máquina de estados de incidentes
| Desde → hacia | Condición / actor |
|---|---|
| New → Triaged | Worker o operador, clasificación inicial y referencias |
| Triaged → Investigating | Operador o flujo autorizado de solo lectura |
| Triaged/Investigating → False Positive | Humano, motivo y evidencia; IA solo sugiere |
| Investigating → Confirmed | Humano o regla determinista aprobada con evidencia suficiente |
| Confirmed → Awaiting Approval | Propuesta tipada vinculada a caso, acción y versión |
| Awaiting Approval → Containment | Aprobación válida + motor allow + ejecución verificada |
| Awaiting Approval → Confirmed | Rechazo, vencimiento, fallo o cancelación; conservar historial |
| Confirmed → Containment | Solo acción preautorizada de bajo impacto, si perfil/política habilita |
| Containment → Eradication → Recovery | Operador valida pasos y evidencia, registra reversión si necesario |
| Recovery → Resolved | Verificación de recuperación y riesgo residual |
| Resolved/False Positive → Closed | Responsable humano registra conclusión y retención |
| Closed → Reopened → Investigating | Nueva evidencia, motivo, auditoría; acciones antiguas no se reejecutan |

Se permite cerrar caso sin acción de contención si responsable documenta razón y evaluación; no saltar verificaciones de acciones realizadas. Usar versión optimista (If-Match) y devolver 409 ante conflicto. Incidentes, aprobaciones y acciones poseen estados separados para permitir varias propuestas sin bloquear gestión del caso. NIST SP 800-61r3 integra respuesta con CSF 2.0 [R10]; el flujo interno no es equivalencia literal de todas sus funciones.

## Playbooks y política de ejecución
Motor DAG tipado, sin scripts arbitrarios, loops acotados, pasos `read`, `propose`, `approval`, `execute`, `verify`, `notify`, `rollback`. Manifest incluye versión, trigger, conditions, input schema, actions allowlist, risk, TTL, max_steps, timeout, retry, approval policy, expected effects, rollback y audit. Acción propuesta tiene UUID, tipo, parámetros validados, org, activo, hash de parámetros, versión de política y evidencias. Aprobación web con MFA/step-up para alto impacto, identidad y rol independientes, fecha de expiración, hash exacto y motivo; cambios invalidan aprobación. Ejecutor reevalúa permisos, estado del activo, protected list, capacidad de conector, kill switch y vigencia justo antes de actuar; fail closed. Verificar efecto con lectura del proveedor; no confirmar a partir del HTTP 200 solamente. Si resultado ambiguo, reconciliar o escalar, no repetir ciegamente. Rollback solo del cambio propio y con verificación; no restaurar config global que sobrescriba cambios ajenos. Journal de acciones: proposed → authorized/rejected/expired → executing → verified/failed/unknown → reverted si aplicable.

| Playbook | Disparador/lecturas | Resultado permitido por defecto |
|---|---|---|
| PB-AUTH | autenticaciones anómalas; consultar historial y activo | caso, revisión de sesiones; contención temporal solo aprobada |
| PB-FIM | cambio inesperado de archivo; FIM, dueño, cambio planificado | preservar evidencia y revisar, no borrar archivo |
| PB-MALWARE | alerta de malware; hash y evidencia disponible | aviso crítico, revisión de aislamiento por humano |
| PB-NET | alerta IDS; activo, interfaz y registros relacionados | investigar, propuesta de bloqueo reversible si permitido |
| PB-VULN | vulnerabilidad crítica; inventario, KEV, exposición | ticket de remediación y verificación humana |
| PB-CONFIG | desviación de configuración | caso y propuesta de revisión; no cambiar configuración automática |
| PB-PRIV | alta de usuario privilegiado | verificar cambio autorizado, notificar responsable |
| PB-OFFLINE | heartbeat ausente | alerta de cobertura, verificar conectividad |
| PB-ACCESS | posible acceso no autorizado | investigar, escalar, preservar evidencia |
| PB-CRITICAL | servicio crítico afectado | notificar propietario, coordinar continuidad, no aislar automáticamente |

Todos los playbooks requieren trigger, límites y prueba dry-run antes de publicar. `ejemplos/playbook-auth.yaml` es propuesta de manifiesto. SOAR externo (Shuffle) futuro debe usar el mismo policy gateway; no bypass. DFIR-IRIS opcional: definir un único owner del caso y reconciliación por ID; si IRIS es externo, no duplicar estado sin contrato.

## Autonomía
N0 monitoriza; N1 agrega asistencia IA; N2 realiza investigaciones de solo lectura y casos automáticos (default tras prueba); N3 ejecuta acciones aprobadas; N4 acciones concretas de bajo impacto, reversibles y preautorizadas con alcance/TTL. N0–N2 no tienen acceso a credenciales de escritura en firewall/endpoints. N3/N4 requieren simulación, aprobación de política, registro y prueba de reversión. Kill switch por org y global suspende ejecución sin detener detección; si la política no está disponible, no actuar. No ejecutar shell arbitraria, eliminar archivos/evidencias o bloquear servicios críticos automáticamente. La autorización de N4 no sustituye la aprobación de acciones de alto impacto.

## Notificaciones
Notificación interna siempre disponible si Core está sano; Telegram opt-in, solo resumen sanitizado (ID opaco, severidad, categoría, estado y enlace interno sin token). No incluir usuarios, IPs sensibles, payloads ni secretos. `sendMessage` sobre HTTPS y `getUpdates` con long polling [R11]; guardar offset después de procesar en ledger unique(update_id, bot_id). Bot inicia vinculación mediante nonce único de sesión web autenticada y chat privado autorizado; comprobar Telegram user ID y chat ID, revocación desde dashboard. Comandos `/start`, `/help`, `/status`, `/health`, `/alerts`, `/incidents`, `/agents`, `/assets`, `/report`, `/summary` entregan solo agregados autorizados; sin ejecución de contención. Rate limit por usuario y canal, agrupar avisos de baja prioridad, críticos no esperan a IA. Preferencias por rol, severidad, idioma, horario, política de escalamiento. Cola persistente, backoff y retry_after si 429, DLQ/alarma por fallos; estado sent significa aceptación por API, no lectura humana. Token de bot en almacén secreto, rotación y redacción de URLs. Si Internet cae, conservar avisos pendientes con TTL; críticos visibles localmente, al volver emitir resumen sin tormenta. Canal alternativo correo/Mattermost/Matrix/webhook mediante adaptador validado. No prometer privacidad local de Telegram; documentar salida de metadatos y consentimiento organizacional.
