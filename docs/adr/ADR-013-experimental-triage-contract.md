# ADR-013 · Contrato experimental de triage y aislamiento de inferencia

**Estado** Aceptado para el PoC. Revisión antes de promover un modelo a Lite.  
**Contexto** La solicitud de F00 agrega identidad de alerta, citas, investigación y revisión humana. El JSON Schema v0.1.0 tiene un conjunto de campos y estados distinto.

**Decisión** Mantener el sobre de eventos base para ingesta y usar un esquema experimental de triage de diez campos en F00. Validar identidad, evidencia y abstención fuera del modelo. Conservar el contrato de producción v0.1.0. Resolver la futura versión de Model Gateway con evaluación y mapeo explícito.

**Alternativas** Sobrescribir el esquema existente, procesar texto libre o versionar el contrato experimental. El contrato experimental permite verificar la interfaz y registrar diferencias para F05.

**Consecuencias y riesgos** Un JSON formalmente válido puede contener un hecho falso. El benchmark separa validez de esquema, pertenencia de citas y calidad semántica. El runtime usa inferencia local con herramientas ausentes y transporte restringido. Reabrir con evidencia de modelo estable, casos revisados y consumidor de contrato definido. [Salida estructurada](https://docs.ollama.com/capabilities/structured-outputs)
