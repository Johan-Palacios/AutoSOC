# Dimensionamiento de AutoSOC

El equipo de F00 tiene 39,4 GiB físicos visibles y el daemon Docker dispone de 19,2 GiB. C alberga el VHDX de Docker y tenía 64,7 GB libres antes de las imágenes de Wazuh. El espacio virtual libre de WSL no mide esa reserva. Mantener al menos 8 GiB de margen físico adicional al instalar Wazuh en el host experimental. Al sumar VMware, medir nuevamente y ejecutar una VM por vez durante el enrolamiento si la RAM o el disco se reducen.

## Perfiles orientativos

| RAM del equipo | Desarrollo y pruebas unitarias | Integración y producción candidata |
|---|---|---|
| 8 GB | Edición, contratos, fixtures y pruebas unitarias. | Pruebas de PostgreSQL aislado y Wazuh remoto. |
| 16 GB | Código y PostgreSQL local. | Wazuh single-node y Ollama por turnos, con VM externa. Lite nativo sin IA simultánea requiere piloto. |
| 32 GB | Wazuh, PostgreSQL e inferencia pequeña con límites. | Lite candidato. Una VM opcional si deja reserva para el host. |
| 64 GB | Laboratorio de integración más dos VMs de pruebas, sujeto a I/O y carga. | Business candidato con inferencia separable y almacenamiento dedicado. |
| 128 GB | Laboratorio de migración y pruebas con servicios separados. | Enterprise o Distributed como perfil de diseño. Añadir nodos y sedes según carga y RPO/RTO medidos. |

En el proyecto experimental se fijaron 3 GiB para Manager, 4 para Indexer, 2 para Dashboard, 0,75 para PostgreSQL y 8 para Ollama. Estos valores son límites y pueden coexistir en F00 según medición. Windows, WSL, Docker, herramientas de desarrollo y VMs tienen consumos distintos que se miden por separado. El backend definitivo y el frontend aún carecen de mediciones propias.

## Escenarios por volumen

Escenario ilustrativo de 0,2 EPS y 0,005 APS por endpoint. Retención de 30 días, evento promedio de 1 KiB, alerta de 4 KiB y factor 2 para la expansión. Cambiar estos parámetros por datos del piloto. La columna de eventos aplica solo si la política habilita guardar eventos crudos. Dimensionar también con margen para WAL, respaldos, reservas, evidencias selectivas, modelos y picos de escritura.

| Endpoints | EPS | APS | Alertas (GiB) | Eventos crudos (GiB) |
|---|---|---|---|---|
| 5 | 1.0 | 0.025 | 0.49 | 4.94 |
| 10 | 2.0 | 0.050 | 0.99 | 9.89 |
| 25 | 5.0 | 0.125 | 2.47 | 24.72 |
| 50 | 10.0 | 0.250 | 4.94 | 49.44 |
| 100 | 20.0 | 0.500 | 9.89 | 98.88 |
| 500 | 100.0 | 2.500 | 49.44 | 494.38 |

El cálculo es tasa × 86 400 × días × tamaño × expansión. Registrar alertas por regla, uso de disco diario y percentiles de alerta a caso. Registrar investigaciones por día, latencia por tarea, concurrencia y edad de la cola. Inferencia se dimensiona con una prueba en el modelo y cuantización elegidos.

## Umbrales de revisión

- Aumentar RAM si el sistema entra en swap sostenido o supera 80 % de memoria durante el piloto. Aumentar almacenamiento si la proyección de retención supera 70 % de la unidad.
- Separar Ollama si la cola de inferencia incumple el tiempo de investigación en el piloto o interfiere con detección. Comparar GPU y CPU por rendimiento y costo total medidos.
- Añadir workers cuando se acumule atraso con capacidad libre en PostgreSQL. Separar SQL si medición confirma que I/O o latencia de transacciones limita el flujo.
- Escalar Wazuh si la edad del índice, el volumen, la disponibilidad o los objetivos de recuperación lo exigen. Considerar JetStream ante backlog sostenido y contención medida, consumidores independientes o sedes con replicación. Mantener el inbox, outbox y dedupe durante una migración.

## Costos

TCO anual = amortización de hardware + energía + operación + copias/UPS + conectividad + soporte + licencias opcionales. A 45 W continuos, USD 0,20/kWh y cuatro horas mensuales a USD 10/h, un equipo reutilizado con USD 100/año de respaldo da unos USD 659/año. Un host nuevo de USD 500 a tres años, 50 W, cinco horas/mes y USD 150 de respaldo da unos USD 1004/año. Se trata de supuestos paramétricos del DSS. Medir potencia media con el piloto y cotizar capacidad antes de comprar. [V15 del DSS](../../dss/v0.1.0/AutoSOC_DSS/volumenes/V15-economia.md)
