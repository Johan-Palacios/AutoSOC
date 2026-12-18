# Instrucciones para trabajar en AutoSOC

Consulta [la política de orquestación](docs/engineering/AGENT_ORCHESTRATION.md) para asignar tareas de desarrollo y verificar su entrega. Conserva los datos de los laboratorios y revisa el estado de Git antes de editar.

## Estructura y rutas

- Mantén una sola implementación canónica: API en `apps/api/`, interfaz en `apps/dashboard/` y herramientas operativas compartidas en `infrastructure/`.
- `docs/phases/` registra trazabilidad, aceptación y evidencia; no dupliques allí aplicaciones ni infraestructura ejecutable.
- `experiments/lab/` conserva código experimental. No lo conviertas en una segunda implementación operacional.
- Evoluciona los módulos y contratos ya existentes. No regeneres la aplicación completa al abrir una fase nueva.
- Usa rutas relativas a la raíz del repositorio en documentación, ejemplos, reportes, código y mensajes. Para rutas locales calculadas usa variables de entorno, `Path(__file__)`, `$PWD` o `$env:TEMP`; nunca escribas rutas personales de la máquina.
- Ejecuta los comandos desde la raíz del repo salvo que el ejemplo indique `cd` explícitamente. Mantén fuera de Git los secretos y `.runtime/`.
- No muevas ni sobrescribas `.runtime/`, `.venv/`, certificados, volúmenes o evidencia histórica sin autorización explícita. Si el código necesita compatibilidad tras reorganizar rutas, resuelve el runtime antiguo por configuración y no copies sus datos.

## Navegación con Graphify

- Usa `graphify-out/GRAPH_REPORT.md` para orientarte sobre los módulos principales y sus relaciones. Consulta `graphify-out/graph.json` para seguir dependencias concretas y `graphify-out/graph.html` cuando la vista visual ayude a entender el recorrido.
- Antes de confiar en el grafo, compara su commit de origen con `git rev-parse HEAD` y revisa `git status --short` y `git diff`. El grafo puede omitir cambios locales y archivos no clasificados.
- Trata las relaciones inferidas como pistas. Confirma en el código, las pruebas y la configuración las dependencias relevantes para el cambio.
- Si Graphify no está disponible o el grafo está desactualizado, continúa la inspección con el código fuente y `rg`. No bloquees el trabajo por falta del grafo.
- Después de un cambio estructural que altere relaciones entre módulos, ejecuta `graphify update .` desde la raíz si la herramienta está disponible y revisa el diff generado. No actualices el grafo para cambios que no afecten su mapa.
