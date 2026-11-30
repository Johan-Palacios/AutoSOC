# Modelo de amenazas de AutoSOC · F00

Fecha de revisión 2026-11-28. Extiende [V10 del DSS](../dss/v0.1.0/AutoSOC_DSS/volumenes/V10-seguridad.md) con los límites del laboratorio y los controles que deben entrar en F01. Los activos son identidades de usuarios y dispositivos, datos operacionales de PostgreSQL, alertas y referencias de evidencias, secretos y certificados, y artefactos de software y modelos.

| Límite de confianza | Amenaza STRIDE | Controles desde F01 | Prueba de aceptación inicial |
|---|---|---|---|
| Endpoint → Wazuh | Suplantación, replay, telemetría manipulada | Identidad por agente, enrolamiento de un solo uso en el control plane, revocación, origen y reloj registrados. | Rechazar identidad revocada, aislar replay y conservar origen. |
| Wazuh → conector | Elevación, lectura excesiva, falsificación | Certificados verificados, identidades separadas para lectura y alta, scope de índices y operaciones, límite de consulta. | CA no confiable y operación fuera del rol rechazadas. |
| Conector → inbox y workers | Manipulación, pérdida, denegación, repudio | Esquema y tamaño de entrada, identidad común, ACK después del commit, dedupe, leases y auditoría. | Dos workers procesan sin doble efecto, credencial incorrecta se rechaza, fallo de persistencia se recupera. |
| Evidencia → IA | Prompt injection, hallazgos inventados, exfiltración | Evidencia delimitada y minimizada. Inferencia local sin API administrativa, herramientas, secretos ni salida al exterior. Esquema y citas verificados. | Entradas adversariales inertes y referencias ajenas rechazadas. Crítico llega a caso con IA caída. |
| Outbox → Telegram | Divulgación, suplantación, duplicados | Destino permitido, plantilla fija sanitizada, secretos locales, timeout, registro del resultado sin token. | Capturar cuerpo de cinco campos y verificar retry con 429. |
| Operador → plano de control | Robo de sesión, elevación, repudio | OIDC, RBAC con denegación por defecto, restricciones de organización, TLS, MFA para administración, auditoría de cambios. | Scopes incorrectos y acceso cruzado denegados con registro de auditoría. |
| Host → Docker | Socket privilegiado, fuga de puertos, consumo de recursos | Socket reservado al operador. Contenedores con permisos acotados, loopback o red privada y límites. | Revisar exposición en Compose y demostrar fallo dentro del límite experimental. |
| Dependencias y modelos | Cadena de suministro y modelo comprometido | Fijar imágenes por digest, hash de modelos, procedencia, SBOM, Trivy y Gitleaks en gates de F01. Registrar licencias y cambios de prompt. | Reject tag flotante y fixtures de secretos. Revisar contenido y evaluación antes de activar un artefacto nuevo. |
| Organizaciones y sedes | Lectura o modificación entre organizaciones | Instancias separadas en primera edición. Sitios remotos con identidad individual y políticas explícitas. | Pruebas cruzadas de autorización de API, jobs y evidencia antes de activar un perfil compartido. |

El modelo no recibe credenciales, acceso al socket Docker ni herramientas para actuar sobre infraestructura. Una conclusión de IA conserva su estado de revisión y sus referencias. El SIEM conserva reglas y recepción, y la persistencia y el aviso crítico conservan su flujo ante fallo de IA.

Ver [registro de riesgos y responsables](../phases/F00/RISK_REGISTER.md).
