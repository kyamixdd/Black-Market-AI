---
kind: business_term
name: Business Glossary
category: business_term
scope:
    - '**'
---

### paper trading
- Definition：The application's simulated trading mode where orders, fills, fees, spread, slippage, funding, leverage and liquidation are modeled but no real exchange orders are placed. It is the only supported production mode; real-money execution is disabled by the `REAL_TRADING_ENABLED` flag.
- Aliases：simulated trading、paper-trading

### promotion gate
- Definition：The mandatory validation checkpoint that a River model must pass (accuracy, F1, configured metric) before it is allowed to influence live decisions. An unvalidated model is rejected even if training completed successfully.
- Aliases：model promotion gate、validation gate

### walk-forward validation
- Definition：The rolling-holdout evaluation procedure used to validate River models before promotion, splitting historical data into training and test windows and measuring directional accuracy / calibration across folds.
- Aliases：walkforward validation、walk-forward

### strategy evolution
- Definition：The automated process that generates candidate parameter experiments against the baseline strategy, runs them through the backtester, compares results, and — if accepted — promotes the winning parameters into the nested baseline configuration.
- Aliases：evolution engine、parameter evolution

### drift monitor
- Definition：Subsystem that watches prediction accuracy, calibration, per-strategy performance and regime/system-resource drift over time and raises alerts when measured metrics deviate beyond thresholds.
- Aliases：DriftMonitor、drift monitoring

### Tauri desktop shell
- Definition：The supported production target: a Tauri application wrapping a React/TypeScript dashboard (Vite + Tailwind + lightweight-charts) around the local Python FastAPI backend. The Next.js web frontend (`blackmarket-web/`) is retained only as legacy reference and has no supported build or deployment.
- Aliases：desktop app、tauri app
