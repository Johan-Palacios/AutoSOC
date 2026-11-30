# ADR-011 · Lectura de alertas Wazuh en F00

**Estado** Aceptado para el PoC. Revisión antes de F03.  
**Contexto** El DSS v0.1.0 propone integración JSON con spool y reconciliación por Indexer. La Server API sirve para salud e inventario. El PoC requiere una consulta reproducible de la alerta sin instalar un script de integración en el Manager.

**Decisión** Separar Server API para inventario y salud de Indexer API para leer alertas. Consultar un rango con páginas acotadas y conservar el origen, la identidad de documento y el hash de la proyección obtenida. La vía primaria futura del DSS sigue siendo un candidato para F03 y se decidirá con pruebas de retraso y entrega.

**Alternativas** Lectura directa de alertas JSON en disco, integración filtrada con spool y lectura por Indexer. El acceso a archivos crea un acoplamiento de despliegue. El spool resulta adecuado cuando es necesario tolerar conectividad intermitente. Indexer utiliza una API explícita y exige retención y permisos correctos.

**Consecuencias y riesgos** Puede haber retraso de indexación u omisión por retención. En F03 medir desfase, probar cursor durable y solapamiento, y verificar estabilidad con índices rotados. Reabrir si una alerta crítica supera el SLO, si el rol no puede limitarse o si el proveedor cambia el esquema. [Indexer API](https://documentation.wazuh.com/current/user-manual/indexer-api/use-case.html)
