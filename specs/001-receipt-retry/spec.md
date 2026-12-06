# One purchase despite retries
Source: [Family Ledger Spectra](https://github.com/GuiMiran/family-ledger/tree/560d3a2643d4c38d2ec14dac791776fbb02722b0/.spectra), BR-008 / INV-005 / AC-009 (partial). Exact HTTP examples: tests/test_receipt_api.py at same revision.
Synthetic A and B, empty SQLite, one valid €4 purchase. POST /api/v1/receipts.
S smoke: first submission returns 201 and ID. R retry: same key and payload returns identical 201; one receipt and €4 confirmed. C conflict: changed description, same key → 409, still one and €4. F isolation: B cannot read A by ID (404), sees empty list, same key creates distinct ID.
Not testing concurrent writes, rollback, inventory, OCR or browser. No deployment authority.
