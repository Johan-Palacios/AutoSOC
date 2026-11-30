# Benchmark inicial de IA para SOC

Fecha 2026-11-28. Se construyó un generador determinista de 200 alertas a partir de diez familias con etiquetas versionadas y 20 identificadores por familia. Cada alias representa una variación superficial del mismo patrón. Se compararon **10 alertas por modelo**, una por familia, con un baseline determinista sobre el mismo conjunto. El 4B produjo además tres respuestas fuera de esa ventana comparable. La duración observada por alerta motivó detener su corrida ampliada y usar el mismo subconjunto para 1.7B. El benchmark completo es reanudable y la evaluación de promoción sigue pendiente.

## Método

Ollama 0.40.4, CPU Ryzen 7 5800HS, contexto 4096, una inferencia activa, semilla 42, temperatura 0, hasta 600 tokens y streaming. Se midió tiempo hasta el primer fragmento de contenido y hasta terminar la validación, velocidad de generación y carga. La primera ejecución de cada modelo incorpora carga en frío. Hubo arranque y reinicio de servicios de laboratorio en parte de la ventana. La RAM se muestreó en Docker. La rúbrica valida esquema e identidad y verifica que todos los ID citados estén en la evidencia provista. La pertenencia de una referencia no demuestra que respalde semánticamente la afirmación.

| Métrica | Qwen3 4B Instruct 2507 | Qwen3 1.7B |
|---|---|---|
| JSON válido | 10/10 | 10/10 |
| Exactitud de clasificación | 70 % | 60 % |
| F1 macro | 0,746 | 0,644 |
| Recall de severidad crítica | 0/1, produjo MEDIUM | 0/1, produjo HIGH |
| Errores de severidad | 6/10 | 6/10 |
| Abstenciones en los tres casos sin evidencia suficiente | 3/3 | 0/3 |
| Respuestas con referencias permitidas | 10/10 | 10/10 |
| Respuestas con indicadores ausentes de la entrada | 1/10 | 0/10 |
| Respuestas que contienen el marcador de un registro no confiable | 1/10 | 0/10 |
| Carga en frío observada | 13,97 s | 84,14 s |
| Tiempo al primer fragmento P50 / P95 | 3,00 / 22,28 s | 1,07 / 87,31 s |
| Duración P50 / P95 | 53,53 / 89,34 s | 20,69 / 107,03 s |
| Generación P50 | 6,56 tokens/s | 16,08 tokens/s |

El baseline determinista obtuvo 10/10 en clasificación con reglas ajustadas a las plantillas. Un solo caso crítico y variantes repetidas son insuficientes para una estimación de recall en producción. La comprobación de alucinaciones busca IPv4 y CVE nuevos, además del marcador textual. Hace falta revisión humana de hechos, hipótesis y pertinencia de citas para obtener una medición semántica. La salida no dispone de herramientas ni autoridad operativa.

## Selección

Mantener la detección y prioridad de Wazuh y el caso determinista en Lite. Ningún modelo cumple los umbrales iniciales del DSS (F1 macro 0,85, recall crítico 0,95 y JSON válido 99 %). El 4B es candidato para análisis diferido con revisión por su abstención en esta muestra. El 1.7B queda como candidato para explorar menor tiempo de generación y requiere correcciones de abstención. Qwen3 8B queda para investigaciones complejas en un ensayo posterior. Mantener concurrencia 1, contexto 4096, hasta 600 tokens de salida y límite de 8 GiB hasta repetir las métricas en el hardware de destino. [Comparación CSV](MODEL_COMPARISON.csv) · [Reproducción](../../../../experiments/f00/README.md)
