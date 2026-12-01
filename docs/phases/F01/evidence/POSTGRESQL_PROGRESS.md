# Avance de PostgreSQL y cola F01

El 29 de noviembre de 2026 se creó el proyecto Compose `autosoc-f01`, con volumen propio y PostgreSQL 17.12 fijado por digest. El servicio publica el puerto 55433 únicamente en loopback. El secreto se generó para este laboratorio y se conserva en un archivo local ignorado por Git.

Alembic aplicó la revisión `0001` en la base de F01. Las pruebas usan esquemas temporales independientes. La última ejecución registró 14 pruebas aprobadas sin advertencias, incluyendo las cuatro pruebas previas y pruebas con PostgreSQL real para concurrencia, deduplicación, rollback, recuperación, reintentos y agotamiento de leases.

El rol de aplicación, la auditoría con permisos restringidos, el reinicio de base, el downgrade y el flujo de API autenticada siguen pendientes. La implementación se encuentra en desarrollo y F01 permanece abierta.
