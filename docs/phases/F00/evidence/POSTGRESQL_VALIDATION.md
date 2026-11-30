# Validación de PostgreSQL

Estado **PASSED** el 28 de noviembre de 2026. Versión 17.12 en Debian Bookworm mediante imagen fijada y volumen privado. El PoC persiste activos, alertas normalizadas, referencias de origen, casos, trabajos y auditoría. El contrato de ingesta se validó con JSON Schema del DSS.

Tras un reinicio controlado del servicio PostgreSQL, el caso sintético `88bb597c-2fa0-5aa0-990a-2372b968c2ec` se conservó con severidad CRITICAL y estado `analysis_unavailable`. Se conservó el mismo ID de correlación en recepción, creación de caso y estados de notificación e IA. El replay devolvió `inserted: false` y el mismo ID. PostgreSQL volvió a estado saludable.

La muestra valida reinicio y persistencia del volumen. El restaurado desde backup independiente y los objetivos de recuperación del perfil requieren un ensayo posterior. [Código y runbook](../../../../experiments/f00/README.md)
