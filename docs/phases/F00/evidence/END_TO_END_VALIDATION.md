# Validación integral del PoC

Fecha 2026-11-28. **PASSED para el recorrido de laboratorio. BLOCKED para CA-F00-014** hasta disponer de Windows, Linux y Telegram reales.

| Etapa | Evidencia del recorrido |
|---|---|
| Evento y detección | Se añadió un marcador benigno al archivo monitorizado localmente por Wazuh Manager. La regla 100101 generó una alerta. |
| Indexer y conector | La identidad de lectura encontró el documento mediante HTTPS. La consulta se limitó a los campos de la proyección de alerta. |
| Referencia | SHA-256 de la proyección `21b09b16a576e0c6efb47ae595d6fd01d241862e43cd10957fce72cd575566b5`. |
| Registro y replay | PostgreSQL registró `16a4e6b8-970b-5902-b116-473c753052a5`. La segunda ingesta devolvió el mismo ID y mantuvo un caso. |
| Caso | El worker creó el caso MEDIUM y dejó en cola el aviso y la IA. |
| Aviso | El simulador local de Telegram recibió exactamente cinco campos y devolvió el recibo ficticio 42. |
| IA local | Qwen3 1.7B completó análisis estructurado con validación externa de esquema e identidad. |
| Auditoría | `event_received`, `event_replayed`, `create_case_done`, `notify_done`, `notification_receipt_42` y `analyze_done` conservaron el mismo ID de correlación. |

La primera llegada fue un evento benigno generado en el Manager. El backend central y PostgreSQL eran servicios reales y el destino de notificación era un simulador local. El recorrido a validar sigue siendo alerta de los agentes de ambas VMs, recepción por Manager, Indexer, caso y notificación a un bot y chat autorizados. [Conector](WAZUH_CONNECTOR_VALIDATION.md) · [Endpoints pendientes](ENDPOINT_VALIDATION.md) · [Opciones de reproducción](../../../../experiments/f00/README.md)

## Segunda prueba con Ollama detenido

Wazuh detectó un segundo marcador y el ID `15948d43-6ee6-5c12-a8df-da6545f19cdc` llegó al caso y a la notificación de cinco campos. PostgreSQL conservó el trabajo de análisis reintentable y la auditoría registró `analyze_pending` con error de red. [Resiliencia](RESILIENCE_REPORT.md)
