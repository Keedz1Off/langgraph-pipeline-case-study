# AI context: LangGraph integration host

Reviewed documentation snapshot: 2026-12-04. Read `GUIDE.md`, `MATRICES.md`, `README.md`, and the linked source/evidence before making a claim.

- Classification: Three consistency failures in a synthetic application.
- Recorded observation: The synthetic host had checkpoint/ledger disagreement, duplicate execution attempts and an execution record after denial.
- Current CI mode: Saved-evidence checks; local runtime lab also shipped.
- Limits: Исторический локальный run: 70 passes / 3 failures из 73 cases. Это гарантии конкретного host-приложения; не три доказанные уязвимости LangGraph.
- Catalog source snapshot: `0a43cf5efa40c77459eca2aa3411a489cb6bec91`; target revisions are recorded separately in the case.
- Main method and full portfolio state: https://github.com/Keedz1Off/MatrixBound/blob/main/AI_CONTEXT.md
- Graph: green = normal, pink = negative; color is not pass/fail. PLANNED = execution unconfirmed. GRAPH.md contains the picture and legend; source records remain in docs/graph-scenarios.json.

This file is not a live run result. Inspect current HEAD and Actions for a new execution claim. Preserve historical evidence and distinguish local fixes, known bugs, original findings and seeded faults. Refresh the readable matrix view with `python scripts/render_matrix_view.py`; check it using `--check`.
