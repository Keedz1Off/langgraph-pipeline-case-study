# AI handoff: LangGraph integration host

Implementation update: 2026-12-11. Read `README.md`, `GUIDE.md`, `security/live.json` and `RUNTIME_STATE.json` first.

- `An authored synthetic approval host using actual pinned LangGraph and SQLite, with process termination, restart and overlapping decisions.`
- Source pins: `security/live.json`. Real target tests: `lab/`. Environment: Python 3.12.
- `security/run.py` inventories the selected production Python source roots, reviews changes against the immutable case Git base, runs real tests, saves new observations/coverage and enforces verdicts.
- `security/decisions.json` is an append-only before/after-hash decision journal. Never mass-approve changed units; read code, path, rule and oracle. New scenario/matrix IDs must be new relative to base.
- All executable matrices run; no automatic LLM semantic reviewer or full-security-coverage claim.
- Exact named known failures remain raw failures with `KNOWN_FAIL`. Missing/changed/stale results and unavailable environments block. `--strict` rejects known failures too.
- Historical `evidence/` and `matrices/` measurements are retained and are not runtime behavior inputs. The existing graph is a historical catalog map.
- Failures concern this integration host, not established upstream LangGraph vulnerabilities. Effects are dummy SQL records. Concurrent cases initialize schema before racing decisions; concurrent cold schema setup is outside the experiment.
- Read unbound units and measured coverage. Do not equate complete inventory with complete audit. No new upstream-vulnerability or released-fix claim without evidence.
- Local verification and hosted execution are separate. Check RUNTIME_STATE.json and the actual GitHub Actions run; never claim an unobserved hosted result.
- User supplied Layered Boundary Matrices instructions; credit Sera5imSec. Do not copy private source, implement the learner's library, push, merge or deploy as an incidental task.
