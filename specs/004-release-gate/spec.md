# 004 · Release gate for Family Ledger
Requested by the owner on 2026-12-29: no version reaches another environment before QA has evaluated that same version. Today the BR-008 checks are advisory, manual and pinned to an old product commit.

## Requirements
- RG-1 The gate evaluates the exact product commit it is given, never a fixed older one.
- RG-2 It is black-box: HTTP and browser only. Expected values live here and are not computed with product code.
- RG-3 It runs on the product's Docker image with PostgreSQL 16, not on SQLite.
- RG-4 It covers: health and version, rejected access, repeated receipt (BR-008), changed payload under the same key, simultaneous retries, isolation between families, confirmed purchases in inventory, manual product review, private invitation, and the mobile screen against the real API.
- RG-5 The same journey runs against the deployed integration environment, with synthetic families only.
- RG-6 It fails closed. A missing check, credential or report is a failure, never a pass.
- RG-7 The gate is itself tested: known defects injected in a stub must make it fail.

## Boundaries
No production access, no household data, no merge or deployment rights. The gate reports; branch rules and the owner decide. BR-008 history in 001–003 is unchanged.
