# Factibilidad de red

WSL 2 funciona en NAT en este equipo. El laboratorio Docker publica las interfaces de PostgreSQL, Ollama e interfaces administrativas Wazuh exclusivamente por loopback de Windows. Los contenedores del proyecto comparten una red de laboratorio para DNS y comunicación interna. La dirección virtual de un contenedor o de WSL no es una identidad persistente.

## Topología propuesta

```mermaid
flowchart LR
  E[VM Windows y VM Linux autorizadas] -->|1514 TCP telemetría y 1515 TCP enrolamiento| L[Manager en red privada de laboratorio]
  L -->|TLS| I[Indexer]
  O[Operador local] -->|HTTPS loopback o túnel autorizado| D[Dashboard]
  I -->|Lectura TLS| C[Conector]
  C --> P[(PostgreSQL)]
  F[OPNsense VM o firewall existente] -->|Syslog autorizado en F09| S[Colector de laboratorio]
  U[Suricata en Linux nativo] -->|EVE JSON en F09| S
```

Para VMware, crear una red host-only de laboratorio con un segmento que no colisione con Docker, WSL, VPN ni red corporativa. Habilitar 1514/1515 exclusivamente sobre la interfaz privada del laboratorio después de confirmar alcance, autenticación y filtros. Mantener API, Indexer y Dashboard en loopback o en una red de administración privada. Validar conectividad desde cada VM con una solicitud benigna y sin modificar router ni firewall de producción. El modo reflejado de WSL 2 se puede evaluar después si NAT impide el flujo. La evaluación no requiere un cambio global ahora. [Red de WSL](https://learn.microsoft.com/windows/wsl/networking) · [Puertos de Wazuh](https://documentation.wazuh.com/current/getting-started/architecture.html)

OPNsense es FreeBSD y se evalúa en VM independiente o hardware dedicado. El tráfico de Windows, VMware y Docker no queda visible por defecto a Suricata dentro de WSL. En F09 usar Linux nativo y una interfaz de prueba, tap o puerto espejo autorizados. Validar pérdida de captura y mapeo EVE JSON a reglas. Evaluar nftables en un host Linux experimental teniendo en cuenta reglas de Docker. Preferir Syslog TCP/TLS con fuente autenticada y buffer cuando el firewall lo soporte. Si solo está disponible UDP, medir pérdidas y duplicados. [Hardware de OPNsense](https://docs.opnsense.org/manual/hardware.html) · [Guía Suricata](https://docs.suricata.io/en/latest/) · [Docker y filtrado Linux](https://docs.docker.com/engine/network/packet-filtering-firewalls/)

Las pruebas de captura, throughput, red reflejada y topología de VMware quedan para la disponibilidad de las VMs y F09 según su alcance. La detección centralizada no necesita situar AutoSOC en la ruta del tráfico empresarial.
