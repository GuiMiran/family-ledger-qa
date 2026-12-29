# Puerta de calidad
Evalúa una versión concreta de Family Ledger antes de que pase a otro entorno. Contrato: [004](../specs/004-release-gate/spec.md).

```sh
python -m pip install -r gate/requirements.txt
python gate/test_journey.py                 # la puerta detecta fallos conocidos
gate/run_stack.sh ../family-ledger results  # imagen Docker + PostgreSQL 16 + navegador
```

Termina con error si algo falla o si falta una prueba. Solo usa familias inventadas. Family Ledger la ejecuta desde su propio flujo, fijada a un commit de este repositorio.
