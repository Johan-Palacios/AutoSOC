# AutoSOC — F01: Finalización integral de la fundación de ingeniería

## 1. Misión principal

Actúa como un equipo autónomo de ingeniería de software de nivel sénior, coordinado por un arquitecto principal y compuesto por agentes especializados en desarrollo, arquitectura, ciberseguridad, frontend, backend, QA, DevSecOps, documentación y auditoría técnica.

Tu responsabilidad es completar integralmente la fase F01 de AutoSOC en esta intervención.

No quiero continuar ejecutando F01 mediante instrucciones independientes para cada subfase.

F01-A y F01-B ya cuentan con GO técnico. Debes conservar estos resultados, completar las actividades restantes de F01-C y F01-D, resolver los incumplimientos correspondientes a F01 y ejecutar la aceptación integral.

Las subdivisiones existentes podrán utilizarse internamente como unidades de trabajo y trazabilidad, pero no como puntos de interrupción que requieran una nueva instrucción del mantenedor.

El objetivo es entregar F01 completa, funcional, integrada, probada y documentada.

## 2. Autorización del mantenedor

Autorizo:

- La ejecución integral de F01.
- El cierre formal de F01-B cuando su aceptación y evidencias respalden el GO técnico.
- La implementación completa de F01-C y F01-D.
- La corrección de defectos descubiertos durante la integración.
- La creación de pruebas y herramientas necesarias.
- La utilización de subagentes disponibles.
- La ejecución de tareas independientes en paralelo.
- La instalación local de dependencias de desarrollo necesarias, previa comprobación de compatibilidad, recursos y seguridad.
- La actualización de documentación, contratos y evidencias.
- La ejecución de la aceptación integral de F01.

No solicites autorización adicional para pasar de una actividad interna de F01 a otra.

Esta autorización no incluye:

- Push.
- Merge.
- Publicación del repositorio.
- Commits de implementación.
- Operaciones destructivas.
- Eliminación de datos persistentes.
- Exposición pública de servicios.
- Uso de servicios de IA de pago.
- Inicio de F02.

Conserva cualquier autorización documental anterior exclusivamente dentro de su alcance original.

## 3. Contexto actual del proyecto

Repositorio:

    /home/johan/workspace/autosoc

Rama activa reportada:

    main

HEAD de referencia:

    8564b97

Comprueba el HEAD real antes de trabajar.

Estado conocido:

### F00

- CONDITIONAL GO.
- 17/20 criterios.
- Agentes Windows y Linux reales pendientes.
- Telegram real pendiente.
- Recorrido integral endpoint real a notificación pendiente.

### F01-A

- GO técnico.
- 89/89 criterios complementarios.
- OIDC real.
- Keycloak.
- MFA humano obligatorio.
- Sesiones BFF.
- Identidades humanas y de servicio.
- Bootstrap transaccional.
- RBAC.
- Autorización por recurso.
- Restricciones organizacionales.
- Revocación.
- Roles PostgreSQL restringidos.
- Auditoría protegida contra mutaciones operativas.

### F01-B

- GO técnico dentro del alcance sintético y local.
- 239 pruebas PASSED.
- 0 FAILED.
- 0 SKIPPED.
- Contrato de ingesta versionado.
- Ingesta autenticada.
- Persistencia transaccional de alerta, caso, outbox, trabajo y auditoría.
- Idempotencia.
- Procesamiento durable.
- Workers restringidos.
- Recuperación tras reinicios.
- Consulta RBAC.
- Migración 0004.
- Sin drift.
- Registros históricos preservados.
- Gitleaks sin hallazgos.
- pip-audit sin vulnerabilidades Python conocidas según la ejecución reportada.

### Pendientes conocidos

- F01-C: interfaz gráfica funcional.
- F01-D: DevSecOps y aceptación.
- Docker Scout BLOCKED.
- CI remoto NOT RUN.
- uv lock --check no repetido por falta de disponibilidad de uv en PATH.
- Ruff no instalado.
- Lint Python no verificado.
- OpenAPI público por defecto.
- Rate limiting local por proceso.
- TLS PostgreSQL productivo correspondiente a F02.

### Estado de infraestructura

- PostgreSQL F01 saludable.
- Keycloak temporal de B detenido, con volumen conservado.
- Wazuh apagado.
- Ollama apagado.
- Recursos históricos de F00 preservados.

### Estado de Git

- main activa.
- Dos commits por delante de origin/main en el último informe.
- Cambios staged anteriores preservados.
- F01-B sin commit.
- Sin push ni merge.

Comprueba estos datos mediante inspección real.

No asumas que el estado histórico sigue siendo idéntico.

## 4. Metodología de trabajo autónoma

No limites esta intervención a generar un plan.

Después de inspeccionar el repositorio, ejecuta el trabajo.

Organiza internamente un backlog de actividades, dependencias, riesgos y criterios de aceptación.

Utiliza puntos de control persistentes dentro del repositorio para conservar el progreso y facilitar la recuperación de contexto.

Cada actividad debe contar con:

- Identificador.
- Objetivo.
- Archivos afectados.
- Dependencias.
- Responsable.
- Criterio de finalización.
- Estado.
- Evidencia.

Utiliza estados:

- PENDING.
- IN_PROGRESS.
- PASSED.
- FAILED.
- BLOCKED.
- NOT RUN.

