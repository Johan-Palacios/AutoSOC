# Diagnóstico del entorno

Fecha 2026-11-28. Windows 11 Home, build 26300, y WSL 2.7.14. Ubuntu 24.04.5 LTS x86_64, kernel 6.18.33.2-microsoft-standard-WSL2 y PID 1 systemd. NAT activo. DNS resolvió el registro Docker mediante `getent`, el endpoint HTTPS del registro respondió 401 (autenticación esperada) y GitHub Raw respondió 200. El kernel de Ubuntu informó `vm.max_map_count=1048576` y el del backend de Docker Desktop, `262144`.

| Herramienta | Windows | Ubuntu |
|---|---|---|
| Git | 2.45.1.windows.1 | 2.43.0 |
| Python | 3.14.3 | 3.12.3, paquete de Ubuntu |
| Node.js | 24.13.1 | No encontrado por la comprobación inicial |
| Docker / Compose | 29.9.2 / 5.6.1 | CLI de integración visible. El socket predeterminado no estaba disponible. |
| curl / OpenSSL | curl.exe utilizable | Ambos disponibles |

Desde el host y Ubuntu se usó el loopback del laboratorio para los servicios publicados de forma local. Se verificaron conexiones únicamente a servicios del proyecto o destinos HTTPS oficiales. El informe omite direcciones y procesos de otros servicios del host. [Red de WSL](https://learn.microsoft.com/windows/wsl/networking)

Diagnóstico reproducible en [scripts/diagnostics](../../../../scripts/diagnostics/).
