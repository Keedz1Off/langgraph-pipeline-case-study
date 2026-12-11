# Executable boundary map

Current rules and scenario bindings: [security/live.json](security/live.json). Exact collected tests and verdicts are in each fresh runtime report.

Large nodes are obligations. Green leaves are allowed controls; pink leaves are negative scenarios. Edges show catalog membership, not application call order. A leaf may bind several parametrized tests. Colors never mean pass/fail.

```mermaid
flowchart LR
    Source["Pinned target source"]
    M0["LG-THREAD<br/>Confine thread operations to owner and tenant"]
    Source --> M0
    M0 --> S0_0["LG-THREAD-P"]:::positive
    M0 --> S0_1["LG-THREAD-R"]:::negative
    M1["LG-STORE<br/>Isolate principal store namespaces"]
    Source --> M1
    M1 --> S1_0["LG-STORE-P"]:::positive
    M1 --> S1_1["LG-STORE-R"]:::negative
    M2["LG-APPROVAL<br/>Validate the approver and bound decision"]
    Source --> M2
    M2 --> S2_0["LG-APPROVAL-P"]:::positive
    M2 --> S2_1["LG-APPROVAL-R"]:::negative
    M3["LG-PERSISTENCE<br/>Persist only through configured durable backends"]
    Source --> M3
    M3 --> S3_0["LG-PERSISTENCE-P"]:::positive
    M3 --> S3_1["LG-PERSISTENCE-R"]:::negative
    M4["LG-CRASH<br/>Keep ledger and graph state consistent after a crash"]
    Source --> M4
    M4 --> S4_0["LG-CRASH-P"]:::positive
    M4 --> S4_1["LG-CRASH-R"]:::negative
    M5["LG-CONCURRENT<br/>Avoid duplicate effects and denial inconsistency"]
    Source --> M5
    M5 --> S5_0["LG-CONCURRENT-P"]:::positive
    M5 --> S5_1["LG-CONCURRENT-R"]:::negative
    classDef positive fill:#153c34,stroke:#57d7ad,color:#f4fffc
    classDef negative fill:#452537,stroke:#ef82a8,color:#fff4f8
```

[Rules, independent observations and limits](GUIDE.md) · [Local verification](RUNTIME_STATE.json)

## Historical experiment graph

The earlier image/Canvas below retains its historical scenario IDs. Its counts can differ from the current grouped executable catalog.

Current runtime bindings are in [security/live.json](security/live.json). This image describes the historical catalog, not the current test verdicts; grouped obligations may have different counts.

# LangGraph integration / Boundary graph

![Boundary graph](docs/assets/boundary-matrix-graph.png)

A map of rules and their scenarios. Thin links group related entries; they do not show execution order.

- **Large node:** rule ID; the small label names its section.
- **Green dot:** normal scenario. **Pink dot:** negative scenario.
- **Dashed / hollow branch:** planned; execution is unconfirmed.
- **Color is not pass/fail.** Read the recorded outcome and evidence separately.

[Download ZIP](docs/assets/boundary-matrix-graph.zip?raw=true) · [SVG](docs/assets/boundary-matrix-graph.svg) · [Canvas](docs/assets/boundary-matrix-graph.canvas?raw=true)

Obsidian: unzip, open the folder as a vault, then open `boundary-matrix-graph.canvas`. Nodes are movable.

[Matrices](MATRICES.md) · [Source data](docs/graph-scenarios.json) · [README](README.md)
