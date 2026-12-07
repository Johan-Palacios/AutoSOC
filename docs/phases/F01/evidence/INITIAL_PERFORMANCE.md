# Medición inicial F01-B

El harness envió 100 eventos sintéticos al endpoint real con concurrencia máxima de 10 y después drenó 100 trabajos con el worker restringido.

| Medida | Observación |
|---|---:|
| Eventos enviados | 100 |
| HTTP 202 | 100 |
| Duplicados | 0 |
| Fallos | 0 |
| Duración total | 2.690 s |
| Rendimiento | 37.18 eventos/s |
| Latencia p50 | 257.06 ms |
| Latencia p95 | 331.27 ms |
| Latencia p99 | 394.35 ms |
| Jobs completados | 100 |

Es una única muestra local en Docker Desktop/WSL, no un benchmark de diseño ni un SLO. La medición puntual de memoria está en [F01-B_RESOURCE_USAGE.json](F01-B_RESOURCE_USAGE.json); no extrapolar a carga sostenida.
