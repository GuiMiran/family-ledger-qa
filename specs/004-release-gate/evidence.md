# Evidence
Product under test: family-ledger 78dfbab72b2ea1a6a59dc4846a5aa1a7732b9dc8 (0.5.0). Date: 2026-12-29.

| Requirement | Task | Evidence | Result |
|---|---|---|---|
| RG-2, RG-4 | T001 | `gate/journey.py` against a local PostgreSQL 16 server, run twice on the same database | PASS, 10 of 10 checks both times |
| RG-4 | T002 | `gate/browser.py`, Chromium, 390 px and 1280 px, real API | PASS |
| RG-1, RG-3 | T003 | `gate/run_stack.sh` in the Release gate workflow of this pull request | See the run for the exact head; Docker was not available locally |
| RG-6, RG-7 | T004 | `python gate/test_journey.py`: 10 injected defects, missing and unknown checks | Each one rejected |
| RG-7 | T004 | Real product with the idempotency lookup disabled | FAIL, `retry_not_duplicated` (409) |
| RG-7 | T004 | Real product with the family filter removed when reading a receipt | FAIL, `families_isolated` (200 instead of 404) |
| RG-5 | T001 | Deployed integration | Pending: needs the `INTEGRATION_JWT_SECRET` secret in family-ledger |

Spec Kit commands were not run; the packet was written by hand in its format. Independent owner review pending. OCR of photos and store prices are not covered by this gate.