Evita finalizar la intervención mientras existan actividades obligatorias técnicamente ejecutables.

Si aparece un bloqueo externo, documenta su causa y continúa con todas las actividades independientes.

No conviertas un bloqueo parcial en una interrupción general de F01.

No generes nuevas subdivisiones que requieran autorización del mantenedor.

## 5. Orquestación multiagente

Cuando el entorno permita utilizar subagentes, delega tareas independientes.

El agente principal deberá conservar la responsabilidad sobre:

- Arquitectura.
- Decisiones críticas.
- Seguridad.
- Contratos.
- Coordinación.
- Integración.
- Resolución de conflictos.
- Revisión de cambios.
- Aceptación final.

No delegues la aceptación integral exclusivamente a los mismos agentes que implementaron los componentes.

### Distribución recomendada

| Agente | Responsabilidad |
|---|---|
| Arquitecto principal | Coordinación, decisiones técnicas y aceptación |
| Frontend | Layout, diseño y componentes React |
| Integración | OIDC, BFF, MFA, cliente API y RBAC |
| QA | Pruebas unitarias, integración y navegador |
| DevSecOps | CI, lint, dependencias y seguridad |
| Documentación | Contratos, runbooks, informes y trazabilidad |
| Auditor | Revisión independiente de resultados |

Esta distribución es orientativa.

No crees agentes innecesarios cuando una tarea pueda completarse con menor coste mediante ejecución directa.

## 6. Optimización de modelos y consumo de tokens

Utiliza el modelo principal de mayor capacidad para:

- Decisiones arquitectónicas.
- Autenticación y autorización.
- Seguridad.
- Transacciones.
- Concurrencia.
- Resolución de defectos complejos.
- Integración.
- Auditoría final.

Cuando el entorno permita seleccionar modelos por subagente, utiliza modelos rápidos, ligeros o económicos para:

- Inventarios de archivos.
- Localización de funciones.
- Revisión de documentación.
- Generación de componentes repetitivos.
- Creación de fixtures.
- Pruebas sencillas.
- Actualización de tipos.
- Correcciones mecánicas.
- Formateo.
- Comparación de contratos.
- Clasificación de resultados.
- Preparación de informes.

No inventes nombres de modelos ni capacidades que el entorno no ofrezca.

Comprueba los modelos y mecanismos de delegación realmente disponibles.

Si no puedes seleccionar modelos por subagente, utiliza tareas delimitadas con contextos reducidos.

Si no existe soporte para subagentes, continúa de manera secuencial mediante el agente principal.

La falta de subagentes no constituye un bloqueo para F01.

## 7. Reducción del contexto redundante

No proporciones a todos los subagentes el DSS completo, todos los informes históricos y el historial entero del repositorio.

Entrega únicamente:

- Objetivo concreto.
- Archivos relevantes.
- Contratos aplicables.
- Restricciones.
- Criterios de aceptación correspondientes.
- Formato esperado de salida.

Solicita resultados estructurados y concisos:

    TASK_ID:
    STATUS:
    FILES_CHANGED:
    TESTS_EXECUTED:
    RESULTS:
    RISKS:
    BLOCKERS:
    NEXT_ACTION:

No solicites explicaciones extensas cuando sean suficientes resultados verificables.

Utiliza herramientas de búsqueda, inspección de archivos y ejecución de comandos para evitar cargar innecesariamente grandes cantidades de contenido.

Persiste las decisiones y resultados importantes en archivos.

No dependas exclusivamente de la memoria conversacional.

Evita repetir análisis que ya poseen evidencia vigente.

La optimización de tokens no debe reducir la calidad de las pruebas ni debilitar controles de seguridad.

## 8. Paralelismo seguro

Identifica actividades que puedan ejecutarse simultáneamente.

Por ejemplo:

- Diseño de componentes frontend.
- Inventario de contratos API.
- Preparación de CI.
- Revisión de dependencias.
- Diseño de pruebas.
- Documentación operacional.

No permitas que varios agentes modifiquen simultáneamente el mismo archivo, migración, configuración crítica o lockfile.

Define propietarios exclusivos por archivo o módulo.

Utiliza entornos aislados cuando sea necesario y cuando no comprometan el árbol de trabajo existente.

No crees múltiples copias pesadas del repositorio o de la infraestructura sin necesidad.

Integra los cambios mediante el agente principal.

No realices merges o commits sin autorización.

Evita ejecutar simultáneamente múltiples suites pesadas que puedan saturar WSL o Docker.

## 9. Inspección obligatoria

Revisa:

    AGENTS.md
    docs/dss/v0.2.0/
    docs/phases/F01/STATUS.md
    docs/phases/F01/F01-A_ACCEPTANCE.md
    docs/phases/F01/F01-B_PLAN.md
    docs/phases/F01/F01-B_ACCEPTANCE.md
    docs/phases/F01/F01-B_REPORT.md
    docs/phases/F01/evidence/
    docs/adr/
    docs/security/
    infrastructure/f01/
    apps/

Identifica:

- Requisitos oficiales de F01.
- Criterios originales de aceptación.
- Decisiones arquitectónicas.
- Contratos disponibles.
- Estado real de la API.
- Estructura del frontend.
- Automatizaciones existentes.
- Dependencias.
- Herramientas de calidad.
- Pendientes.
- Riesgos.
- Recursos disponibles.

