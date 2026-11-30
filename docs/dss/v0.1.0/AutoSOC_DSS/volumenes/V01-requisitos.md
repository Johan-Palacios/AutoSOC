# V01 · Especificación de requisitos y casos de uso
Versión 0.1.0 · Diseño propuesto · V00

## Convenciones
Los requisitos RF/RNF son normativos dentro de esta propuesta, no capacidades implementadas. MoSCoW: Must (M), Should (S), Could (C), Won't en MVP (W). La matriz `matrices/requisitos.csv` es fuente canónica inicial; incluye actor, fase, perfil, precondición, comportamiento, excepción, dependencia, aceptación, método y prueba. Las restricciones de seguridad se aplican a toda fase, incluso antes de F16. Requisitos de negocio: no exigir proveedor IA comercial, no obligar firewall nuevo, no operar activos no autorizados, no conceder permisos al modelo, mantener evidencias y continuidad de detección independiente.

## Actores y reglas transversales
Administrador (configuración/alta), operador (investigación/casos), responsable de seguridad (políticas/agentes), aprobador (acciones), auditor (lectura auditoría), ejecutivo (agregados), endpoint/colector (telemetría), worker (procesamiento), modelo (solo inferencia), ejecutor (acción autorizada), sistema externo (conector). Todo actor requiere identidad y scope; excepción: bootstrap de un solo uso. Toda operación que cambie estado registra actor, instante, objeto, resultado y correlation_id. Toda consulta restringe org y permisos; ausencia de permiso se deniega por defecto. Las operaciones idempotentes reutilizan recibo; conflicto de parámetros se rechaza. Todo estado degradado debe ser observable. Los requisitos de latencia se miden en carga de diseño, no en hardware no certificado.

## Casos de uso iniciales
Todos tienen precondición de actor autenticado y autorizado salvo instalación/bootstrap; entradas se validan según V08, excepciones generan error y auditoría sin cambios no autorizados. La tabla define flujos de referencia; detalle de protocolos y máquinas de estados en volúmenes asociados. Cada UC se verifica con test de trazabilidad. IDs se conservan aunque se amplíe el catálogo.

| ID / actor | Precondición y flujo principal | Alternativo/error / postcondición |
|---|---|---|
| UC-01 Administrador · instalar | Host autorizado; preflight→perfil→secretos→servicios→health | Requisito insuficiente: abortar sin destruir volúmenes; instalación verificada |
| UC-02 Operador · alta endpoint | Sede/política; token único→paquete verificado→registro→heartbeat/evento | Expirado/duplicado: rechazar o reconciliar; activo con identidad |
| UC-03 Seguridad · agente virtual | Modelo aprobado; borrador→manifest→sandbox→evaluación→publicar | Fallo o permiso prohibido: no publicar; versión inmutable |
| UC-04 Aprobador · contención | Caso confirmado y propuesta; revisar alcance/hash→MFA→policy→ejecutar→verificar | Rechazo/expiración/fallo: no actuar o reconciliar; recibo auditado |
| UC-05 Admin · añadir nodo | Host/red aprobados; registrar certificado→health→benchmark→canary | Nodo no cumple: desactivar; capacidad nueva registrada |
| UC-06 Admin · restaurar | Backup íntegro, host aislado; restaurar claves/estado/evidencia→verificar→cutover | Hash/RTO falla: no declarar recuperación; reporte y rollback |
| UC-07 Admin · configurar organización | Bootstrap único→org, admin, idioma→revocar bootstrap | Colisión/expiración: reanudar seguro; org activa |
| UC-08 Admin · añadir sucursal | CIDR y política aprobados→colector mTLS→spool→prueba enlace | CIDR conflictivo o cert inválido: no activar; sede visible |
| UC-09 Admin · alta masiva | Lista autorizada→dry-run→validar→alta por fila | Error por fila y reporte; no duplicar ni revertir altas sanas sin decisión |
| UC-10 Admin · retirar agente | Activo identificado→revocar→reconciliar→retención | Offline: bloquear identidad y marcar pendiente; historial intacto |
| UC-11 Admin · conectar firewall | Proveedor permitido→credencial mínima→capabilities→test lectura | No soporta API: solo logs/manual; estado read-only |
| UC-12 Admin · modelo IA | Fuente y licencia→digest→registrar→evaluar→activar | OOM/falla de calidad: mantener anterior; registro versionado |
| UC-13 Seguridad · conocimiento | Fuente autorizada→hash/licencia→parsear→ACL→indexar | Fuente sospechosa: cuarentena; versión consultable con citas |
| UC-14 Conector · evento | Identidad y esquema→validar→persistir→ACK→normalizar | 503 sin commit, retry; duplicado mismo recibo |
| UC-15 Worker · alerta/caso | Alerta válida→regla/dedupe→prioridad→caso→aviso crítico | IA no disponible: caso sin análisis; evidencia referenciada |
| UC-16 Agente · investigación | Caso y ACL→consultas acotadas→hipótesis/citas→validación | Falta evidencia: abstención; conclusión pendiente de revisión |
| UC-17 Operador · revisar evidencia | Caso visible→fuente/hash→línea temporal→decisión | Fuente ausente: indicar hueco; registro de revisión |
| UC-18 Operador · propuesta/aprobación | Playbook permitido→acción tipada→revisión→solicitud | Parámetros inválidos/protegidos: denegar; propuesta sin efecto |
| UC-19 Operador · revertir | Acción verificada y rollback soportado→autorización→revertir→verificar | Estado cambió/conflicto: escalar; registro de reversión |
| UC-20 Worker · notificar | Caso visible→sanitizar→outbox→enviar→recibo | Canal caído: cola TTL/aviso interno; no bloquear caso |
| UC-21 Ejecutivo · informe | Periodo/ACL→agregación→generar→descargar | Sin datos: explicitar cobertura; artefacto filtrado |
| UC-22 Admin · añadir worker | Capacidad y red→identidad→lease→prueba carga | No healthy: drenar; procesamiento sin efectos duplicados |
| UC-23 Admin · migrar | Backup/plan→staging→drain→transferencia→validación | Fallo: rollback según datos nuevos; IDs conservados |
| UC-24 Admin · fallo infraestructura | Alerta de salud→modo degradado→runbook→verificar | Escalar soporte si RTO amenaza; gap documentado |
| UC-25 Admin · actualizar | Versiones aprobadas→backup→staging→canary→promover | Falla: rollback/restore; versión reportada |
| UC-26 Operador · cerrar caso | Resolución y evidencia→revisión→cierre | Evidencia insuficiente: mantener abierto; audit y retención |
| UC-27 Auditor · revisar controles | Permiso lectura→filtrar→export sanitizado→verificar hash | Objeto ajeno: no visible; registro de acceso |

## Aceptación del MVP
F07: UC-01/02/07/14/15/16/20 y recuperación UC-06 de alcance básico pasan de extremo a extremo; caso visible sin IA/Telegram; RBAC y auditoría, backup restaurado, telemetría de Windows/Linux; el responsable firma evidencia de piloto. F12: incorporar agente virtual declarativo sin editar dominio. F14: añadir nodo/worker/sede y migrar preservando IDs. F18: multi-tenancy no se habilita hasta demostrar aislamiento. La matriz es inicial: las operaciones CRUD secundarias y criterios por integración avanzada se refinan antes de su fase; no asumir cumplimiento completo por esta documentación.
