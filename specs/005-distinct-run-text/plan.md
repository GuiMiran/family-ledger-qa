# Plan

- `gate/journey.py`: 48 caracteres aleatorios por texto, sin palabras comunes salvo «QA».
- `gate/test_journey.py`: prueba de similitud entre ejecuciones.
- Verificación: pruebas de la puerta y 25 ejecuciones seguidas contra una misma base de datos.
- Después de fusionar, family-ledger actualiza `QA_COMMIT` en `release-gate.yml`.
