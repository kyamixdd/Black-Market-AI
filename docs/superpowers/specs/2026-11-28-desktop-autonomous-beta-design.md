# BlackMarket AI Desktop Autonomous Beta — Design Specification

- **Date:** 2026-11-28
- **Status:** Approved in conversation
- **Baseline:** `4281df1d0ea6d80bab2c4f3e4d6f7cdd11706c8b`
- **Primary audit:** [BlackMarket-AI-Full-Audit-Report.md](../../BlackMarket-AI-Full-Audit-Report.md)

## 1. Purpose

Stabilize the existing BlackMarket AI project for its first public beta as a desktop-only application with genuinely functional autonomous ML paper trading. The release must preserve the current architecture, React design system, simulator-only trading boundary, and public-market-data-only exchange integration.

Autonomous ML paper trading is mandatory. It must not be silently disabled, replaced by heuristic-only execution, or enabled through weakened validation gates. If the corrected model cannot pass validation and end-to-end safety tests, the release remains blocked and the exact blocker is reported.

## 2. Approved scope

### 2.1 Included

- Windows Tauri desktop application and bundled Python/FastAPI backend.
- Interactive terminal dashboard through `main.py --tui` and `terminal/dashboard.py`.
- Public Spot and USDⓈ-M Futures market data.
- Autonomous ML-driven paper trading for supported markets.
- Manual paper trading with the same safety policy as autonomous trading.
- Model training, validation, calibration, promotion, rollback, and monitoring.
- Signal generation, risk management, simulated execution, position lifecycle, persistence, learning, and recovery.
- Assistant, community, research, strategy evolution, diagnostics, notifications, and settings features retained in the desktop product.
- Regression, integration, real-time terminal, desktop build, and unsigned installer verification.
- Removal of the complete legacy web application and all web-service dependencies.

### 2.2 Excluded

- Real-money execution.
- Binance private account endpoints, API-key authentication, request signing, or private streams.
- Hosted web application, web proxy, web deployment, or web service.
- UI redesign, theme changes, new visual design system, or replacement product architecture.
- Authenticode signing for this release; the unsigned candidate is acceptable for validation.
- Profit guarantees or claims based on unvalidated performance.

## 3. Product boundaries and invariants

The following invariants are release-blocking:

1. Paper trading only; no code path can submit a real exchange order.
2. No unvalidated model can become active or influence autonomous execution.
3. Stale, incomplete, malformed, or temporally invalid market data cannot open or close positions.
4. Effective position size, leverage, daily loss, and aggregate exposure limits are enforced at every entry and position mutation.
5. Duplicate signals, orders, and position creation are prevented by durable idempotency.
6. Autonomous execution stops immediately when paused, emergency-stopped, risk-limited, or shut down.
7. Every decision records model identity, feature snapshot, reasoning evidence, risk decision, order identity, execution, and outcome.
8. Account state and trade history survive restart and restore coherently.
9. Failed tests or validation gates are never bypassed to meet a deadline.
10. The existing desktop UI theme and layout remain visually unchanged except for behavior or accessibility corrections that do not alter the design language.

## 4. Current blockers to resolve

The implementation must address the findings in the current audit report, with web-specific findings resolved by complete web removal and signing explicitly deferred.

### 4.1 Model and research blockers

- No active validated RF/XGB champion.
- All existing model-validation artifacts fail promotion gates.
- First-champion trainer/repository gate conflict.
- Inactive River candidate participates in live inference.
- Non-atomic activation and incomplete rollback.
- Training/serving feature and timestamp mismatch.
- Legacy backtester lookahead and non-executable fills.
- Strategy Lab metric, timeframe, cost, unit, and comparison defects.
- Strategy evolution does not deploy approved parameters.

### 4.2 Safety and execution blockers

- Settings schema collision can brick startup.
- Stale/incomplete data can reach entry, exit, liquidation, funding, and limit-order paths.
- Adaptive leverage/risk limits are overwritten by static limits.
- Manual order and close paths bypass the global paper-trading switch.
- Position PATCH can widen risk without portfolio revalidation.
- Timeframe contracts diverge across layers.
- Daily-equity rollover/reconstruction can misstate loss.
- Futures paths mix last-trade and mark price.
- Exchange tick/step/precision/min-notional filters are not enforced.
- `RECOVERY_REVIEW` orders have no resolution workflow.

### 4.3 Persistence and recovery blockers

- Partial-close history can duplicate a position’s final result.
- Backup omits daily-equity state and restore does not reload runtime state.
- EventBus can drop events without caller-visible failure or replay.
- Snapshot events crowd actionable history.
- Realtime monitoring and async tasks are volatile.
- Telegram dedup occurs before successful delivery.

