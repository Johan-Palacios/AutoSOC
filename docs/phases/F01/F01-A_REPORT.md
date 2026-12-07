# Cierre técnico integral F01-A

Fecha de consolidación: 2026-12-05. Cierre formal aprobado por el mantenedor el 2026-12-06: **F01-A COMPLETED, GO dentro del alcance de identidad y seguridad validado.** F01 permanece IN_PROGRESS.

Se consolidan A.1 OIDC (12 criterios), A.2 bootstrap/identidad/sesiones (17), A.3 autorización por recurso (20), A.4 PostgreSQL/auditoría (25) y A.5 aceptación conjunta (15), sin reemplazar los 15 criterios originales. Los 74 criterios previos conservan sus resultados históricos.

La arquitectura usa Keycloak como emisor OIDC y autoridad de MFA, BFF con cookies seguras y sesiones opacas PostgreSQL, identidad local issuer/subject, permisos desde PostgreSQL y ámbito organizacional resuelto en servidor. Los servicios usan Client Credentials y registro local; no adquieren privilegios humanos. Bootstrap y recuperación son CLI local restringido, no autorregistro administrativo.

API, worker, migrator y bootstrap tienen conexiones independientes; owner NOLOGIN separa propiedad de operación. La auditoría admite inserciones y rechaza mutaciones históricas operacionales. Cambio y auditoría obligatoria se confirman juntos. Un fallo total de PG no permite prometer auditoría persistente.

La evidencia final revalidada es **230 PASSED, cero fallos y omisiones**, 146,682 s JUnit, más harness reales separados A1/A2/A3/A4 (6/18/20/15 observaciones) y un recorrido integrado A3/A4/A5 satisfactorio. Los 15 valores A4 son observaciones del ejecutor, no escenarios independientes. Contraseñas/OTP incorrectos y replay, bearer humano sin autoridad BFF, filtros adversariales, cursor entre actores, BOLA entre dos organizaciones, servicios fuera de ámbito, revocación, último administrador y SQL privilegiado se verifican negativamente.

Se corrigieron errores de identidad 500 sin correlación, falta de MFA demostrado, dos dependencias con avisos, reconexión del coordinador de fallos y cobertura del inventario. Todas las correcciones tienen regresión; el primer intento integral fallido se conserva.

Gitleaks revisa candidatos e historial y pip-audit no detecta vulnerabilidades Python conocidas. El inventario incluye Origin, motivo de exposición y restricciones de producción; identifica que OpenAPI/Swagger/ReDoc siguen públicos por defecto y deben restringirse antes de producción. Docker Scout de imágenes está BLOCKED por sesión Docker Hub; no es un resultado satisfactorio ni una conclusión sobre paquetes OS. [Validación y límites](evidence/SECURITY_VALIDATION.md) · [Inventario de rutas](evidence/F01-A5_ROUTE_INVENTORY.json).

No se declara producción: TLS PostgreSQL e instalación final van a F02 según V14; CI/DevSecOps completo a F01-D; siguen H2/start-dev, usuario OS compartido y retención operacional. Aprovisionar/desactivar usuarios sigue siendo CLI local; no se construyó CRUD HTTP empresarial. El permiso users:manage no implica una ruta web de escritura inexistente.

[15 criterios originales](F01-A_ACCEPTANCE.md) · [A5](F01-A5_ACCEPTANCE.md) · [Informe detallado](F01-A5_REPORT.md) · [Trazabilidad](evidence/F01-A_TRACEABILITY.json) · [Hallazgos detallados](evidence/SECURITY_FINDINGS.json).

El mantenedor autorizó iniciar F01-B. La regresión de línea base ejecutada el 2026-12-06 sobre `8564b97` dio 230 PASSED, cero fallos y cero omisiones en 120,74 s, con migraciones limpias y PostgreSQL de F01 aislado. Esta comprobación no cambia ni sustituye los resultados históricos de A.1–A.5. El GO no certifica producción; se mantienen TLS PostgreSQL productivo en F02, límites de laboratorio y las excepciones F00.