Comprueba git status, HEAD, git diff, git diff --cached y archivos no rastreados.

Preserva los cambios staged existentes.

No utilices git add . indiscriminadamente.

## 10. Preservación documental

Conserva esta instrucción íntegra como especificación de ejecución integral de F01.

Ruta propuesta:

    docs/phases/F01/F01_COMPLETION_PLAN.md

Genera un registro persistente de ejecución:

    docs/phases/F01/F01_EXECUTION_STATE.md

Adapta estas rutas a las convenciones existentes.

Mantén actualizados:

- Plan.
- Actividades.
- Dependencias.
- Resultados.
- Decisiones.
- Hallazgos.
- Evidencias.
- Riesgos.
- Próximas acciones.

Si existe compactación de contexto, utiliza estos archivos para recuperar el estado sin repetir trabajo.

Conserva íntegros los planes históricos y matrices de aceptación de F01-A y F01-B.

No sustituyas los criterios existentes por una nueva numeración.

## 11. Cierre de F01-B

Comprueba los criterios B-001 a B-025.

Verifica especialmente:

- Ingesta autenticada.
- Idempotencia.
- Atomicidad.
- Conservación de severidad crítica.
- Outbox.
- Workers restringidos.
- Leases.
- Fencing.
- Recuperación tras reinicios.
- Readiness.
- Rendimiento inicial.
- Trazabilidad.
- Contratos para el frontend.

Si la aceptación respalda el GO técnico, registra su cierre formal conforme a la autorización proporcionada.

Si aparece un incumplimiento obligatorio, corrígelo.

No reconstruyas F01-A ni F01-B.

Ejecuta una regresión inicial de las 239 pruebas reportadas o de la línea base vigente si existe una posterior debidamente documentada.

Continúa automáticamente con la implementación restante.

## 12. Interfaz gráfica de AutoSOC

Implementa una aplicación web funcional conectada a la API real.

Respeta las tecnologías aprobadas en el DSS.

Utiliza React y TypeScript cuando correspondan al stack establecido.

Reutiliza las herramientas y componentes existentes.

Organiza el frontend modularmente:

- Autenticación.
- Layout.
- Cliente API.
- Componentes comunes.
- Alertas.
- Casos.
- Procesamiento.
- Identidades.
- Servicios.
- Roles.
- Auditoría.
- Configuración.
- Salud operacional.

No crees una demostración estática.

No utilices mocks como fuente de información en el funcionamiento normal de la aplicación.

Los mocks y fixtures deberán limitarse a pruebas, desarrollo aislado o escenarios claramente identificados.

## 13. Identidad visual

Diseña AutoSOC como una plataforma especializada en operaciones de seguridad.

Utiliza una estética empresarial y profesional.

Referencias conceptuales:

- Wazuh.
- Microsoft Sentinel.
- Elastic Security.
- CrowdStrike Falcon.

No copies sus interfaces, marcas ni recursos protegidos.

Características:

- Tema oscuro predeterminado.
- Azul noche.
- Gris grafito.
- Acentos cian o verde azulado.
- Tablas de alta densidad.
- Navegación lateral.
- Barra superior contextual.
- Jerarquía visual clara.
- Tipografía legible.
- Espaciado consistente.
- Animaciones discretas.
- Estados operacionales diferenciados.

Paleta inicial:

| Elemento | Color |
|---|---|
| Fondo | #0B111C |
| Navegación | #111B2B |
| Superficies | #152132 |
| Bordes | #28364A |
| Texto principal | #F1F5F9 |
| Texto secundario | #94A3B8 |
| Acento | #4ED4C7 |
| Crítico | #F87171 |
| Alto | #FB923C |
| Medio | #FBBF24 |
| Bajo | #60A5FA |

Adapta la paleta al contraste necesario.

No utilices el color como único indicador de severidad.

Centraliza los tokens de diseño.

Evita efectos que dificulten la lectura de información operacional.

## 14. Navegación y layout

Implementa:

### Operaciones

- Vista general.
- Alertas.
- Casos.
- Procesamiento.

### Administración

- Identidades.
- Servicios.
- Roles y permisos.
- Auditoría.
- Configuración.
- Salud del sistema.

### Barra superior

- Breadcrumbs.
- Organización activa cuando corresponda.
- Identidad.
- Estado de sesión.
- Menú de usuario.
- Logout.
- Identificación del entorno de laboratorio.

Muestra únicamente capacidades realmente disponibles y autorizadas.

No implementes rutas, acciones o módulos ficticios.

Los módulos futuros podrán mantenerse fuera de la navegación funcional.

## 15. Autenticación real

Reutiliza OIDC y BFF.

Implementa:

- Pantalla de entrada.
- Redirección a Keycloak.
- MFA humano real.
- Recuperación de sesión.
- Identidad actual.
- Permisos efectivos.
- Expiración.
- Revocación.
- Logout.
- Tratamiento de sesión inválida.

No implementes formularios propios de contraseña o TOTP que sustituyan Keycloak.

No almacenes tokens en localStorage o sessionStorage.

No entregues credenciales de servicio al navegador.

Respeta:

- Cookies HttpOnly.
- Secure.
- SameSite.
- CSRF.
- Origin.
- Restricciones de redirección.
- Separación entre identidades humanas y de servicio.

Utiliza el mecanismo de mismo origen o proxy establecido por la arquitectura.

