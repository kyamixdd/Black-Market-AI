# Unreleased — Audit and release hardening

This note records source/documentation changes only. No installer or hosted deployment was produced during this audit. A previously built 1.0.0 x64 NSIS artifact was exercised for install, readiness, loopback authentication, duplicate launch, and graceful close; it depended on host Python/backend dependencies, and visual/custom-button interaction was not manually verified. The application version remains `1.0.0`.

## Changes in this workspace

- Removed the non-placeholder Telegram token and chat ID from `.env.example`; Telegram is disabled in the template.
- Removed unused Binance API key/secret configuration. Public market-data access does not require exchange credentials.
- Reject `REAL_TRADING_ENABLED=true` during startup configuration validation. Paper trading remains the only execution mode.
- Reject malformed explicit boolean/numeric settings and unsupported non-SQLite database URLs during configuration validation.
- Added a regression test for rejecting real-trading configuration.
- Registered the `live` pytest marker and selected the async fixture loop scope.
- Reconciled current project, security, and release status documentation and updated `docs/LOCAL_AUDIT_REPORT.md`.

## Autonomous continuous operation (30 November 2026)

- Added `learning/evolution_service.py`: an always-on strategy-evolution loop wired into the orchestrator. Each cycle generates parameter experiments strictly within `EVOLUTION_SPACE`, gates them through live-anchored backtests, runs a rolling out-of-sample shadow A/B test, automatically promotes winners onto the live intelligence strategies (or rejects), and observes labeled accuracy afterward with automatic rollback on regression. Controlled by `AUTO_STRATEGY_EVOLUTION_ENABLED` (on by default); status is exposed via the Telegram `/evolution` command and the `/evolution`-related configuration flags (`STRATEGY_EVOLUTION_INTERVAL_SECONDS`, `STRATEGY_EVOLUTION_LOOKBACK_DAYS`).
- `learning/strategy_evolution.py`: experiment and baseline backtests now support live-anchored lookback windows (the candle cache has no fixed historical range) and shadow evaluation accepts real rolling out-of-sample evidence; the original acceptance/promotion/rollback gates are unchanged.
- Audit remediation: experiment parameters are genuinely applied to strategies during backtests, promoted parameters now reach the live trading strategies, promotion no longer writes inert top-level config keys, and the drift monitor receives accuracy/calibration/per-strategy evidence from the live learning loop.
- Verified: 723 backend tests pass (`-m "not live"`), 17 desktop service tests, 6 Rust tests, lint clean, and a clean backend boot with both the learning and evolution services started behind fail-closed gates.
- Assistant-config evolution (`core/controlled_evolution.py`) remains deliberately human-approved and is unchanged.

## Release status

Public release remains blocked. Revoke the exposed Telegram token, resolve adaptive-risk evidence limitations, establish a reviewed source commit, rerun CI, and complete desktop installer, backup/restore, dependency, security, and legal acceptance. Review tracked local data/build outputs before publication. See `RELEASE_READINESS.md` and `docs/PROJECT_STATUS.md`.
