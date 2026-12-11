# Case documentation

Read `AI_CONTEXT.md` and `GUIDE.md` first. Preserve the target version, evidence provenance and limits. Never describe a saved-evidence check as a fresh execution of the original target. Do not equate matrix-row counts with vulnerability counts or graph colors with test results.

After changing matrix descriptions, run `python scripts/render_matrix_view.py` and `python scripts/render_matrix_view.py --check`. Do not edit historical measurements merely to obtain a passing check. The new guide pages are AI-assisted documentation, not new vulnerability findings.

## Real runtime checks

Read the current executable security catalog and RUNTIME_STATE.json before describing CI. Runtime target tests are separate from archive/gate unit tests. Use the event immutable base, retain missing/skipped/errors as review and never bulk-refresh source decisions or historical measurements. After changing the gate, run its unittest suite; after changing behavior fixtures, run the affected real target variants. Keep fresh raw failures and scope limits visible. Do not equate complete Python inventory with complete security coverage.