No desactives controles de seguridad para facilitar las pruebas.

## 16. Autorización frontend

Construye la navegación y visibilidad de acciones a partir de permisos reales.

Comprueba:

- Protección de rutas.
- Acciones según permisos.
- Restricciones organizacionales.
- Respuestas 401, 403 y 404.
- Revocación de permisos.
- Revocación de sesiones.
- Limpieza de caché al cambiar de identidad.
- Separación de datos entre organizaciones.

El frontend no constituye una frontera de seguridad independiente.

El backend deberá continuar verificando todas las operaciones.

No expongas datos que un usuario no está autorizado a consultar.

## 17. Dashboard operacional

Presenta únicamente datos disponibles mediante contratos reales.

Considera:

- Alertas totales.
- Alertas críticas.
- Casos abiertos.
- Trabajos pendientes.
- Trabajos fallidos.
- Actividad reciente.
- Estado de componentes.

Diferencia:

- Valor cero.
- Dato no disponible.
- Error de consulta.
- Dato desactualizado.
- Componente deshabilitado.
- Componente todavía no integrado.

No inventes estadísticas, porcentajes ni gráficos.

Si una agregación no está disponible, utiliza un estado informativo o implementa una ampliación mínima del backend cuando resulte indispensable y compatible con el alcance de F01.

No descargues todos los registros para calcular agregados de forma insegura o ineficiente.

## 18. Centro de alertas

Implementa:

- Listado.
- Severidad.
- Identificador.
- Fuente.
- Categoría.
- Referencia de detección.
- Fecha.
- Estado.
- Caso asociado.
- Búsqueda.
- Filtros.
- Paginación por cursor.
- Detalle de alerta.

Adapta las capacidades al contrato real.

Presenta el contenido de los eventos como datos no confiables.

No renderices HTML proporcionado por alertas.

No ejecutes comandos ni instrucciones incluidas en los eventos.

## 19. Gestión de casos

Implementa:

- Listado.
- Filtros.
- Paginación.
- Detalle.
- Severidad original.
- Severidad efectiva.
- Estado.
- Fuente.
- Correlation ID.
- Alertas relacionadas.
- Procesamiento.
- Referencias de evidencia autorizadas.

Organiza el detalle mediante:

- Resumen.
- Detección.
- Alertas asociadas.
- Procesamiento.
- Evidencias.
- Trazabilidad.

No implementes acciones de contención, eliminación, cierre o asignación que todavía no estén soportadas por el backend.

No presentes referencias a evidencias como archivos descargables cuando no exista un contrato autorizado.

## 20. Procesamiento durable

Presenta los estados realmente disponibles:

- Pendiente.
- En ejecución.
- Completado.
- Reintento.
- Fallo terminal.
- Deshabilitado.

Muestra información sanitizada.

No expongas detalles internos sensibles.

No implementes reintentos manuales, cancelaciones o modificaciones directas de trabajos sin operaciones autorizadas.

El navegador no deberá acceder directamente a PostgreSQL.

## 21. Identidades y administración

Reutiliza los contratos existentes para:

- Consulta de usuarios.
- Consulta de identidades humanas.
- Consulta de servicios.
- Estado de identidades.
- Catálogo de roles.
- Permisos efectivos.
- Asignación y revocación de roles cuando corresponda.
- Auditoría.
- Configuración disponible.

Conserva las proyecciones limitadas.

No expongas:

- Contraseñas.
- Tokens.
- Secretos de clientes.
- Semillas TOTP.
- Credenciales PostgreSQL.
- Cookies sensibles.

Verifica prohibición de autoescalamiento y protección del último administrador.

No muestres una operación rechazada como exitosa.

No implementes modificaciones del catálogo global si la API no las permite.

## 22. Auditoría

Implementa una interfaz de consulta de auditoría restringida a identidades autorizadas.

Incluye los campos realmente disponibles:

- Timestamp.
- Actor.
- Acción.
- Recurso.
- Resultado.
- Organización.
- Correlation ID.
- Metadatos sanitizados.

Respeta filtros, proyecciones y paginación.

No incorpores funciones de actualización, eliminación o truncado de registros de auditoría.

No concedas automáticamente acceso a un administrador cuando el catálogo de permisos no lo autorice.

## 23. Salud del sistema

Presenta información real sobre:

- API.
- PostgreSQL.
- Worker.
- Keycloak cuando corresponda.
- Migraciones.
- Procesamiento durable.
- Dependencias opcionales.

Diferencia liveness de readiness.

Representa Ollama, Wazuh y Telegram como deshabilitados, no integrados o no disponibles según su estado real.

No marques saludable un componente que no ha sido comprobado.

No reveles información sensible mediante esta pantalla.

## 24. Experiencia de usuario y accesibilidad

Implementa estados consistentes para:

- Carga.
- Error.
- Vacío.
- Sin permisos.
- Sesión expirada.
- Dependencia indisponible.
- Datos desactualizados.

Garantiza navegación mediante teclado.

Incluye:

- Focus visible.
- Etiquetas accesibles.
- Contraste adecuado.
- Mensajes comprensibles.
- Confirmación de operaciones sensibles.
- Diseño adaptable a distintos tamaños de pantalla.
- Preferencias de movimiento reducido cuando corresponda.

Prioriza el uso en escritorio por analistas SOC, sin impedir el acceso desde dispositivos móviles.

