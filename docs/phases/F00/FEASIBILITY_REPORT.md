# Factibilidad de AutoSOC

AutoSOC es viable para desarrollo y pruebas de integración en el equipo Windows/WSL observado. El daemon ejecutó Manager, Indexer, Dashboard, PostgreSQL y Ollama simultáneamente. La operación simultánea sirve para validar interfaces y modo degradado, con latencia variable bajo carga y reinicios. Linux nativo continúa como destino de producción.

| Observación | Muestra del laboratorio |
|---|---|
| Wazuh en estado saludable | Manager 449,5 MiB, Indexer 1,628 GiB y Dashboard 159,7 MiB, con límites 3/4/2 GiB respectivamente. |
| PostgreSQL | 36,9–46,5 MiB en muestras de salud y actividad. Límite 768 MiB. |
| Ollama 4B | Aproximadamente 5,51–6,16 GiB del contenedor según carga y caché. Hasta 789 % CPU en una muestra. Límite 8 GiB. |
| Disco físico | La unidad C aloja el VHDX de Docker. El espacio libre varió de 64,7 GB antes de descargar Wazuh a 38,6 GB antes de descargar 1.7B. No se atribuye la variación total a AutoSOC. |
| Observabilidad | Se midió el rango de contenedores y E/S por snapshots. Las mediciones de perfiles empresariales necesitan un piloto independiente. |

Se corrió el camino sintético PostgreSQL de ingesta a caso con 25 eventos por tramo. A tasas programadas de 1, 5 y 10 alertas/s, el p95 medido durante inferencia y arranques fue 38,97, 43,20 y 43,71 s respectivamente. El programa es serial y el p95 incluye atraso respecto al instante de llegada programado. En una segunda corrida sin inferencia activa se midieron 53,99 s, 0,116 s y 0,117 s. La primera serie de esa corrida mostró un atasco inicial y las otras dos mejoraron. El contraste indica alta variabilidad en el entorno y exige ensayos sostenidos, workers concurrentes y un host Linux controlado para validar el SLO de 30 s. Las tasas no representan throughput aceptado.

PostgreSQL conserva el estado de Lite y una cola durable con exclusión concurrente y procesamiento idempotente. Telemetría y prioridad siguen a cargo de Wazuh. Local-first e IA opcional son compatibles con el diseño. La integración de Telegram sigue siendo opcional para operar el producto, mientras que su envío real es una condición de aceptación pedida para F00.

Escalar por workers, composición modular, separación de almacenamiento e inferencia, y finalmente colectores por sede. Decidir el traslado de colas a JetStream con evidencia de latencia, atraso y replicación. [Capacidad y TCO](CAPACITY_PLANNING.md) · [Arquitectura v0.2.0](../../dss/v0.2.0/ARCHITECTURE_BOUNDARIES.md) · [Cierre de F00](CLOSURE_REPORT.md)
