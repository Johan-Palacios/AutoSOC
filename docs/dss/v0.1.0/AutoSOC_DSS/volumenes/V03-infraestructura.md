# V03 · Infraestructura, redes y despliegue
Versión 0.1.0 · 2026-11-26 · Diseño propuesto · V02, V11

## Topologías y zonas
Lite: mantener router/firewall existente, host Linux dedicado en LAN administrativa o VLAN SOC. Si no hay VLAN, filtrar por host y no exponer servicios internos. Business: VLAN de usuarios 10.20.10.0/24, servidores 10.20.20.0/24, SOC 10.20.30.0/24, administración 10.20.40.0/24, DMZ 10.20.50.0/24, IA 10.20.60.0/24 (ejemplos, evitar solapamientos). Enterprise: separar almacenamiento y mensajería, balanceadores y enlaces redundantes; Distributed: CIDR único por sede o NAT gestionado, VPN site-to-site, spool local. Laboratorio aislado sin rutas a producción. La interfaz de administración del firewall solo es accesible por red de administración y ejecutor específico. OPNsense basado en FreeBSD, VM o hardware con NIC adecuadas; no es un contenedor Linux [R07]. Suricata integrado o sensor pasivo con SPAN/TAP; IPS solo tras pruebas de throughput, pérdida y reversión. El sensor no ve tráfico que no pasa por su punto de captura; TLS limita visibilidad de payload.

## Matriz de comunicaciones
Los puertos de AutoSOC son propuestas; los de Wazuh corresponden a documentación [R02–R04]. Permitir por identidad/red y dirección, no publicar todos por defecto. DNS/NTP aprobados, certificados con SAN y CA propia/empresarial, reloj UTC. VPN no reemplaza autenticación de aplicación.

| Origen → destino | Puerto/protocolo | Propósito / seguridad |
|---|---|---|
| Operador VPN/admin → proxy | TCP 443 HTTPS | UI/API, OIDC MFA, TLS |
| Proxy → API | TCP 8000 HTTP/TLS interno | Solo red privada, identidad del proxy |
| Endpoint → Wazuh Manager | TCP 1514 | Telemetría, claves de agente y protocolo cifrado Wazuh |
| Endpoint → Manager | TCP 1515 | Registro si se habilita ese método; limitar origen/ventana |
| Broker de alta → Manager API | TCP 55000 HTTPS | Alta y estado, cuenta acotada; nunca al navegador |
| Manager/Filebeat → Indexer | TCP 9200 HTTPS | Indexación TLS, identidad de servicio |
| Dashboard Wazuh → Manager/Indexer | TCP 55000/9200 | Red interna TLS, permisos de lectura/configuración según rol |
| Nodos Wazuh → pares | TCP 1516 | Clúster, restringido a miembros |
| Indexer → pares | TCP 9300 por defecto según configuración | Transporte de clúster TLS, confirmar en PoC |
| Firewall → colector | TCP 6514 TLS si soportado; 514 TCP/UDP solo segmento confiable | Syslog, etiquetar fuente; UDP sin garantía |
| Conector Wazuh → API ingesta | TCP 443/8000 según zona | mTLS o credencial de servicio, recepción durable |
| API/workers → PG | TCP 5432 | TLS entre hosts, roles por módulo |
| Gateway → Ollama | TCP 11434 | Red IA privada, proxy autenticado entre hosts; sin publicación WAN |
| Workers → NATS futuro | TCP 4222 | TLS, credencial y ACL de subjects |
| Colector remoto → central | TCP 443 | VPN+mTLS, spool y ACK |
| Ejecutor → firewall | TCP 443 | API HTTPS, credencial de alcance limitado |
| Bot → Telegram | TCP 443 | Solo salida HTTPS, DNS/egress restringido |
| Servicios → DNS/NTP | 53 TCP/UDP, 123 UDP | Resolvedores/reloj aprobados |
| Monitor → exporters | Puertos configurados explícitamente | Lectura privada, autenticación según componente |

