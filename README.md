# AutoSOC

Plataforma autohospedada de operaciones de seguridad para pequeñas y medianas empresas. Wazuh detecta mediante reglas; PostgreSQL conserva alertas y casos; la IA local puede apoyar el análisis cuando se habilite.

## Estructura del proyecto

- `apps/api/`: API, dominio, aplicación, persistencia, seguridad y migraciones. Es la implementación canónica del backend.
- `apps/dashboard/`: aplicación web. Es la implementación canónica de la interfaz.
- `infrastructure/`: Compose, imágenes, scripts operativos y herramientas compartidas de desarrollo y CI.
- `experiments/lab/`: laboratorio experimental conservado de F00. No es una segunda implementación de producción.
- `docs/dss/`: diseño vigente y documentación de contratos.
- `docs/adr/`: decisiones arquitectónicas.
- `docs/runbooks/`: procedimientos operativos actuales.
- `docs/phases/`: alcance, aceptación, seguimiento y evidencia histórica de cada fase; no contiene copias del código de producción.

Las fases describen cómo evolucionó el proyecto; no son unidades que regeneran aplicaciones independientes. Las fases nuevas deben ampliar `apps/api/`, `apps/dashboard/` y `infrastructure/` mediante cambios compatibles y migraciones versionadas.

## Documentación principal

- [DSS vigente v0.2.0](docs/dss/v0.2.0/README.md)
- [Estado y evidencia de F00](docs/phases/F00/STATUS.md)
- [Laboratorio experimental](experiments/lab/README.md)
- [Seguimiento de F01](docs/phases/F01/STATUS.md)
- [Runbooks de F01](docs/runbooks/F01/FOUNDATION_RUNBOOK.md)
- [Estructura y reglas de evolución](docs/engineering/REPOSITORY_STRUCTURE.md)
- [Política de trabajo con agentes](docs/engineering/AGENT_ORCHESTRATION.md)

## Rutas y comandos

Las rutas de este repositorio se documentan relativas a su raíz. Ejecuta los comandos desde la raíz indicada por el propio runbook; los datos locales se resuelven mediante variables de entorno o directorios ignorados como `.runtime/`. No añadas rutas personales de Windows, WSL o Linux a código, documentación, ejemplos o evidencias nuevas.

Revisa `AGENTS.md` y la política de agentes antes de modificar el proyecto. Conserva los runtimes y volúmenes de laboratorio. No reutilices datos de F00 en servicios de F01.
