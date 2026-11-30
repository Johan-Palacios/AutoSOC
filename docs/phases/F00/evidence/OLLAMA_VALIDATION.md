# Validación de Ollama

Estado **PASSED** para inferencia local por CPU en Compose el 28 de noviembre de 2026. Versión de servidor probada 0.40.4, fijada en [images.lock.yaml](../../../../experiments/f00/images.lock.yaml). API local en loopback, ausencia del campo de herramientas y variables de proceso con servicio cloud deshabilitado. La concurrencia 1, un modelo cargado a la vez y 4096 tokens de contexto se usan como configuración inicial de laboratorio. Límite Docker de 8 GiB. El modelo retorna streaming por API y el adaptador valida JSON y referencias externamente.

| Modelo | Bytes del artefacto | ID de digest | Resultado de ejecución |
|---|---|---|---|
| Qwen3 4B Instruct 2507 Q4_K_M | 2 497 293 803 | 0edcdef34593 | Ejecución confirmada por `ollama ps` con 100 % CPU y contexto 4096. |
| Qwen3 1.7B Q4_K_M | 1 359 293 444 | 8f68893c685c | Inferencia completada con diez fixtures comparables. |
| Qwen3 8B Q4_K_M | 5,2 GB publicados | 500a1f067a9f | Candidato documental. Descarga restringida por tamaño y sin ensayo. |

Los pesos se almacenaron en el volumen dedicado del laboratorio. Se observaron 5,51 a 6,16 GiB de RAM del contenedor durante carga e inferencia de 4B y manejo de caché. El modelo cargado reportó 3,2 GB de tamaño en ejecución. Son muestras, con efectos de caché. VRAM y tiempos nativos no se midieron. AMD Radeon integrada y `/dev/dxg` se detectaron, sin inferencia acelerada confirmada. Usar Ollama nativo en WSL o Linux permite evaluar otras configuraciones CPU/GPU, pero requiere medirlas por separado y revisar controladores. [API local](https://docs.ollama.com/api/chat) · [Compatibilidad GPU](https://docs.ollama.com/gpu) · [Resultados del benchmark](AI_BENCHMARK.md)
