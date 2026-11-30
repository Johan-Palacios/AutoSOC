# Registro de riesgos de F00

Probabilidad e impacto cualitativos del laboratorio y del próximo piloto. Los responsables indican roles previstos.

| Riesgo | Prob. | Impacto | Mitigación y criterio de cierre | Responsable |
|---|---|---|---|---|
| F00-R01 Disco físico se llena antes que el VHDX | Alta | Alto | Preflight de disco real, rotación, retención, reserva y alarma. Repetir análisis con VMs activas. | Infraestructura |
| F00-R02 CPU/VRAM insuficientes para análisis oportuno | Alta | Medio | Medir baseline y latencia. Caso y aviso deterministas. Inferencia diferida o nodo separado. | Responsable de IA |
| F00-R03 Sin VMs Windows/Linux autorizadas para F00.05 | Confirmada | Alto | Usuario prepara VMware. Probar ambas plataformas y repetir E2E. | Mantenedor |
| F00-R04 Telegram sin destino autorizado | Confirmada | Medio | Adaptador y simulador, salida real solo con chat y credencial local autorizados. | Operación SOC |
| F00-R05 Secreto, API o Dashboard expuestos | Media | Alto | Bind privado, CA, identidades separadas, credencial generada, rotación y revisión. | Seguridad |
| F00-R06 Entrada falsa o prompt injection | Alta | Alto | Citas y métricas, modelo sin permisos, auditoría y revisión humana. | Seguridad e IA |
| F00-R07 Pérdida de alertas tras caída de una fuente | Media | Alto | Inbox/outbox, spool, cursor con solapamiento, replay idempotente y reconciliación. | Ingeniería de datos |
| F00-R08 Licencia o dependencia no verificada | Media | Alto | SBOM por digest, avisos y condiciones por artefacto, control de actualizaciones. | Mantenedor |
| F00-R09 WSL o NAT limita ensayos de sensor y sucursal | Alta | Medio | Linux nativo para piloto. Prueba VMware y banco de red independiente en F09. | Redes |
| F00-R10 Daño o pérdida del host único | Media | Alto | Validar restauración en otro host, respaldos externos y gates RPO/RTO. | Operación |
| F00-R11 Duplicado visible tras timeout de Telegram | Media | Bajo | ID estable, reintentos acotados y operación manual cuando entrega queda ambigua. | Operación SOC |
| F00-R12 Aislamiento insuficiente al escalar | Media | Alto | Instancias separadas, identidad por organización y pruebas de autorización antes de habilitar un perfil compartido. | Seguridad |
| F00-R13 Entrada dinámica de Wazuh durante paginación | Media | Medio | Lectura acotada en F00. En producción usar cursor persistente y solapamiento. Evaluar PIT según versión y permisos. | Conector |
