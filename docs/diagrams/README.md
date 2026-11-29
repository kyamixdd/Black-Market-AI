# Audit diagram evidence and regeneration

These Graphviz DOT files accompany [BlackMarket-AI-Full-Audit-Report.md](../BlackMarket-AI-Full-Audit-Report.md). They model the current repository at HEAD `4281df1` as inspected on 2026-11-28, not an intended future architecture.

## Views

| File | Purpose | Primary evidence |
|---|---|---|
| [current-state-architecture.dot](current-state-architecture.dot) | Local user, desktop process, Python services, durable state, and public integrations | `core/orchestrator.py:57-136`; `src_tauri/backend/main.py`; `blackmarket-desktop/src-tauri/src/backend.rs`; `database/repositories.py`; runtime DB/log/model inspection |
| [market-to-paper-trade-flow.dot](market-to-paper-trade-flow.dot) | Public market data through signal validation, model/risk gates, simulated execution, persistence, and learning | `market/scanner.py`; `market/data_integrity.py`; `intelligence/intelligence_core.py`; `core/orchestrator.py`; `paper_trading/simulator.py`; `learning/live_service.py` |
| [deployment-release-topology.dot](deployment-release-topology.dot) | Configured tagged-release path, verified local artifact, supported Windows topology, and evidence gaps | `.github/workflows/desktop-release.yml`; `.github/workflows/desktop-ui-checks.yml`; `scripts/build_windows_installer.ps1`; `release-output/release-manifest.json` |
| [risk-priority-map.dot](risk-priority-map.dot) | Selected consolidated findings from F-01 through F-54 grouped by remediation gate | Report sections 8–11; report finding IDs match node labels |

## Reading rules

- Solid edges represent relationships directly supported by current code, configuration, or inspected runtime data.
- Dashed edges represent evidence gaps, unverified runtime/release behavior, or optional paths; they are not proof of a successful deployment or call.
- Bracketed `[code]`, `[runtime]`, `[data]`, `[defect]`, `[partial]`, and `[deprecated]` labels distinguish source presence from observed behavior.
- The flow diagram deliberately shows the current autonomous paper-trading path as blocked because the runtime has no active validated RF/XGB champion or calibrated threshold and has zero paper-order rows.
- Diagram node labels are architectural summaries. The report remains the authoritative detailed finding register.

## Regeneration

Graphviz is the canonical renderer. From the repository root:

```bash
dot -Tsvg docs/diagrams/current-state-architecture.dot -o docs/diagrams/current-state-architecture.svg
dot -Tsvg docs/diagrams/market-to-paper-trade-flow.dot -o docs/diagrams/market-to-paper-trade-flow.svg
dot -Tsvg docs/diagrams/deployment-release-topology.dot -o docs/diagrams/deployment-release-topology.svg
dot -Tsvg docs/diagrams/risk-priority-map.dot -o docs/diagrams/risk-priority-map.svg
```

No SVG or PNG was generated during this audit because the local environment had neither a Graphviz executable nor a DOT parsing library. The DOT sources therefore remain syntax-unvalidated by Graphviz and visually unverified. They should be opened in a Graphviz-compatible viewer or rendered before publication.

## Maintenance

Regenerate the diagrams whenever entry points, deployment workflows, critical flow ordering, or finding IDs change. Keep unknown or unverified branches visible. Do not convert a code import into a runtime-call claim, or a configured CI step into a passed-CI claim, without new evidence.