Ejecuta comprobaciones automatizadas de accesibilidad y registra las limitaciones que requieran validación manual.

## 25. Contratos frontend/backend

Conserva una fuente verificable de contratos.

Revisa:

    docs/phases/F01/evidence/FRONTEND_API_CONTRACT.md

Utiliza OpenAPI y los esquemas reales.

Evita duplicaciones inconsistentes entre tipos TypeScript y modelos Python.

Cuando sea necesario, genera tipos a partir del contrato o valida explícitamente su correspondencia.

Incluye:

- Métodos.
- Rutas.
- Permisos.
- Esquemas.
- Estados.
- Errores.
- Paginación.
- Requisitos CSRF.
- Política de autenticación.

No inventes endpoints.

Toda ampliación deberá incluir pruebas de autorización, validación y regresión.

## 26. Integración real mediante navegador

Ejecuta un recorrido integral con componentes reales:

    Navegador
        → AutoSOC frontend
        → Keycloak
        → MFA
        → BFF
        → Identidad interna
        → RBAC
        → API
        → PostgreSQL
        → Consulta de alerta y caso

Genera previamente una alerta sintética mediante una identidad de servicio autorizada.

Comprueba:

- Creación del caso.
- Procesamiento durable.
- Visualización en la interfaz.
- Correlación entre referencias del backend y frontend.
- Acceso permitido.
- Acceso denegado.
- Revocación.
- Logout.

No sustituyas este recorrido por una captura estática.

Utiliza navegador real y herramientas de automatización disponibles.

## 27. Pruebas frontend

Implementa pruebas adecuadas para:

- Componentes.
- Cliente API.
- Manejo de errores.
- Routing.
- Autenticación.
- Permisos.
- Tablas.
- Filtros.
- Paginación.
- Estados operacionales.
- Logout.
- Expiración.
- Accesibilidad.

Ejecuta pruebas end-to-end sobre la aplicación real.

Incluye escenarios:

- Login con MFA.
- Identidad autorizada.
- Identidad sin permiso.
- Consulta de alerta.
- Consulta de caso.
- Acceso directo a ruta no autorizada.
- Revocación de rol.
- Sesión expirada.
- Logout.
- Dependencias indisponibles.
- Eventos con contenido no confiable.

No debilites los controles backend para facilitar Playwright u otra herramienta de pruebas.

## 28. Recuperación de herramientas pendientes

Resuelve los pendientes de herramientas de desarrollo correspondientes a F01.

### uv

Localiza la instalación existente.

Si no está disponible, instala o restaura la herramienta mediante un procedimiento compatible, verificable y documentado.

Ejecuta:

    uv lock --check

O el comando equivalente soportado por la versión efectiva.

No modifiques uv.lock únicamente para conseguir un resultado aprobado.

Investiga cualquier discrepancia real.

### Ruff

Utiliza la configuración del proyecto.

Si Ruff no está disponible, incorpora o recupera la dependencia de desarrollo conforme al mecanismo aprobado.

Ejecuta las comprobaciones de lint y formato correspondientes.

Corrige defectos reales sin introducir cambios masivos innecesarios.

### Frontend

Ejecuta:

- Instalación reproducible.
- Verificación del lockfile.
- TypeScript.
- Lint.
- Build.
- Pruebas.
- Accesibilidad.
- E2E.

No declares aprobado ningún control que no se haya ejecutado.

## 29. Pipeline DevSecOps

Completa el pipeline de integración continua correspondiente a F01.

Revisa el proveedor y los workflows existentes.

Incluye, según el stack:

- Instalación reproducible.
- Validación de lockfiles.
- Lint.
- Formato.
- Type checking.
- Pruebas unitarias.
- Pruebas PostgreSQL.
- Pruebas de integración.
- Build frontend.
- Validación de migraciones.
- Validación de contratos.
- Escaneo de secretos.
- Escaneo de dependencias.
- Escaneo de imágenes cuando corresponda.
- Generación de evidencias.

Configura permisos mínimos para los workflows.

Evita exponer secretos a código no confiable.

No utilices etiquetas flotantes de dependencias críticas sin una política documentada.

No incorpores despliegues automáticos a producción.

No realices push para activar el pipeline sin autorización.

## 30. CI local y remoto

Ejecuta localmente todas las comprobaciones posibles.

Cuando exista un mecanismo para validar los workflows sin publicación, utilízalo.

Comprueba sintaxis, configuración, dependencias y reproducibilidad.

Diferencia:

- Workflow implementado.
- Validación local ejecutada.
- CI remoto ejecutado.
- CI remoto no ejecutado.

Si la ejecución remota requiere push, acceso externo o autorización no concedida, conserva su estado NOT RUN o BLOCKED según corresponda.

No presentes una ejecución local como evidencia de CI remoto.

Contrasta este pendiente con los criterios oficiales de F01 para determinar su impacto en el veredicto.

## 31. Seguridad de dependencias e imágenes

Ejecuta:

- Gitleaks.
- Auditoría de dependencias Python.
- Auditoría de dependencias frontend.
- Verificación de componentes bloqueados.
- Escaneo de imágenes aplicables.

Docker Scout permanece BLOCKED según la evidencia anterior.

Investiga si puede resolverse mediante las herramientas disponibles sin requerir credenciales no autorizadas.

