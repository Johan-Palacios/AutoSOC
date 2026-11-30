# Validación de Wazuh 4.14.11

Fecha 2026-11-28. Se descargaron y fijaron Manager, Indexer y Dashboard a partir del Compose single-node oficial. El kernel de Docker Desktop expuso `vm.max_map_count=262144`, con 16 CPU, 19,2 GiB de RAM y 64,7 GB libres en la unidad física C antes del despliegue. Se usaron credenciales y CA nuevas para el laboratorio. Los puertos administrativos se limitaron a loopback. Se desactivó Active Response en la configuración experimental.

| Ensayo | Resultado observado |
|---|---|
| Salud y comunicación | Los tres contenedores pasaron sus health checks. Indexer respondió `green`. |
| Dashboard | Autenticación de laboratorio por HTTPS devolvió HTTP 200 y cookie de sesión. |
| TLS | Windows y Ubuntu usan certificados de laboratorio por CA y nombre/IP. Las claves de Manager se copian a un volumen privado escribible antes del arranque. |
| Evento | Regla de laboratorio 100101 detectó el marcador benigno en un archivo local del Manager. El documento estuvo disponible en el Indexer tras reiniciar los servicios. |
| Memoria y CPU | Una muestra saludable dio Manager 449,5 MiB y 16,72 % CPU, Indexer 1,628 GiB y 1,01 % CPU, Dashboard 159,7 MiB y 0,35 % CPU. Los porcentajes de Docker pueden superar 100 % en cargas multicore. |
| Disco | `du` observó 2 MiB en logs y 15 MiB en la ruta var y 10 712 MiB en la cola local del Manager y 3 MiB en la ruta de datos del Indexer en una muestra. Hay otros volúmenes y la E/S acumulada no mide tamaño residente. |
| Recuperación | Se recreó Manager para corregir el montaje TLS y se reiniciaron los tres servicios al rotar los certificados. Indexer repobló shards y recuperó estado verde. |

Una clave TLS montada solo lectura directamente sobre el destino hizo fallar el intento inicial. La imagen de Wazuh ajusta sus permisos al arrancar. El generador actual siembra la clave en un volumen privado escribible. Se añadieron las extensiones X.509 de identificación y uso de clave que exige la validación estricta de Python 3.14. La asignación de políticas también requirió subir el timeout del API del contenedor experimental y reutilizar la política oficial de lectura de grupos. El tiempo de recuperación varió en WSL con inferencia activa y arranque de otros servicios.

La fuente probada para la regla fue el propio Manager de laboratorio. La recepción desde Windows y Linux por agente sigue en [ENDPOINT_VALIDATION](ENDPOINT_VALIDATION.md). [Versión y configuración upstream](https://github.com/wazuh/wazuh-docker/releases/tag/v4.14.11) · [Generador reproducible](../../../../experiments/f00/wazuh/prepare.py)
