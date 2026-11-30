# Validación de cola durable

Estado **PASSED** el 28 de noviembre de 2026 con PostgreSQL 17.12 real. La suite reportó 11 pruebas satisfactorias en su primera ejecución. Cuatro ejercitaron la base real y siete probaron adaptadores y contratos.

- Ocho trabajos se reclamaron entre cuatro workers sin duplicación. Replay devolvió el recibo anterior y un cambio en el contenido para el mismo ID quedó rechazado y auditado.
- Una tarea abandonada se reclamó al vencer el lease. El token anterior dejó de ser válido. Se creó un solo caso.
- Se simularon 503 de Ollama y Telegram. Ambos trabajos quedaron reintentables y el caso permaneció disponible.
- Una salida inválida agotó el reintento acotado. El evento original y el caso quedaron consultables y el error se auditó.

Inbox y outbox usan transacciones separadas por efecto. La creación del caso y los trabajos de notificación/análisis comparten transacción. El diseño permite entrega al menos una vez y protege la idempotencia del caso. Telegram puede duplicar un aviso si el envío queda ambiguo. Valkey y JetStream quedan como opciones de escala sujetas a latencia, contención, atraso y necesidad de replicación. [ADR-012](../../../adr/ADR-012-durable-queue-and-case-order.md)
