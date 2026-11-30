# V04 · Activos, agentes de endpoints y Wazuh
Versión 0.1.0 · Diseño propuesto · V01/V03/V08

## Cobertura y fuentes
| Activo | Método | Evidencia / límites |
|---|---|---|
| Windows estaciones/servidores | Wazuh Agent nativo | Eventos configurados, FIM, inventario; Sysmon opcional y validado |
| Linux estaciones/servidores/VM | Wazuh Agent nativo | Auth, syslog, FIM, inventario, paquetes, políticas |
| macOS | Agente compatible, fase posterior | Matriz real de capacidades por OS/versión; no asumir paridad |
| Host Docker | Agente en host, fuentes de logs autorizadas | Contenedor agente no monitoriza host directamente [R02] |
| Contenedores/apps/DB | Logs de aplicación y auditoría específicos | No registrar contenido sensible innecesario; sin acceso indiscriminado a DB |
| Router/switch/firewall | Syslog/API/colector | Capacidades por firmware; UDP puede perder eventos |
| Cloud/IoT | Colector/API soportada | Fase posterior; no instalar agente genérico sin soporte |

## Alta y reconciliación
UC-02: operador `asset:enroll` selecciona sede, plataforma, criticidad, grupo y política. API genera solicitud con UUID, token de un solo uso (15 minutos objetivo), hash del token, uso máximo uno, actor, sede y expiración; no es un token nativo Wazuh. Broker valida el token y crea el registro mediante mecanismo soportado (API Wazuh o enrollment configurado [R04]). Credenciales de Manager nunca se entregan al usuario del endpoint. Cuando se usa API, la clave de cliente se transfiere por canal protegido, no por URL ni logs. Instalación nativa mediante paquete verificado y guía según OS; el operador confirma autorización. Ingesta correlaciona `connector_id+external_agent_id` con `asset_id` UUID; verificar identidad, fingerprint permitido y agente activo antes de aprobar. No confiar en hostname/IP como identidad única. Alta masiva: archivo autorizado con IDs, dry-run, validación de colisiones, cuota, operación por elemento y auditoría; Ansible/MDM/GPO solo si la empresa ya autoriza su uso. Evitar clonar imágenes con claves de agente existentes.

| Estado | Transición autorizada / criterio |
|---|---|
| Pending Enrollment | solicitud creada → Enrolling al consumir token válido; expirada → Revoked |
| Enrolling | clave importada y primer heartbeat confirmado → Active; timeout → Degraded |
| Active | heartbeat vencido → Disconnected; upgrade autorizado → Updating; pérdida parcial → Degraded |
| Disconnected | heartbeat válido → Active; revocar → Revoked |
| Degraded | diagnóstico y telemetría válida → Active |
| Updating | versión y prueba confirmadas → Active; fallo → Degraded/rollback |
| Quarantined | estado de contención confirmado, no solo propuesta; retiro autorizado → Active/Degraded |
| Revoked | revocación del registro y acceso; nuevo enrollment separado si vuelve |
| Decommissioned | retiro aprobado y retención de historial; no borrar evidencias por cascada |

Heartbeat se consulta del proveedor cada 60 s como objetivo inicial; marcar stale tras tres periodos, ajustar al comportamiento real. Mantener timestamps `last_seen`, `last_event`, `last_inventory`. Los estados de AutoSOC son propios; mapear estados Wazuh sin inventar equivalencia. Rotación de claves por procedimiento soportado, actualización gradual (canary 5% orientativo), prueba de logs/FIM tras actualizar. Desconexión inesperada crea hallazgo y aviso sin afirmar compromiso. Inventario: org/sede, UUID, nombre, OS, IPs observadas, owner, departamento, criticidad, etiquetas, estado, fuente, agente, versiones, vulnerabilidades, políticas e historial; campos de IP/owner opcionales, accesos restringidos. Reconciliación diaria: comparar fuentes, fusionar solo con evidencia de identidad y aprobación, preservar alias históricos.

## Integración con Wazuh
Manager realiza decoders/reglas; Filebeat alimenta Indexer y Dashboard consulta APIs/indexador [R03]. AutoSOC recibe alertas JSON a través de integración personalizada filtrada [R04] hacia un spool durable local y luego API ingesta; si falla, reintentar sin bloquear indefinidamente el Manager. Reconcilia mediante consulta periódica al indexador con cursor y solapamiento temporal para detectar omisiones; no utilizar la API de administración como API de búsqueda de logs. Leer evidencia con permisos sobre índices autorizados, paginación estable, límite de rango y campos. Las credenciales de lectura y alta son distintas. Versionar parser/decoders/reglas; probar fixtures de versión y reglas locales en laboratorio. Guardar referencia externa, hash de payload recibido y copia de evidencia necesaria antes de retención; no duplicar todos los archivos de eventos. Archivos/raw archives solo si política y capacidad lo permiten. FIM, evaluación de configuración y vulnerabilidades son funcionalidades de Wazuh sujetas a SO/versiones y fuentes habilitadas. Active Response deshabilitado inicialmente para acciones automatizadas de AutoSOC; cualquier integración posterior aplica V07/V10. Backup y upgrade según procedimientos del proveedor; prueba de certificados y estado de clúster en staging.