Si no resulta posible, evalúa una alternativa local y gratuita técnicamente equivalente, por ejemplo Trivy o Grype, cuando sea compatible con el DSS y los recursos disponibles.

La selección deberá justificarse.

No instales múltiples escáneres redundantes.

Conserva Docker Scout como BLOCKED si no se ejecutó, aunque exista evidencia independiente mediante otra herramienta.

Una herramienta alternativa solo podrá satisfacer el requisito general de escaneo si el criterio original lo permite.

Registra:

- Herramienta.
- Versión.
- Base de vulnerabilidades.
- Fecha.
- Cobertura.
- Hallazgos.
- Severidad.
- Limitaciones.

No declares ausencia absoluta de vulnerabilidades.

## 32. Exposición de OpenAPI y rate limiting

Revisa los pendientes:

- Documentación OpenAPI pública por defecto.
- Rate limiting local por proceso.

Contrasta los requisitos del DSS.

Implementa las correcciones que correspondan a F01.

La exposición de documentación deberá ser una decisión explícita de configuración, diferenciando laboratorio y producción.

El rate limiting deberá conservar una semántica documentada.

No presentes un mecanismo por proceso como un límite global distribuido.

Si el rate limiting distribuido corresponde a una fase posterior, conserva el requisito y su criterio de aceptación.

No introduzcas Redis u otra dependencia adicional únicamente para resolver una capacidad no exigida en F01.

## 33. Revisión de arquitectura y seguridad

Ejecuta una revisión integral sobre los cambios acumulados.

Comprueba:

- Separación de responsabilidades.
- Dependencias.
- Puertos arquitectónicos.
- OIDC.
- MFA.
- Sesiones.
- CSRF.
- Origin.
- RBAC.
- Autorización por recurso.
- Restricciones organizacionales.
- Mínimo privilegio.
- Auditoría.
- Idempotencia.
- Atomicidad.
- Leases.
- Fencing.
- Manejo de errores.
- Validación de entradas.
- Seguridad frontend.
- Cachés.
- Exposición de datos.
- Configuraciones por entorno.

No amplíes el alcance a funcionalidades productivas de fases posteriores.

Corrige los defectos bloqueantes dentro de F01.

Registra los demás hallazgos conforme a su impacto y a los criterios originales.

## 34. Gestión de recursos

El entorno utiliza Windows, WSL y Docker Desktop.

Comprueba recursos reales antes de iniciar servicios.

Optimiza:

- Memoria.
- CPU.
- Espacio físico.
- Espacio WSL.
- Imágenes.
- Contenedores.
- Volúmenes.
- Concurrencia de pruebas.

Reutiliza las imágenes y herramientas existentes.

Inicia únicamente:

- PostgreSQL F01.
- Keycloak de laboratorio.
- API.
- Frontend.
- Worker.
- Componentes estrictamente necesarios para pruebas.

Mantén Wazuh y Ollama apagados cuando no sean necesarios.

No descargues modelos de IA.

No dupliques bases de datos pesadas.

No inicies máquinas virtuales innecesarias.

No elimines volúmenes ni imágenes de otros proyectos.

Preserva F00 y sus recursos históricos.

No ejecutes operaciones de limpieza global como docker system prune --volumes.

## 35. Regresión integral de F01

Ejecuta una regresión completa que cubra:

### Fundación de seguridad

- OIDC real.
- MFA.
- BFF.
- Sesiones.
- Identidades.
- Bootstrap.
- RBAC.
- Revocación.
- Autorización por recurso.
- Roles PostgreSQL.
- Auditoría.

### Backend operacional

- Ingesta.
- Validación.
- Normalización.
- Idempotencia.
- Casos.
- Outbox.
- Workers.
- Leases.
- Fencing.
- Reintentos.
- Recuperación.
- Readiness.

### Frontend

- Autenticación.
- Navegación.
- Alertas.
- Casos.
- Administración.
- Auditoría.
- Salud operacional.
- Accesibilidad.
- E2E.

### DevSecOps

- Lockfiles.
- Lint.
- Formato.
- Type checking.
- Build.
- Migraciones.
- Contratos.
- Secretos.
- Dependencias.
- Imágenes.
- Configuración CI.

Utiliza los harness existentes de A y B.

No elimines pruebas históricas para reducir tiempos.

No marques pruebas omitidas como aprobadas.

Diferencia pruebas automatizadas, escenarios reales, comprobaciones y campos observados.

No sumes métricas incompatibles.

## 36. Recorrido integral final

Demuestra el siguiente recorrido en un entorno real de laboratorio:

    Identidad de servicio autorizada
        → Keycloak Client Credentials
        → Ingesta HTTP autenticada
        → RBAC
        → Validación
        → Persistencia
        → Creación de caso
        → Outbox
        → Worker
        → Auditoría
        → Usuario humano
        → MFA
        → BFF
        → Frontend AutoSOC
        → Consulta del caso
        → Verificación de permisos
        → Logout

Conserva un Correlation ID verificable.

Demuestra que el caso permanece disponible después de un reinicio controlado.

Comprueba que las dependencias opcionales deshabilitadas no impiden el funcionamiento del núcleo.

No representes este recorrido sintético como una integración real de Wazuh, Ollama o Telegram.

## 37. Criterios complementarios de frontend

Conserva los criterios F01-C previamente registrados, si existen.

Si no existe una matriz formal, utiliza las siguientes comprobaciones complementarias, vinculándolas con el DSS y sin sustituir requisitos anteriores:

