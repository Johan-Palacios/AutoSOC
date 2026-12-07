# Validación de seguridad F01-B

## Autenticación y autorización

El recorrido OIDC usa Keycloak real y clientes separados. La ingesta rechaza solicitudes anónimas, tokens humanos y audience incorrecta; comprueba identidad interna activa, alerts:ingest, organización y fuente. El servicio no obtiene administración implícita. Lecturas humanas pasan por BFF, permiso y ámbito SQL.

## Persistencia y auditoría

API y worker se comprobaron con sus identidades PostgreSQL efectivas. UPDATE, DELETE, TRUNCATE y SET OWNER fueron denegados para ambos. Migraciones usan migrator. Auditoría registra actor, tipo, organización, acción, correlación y metadatos sanitizados. Append-only es una garantía frente a roles operativos, no frente al owner/administrador PostgreSQL.

## Errores, límites y secretos

FastAPI limita solicitudes a 64 KiB y emite problem details sin credenciales ni detalles de la base. El runtime OIDC/PostgreSQL está en infraestructura local ignorada de Git, con permisos privados. Los resultados reales no contienen tokens. El limitador de frecuencia es local al proceso.

## Escaneo y dependencias

- Gitleaks 8.30.0 offline sobre 317 candidatos Git (2,224,326 bytes), incluyendo los documentos y runner finales: no se encontraron secretos.
- pip-audit 2.10.1 con herramienta/requisitos fijados: cero vulnerabilidades Python conocidas, [reporte](F01-B_DEPENDENCY_AUDIT.json).
- uv.lock no cambió. uv lock --check había pasado antes de la validación final; uv no estaba en PATH al intentar repetirlo en esta sesión.
- Docker Scout de imágenes, CI remoto y análisis OS de contenedores no se ejecutaron en F01-B; el bloqueo histórico de Scout no se interpreta como limpio.

## Riesgos pendientes

Keycloak de laboratorio; TLS PostgreSQL productivo pendiente de la puerta F02; OpenAPI/Swagger/ReDoc públicos por defecto; rate limit por proceso. No hay certificación empresarial.
