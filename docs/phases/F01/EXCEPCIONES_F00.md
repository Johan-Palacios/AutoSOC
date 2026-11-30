# Excepciones de F00 autorizadas para F01

El mantenedor autorizó avanzar a F01 bajo CONDITIONAL GO. F00 conserva sus tres criterios bloqueados.

| Criterio | Responsable previsto | Riesgo | Condición de aceptación | Fase límite |
|---|---|---|---|---|
| CA-F00-006 | Infraestructura de laboratorio | Falta evidencia de cobertura de endpoints reales. | Enrolar las VMs VMware Windows y Linux y verificar heartbeat, alerta FIM y revocación en cada SO. | F03 |
| CA-F00-013 | Operación SOC | Entrega externa no comprobada. | Enviar un aviso ficticio sanitizado a un bot y chat autorizados y registrar el recibo. | Antes del cierre de F07 |
| CA-F00-014 | QA de integración | Falta trazabilidad integral desde endpoints reales. | Repetir el recorrido desde cada endpoint hasta el caso durable, análisis local validado y notificación autorizada, con la misma correlación. | Antes del cierre de F07 |