### 4.4 Desktop/API/UI blockers

- No post-readiness backend crash recovery.
- Startup retry generations can race.
- Workspace restore trusts unvalidated nested state.
- CORS omits PUT.
- Frontend silently converts failures to null and allows stale refresh overwrites.
- Health checks omit critical worker/data conditions.
- Synchronous database/model/backup work blocks async loops.
- Assistant constraints are recognized but dropped.
- Community provenance/scanning and browser owner-header gaps.
- Absolute-URL auth attachment, RSI semantics, volume state, accessibility, dead code, and flaky/weak tests.

### 4.5 Release blockers

- Complete removal of `blackmarket-web` and all references.
- Historical Telegram token revocation.
- Dependency reproducibility and lock integrity.
- Current branch does not trigger main CI.
- Tagged release bypasses main verification gates.
- Missing root release-notes path.
- Network-dependent installer smoke and misleading WebSocket readiness.
- Tracked runtime/generated artifacts.
- Unsigned local-uncommitted artifact provenance; signing deferred, provenance is not.

## 5. Technical approach

### 5.1 Preserve the existing architecture

Retain:

- Tauri 2/Rust desktop supervisor.
- Bundled Python/FastAPI backend.
- React/TypeScript/Zustand desktop UI.
- Orchestrator/EventBus domain structure.
- Public exchange clients and WebSocket manager.
- SQLAlchemy/aiosqlite repositories and SQLite WAL.
- Paper simulator and risk engines.
- Existing ML training and validation modules.

Changes are targeted corrections, shared contracts, and tests rather than a rewrite.

### 5.2 Isolated implementation workspace

Implementation occurs in a dedicated stabilization worktree so the current dirty runtime tree remains intact. Runtime databases, logs, local models, and untracked validation artifacts are not copied as release inputs. Application changes are integrated back only after verification and explicit user approval.

### 5.3 Complete web removal

- Delete the entire `blackmarket-web` tree, including tracked source, generated `.next`, build-info, dependencies, and ignored local web configuration.
- Remove web package/version checks from `scripts/verify_release_version.py`.
- Remove web-specific ignore rules, scripts, workflow steps, and documentation references.
- Ensure desktop build, backend wheel, installer, and tests do not import or invoke web code.
- Do not replace the web application with another hosted service.

### 5.4 Shared settings and contract model

- Introduce one versioned runtime-settings schema with explicit general, intelligence, assistant, evolution, and notification sections.
- Serialize read-modify-write operations.
- Validate and migrate older settings deterministically.
- Use shared constants/types for markets, symbols, timeframes, freshness, and risk policy.
- Reject inconsistent configuration at startup with actionable errors.

### 5.5 Market-data validity and freshness

- Track exchange event time and local receipt time separately.
- Define operation-specific maximum ages for entry, exit, stop/take-profit, liquidation, funding, and limit fills.
- Require complete, fresh data for every timeframe used by the active model.
- Reject future-skewed, non-finite, stale, or incomplete data before execution.
- Health and UI status derive from recent accepted payloads, not merely running managers.
- Fail closed while visibly reporting why trading is blocked.

### 5.6 Effective risk policy

- Compute one immutable effective policy per decision.
- Effective leverage and position size are bounded by the strictest static, adaptive, and administrator limits.
- Daily loss uses mark-to-market equity and a coherent UTC-day baseline.
- Aggregate exposure includes open positions and pending reservations.
- Position PATCH and close/partial-close operations revalidate complete portfolio state.
- Administrative maxima dominate adaptive floors.
- Runtime setting changes take effect immediately or require an explicit safe restart.
- Emergency stop is persistent, immediately checked before every autonomous mutation, and visible in desktop and terminal UIs.

### 5.7 Idempotent autonomous execution

- Assign a durable decision ID derived from signal identity, model artifact, feature snapshot, and decision epoch.
- Require idempotency keys for manual order requests.
- Add database uniqueness constraints for active order claims and final position-close records.
- Reuse the existing `FILLING` claim pattern and extend it to decision/order/position creation.
- Duplicate delivery returns the original result without creating another order or position.
- Partial closes use immutable fill events and one canonical final position result.

### 5.8 Model governance

