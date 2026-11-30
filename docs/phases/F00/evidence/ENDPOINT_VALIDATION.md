# Endpoints Windows y Linux

Estado **BLOCKED** para la recepción de telemetría Windows y Linux. El usuario preparará VMs en VMware. La evidencia del Manager con una fuente local de laboratorio se registra en el informe Wazuh y en el flujo integral.

## Ensayo reproducible en las VMs

1. Confirmar propietarios, nombres de VMs, red host-only y alcance. Verificar paquetes y versión de Wazuh Agent para cada SO. Habilitar únicamente los puertos de agentes en la interfaz privada de laboratorio.
2. Instalar los agentes autorizados en cada VM. Registrar agentes con identidad independiente, autenticación del Manager y grupo F00. Confirmar el estado desde Server API y la asignación de configuración.
3. Configurar FIM sobre una carpeta temporal de la VM. Modificar un archivo de prueba y registrar hora, agente, regla y referencia de Indexer. Repetir una vez por SO.
4. Detener y reanudar solo el agente de laboratorio. Confirmar cambio de conectividad y nueva telemetría. Revocar el agente de prueba, comprobar que su identidad anterior pierde acceso e incluir el resultado en auditoría.
5. Repetir el camino desde el fixture real hasta el caso y el canal Telegram de pruebas autorizado. Difundir únicamente evidencia sanitizada.

El asistente futuro indica plataforma y grupo, muestra un comando o paquete verificado, presenta un enlace local temporal, y confirma primer heartbeat y alerta antes de declarar el alta. Debe permitir cancelar, reintentar y revocar con historial. [Instalación de agente Wazuh](https://documentation.wazuh.com/current/installation-guide/wazuh-agent/index.html) · [Red del laboratorio](../NETWORK_FEASIBILITY.md)
