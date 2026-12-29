# Especificación: textos de prueba que no se parezcan entre ejecuciones

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Base**: `2ba5286`

## Problema

`QA integration` falló en family-ledger `a36b390` con `product_review: {mine: 0, theirs: 1}`. La app funcionaba bien. Integración conserva los datos entre ejecuciones, y cada ejecución enseña a la app un producto «QA APPLES» seguido de 10 caracteres. La app reconoce textos parecidos (similitud 0,72 o más), así que a veces reconoce el nuevo y no pregunta.

Medido: entre dos ejecuciones cualesquiera coincide el 1,6 % de los pares, y el riesgo crece con cada ejecución. Contra una misma base local, la 0.7.0 falló 4 de 25 veces con el mismo resultado.

## Requisitos

- **FR-001** El texto de cada compra de prueba no se parece al de otras ejecuciones: similitud por debajo de 0,6.
- **FR-002** No cambian las comprobaciones, los valores esperados ni la decisión.
- **FR-003** Todos los defectos inyectados se siguen detectando.

## Fuera de alcance

Limpiar los datos de integración y cambiar cómo reconoce productos la app.
