# Plan
- `gate/journey.py`: HTTP journey. Totals are compared as differences, so it can be repeated on a database that keeps data.
- `gate/browser.py`: Chromium at 390 px and 1280 px against the real API.
- `gate/run_stack.sh`: builds the product image, starts PostgreSQL 16 and the API on a private Docker network, provisions two synthetic families and runs both.
- `gate/test_journey.py`: stub service, correct and with injected defects.
- `.github/workflows/release-gate.yml`: runs the gate on QA pull requests against product `main`, or on demand against any commit.
- family-ledger calls these files from its own workflow at a pinned QA commit, so changing the gate needs a visible change there.

Risk: the family tokens are signed by the gate with the environment's secret. Integration has its own secret and database; production's are never used.
Rollback: revert; nothing in the product depends on this repository at run time.