## Perfiles Compose y responsabilidades
`core` incluye proxy, API, worker ingesta/casos, PG, identidad y UI; Wazuh usa stack oficial fijado. `ai` añade gateway/worker y Ollama local o remoto; `network` añade colector; `incident-management` amplía casos, no elimina casos básicos; `threat-intelligence`/`monitoring`/`backup` añaden workers; `lab` se instala en otro proyecto/red; `full` es selección de perfiles, no un requisito. No usar Docker socket en API/IA ni montar volúmenes de host amplios. Imágenes con UID no privilegiado cuando el proveedor lo soporte, drop capabilities, filesystem read-only si compatible, tmpfs y límites; no imponer controles incompatibles a Wazuh sin pruebas. Montar claves de solo lectura y limitar permisos host. Healthcheck verifica el servicio real, readiness verifica dependencias; reinicio con límite y alerta, no bucle invisible.

## Instalación (runbook de diseño, no ejecutable aún)
1. Inventariar activos, autorización, riesgos y presupuesto; reservar host, IP, DNS, NTP, almacenamiento de backup y cuenta de soporte.
2. Verificar CPU/arquitectura, memoria, disco/IOPS, kernel, compatibilidad Docker Engine/Compose, puertos libres y espacio de retención. Wazuh indexer requiere preflight de parámetros de kernel según guía oficial [R02]; no aplicar cambios sin aprobación del host.
3. Validar manifiesto de versiones, firmas/digests disponibles, SBOM, licencias y dependencias; descargar desde origen aprobado o importar paquete offline comprobado.
4. Crear secretos aleatorios y CA/certificados adecuados. No usar contraseñas de ejemplo del stack Wazuh; guardar credenciales fuera de Git, cifrar respaldo y restringir archivos.
5. Desplegar Wazuh oficial, validar salud e indexación; desplegar PG/IdP, aplicar migraciones, proxy/API/UI y workers. Ejecutar comprobación RBAC, TLS y ausencia de puertos públicos.
6. Inicializar organización y administrador MFA por token de bootstrap único; revocarlo. Registrar conector, primer endpoint y prueba de alerta sintética. Habilitar IA solo tras comprobar RAM, modelo local y validación JSON; Telegram es opcional.
7. Guardar reporte de instalación sanitizado, respaldo inicial y prueba de restauración. Fallo: conservar volumen y diagnóstico, no recrear secretos ni destruir datos al reintentar. Instalar por estados `preflight→configured→started→verified`, lock de instalación y checkpoints.

## Firewall e IDS/IPS
Adaptador anuncia capacidades `read_logs`, `read_state`, `propose`, `apply_temporary_block`, `verify`, `revert`; no declarar una capacidad si firmware/permisos no la soportan. OPNsense tiene API de automatización para reglas soportadas, no todas las reglas son necesariamente visibles [R07]. Modo inicial read-only. Para respuesta futura: alias dedicado de contención, TTL y reconciliación, identidad mínima, validar activo/IP contra lista protegida, aprobación y reversión; si la API no permite granularidad suficiente, mantener modo manual. nftables se administra en host autorizado, respetando las reglas creadas por Docker [R08]; no deshabilitar filtrado automático sin sustituto probado. Suricata EVE/alertas mediante archivo/forwarder autorizado, probar decoders reales. Zeek opcional para metadatos; WAF Coraza opcional para apps propias; no exigirlos a pymes.

## Evolución a K3s/Kubernetes
Solo cuando varios hosts y equipo operativo lo justifiquen. Deployments API/workers, StatefulSets u operadores soportados para servicios con estado, PVC con clase de almacenamiento probada, Ingress privado, NetworkPolicy con CNI que la aplique, identidades de servicio, RBAC, secretos cifrados, ResourceQuota, probes, anti-afinidad, disruption budgets y nodos GPU. HPA basado en backlog/latencia para workers; no replicar PG/Wazuh por simple aumento de `replicas`. Usar topologías soportadas y pruebas de restauración y failover. No desplegar laboratorio vulnerable en namespace de producción.
