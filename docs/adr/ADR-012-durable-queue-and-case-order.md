# ADR-012 · Procesamiento durable y creación temprana de casos

**Estado** Aceptado para AutoSOC Lite como decisión de arquitectura inicial.  
**Contexto** V02 y V06 proponen PostgreSQL con inbox/outbox. IA y Telegram son dependencias con latencia y fallos propios.

**Decisión** Confirmar la entrada después del commit. Crear el caso con la alerta y su severidad determinista. En la misma transacción crear trabajos independientes para análisis y aviso. Reclamar trabajos con bloqueo de fila, arrendamiento y token de vigencia. Mantener cada entrega externa bajo un identificador estable.

**Alternativas** Bloquear el caso hasta que termine IA, usar mensajería distribuida desde el primer despliegue o persistir cola y estado juntos. Mantener estado y cola juntos reduce servicios y hace comprobable la atomicidad del caso.

**Consecuencias y riesgos** Bloqueo parcial, bloat y retención requieren métricas y mantenimiento. Las transacciones no se mantienen abiertas durante llamadas externas. Si el proceso cae después de un envío, el proveedor puede aceptarlo y el recibo local perderse. Revisar al observar incumplimiento sostenido de SLO, backlog creciente, contención de persistencia o necesidad de consumidores y replicación por sede. [Bloqueos de filas y SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html)
