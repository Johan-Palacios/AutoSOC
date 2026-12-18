# Validación del conector experimental

Fecha 2026-11-28. Se implementó el conector en [wazuh.py](../../../../experiments/lab/autosoc_lab/wazuh.py), con CA explícita, autenticación por Server API, lectura de Indexer, filtros temporales y paginación. Limita intervalo a 24 horas y cada consulta a 100 por página y 1000 documentos como máximo. Conserva el ID del documento, su localizador, hash de la proyección recibida y un sobre con correlación e identidad validado contra el DSS.

- **Indexer API real.** Un usuario restringido a `wazuh-alerts*` leyó 188 alertas en una consulta temporal, incluida la alerta benigna de la regla 100101. Se almacenan solo metadatos seleccionados.
- **Server API.** El conector autenticado obtuvo salud con los daemons principales en ejecución, un registro local y un grupo. Los roles rechazaron la configuración administrativa del Manager y los usuarios internos del Indexer. El ensayo sin la CA local rechazó el certificado del Indexer.
- **Pruebas.** Los fixtures verifican dos páginas, JSON Schema y repetición de IDs. El PoC lee Indexer directamente. Para F03 evaluar la integración JSON filtrada con spool, checkpoint persistente, solapamiento temporal y reconciliación de la estrategia del DSS.

La referencia hash se calcula sobre el subconjunto de campos consultados. El conector no ingiere todas las fuentes ni reemplaza el servidor Wazuh como autoridad de detección. [Server API](https://documentation.wazuh.com/current/user-manual/api/index.html) · [Indexer API](https://documentation.wazuh.com/current/user-manual/indexer-api/use-case.html) · [ADR-011](../../../adr/ADR-011-wazuh-alert-ingestion.md)
