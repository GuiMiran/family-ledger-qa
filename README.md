# Family Ledger QA | Can a retry double the family budget?
**ES:** Si el móvil pierde la respuesta y reenvía una compra de 4 €, deben seguir figurando 4 €, no 8 €. Una segunda familia puede usar la misma clave sin ver la primera compra.
**EN:** A successful HTTP retry can still double spending. Check the receipt list and confirmed total, then repeat across a second isolated family.

**[Puerta de calidad / Release gate](gate/README.md)** evaluates an exact product commit before it reaches another environment.

## Run from this Git checkout (Python 3.12, fresh virtual environment)
```sh
git clone https://github.com/GuiMiran/family-ledger.git ../ledger-target
git -C ../ledger-target checkout --detach 560d3a2643d4c38d2ec14dac791776fbb02722b0
python -m pip install -e ../ledger-target
python -m unittest test_gate
python verify.py
```
Or run Independent receipt checks manually in GitHub Actions. No secrets or live receipts. Requires public target access. Nonzero exit or missing report means no approval.

[Contract and cases](specs/001-receipt-retry/spec.md) · [Evidence](specs/001-receipt-retry/evidence.md) · [Agent instructions](AGENTS.md)

Read JSON arrays left to right. S: create status, ID present. R: retry status, same response, list status, only original ID, analytics status, total €4. C: conflict status then same four readback checks. F: other-family lookup status, list status, empty, create status, distinct ID. PASS applies only to these observations. A false-green control simulates duplicate observations, not a mutated deployment.

## Trust boundary
Separate source history, same Python process. Uses product setup and token helpers, not product tests. ASGI + SQLite, not network, browser, authentication flow or PostgreSQL concurrency. Dependencies not locked. Git labels and tracked-file checks are diagnostic, not attestations. No release approval or autonomous agent benchmark.
Before enforcement: restrict product writers, require independent owner review and protected checks, isolate target process, pin dependencies/actions and verify artifact provenance. Next: SoQATest browser domain pack, PostgreSQL retry race, GUIDO proposals evaluated blind against frozen controls. No integration claimed.