| ID | Comprobación |
|---|---|
| C-001 | Arquitectura frontend compatible |
| C-002 | Instalación reproducible |
| C-003 | Layout e identidad visual |
| C-004 | Autenticación OIDC real |
| C-005 | MFA humano obligatorio |
| C-006 | Sesiones BFF seguras |
| C-007 | Navegación por permisos |
| C-008 | Protección de rutas |
| C-009 | Restricciones organizacionales |
| C-010 | Dashboard con datos reales |
| C-011 | Listado de alertas |
| C-012 | Detalle de alertas |
| C-013 | Filtros y paginación |
| C-014 | Listado de casos |
| C-015 | Detalle y trazabilidad de casos |
| C-016 | Estado de procesamiento |
| C-017 | Consulta de identidades y servicios |
| C-018 | Roles y operaciones autorizadas |
| C-019 | Consulta de auditoría protegida |
| C-020 | Configuración y salud operacional |
| C-021 | Estados de carga y errores |
| C-022 | Accesibilidad y diseño adaptable |
| C-023 | TypeScript, lint y build |
| C-024 | Pruebas E2E con navegador real |
| C-025 | Contratos, seguridad y documentación |

Estos identificadores son complementarios y no modifican los requisitos oficiales.

No declares una pantalla aprobada únicamente porque se renderiza.

## 38. Criterios complementarios de DevSecOps

Conserva los criterios F01-D previamente registrados, si existen.

Si no existe una matriz formal, utiliza:

| ID | Comprobación |
|---|---|
| D-001 | Dependencias Python reproducibles |
| D-002 | Dependencias frontend reproducibles |
| D-003 | Lint y formato Python |
| D-004 | Lint y formato frontend |
| D-005 | Type checking y build |
| D-006 | Regresión backend completa |
| D-007 | Regresión frontend completa |
| D-008 | E2E integrado |
| D-009 | Migraciones verificadas |
| D-010 | Contratos consistentes |
| D-011 | Escaneo de secretos |
| D-012 | Auditoría de dependencias |
| D-013 | Escaneo de imágenes aplicables |
| D-014 | Workflows CI configurados |
| D-015 | Validación de ejecución del pipeline |
| D-016 | Permisos mínimos del pipeline |
| D-017 | Configuraciones seguras por entorno |
| D-018 | Revisión de OpenAPI y rate limiting |
| D-019 | Runbooks reproducibles |
| D-020 | Inventario de componentes y evidencias |
| D-021 | Revisión de seguridad integral |
| D-022 | Preservación de datos y recursos |
| D-023 | Riesgos y excepciones trazados |
| D-024 | Aceptación integral del DSS |
| D-025 | Veredicto y entrega reproducible |

Diferencia requisitos obligatorios de comprobaciones complementarias.

No utilices la aprobación de estos criterios para ocultar incumplimientos originales.

## 39. Documentación y entregables

Actualiza o genera, según las convenciones existentes:

    docs/phases/F01/STATUS.md
    docs/phases/F01/F01_COMPLETION_PLAN.md
    docs/phases/F01/F01_EXECUTION_STATE.md
    docs/phases/F01/F01-C_REPORT.md
    docs/phases/F01/F01-C_ACCEPTANCE.md
    docs/phases/F01/F01-D_REPORT.md
    docs/phases/F01/F01-D_ACCEPTANCE.md
    docs/phases/F01/F01_REPORT.md
    docs/phases/F01/F01_ACCEPTANCE.md
    docs/phases/F01/evidence/F01_FINAL_TEST_RESULTS.xml
    docs/phases/F01/evidence/F01_FINAL_REAL_RESULTS.json
    docs/phases/F01/evidence/F01_SECURITY_RESULTS.json
    docs/phases/F01/evidence/F01_FRONTEND_VALIDATION.md
    docs/phases/F01/evidence/F01_CI_VALIDATION.md
    docs/phases/F01/evidence/FRONTEND_API_CONTRACT.md

Conserva las evidencias anteriores.

No sobrescribas resultados históricos.

Evita duplicar informes extensos cuando sea suficiente una referencia verificable.

Genera un runbook para:

- Iniciar AutoSOC.
- Configurar las dependencias.
- Acceder desde el navegador.
- Autenticarse.
- Completar MFA.
- Crear una alerta sintética.
- Consultar el caso.
- Ejecutar el worker.
- Ejecutar las pruebas.
- Diagnosticar errores.
- Detener el entorno conservando datos.

## 40. Evidencias visuales

Genera capturas reales de la aplicación ejecutada.

Incluye, cuando estén disponibles:

- Pantalla de entrada.
- Dashboard.
- Alertas.
- Detalle de alerta.
- Casos.
- Detalle de caso.
- Procesamiento.
- Roles.
- Auditoría.
- Salud del sistema.

No utilices imágenes generadas mediante IA como evidencia de implementación.

Sanitiza identificadores y datos sensibles.

No captures contraseñas, semillas TOTP, tokens ni cookies.

## 41. Validación independiente

Cuando exista soporte para subagentes, delega una revisión independiente final a un agente que no haya implementado los componentes evaluados.

Entrega al auditor:

- Requisitos oficiales.
- Matrices de aceptación.
- Evidencias.
- Cambios de código.
- Resultados de pruebas.
- Riesgos.
- Bloqueos.

