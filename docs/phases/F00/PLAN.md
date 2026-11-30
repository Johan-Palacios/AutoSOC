# F00 · Plan de ejecución

Validar una ruta local, asequible y extensible de detección hasta creación de caso, análisis y aviso. El entorno de desarrollo es Windows con Ubuntu WSL 2. El destino de producción es Linux nativo.

1. Inventariar el repositorio, importar el DSS v0.1.0 y diagnosticar host, WSL y Docker.
2. Seleccionar y fijar artefactos desde fuentes oficiales. Preparar Wazuh, PostgreSQL y Ollama en el proyecto local `autosoc-f00`.
3. Probar cada interfaz con mínimos privilegios. Validar Windows y Linux únicamente en las VMs de VMware autorizadas cuando estén disponibles.
4. Demostrar persistencia, concurrencia, análisis estructurado, notificación sanitizada y continuidad ante fallos.
5. Revisar dimensionamiento, amenazas, contratos y trazabilidad. Preparar el DSS v0.2.0 y emitir el veredicto según [aceptación](ACCEPTANCE.md).

El estado y los bloqueos de la fase se registran en [STATUS](STATUS.md). Los cambios de sistema, instalaciones de agentes y descargas de modelos grandes requieren autorización específica. El cierre de F00 no inicia F01.
