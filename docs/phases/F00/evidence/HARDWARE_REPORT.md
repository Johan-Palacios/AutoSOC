# Diagnóstico de hardware

Medición del 28 de noviembre de 2026. Windows se consultó mediante CIM y Ubuntu mediante `lscpu`, `free`, `df` y comprobaciones de dispositivos.

| Recurso | Windows físico | Ubuntu WSL 2 |
|---|---|---|
| CPU | AMD Ryzen 7 5800HS, x64, 8 núcleos, 16 hilos | 16 CPU lógicas visibles, AMD-V y Microsoft Hypervisor reportados. |
| RAM | 42 311 270 400 B visibles, 39,4 GiB. Unos 14,8 GiB libres en la muestra. | 19 GiB asignados, 18 GiB disponibles en la muestra inicial. |
| Swap | Archivo de paginación de Windows fuera del ensayo. | 5 GiB, 0 usados en la muestra inicial. |
| Discos | Unos 61 GiB libres en C y 58 GiB en G antes de descargar el laboratorio. Docker Desktop almacena el VHDX en C. | Volumen raíz virtual de 251 GiB, 176 GiB disponibles. Su capacidad virtual excede el espacio libre del host. |
| GPU | AMD Radeon integrada, driver 31.0.21923.1000. VRAM dedicada sin medición fiable. | `/dev/dxg` presente. Sin GPU NVIDIA ni aceleración de Ollama demostrada. |

## Propuesta para WSL

La configuración global actual entrega aproximadamente 19 GiB a WSL. Como punto de partida conservar un presupuesto similar a `memory=20GB`, `processors=12`, `swap=5GB` en `[wsl2]` y mantener NAT. Usar también los límites de cada contenedor. Si el host requiere RAM para VMware, correr una VM por vez y repetir las mediciones antes de elevar el límite de WSL. La propuesta no se aplicó. [Configuración avanzada de WSL](https://learn.microsoft.com/windows/wsl/wsl-config)
