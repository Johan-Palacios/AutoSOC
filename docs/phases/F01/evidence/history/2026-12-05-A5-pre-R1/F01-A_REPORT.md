# Cierre técnico integral F01-A

Fecha: 2026-12-05. **GO técnico; preparada para cierre formal del mantenedor.** F01 permanece IN_PROGRESS.

Se consolidan A.1 OIDC (12 criterios), A.2 bootstrap/identidad/sesiones (17), A.3 autorización por recurso (20), A.4 PostgreSQL/auditoría (25) y A.5 aceptación conjunta (15), sin reemplazar los 15 criterios originales. Los 74 criterios previos conservan sus resultados históricos.

La arquitectura usa Keycloak como emisor OIDC y autoridad de MFA, BFF con cookies seguras y sesiones opacas PostgreSQL, identidad local issuer/subject, permisos desde PostgreSQL y ámbito organizacional resuelto en servidor. Los servicios usan Client Credentials y registro local; no adquieren privilegios humanos. Bootstrap y recuperación son CLI local restringido, no autorregistro administrativo.

API, worker, migrator y bootstrap tienen conexiones independientes; owner NOLOGIN separa propiedad de operación. La auditoría admite inserciones y rechaza mutaciones históricas operacionales. Cambio y auditoría obligatoria se confirman juntos. Un fallo total de PG no permite prometer auditoría persistente.

La evidencia final es **227 PASSED, cero fallos y omisiones**, 289,138 s JUnit, más Keycloak real y fallos controlados. Contraseñas/OTP incorrectos y replay, BOLA entre dos organizaciones, servicios fuera de ámbito, revocación, último administrador y SQL privilegiado se verifican negativamente.

Se corrigieron errores de identidad 500 sin correlación, falta de MFA demostrado, dos dependencias con avisos, reconexión del coordinador de fallos y cobertura del inventario. Todas las correcciones tienen regresión; el primer intento integral fallido se conserva.

Gitleaks revisa candidatos e historial y pip-audit no detecta vulnerabilidades Python conocidas. Docker Scout de imágenes está BLOCKED por sesión Docker Hub; no es un resultado satisfactorio ni una conclusión sobre paquetes OS. [Validación y límites](evidence/SECURITY_VALIDATION.md).

No se declara producción: TLS PostgreSQL e instalación final van a F02 según V14; CI/DevSecOps completo a F01-D; siguen H2/start-dev, usuario OS compartido y retención operacional. Aprovisionar/desactivar usuarios sigue siendo CLI local; no se construyó CRUD HTTP empresarial. El permiso users:manage no implica una ruta web de escritura inexistente.

[15 criterios originales](F01-A_ACCEPTANCE.md) · [A5](F01-A5_ACCEPTANCE.md) · [Informe detallado](F01-A5_REPORT.md) · [Trazabilidad](evidence/F01-A_TRACEABILITY.json) · [Hallazgos](evidence/SECURITY_FINDINGS.json).

Se recomienda avanzar a F01-B después de aprobar formalmente el cierre de F01-A. No se avanzó automáticamente ni se hizo commit, push o merge.