Solicita verificar:

- Correspondencia entre requisitos y evidencias.
- Ausencia de resultados fabricados.
- Ausencia de pruebas omitidas presentadas como aprobadas.
- Seguridad.
- Reproducibilidad.
- Integración real.
- Conservación de datos.
- Alcance.
- Veredicto.

El agente principal deberá resolver los hallazgos bloqueantes y ejecutar las regresiones afectadas.

Si no hay subagentes disponibles, realiza una revisión sistemática final separada de la implementación.

## 42. Veredicto integral

Emite un veredicto único para F01:

### GO

Todos los requisitos obligatorios de F01 están satisfechos y respaldados por evidencias.

### CONDITIONAL GO

Existen limitaciones identificadas que permiten avanzar únicamente bajo condiciones explícitas y que no contradicen criterios obligatorios sin excepción autorizada.

### NO-GO

Existen defectos o incumplimientos obligatorios que impiden aprobar F01.

No declares GO únicamente por acumular una cantidad elevada de pruebas.

Los pendientes de F02 no deben impedir el cierre de F01 si su aplazamiento está respaldado por el DSS.

Los requisitos obligatorios de F01 no pueden trasladarse unilateralmente a otra fase.

Diferencia:

- Pendiente de fase posterior.
- Limitación aceptada.
- Comprobación bloqueada.
- Comprobación no ejecutada.
- Defecto.
- Incumplimiento obligatorio.

Registra el estado correspondiente de F01.

La aceptación formal final del mantenedor deberá conservarse como una actividad diferenciada del veredicto técnico.

## 43. Exclusiones

No implementes todavía:

- F02 completa.
- Infraestructura productiva definitiva.
- Integración definitiva de Wazuh.
- Agentes Windows y Linux reales.
- Correlación avanzada.
- Ollama definitivo.
- Telegram real.
- Equipo SOC multiagente funcional del producto.
- RAG.
- CTI.
- SOAR.
- Agent Builder.
- Firewall.
- Suricata.
- Alta disponibilidad.
- Kubernetes.
- Microservicios.
- Multi-tenancy empresarial.

La utilización de subagentes de desarrollo no significa implementar anticipadamente el sistema multiagente de AutoSOC.

No declares producción lista.

## 44. Orden operativo

Utiliza el siguiente orden como planificación interna:

1. Inspección del repositorio.
2. Persistencia del plan maestro.
3. Inventario y planificación.
4. Verificación de aceptación F01-B.
5. Regresión inicial.
6. Cierre formal autorizado de F01-B.
7. Delegación de tareas independientes.
8. Implementación frontend.
9. Integración de autenticación y permisos.
10. Implementación de pantallas operacionales.
11. Configuración DevSecOps en paralelo cuando resulte seguro.
12. Integración real mediante navegador.
13. Resolución de pendientes de herramientas.
14. Escaneos.
15. Pruebas frontend.
16. Corrección de defectos.
17. Regresión integral.
18. Recorrido vertical final.
19. Revisión independiente.
20. Resolución de hallazgos.
21. Documentación.
22. Aceptación integral.
23. Veredicto final.

No finalices la intervención al completar el frontend.

No finalices la intervención al configurar CI.

No finalices la intervención únicamente con un plan.

Continúa hasta completar la aceptación de F01 o identificar los impedimentos que realmente no puedan resolverse dentro de la autorización concedida.

## 45. Informe final

Entrega un único informe consolidado que contenga:

- Veredicto integral F01.
- Estado formal y técnico.
- Criterios originales satisfechos.
- Resultado de F01-A.
- Resultado de F01-B.
- Resultado de F01-C.
- Resultado de F01-D.
- Pruebas aprobadas, fallidas y omitidas.
- Resultados de integración real.
- Resultados de navegador.
- Capturas reales.
- Lint.
- Build.
- Type checking.
- Migraciones.
- Lockfiles.
- Gitleaks.
- Dependencias.
- Imágenes.
- CI local.
- CI remoto.
- Hallazgos.
- Correcciones.
- Bloqueos.
- Riesgos residuales.
- Recursos utilizados.
- Archivos modificados.
- Estado de Git.
- Estado final de servicios.
- Instrucciones para acceder a AutoSOC.
- Requisitos pendientes de F02.

Si utilizaste subagentes, incluye una síntesis breve de las tareas delegadas y sus resultados.

Reporta consumo de tokens o costes únicamente si el entorno proporciona mediciones reales.

No inventes porcentajes de ahorro.

## Instrucción final

Ejecuta integralmente F01.

Utiliza los resultados existentes de F01-A y F01-B como fundación aprobada.

Completa todo el desarrollo pendiente de la interfaz gráfica, integración, DevSecOps, calidad, seguridad y aceptación.

Utiliza subagentes especializados y modelos de menor consumo cuando estén disponibles y sean adecuados.

Optimiza el contexto y evita trabajo redundante.

Mantén un registro persistente de progreso.

No solicites autorización entre las actividades internas de F01.

No termines después de una subfase.

Resuelve los defectos que aparezcan y continúa con las tareas independientes ante bloqueos externos.

El objetivo es obtener una primera aplicación AutoSOC funcional, verificable y lista para concluir técnicamente F01.

No avances a F02.

No realices push, merge ni commits de implementación sin autorización.

Comienza inmediatamente con la inspección y ejecución real.