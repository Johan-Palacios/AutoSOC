# Validación de Docker y Compose

Estado **PASSED** el 28 de noviembre de 2026. Se recuperó el Docker Desktop instalado iniciando el backend. Contexto efectivo `desktop-linux`, Docker cliente y servidor 29.9.2, Compose 5.6.1, 16 CPU lógicas y 20 654 481 408 B de RAM visibles en el daemon. El socket predeterminado de Ubuntu no estaba activo. Se utilizaron el CLI de Windows para Compose y el loopback local desde Ubuntu y Windows.

| Comprobación | Resultado |
|---|---|
| Registro | PostgreSQL y Wazuh se descargaron en las versiones fijadas. Los digests se registraron en el [lock](../../../../experiments/f00/images.lock.yaml). Ollama 0.40.4 se reutilizó por digest. |
| Proyecto | Se crearon redes, servicios y volúmenes exclusivos con la etiqueta Compose `autosoc-f00`. |
| DNS interno | `getent hosts ollama` respondió desde PostgreSQL en la red del proyecto. |
| Health y acceso | PostgreSQL y Ollama pasaron health checks y aceptaron conexiones en los puertos de loopback del laboratorio. |
| Límites | Docker reportó 805 306 368 B para PostgreSQL y 8 589 934 592 B para Ollama. Un contenedor temporal de 32 MiB terminó con código 137 intentando asignar 64 MiB. PostgreSQL seguía saludable. |
| Reinicio y persistencia | Se reinició PostgreSQL y se recuperaron el caso sintético, el identificador, la auditoría y la deduplicación. |
| Almacenamiento | La unidad Windows C aloja el VHDX. Tenía 64,7 GB libres antes de Wazuh y 38,6 GB antes de descargar el modelo de 1.7B. El espacio libre incluye la variación del host. |

Docker Desktop queda como runtime del laboratorio. Docker Engine nativo se mantiene como objetivo de producción. Si se instala en otro host, confirmar un solo engine, usar el repositorio oficial para Ubuntu y validar allí el kernel, bind mounts, red y permisos antes de repetir la suite. [Instalación oficial](https://docs.docker.com/engine/install/ubuntu/)