- Define one promotion state machine for candidate, validated, champion, active, rolled-back, and rejected models.
- First-champion activation requires absolute validation/calibration/economic evidence but does not require a nonexistent incumbent.
- Later promotion requires complete incumbent comparison evidence.
- River online updates remain inactive challengers until they pass the same offline validation and promotion process.
- Training and serving use a versioned feature schema and identical temporal semantics.
- Prediction records include the exact artifact hashes, weights, feature schema, and data snapshot identity.
- Activation stages and validates artifacts, atomically publishes a manifest/pointer, reloads the predictor, and records a recovery journal.
- Rollback restores the exact prior registry, artifacts, predictor, and version identity.

### 5.9 Model validation gates

A model may become active only when all existing configured gates pass without post-hoc threshold weakening:

- Chronological train/validation/holdout separation.
- Purged timestamp-aware walk-forward folds.
- No future-candle or same-bar executable-fill leakage.
- Finite and complete feature data.
- Calibration within configured tolerance.
- Performance above the configured naive baseline.
- Positive net expectancy after realistic costs.
- Drawdown within configured limits.
- Stability across folds, symbols, and regimes.
- Complete promotion evidence and reproducible artifact hashes.

If any gate fails, autonomous execution remains blocked and the release cannot proceed. The implementation report must identify the failing metric, fold/regime, likely cause, and next experiment.

### 5.10 Backtesting and Strategy Lab

- Decisions use only information available at decision time.
- Fills occur at the next executable price under documented spread/slippage/fee assumptions.
- Stops, take-profit, risk limits, and exits follow chronological order.
- Equity includes unrealized P&L.
- Historical regime is computed from historical data only.
- Historical loading is functional and bounded.
- Strategy Lab metrics use one documented timeframe, cost, and unit contract.
- Comparison work is bounded and server-validated.
- Unvalidated legacy outputs are labeled research-only and cannot be presented as validated performance.

### 5.11 Persistence, events, and recovery

- Use canonical trade/fill records and immutable audit events.
- Add durable event outbox/inbox behavior or equivalent transactional event storage with replay.
- Separate high-frequency snapshots from actionable event history.
- Persist realtime task status and notify on completion/failure.
- Define a versioned backup bundle containing database, daily-equity state, settings, model manifest, and checksums.
- Quiesce writes, checkpoint SQLite, validate, stage, activate, and rebuild runtime state during restore.
- Provide explicit resolution for `RECOVERY_REVIEW` orders.
- Record Telegram delivery state before marking a notification successfully deduplicated.

### 5.12 Desktop supervisor and API behavior

- Supervise backend health for the full process lifetime with bounded restart/backoff.
- Isolate startup/restart generations.
- Reauthenticate and resynchronize after restart without duplicate execution.
- Validate workspace restore against a versioned schema.
- Add PUT to CORS and test all mutation preflights.
- Return explicit typed error states instead of silent nulls.
- Use request generations/cancellation to prevent stale overwrites.
- Move blocking SQLite/model/backup work off async event loops.
- Separate readiness, liveness, and degraded-state reporting.

### 5.13 UI preservation and accessibility

- Do not change colors, typography, spacing scale, layout structure, or component visual style.
- Correct behavior, data binding, keyboard operation, focus management, table semantics, chart text alternatives, and contrast issues without redesigning the theme.
- Add visual regression checks against the current desktop build.
- Keep all existing navigation and feature placement.

## 6. Autonomous trading lifecycle

The release must demonstrate this complete path:

1. Discover supported Spot/Futures symbols and validate their format.
2. Ingest public REST/WebSocket data and maintain required candles.
3. Verify per-timeframe freshness, continuity, and feature completeness.
4. Generate candidate signals and record rejection reasons.
5. Produce a prediction using only the active validated model.
6. Record model version, artifact hashes, feature snapshot, and reasoning evidence.
7. Validate signal/model agreement, calibration, and confidence.
8. Evaluate effective risk, exposure, daily loss, and emergency-stop state.
9. Create a durable idempotent decision and simulated order claim.
10. Execute a simulated fill with fees, spread, slippage, and market filters.
11. Persist the position and reserved balance/collateral.
12. Manage the position with fresh mark price, stop-loss, take-profit, funding, and liquidation rules.
13. Close fully or partially and persist canonical fill/trade records.
14. Update balances, equity, daily baseline, and learning outcomes.
15. Recover cleanly after backend/application restart.
16. Pause or emergency-stop without opening new positions and with deterministic handling of open positions.

## 7. Terminal and real-time verification

The terminal dashboard is the primary end-to-end verification surface.

