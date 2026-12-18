# Estructura y reglas de evolución del repositorio

## Implementaciones canónicas

| Área | Ubicación única | Responsabilidad |
|---|---|---|
| Backend | `apps/api/` | Dominio, casos de uso, API, identidad, persistencia y migraciones |
| Aplicación web | `apps/dashboard/` | Interfaz React y cliente de la API |
| Infraestructura compartida | `infrastructure/` | Compose, imágenes, harness, validadores y herramientas de calidad |
| Laboratorio heredado | `experiments/lab/` | PoC aislado y experimental de F00 |
| Decisiones y manuales | `docs/adr/`, `docs/runbooks/` | Decisiones vigentes y procedimientos actuales |
| Seguimiento | `docs/phases/` | Requisitos, aceptación, estado y evidencia histórica |

Una fase identifica el avance y los criterios de entrega. No crea otra copia del backend, dashboard o infraestructura. Las fases siguientes deben extender los módulos canónicos y sus contratos, con migraciones versionadas cuando cambie el esquema.

## Reorganización aplicada

- El contenido versionado de `infrastructure/f01/` se consolidó en `infrastructure/`. El Compose conserva `name: autosoc-f01`, el servicio, el volumen `f01_database` y su publicación restringida a loopback.
- El laboratorio versionado `experiments/f00/` pasó a `experiments/lab/`. Su paquete importable es `autosoc_lab`; los nombres Compose, los volúmenes, variables `F00_*`, fixtures y comportamiento experimental se conservaron.
- Los manuales operativos de F01 están en `docs/runbooks/F01/`; el runbook general está en `docs/runbooks/F01/FOUNDATION_RUNBOOK.md`.
- README y `AGENTS.md` fijan la estructura y la regla de escribir rutas relativas a la raíz del repositorio en documentación, ejemplos y mensajes.
- Los inventarios y resultados históricos dentro de `docs/phases/**/evidence/` se conservaron. Sólo se repararon enlaces Markdown de navegación cuando el destino cambió.

## Runtimes locales existentes

Los directorios ignorados anteriores `infrastructure/f01/.runtime/`, `experiments/f00/.runtime/` y `experiments/f00/.venv/` no se trasladaron ni copiaron. En este checkout permanecen en su ubicación para proteger secretos, cachés, dependencias, certificados y datos de laboratorio.

En un checkout nuevo, la infraestructura usa `infrastructure/.runtime/` y el laboratorio usa `experiments/lab/.runtime/`. La compatibilidad selecciona datos antiguos sólo cuando existen credenciales en el runtime anterior. Si ambas ubicaciones contienen credenciales, la selección falla de forma cerrada hasta fijar `AUTOSOC_F01_PRIVATE_DIR`. El laboratorio aplica la misma regla para dos archivos `lab.env` y admite `F00_RUNTIME_DIR` como selección explícita.

Desde la raíz del repositorio:

```bash
apps/api/.venv/bin/python infrastructure/runtime_path.py f01
apps/api/.venv/bin/python infrastructure/runtime_path.py f01-tools

cd experiments/lab
python -m autosoc_lab.cli runtime-dir
```

No renombres ni elimines carpetas de runtime/entornos virtuales mientras existan archivos locales que las consuman. Los nombres antiguos que siguen en el código son únicamente fallbacks de compatibilidad.

## Validación de esta reorganización

- Las pruebas `test_runtime_path_resolution.py`: **4 PASSED**.
- Las pruebas PostgreSQL de imports y migraciones: **6 SKIPPED**, requieren `AUTOSOC_TEST_DATABASE_URL`; no se sustituyeron por SQLite.
- `ruff check --select F401,E402` en los módulos afectados: **PASSED**.
- `ruff format --check` en módulos nuevos y modificados del resolutor: **PASSED**.
- `docker compose ... config --quiet` para `infrastructure/compose.yaml` y `experiments/lab/compose.yaml`: **PASSED**. No se iniciaron servicios y se conservaron nombres/volúmenes.
- El runtime F01 siguió resolviendo al directorio ignorado previo. El bytecode accidental generado al compilar recursivamente fue retirado; no se copiaron ni eliminaron otros archivos del runtime.
- El workflow `.github/workflows/f01.yml` apunta a las nuevas rutas. No se ejecutó GitHub Actions remoto.

El CLI de F00 no se pudo ejecutar en el entorno activo: el entorno Python de WSL no tiene sus dependencias del laboratorio instaladas. No se instalaron dependencias ni se activó su volumen. Sus pruebas quedan por ejecutar en el entorno que instala `experiments/lab/requirements.txt`.

## Registro de orquestación

| ID | Modelo solicitado | Modelo efectivo | Resultado |
|---|---|---|---|
| REORG-LAB | GPT-6 Luna | UNKNOWN | Renombró el paquete de laboratorio a `autosoc_lab`; las pruebas del laboratorio quedaron bloqueadas por dependencias ausentes en el Python activo |
| REORG-DOCS | GPT-6 Luna | UNKNOWN | Retiró rutas personales de los seis runbooks operativos asignados |
| REORG-AUDIT | GPT-6.2 Sol | UNKNOWN | Revisión estática de imports, cálculos `parents[]`, referencias CI, Compose y preservación de datos; sin ediciones |

La integración, pruebas posteriores y verificación final se realizaron en la sesión coordinadora. No hubo commit, push ni merge.
