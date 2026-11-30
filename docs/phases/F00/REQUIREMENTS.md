# Requisitos y trazabilidad de F00

Fuente de diseño [DSS v0.1.0](../../dss/v0.1.0/AutoSOC_DSS/README.md), [catálogo RF/RNF](../../dss/v0.1.0/AutoSOC_DSS/matrices/requisitos.csv) y [matriz de pruebas](../../dss/v0.1.0/AutoSOC_DSS/matrices/trazabilidad-pruebas.csv). Los criterios CA de esta fase se toman de la solicitud de F00 y figuran en [ACCEPTANCE](ACCEPTANCE.md).

| Subfases | Casos DSS y objetivos | Demostración |
|---|---|---|
| .01–.04 | UC-01, OBJ-01, OBJ-10 | Preflight, aislamiento, salud, reinicio y límites del laboratorio. |
| .05–.06 | UC-02, UC-10, UC-11, UC-14, OBJ-02, OBJ-11 | Alta y revocación, evento, consulta autorizada y referencia a la fuente. |
| .07 | UC-14, UC-15, UC-20, UC-22, OBJ-04, OBJ-09 | Persistencia, replay, reclamación concurrente y recuperación. |
| .08–.09 | UC-12, UC-16, OBJ-05, OBJ-06, OBJ-12 | Inferencia local, esquema y citas, abstención y benchmark. |
| .10–.12 | UC-15, UC-17, UC-20, UC-24, OBJ-07, OBJ-08 | Aviso mínimo, trazabilidad, fallos y continuidad de detección. |
| .13–.17 | UC-05, UC-06, UC-08, UC-23, UC-27 | Topología, capacidad, riesgos, arquitectura y documentación. |

Las pruebas F00 aportan evidencia de factibilidad a los requisitos de fases posteriores. La aceptación de producción conserva los gates originales.
