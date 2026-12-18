# Orquestación de desarrollo de AutoSOC

La [configuración de proyecto de Codex](../../.codex/config.toml) selecciona `gpt-6.2-sol` con razonamiento medio para la coordinación y `gpt-6-luna` como ejecutor predeterminado. El límite es de tres subagentes simultáneos. Aplica la política también al seleccionar modelos explícitamente en clientes que disponen de esa opción.

- Sol decide sobre arquitectura y seguridad, integra los cambios y verifica las evidencias antes de emitir el veredicto. Usa razonamiento alto cuando la complejidad lo justifique.
- Luna implementa cambios delimitados, pruebas y documentación. Usa esfuerzo bajo para trabajo mecánico y medio para implementación. Devuelve las decisiones complejas al coordinador.
- Asigna propietarios exclusivos para archivos compartidos. Entrega a cada agente el objetivo, rutas, restricciones y comprobaciones aplicables. Coordina builds y regresiones pesadas para evitar duplicarlas.
- Cada entrega recoge ID, modelo solicitado y efectivo, estado, archivos, pruebas, resultados, evidencias, bloqueos y próxima acción. Registra `UNKNOWN` cuando un dato no sea observable. El coordinador registra las decisiones y conserva el progreso en el seguimiento de la fase.

Esta política se aplica al equipo que desarrolla AutoSOC. Los agentes SOC del producto se rigen por su diseño y sus controles de seguridad.

Referencia: [Subagentes de Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents).
