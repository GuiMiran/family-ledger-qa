# Evidencia

**Estado: candidata, pendiente de revisión del responsable.** Comprobaciones locales del 2026-12-29, Python 3.12, datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Causa, con family-ledger `7507f83` (0.7.0) y una sola base SQLite | 25 ejecuciones: 21 PASS y 4 FAIL, siempre `product_review` con `mine: 0, theirs: 1` |
| Rojo inicial | La prueba de similitud falla con los textos anteriores |
| Pruebas de la puerta | 4 superadas; se detectan todos los defectos inyectados |
| Corrección, con family-ledger 0.10.0 (PR 17) y una sola base SQLite | 40 ejecuciones: 40 PASS |

**Límites**: no se ha ejecutado contra el entorno de integración, que usará este cambio cuando family-ledger actualice `QA_COMMIT`.
