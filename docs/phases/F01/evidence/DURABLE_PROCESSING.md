# Procesamiento durable F01-B

La migración 0004 incorpora recibos, fuentes, ledger de efectos y la conservación del sobre original. Una transacción de aceptación escribe recibo, alerta, caso, outbox, trabajo y auditoría; un fallo previo al commit no deja el caso parcialmente creado.

PostgreSQL sigue como cola y fuente de estado según ADR-012. El worker reclama trabajo con lease basado en reloj de base, token de fencing y reintentos limitados. Una clave única por organización/evento/handler hace idempotente el efecto local. La entrega se considera al menos una vez, no exactamente una vez.

La suite PostgreSQL comprueba workers concurrentes, replay, trabajos abandonados, leases vencidos, claims obsoletos, retries, fallos terminales y atomicidad de auditoría. El harness real ejecutó el job de ingesta con autosoc_f01_worker y rechazó ataques operativos a la auditoría.

El worker no llama todavía a Ollama, Telegram ni otros proveedores externos. El efecto local se mantiene aislado de garantías de terceros. El estado del caso recorre pending y processed; el job conserva su propio estado durable.

Evidencia: [JUnit final](F01-B_TEST_RESULTS.xml) y [resultado real](F01-B_REAL_RESULTS.json). Ver también [recuperación](RESTART_RECOVERY.md).
