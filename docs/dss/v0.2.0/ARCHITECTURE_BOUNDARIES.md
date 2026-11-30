# Fronteras de dominio y contratos

Los adaptadores se conectan por puertos del monolito. Los workers son procesos separados. Usar ID de organización y de correlación, revisión del esquema, contexto de identidad y tiempos UTC. La persistencia de casos e incidentes permanece en PostgreSQL. Las referencias de telemetría permanecen en su fuente.

| Puerto | Entradas | Salidas y garantías |
|---|---|---|
| Model Gateway | Tarea, modelo permitido, referencias, esquema, presupuesto y deadline. | Resultado validado, abstención o fallo tipado. Identificar digest y configuración. |
| Event Bus | Sobre versionado con identidad, fuente y causalidad. | Recibo durable tras commit y entrega al menos una vez. Orden por agregado donde sea exigible. |
| Connector | Configuración acotada, credencial referenciada y cursor. | Evento canónico, origen verificable, resultado de salud o error tipado. |
| Agent Registry | Identidad lógica, manifiesto versionado, capacidades y autorización. | Versión inmutable, estado y auditoría. La revocación impide nuevas tareas. |
| Policy Engine | Acción tipada, identidad, alcance, revisión y evidencias. | Decisión permitida o denegada y motivos auditables. El modelo no es autoridad. |
| Incident Engine | Alerta o hallazgo, agregado, versión y actor. | Caso o transición validada con ID estable. La creación no depende de IA. |
| Notification Provider | ID de aviso, payload sanitizado y canal permitido. | Recibo, fallo transitorio, permanente o ambiguo. Preservar idempotencia de dominio. |
| Knowledge Provider | Consulta acotada, contexto de acceso, versión y límite. | Fragmentos con ACL, referencia, fuente y vigencia. |

Escalar primero por procesos de workers e inferencia. Separar servicios si sus objetivos de disponibilidad o contención de recursos difieren. Conservar IDs, esquema y auditoría al migrar un agregado. Usar replicación o spool por sede según RPO y ventanas de replay medidas.
