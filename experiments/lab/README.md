# Laboratorio F00

Proyecto Compose local `autosoc-f00`. PostgreSQL, Ollama y las interfaces administrativas de Wazuh se publican exclusivamente en loopback. Las pruebas de endpoints usan las VMs autorizadas de VMware cuando estén disponibles. Estado y evidencia en [F00](../../docs/phases/F00/STATUS.md).

## PostgreSQL, adaptadores y pruebas

Desde la raíz del repositorio, entra en este directorio:

```bash
cd experiments/lab
python3 -m venv .runtime/venv
. .runtime/venv/bin/activate
python -m pip install -r requirements.txt
python -m autosoc_lab.cli init-env
runtime="$(python -m autosoc_lab.cli runtime-dir)"
```

El CLI preserva el runtime F00 existente tras el cambio de estructura y rechaza una selección ambigua si hay datos en ambos lugares. `F00_RUNTIME_DIR` permite seleccionar explícitamente otro directorio privado. Consulta la ruta elegida con `runtime-dir`; no copies credenciales para ajustarlas a una carpeta nueva. Con Docker Engine en el mismo entorno, inicia PostgreSQL desde `experiments/lab/` con `docker compose --env-file "$runtime/lab.env" up -d --wait postgres`. Con Docker Desktop, usa el Docker CLI habilitado para ese daemon y las mismas rutas del manifiesto y archivo de entorno. Confirma que el daemon está disponible y que los puertos estén libres antes de crear recursos.

```bash
python -m autosoc_lab.cli db-init
F00_TEST_POSTGRES=1 python -m unittest discover -s tests -v
python -m autosoc_lab.cli ingest-fixture --run-id demo
python -m autosoc_lab.cli worker
python -m autosoc_lab.cli status EVENT_ID
PYTHONPATH=. python benchmarks/capacity.py
```

`db-init` crea tablas del PoC. `ingest-fixture` imprime el ID de evento. Repetir con el mismo ID para comprobar deduplicación. El comando `worker` procesa el caso sin IA por defecto. Con un servidor Ollama local, pasar `--ollama`. La opción `--telegram-simulator http://127.0.0.1:PUERTO` dirige las notificaciones de fixtures a un servidor de pruebas. El comando `telegram-test --authorized` realiza un envío ficticio solo si el usuario proporcionó y autorizó el bot y el chat en su entorno local.

## Ejecutar Ollama

1. Verificar espacio físico del disco, RAM y salud del daemon.
2. Añadir `--profile ai` a Compose para iniciar `ollama`. Descargar un solo modelo a la vez con `docker exec autosoc-f00-ollama-1 ollama pull qwen3:4b-instruct-2507-q4_K_M`. Identificar digest y cuantización con `ollama list`. Medir CPU y memoria con `docker stats`.
3. Exportar los fixtures y ejecutar la prueba comparativa. Mantener un archivo de salida por modelo. El valor predeterminado ejecuta las 200 entradas y `--limit 10` cubre las diez familias para una primera comparación.

```bash
PYTHONPATH=. python benchmarks/benchmark.py --dataset > .runtime/soc-dataset.jsonl
PYTHONPATH=. python benchmarks/benchmark.py --limit 10 --out .runtime/qwen3-4b.jsonl
PYTHONPATH=. python benchmarks/benchmark.py --model qwen3:1.7b-q4_K_M --limit 10 --out .runtime/qwen3-1.7b.jsonl
```

## Wazuh 4.14.11

Requiere aproximadamente 8 GB de RAM y 50 GB para un host single-node según el proveedor. Verificar `vm.max_map_count` en el kernel efectivo del daemon y dejar margen físico adicional para el VHDX y los modelos. Usar una ruta privada y local al host que ejecuta Compose. En Docker Desktop la ruta temporal nativa de Windows evita problemas con montajes de archivos UNC desde WSL.

```powershell
# Desde este directorio en PowerShell, con un Python de Windows en venv
$env:PYTHONPATH = (Get-Location).Path
python -m pip install -r requirements.txt -r wazuh/requirements.txt
$runtime = Join-Path $env:TEMP 'autosoc-wazuh-f00'
$env:COMPOSE_IGNORE_ORPHANS = 'true'
python wazuh/prepare.py $runtime
docker compose -p autosoc-f00 -f (Join-Path $runtime 'compose.yaml') up -d --wait --wait-timeout 240
python wazuh/verify.py $runtime --configure
python wazuh/prepare.py $runtime --emit-event
python wazuh/verify.py $runtime --alert --case
```

En Linux usar una ruta `.runtime/wazuh` con el mismo proyecto Compose y `PYTHONPATH=.`. La primera ejecución de `verify --configure` rota la cuenta integrada y asigna al conector identidades de lectura. Usar únicamente la CA del laboratorio. La consulta comprueba que las credenciales no pueden acceder a endpoints de administración. La prueba `--alert` localiza la regla 100101 y registra una referencia del documento. Para probar enrolamiento real, seguir [ENDPOINT_VALIDATION](../../docs/phases/F00/evidence/ENDPOINT_VALIDATION.md).

El directorio de runtime contiene configuración y claves privadas. Conservarlo con permisos restringidos mientras existan los volúmenes de F00. Para pausar el laboratorio, usar `docker compose stop --timeout 60` apuntando a los manifiestos de F00. Conservar los volúmenes e ignorar sugerencias de retirar orphans, ya que los dos manifiestos comparten el proyecto. Para comprobar solo Wazuh, usar sus nombres de servicio en el comando. [Imágenes fijadas](images.lock.yaml)