- Launch with `python main.py --tui` from a controlled runtime environment.
- Use public real-time Spot/Futures data; do not use private exchange credentials.
- Exercise every dashboard view and refresh path.
- Verify scanner, symbols, candles, signals, predictions, model status, risk, orders, positions, trades, equity, events, health, drift, recovery, assistant, and settings.
- Trigger and verify pause, resume, emergency stop, model rejection, stale-data blocking, duplicate delivery, stop/take-profit exit, restart recovery, and backup/restore using safe test fixtures where destructive scenarios require isolation.
- Monitor logs for tracebacks, repeated refresh errors, dropped events, stale readiness, and unhandled task failures.
- Automated Textual pilot tests cover deterministic UI behavior; a live terminal session covers real-time integration.

## 8. Testing strategy

### 8.1 Test-first changes

Each safety-critical fix begins with a regression test that fails on the current implementation. Tests cover:

- Settings round-trip/restart/concurrency.
- Freshness and per-timeframe completeness.
- Effective risk and emergency stop.
- Idempotent order/position creation.
- Full/partial-close accounting.
- Daily-equity rollover/reconstruction.
- Backup/restore interruption and runtime reload.
- First-champion promotion and rollback.
- River challenger isolation.
- Backtest causality and executable fills.
- Desktop supervisor restart/generation behavior.
- API CORS and position mutation policy.
- Terminal dashboard refresh and controls.

### 8.2 Required suites

- Full non-live Python suite with no failures or unexplained skips.
- Desktop service tests, lint, TypeScript build, and production Vite build.
- Rust compile and all Rust unit tests.
- Dependency audits with documented scope.
- SQLite integrity and migration checks.
- Model validation and promotion tests.
- Deterministic end-to-end autonomous lifecycle tests.
- Live public-data terminal acceptance.
- Desktop UI golden-path and regression checks.
- Unsigned NSIS build and install/start/shutdown/uninstall smoke where the environment permits.

### 8.3 No-bypass rule

Do not delete, skip, mute, or weaken failing tests, validation thresholds, safety checks, or release gates. If a test is wrong, fix the test only with evidence and retain equivalent coverage.

## 9. Release acceptance

The first public beta is ready only when:

- The web tree and services are completely absent.
- All release-blocking audit findings are fixed or eliminated by removed scope.
- A model passes all validation and promotion gates and is active.
- Autonomous paper trading completes the full lifecycle in deterministic tests and live terminal verification.
- Risk, freshness, idempotency, pause, emergency stop, persistence, and recovery gates pass.
- Every decision has model and reasoning provenance.
- No real-order or private-exchange code exists.
- Backend, desktop, Rust, and installer checks pass.
- The desktop UI retains its original look and theme.
- Release provenance identifies the exact commit and unsigned artifact hash.
- No unresolved P0/P1 release blocker remains.

Authenticode signing is not required for this validation candidate. All other release gates remain mandatory.

## 10. Stop conditions

Development must stop and report a blocker rather than pretend success when:

- The corrected model fails any required validation gate.
- Real-time public data cannot support complete required timeframes.
- Autonomous lifecycle tests cannot pass without weakening safety invariants.
- Persistence/recovery cannot reconcile exactly.
- A required test suite fails and the root cause is unresolved.
- Desktop behavior cannot be verified in the available environment.
- Installer verification cannot be performed; this must be reported as unverified, not passed.

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Model performance remains inadequate | Correct data/features/labels first; preserve gates; stop release if validation fails |
| Large change set destabilizes the application | Isolated worktree, phased commits only when authorized, continuous targeted and full tests |
| Live public data is unavailable or rate-limited | Deterministic fixtures for tests; separate real-time acceptance; visible degraded state |
| Existing runtime data is damaged | Read-only baseline inspection, explicit backup, no destructive database operations |
| UI changes accidentally alter theme | No design-token/layout edits; visual regression comparison |
| Web removal leaves hidden dependencies | Repository-wide reference scan, version/build/test verification |
| Unsigned artifact is mistaken for signed release | Manifest explicitly records unsigned status; documentation states signing deferred |
| Scope exceeds available context/time | Maintain task ledger and progress checkpoints; never claim completion without evidence |

## 12. Deliverables

- Desktop-only source tree with no web application or service.
- Corrected model validation/promotion/activation/rollback implementation.
- Safe autonomous paper-trading lifecycle with complete provenance.
- Corrected risk, freshness, accounting, persistence, and recovery behavior.
- Stabilized desktop supervisor, API, terminal dashboard, and retained desktop features.
- Regression and end-to-end tests.
- Real-time terminal verification evidence.
- Unsigned release candidate, manifest, and release documentation.
- Final verification report identifying passed gates and any remaining blocker.
