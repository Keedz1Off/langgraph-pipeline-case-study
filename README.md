# LangGraph integration host

An authored synthetic approval host using actual pinned LangGraph and SQLite, with process termination, restart and overlapping decisions.

[Русский: как запустить и читать](GUIDE.md) · [Executable catalog](security/live.json) · [AI handoff](AI_CONTEXT.md) · [Current boundary map](GRAPH.md)

## Current checks

The runtime job imports complete pinned target checkouts and executes the referenced tests. Historical JSON measurements never decide its behavior verdict. A separate integrity job checks the gate and retained archive.

```mermaid
flowchart LR
    Code["Pinned source + proposed changes"] --> Inventory["Inventory paths, symbols and SHA"]
    Inventory --> Admission["Review changed units against immutable Git base"]
    Admission --> Runtime["Fresh environment / actual target code"]
    Runtime --> Scenarios["Allowed controls + negative scenarios"]
    Scenarios --> Oracle["Observe response and independent effects"]
    Oracle --> Result["Verdict + fresh evidence + coverage"]
    Admission -->|Unaccounted change| Review["REVIEW; final gate red"]
```

All executable matrices run on each check. Source admission is incremental; there is no claim of automatic semantic review by an LLM.

## Run

Environment: **Python 3.12**. Variants: `current`. Run from a complete Git clone in a virtual environment.

```sh
python security/prepare.py
python -m pip install -r lab/requirements-third-party.txt
python -m pip install --no-deps ./targets/langgraph/libs/checkpoint ./targets/langgraph/libs/checkpoint-sqlite ./targets/langgraph/libs/sdk-py ./targets/langgraph/libs/prebuilt ./targets/langgraph/libs/langgraph
python security/run.py --target langgraph=targets/langgraph
```

Preparation preserves existing target directories; use a new `--output` directory for another variant and point `--target` there. To review a PR locally, add `--review-base <immutable-case-base-SHA>` to preparation and execution. CI supplies the event base automatically. A source change needs a reasoned decision, not a bulk hash refresh.

## Read a result

`results/<unique-run>/report.md` is the summary. `report.json` contains scenario verdicts; `checks.log`, `junit.xml`, `observations/`, `source-review.json` and `coverage.json` retain fresh details. Read unbound units and measured coverage before drawing conclusions.

- `PASS`: the executed controls and negative scenarios satisfy their scoped rules.
- `FAIL` / `REVIEW_OR_FAIL`: a new violation, missing test, environment error or unresolved source change blocks the gate.
- `KNOWN_FAIL`: a specifically reviewed limitation still fails in this run. Raw failures remain visible. `--strict` blocks these too.
- A known failure that changes or starts passing requires review of its baseline.

## Files

- [security/live.json](security/live.json): obligations, source references and executable test bindings.
- [security/live.json](security/live.json): pinned source identity and scope.
- [security/prepare.py](security/prepare.py): complete target checkout and selected reviewed patch.
- [lab/](lab/): actual tests and independent observation fixtures.
- [security/run.py](security/run.py): source admission, execution and final verdict.
- [security/source_review.py](security/source_review.py): Python AST inventory and changed-unit review.
- `security/decisions.json`: append-only decisions bound to before/after source hashes.
- `security/live.json`: explicit known-failure policy.
- [tests/](tests/): gate regressions and archive integrity, separate from runtime target tests.

## Scope

Failures concern this integration host, not established upstream LangGraph vulnerabilities. Effects are dummy SQL records. Concurrent cases initialize schema before racing decisions; concurrent cold schema setup is outside the experiment.

The production Python roots are inventoried in full; unchanged or unbound units are not automatically audited or tested. Tests cover named paths, not every behavior of the project. Frontend, examples and other languages outside those roots have no runtime coverage claim.

## Historical material

[Recorded measurements](evidence/results.json), [historical matrix rows](MATRICES.md) describe their original experiments. The [boundary map](GRAPH.md) separates the executable catalog from the historical image. Historical row counts can differ from the current grouped executable obligations. The graph is a navigation map, not a live verdict. [Previous README](https://github.com/Keedz1Off/langgraph-pipeline-case-study/blob/5d0a7264a3757b01f1998f68569805a54bc98297/README.md).

Workflow architecture follows the supplied Layered Boundary Matrices instructions; [Sera5imSec's EKS reference](https://github.com/Sera5imSec/eks-boundary-matrix-ci) is credited. No private reference implementation was copied. [MatrixBound](https://github.com/Keedz1Off/MatrixBound).

Local verification: [RUNTIME_STATE.json](RUNTIME_STATE.json) · [Raw reports and independent observations](validation/2026-12-11/). Current hosted execution status: [GitHub Actions](https://github.com/Keedz1Off/langgraph-pipeline-case-study/actions/workflows/checks.yml).
