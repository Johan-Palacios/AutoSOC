# Telegram

El adaptador experimental envía por HTTPS `sendMessage` con ID ficticio, severidad, categoría fija, resumen sintético y estado. El token y chat se leen del entorno local y la URL que contiene el token queda fuera de los logs. El envío real requiere la opción explícita de autorización y un destino de prueba. El worker utiliza el simulador local para notificaciones de fixtures.

Fecha de prueba 2026-11-28. Un servidor HTTP loopback de pruebas recibió las cinco líneas, devolvió un recibo y simuló el 429 con `retry_after=7`. Se verificó el 503 con PostgreSQL real. La solicitud queda en cola y el caso sigue disponible. Reintento acotado por estado, espera máxima entre la pausa del proveedor y el backoff del PoC. Un timeout con entrega incierta puede dejar un duplicado visible en el canal.

Estado de `CA-F00-013` **BLOCKED**. Sigue pendiente un envío a un bot y chat explícitamente autorizados. Introducir credenciales únicamente en el entorno local y conservar fuera de Git. [Telegram Bot API](https://core.telegram.org/bots/api)
