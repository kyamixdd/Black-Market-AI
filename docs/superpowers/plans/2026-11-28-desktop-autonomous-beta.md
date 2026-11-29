# BlackMarket AI Desktop Autonomous Beta Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stabilize the existing Windows desktop application for its first public beta with complete legacy-web removal and a verified, safe, autonomous ML paper-trading lifecycle.

**Architecture:** Preserve the Tauri 2/Rust supervisor, bundled Python/FastAPI backend, React/TypeScript/Zustand UI, Orchestrator/EventBus, SQLAlchemy/aiosqlite persistence, public exchange clients, and paper simulator. Add targeted shared contracts, durable audit/idempotency records, governed model artifacts, and fail-closed lifecycle checks rather than replacing the product. Implementation is isolated from the dirty runtime tree and integrated only after verification and explicit approval.

**Tech Stack:** Python 3.12+, FastAPI, SQLAlchemy, aiosqlite, NumPy, scikit-learn, XGBoost, River, pytest/pytest-asyncio, Textual, React 19, TypeScript, Vite, Zustand, Tauri 2, Rust, NSIS, SQLite WAL.

**Spec:** `docs/superpowers/specs/2026-11-28-desktop-autonomous-beta-design.md`

## Global Constraints

- Paper trading only; no code path can submit a real exchange order.
- No Binance private account endpoints, API-key authentication, request signing, or private streams.
- Autonomous ML paper trading is mandatory for the first public beta and must not be silently disabled, postponed, or replaced by heuristic-only execution.
- No unvalidated model can become active or influence autonomous execution.
- Stale, incomplete, malformed, or temporally invalid market data cannot open or close positions.
- Effective position size, leverage, daily loss, and aggregate exposure limits are enforced at every entry and position mutation.
- Duplicate signals, orders, and position creation are prevented by durable idempotency.
- Autonomous execution stops immediately when paused, emergency-stopped, risk-limited, or shut down.
- Every decision records model identity, artifact hashes, feature snapshot, reasoning evidence, risk decision, order identity, execution, and outcome.
- Account state and trade history survive restart and restore coherently.
- Failed tests or validation gates are never bypassed to meet a deadline.
- The existing desktop UI theme and layout remain visually unchanged except for behavior or accessibility corrections that do not alter the design language.
- Delete the complete `blackmarket-web` tree and all executable references; do not replace it with another hosted service.
- Preserve the existing causal Strategy Lab engine; repair or quarantine the legacy backtester.
- Authenticode signing is deferred; exact commit and unsigned-artifact provenance are not deferred.
- No commits, pushes, tags, releases, or shared-state changes are authorized by this plan. Review checkpoints are working-tree checkpoints only.
- Do not copy the dirty runtime database, logs, local model binaries, ignored web configuration, or untracked validation reports into the stabilization worktree as release inputs.
- Stop and report the exact blocker if model validation, autonomous lifecycle safety, persistence reconciliation, or required verification fails.

---

## Execution Protocol

1. Work from an isolated git worktree created from the recorded baseline `4281df1d0ea6d80bab2c4f3e4d6f7cdd11706c8b` after checking the primary tree status.
2. Copy only this plan and the approved specification into the worktree. Do not copy `data/`, `logs/`, `models/`, `blackmarket-web/.env.local`, or generated bundles.
3. Before each task, run its named failing regression tests against the unmodified implementation and preserve the failure output in the verification ledger.
4. Implement the smallest complete correction, rerun the targeted tests, then run the named neighboring suites.
5. Use `git diff --check`, repository-wide secret/reference scans, and task-specific review before marking a task complete.
6. A reviewer must be able to reject a task independently. Do not combine unrelated cleanup into a safety fix.
7. After each task, update the working-tree verification ledger with commands, exit codes, timestamps, and observed results. Do not create a commit.
8. The final integration gate compares the verified worktree to the primary tree and asks for explicit approval before applying changes. The primary tree's runtime data remains untouched until that approval.

### Required verification ledger fields

```text
Task ID:
Worktree HEAD:
Changed files:
Failing-test evidence:
Targeted test command and result:
Neighboring test command and result:
Static/build command and result:
Manual/runtime evidence:
Known limitations:
Reviewer findings and disposition:
```

### Shared interface definitions

The following contracts are introduced once and consumed by later tasks. Field names are normative; tasks may add fields but may not silently rename them.

```python
# core/trading_contracts.py
from dataclasses import dataclass
from typing import Literal

Market = Literal["SPOT", "FUTURES"]
Side = Literal["LONG", "SHORT"]
Timeframe = Literal["1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"]
Operation = Literal["ENTRY", "EXIT", "STOP", "TAKE_PROFIT", "LIQUIDATION", "FUNDING", "LIMIT_FILL"]

@dataclass(frozen=True)
class MarketDataAssessment:
    accepted: bool
    operation: Operation
    reason: str
    symbol: str
    market: Market
    timeframe: Timeframe
    event_time_ms: int
    received_time_ms: int
    age_seconds: float
    required_timeframes: tuple[Timeframe, ...]
    missing_timeframes: tuple[Timeframe, ...]
    stale_timeframes: tuple[Timeframe, ...]

@dataclass(frozen=True)
class EffectiveRiskPolicy:
    max_risk_pct: float
    max_position_size_pct: float
    max_leverage: float
    max_daily_loss_pct: float
    max_open_risk_pct: float
    max_asset_exposure_pct: float
    max_spot_positions: int
    max_futures_positions: int
    policy_version: str
    static_limits: dict[str, float | int]
    adaptive_limits: dict[str, float | int]
    administrator_limits: dict[str, float | int]

@dataclass(frozen=True)
class DecisionIdentity:
    decision_id: str
    signal_id: str
    model_version: str
    artifact_sha256: dict[str, str]
    feature_schema_version: str
    feature_snapshot_sha256: str
    decision_epoch: int


def make_decision_identity(
    *,
    signal_id: str,
    model_version: str,
    artifact_sha256: dict[str, str],
    feature_schema_version: str,
    feature_snapshot_sha256: str,
    decision_epoch: int,
) -> DecisionIdentity:
    import hashlib
    import json

    identity = {
        "signal_id": signal_id,
        "model_version": model_version,
        "artifact_sha256": artifact_sha256,
        "feature_schema_version": feature_schema_version,
        "feature_snapshot_sha256": feature_snapshot_sha256,
        "decision_epoch": int(decision_epoch),
    }
    canonical = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return DecisionIdentity(
        decision_id=f"DEC-{hashlib.sha256(canonical).hexdigest()}",
        **identity,
    )


def decision_identity_from_signal(signal: Mapping[str, Any]) -> DecisionIdentity:
    return make_decision_identity(
        signal_id=signal["signal_id"],
        model_version=signal["model_version"],
        artifact_sha256=signal["artifact_sha256"],
        feature_schema_version=signal["feature_schema_version"],
        feature_snapshot_sha256=signal["feature_snapshot_sha256"],
        decision_epoch=signal["decision_epoch"],
    )
```

```python
# learning/model_artifacts.py
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class ModelManifest:
    schema_version: int
    model_version: str
    status: str
    feature_schema_version: str
    artifact_sha256: dict[str, str]
    artifact_paths: dict[str, str]
    training_snapshot_sha256: str
    validation_evidence_sha256: str
    required_timeframes: tuple[str, ...]
    created_at: str
    previous_model_version: str | None

@dataclass(frozen=True)
class ModelActivationResult:
    activated: bool
    model_version: str
    previous_model_version: str | None
    manifest_path: Path
    reason: str
```

```python
# paper_trading/accounting.py
@dataclass(frozen=True)
class FillEvent:
    fill_id: str
    position_id: str
    order_id: str
    decision_id: str | None
    sequence: int
    side: str
    quantity: float
    price: float
    fee: float
    slippage: float
    funding: float
    realized_pnl: float
    is_final: bool
    occurred_at: str
```

```python
# core/recovery_contracts.py
@dataclass(frozen=True)
class BackupBundleManifest:
    schema_version: int
    bundle_id: str
    created_at: str
    database_sha256: str
    settings_sha256: str
    daily_equity_sha256: str
    model_manifest_sha256: str
    runtime_state_sha256: str
    application_version: str
    source_commit: str

@dataclass(frozen=True)
class RuntimeReconstructionResult:
    restored: bool
    database_integrity: str
    positions_rebuilt: int
    orders_rebuilt: int
    equity_reconciled: bool
    model_version: str
    rollback_path: Path | None
    reason: str
```

```python
# core/trading_contracts.py
class TradingSafetyError(RuntimeError):
    pass

class AutonomousStopped(TradingSafetyError):
    pass

class RiskLimitExceeded(TradingSafetyError):
    pass

class RecoveryReviewRequired(TradingSafetyError):
    def __init__(self, order_id: str):
        super().__init__(f"recovery_review_required:{order_id}")
        self.order_id = order_id

class ExchangeFilterRejected(TradingSafetyError):
    pass

class MarketDataRejected(TradingSafetyError):
    pass

class ModelNotActive(TradingSafetyError):
    pass

class DecisionRejected(TradingSafetyError):
    pass

class ActivationFailed(RuntimeError):
    pass

@dataclass(frozen=True)
class RiskDecision:
    accepted: bool
    reason: str
    policy: EffectiveRiskPolicy
    approved_quantity: float
    approved_leverage: float
    approved_notional: float
    daily_pnl: float
    aggregate_open_risk: float
    asset_exposure: float

@dataclass(frozen=True)
class DecisionClaim:
    decision_id: str
    duplicate: bool
    generation: int
    original_result: dict[str, Any] | None

@dataclass(frozen=True)
class OrderClaim:
    order_id: str
    duplicate: bool
    generation: int
    recovery_status: str
    original_result: dict[str, Any] | None

@dataclass(frozen=True)
class DailyEquityState:
    date: Any
    baseline_equity: float
    marked_at: str

@dataclass(frozen=True)
class PositionReconciliation:
    position_id: str
    reconciled: bool
    expected_quantity: float
    persisted_quantity: float
    expected_realized_pnl: float
    persisted_realized_pnl: float
    final_result_count: int
    reason: str
```

```python
# core/durable_events.py
@dataclass(frozen=True)
class DomainEvent:
    event_id: str
    event_type: str
    payload: dict[str, Any]
    created_at: str

@dataclass(frozen=True)
class OutboxRecord:
    sequence: int
    event: DomainEvent
    delivered_at: str | None

@dataclass(frozen=True)
class ReplayResult:
    pending: int
    delivered: int
    failed: int
    last_sequence: int
```

```python
# learning/model_artifacts.py
@dataclass(frozen=True)
class CandidateBundle:
    version: str
    rf_path: Path
    xgb_path: Path
    scaler_path: Path
    validation_path: Path
    training_snapshot_sha256: str
    feature_schema_version: str
    hyperparameters: dict[str, Any]
    seed: int

@dataclass(frozen=True)
class StagedModelBundle:
    candidate: CandidateBundle
    manifest: ModelManifest
    staging_directory: Path
    validation_bundle_sha256: str
```

```python
# learning/autonomous_decision.py
@dataclass(frozen=True)
class DecisionContext:
    symbol: str
    market: Market
    now_ms: int
    manifest: ModelManifest
    predictor: Any
    repo: Any
    features: np.ndarray
    candles: Mapping[Timeframe, Sequence[dict[str, Any]]]
    calibration_version: str
    calibrated_min_confidence: float
    strategy_name: str
    strategy_direction: str | None
    regime: str
    feature_summary: dict[str, float]
    signal_id: str
    decision_epoch: int
    static_limits: dict[str, float | int]
    adaptive_limits: dict[str, float | int]
    administrator_limits: dict[str, float | int]
    policy_version: str
    control_state: AutonomousControlState
    portfolio: dict[str, Any]
    proposed_change: dict[str, Any]
    equity_baseline: float

@dataclass(frozen=True)
class AutonomousDecision:
    identity: DecisionIdentity
    direction: str
    probabilities: dict[str, float]
    reasoning_evidence: dict[str, Any]
    market_assessment: MarketDataAssessment
    risk_policy: EffectiveRiskPolicy
    risk_decision: RiskDecision
    status: str
    order_id: str | None = None
    position_id: str | None = None
    outcome: dict[str, Any] | None = None
```

---

## File Map

### New focused modules

- `core/trading_contracts.py` — shared market/timeframe/risk/identity value objects.
- `core/runtime_settings.py` — versioned settings migration and atomic read-modify-write.
- `core/effective_risk.py` — immutable effective-policy calculation and portfolio validation.
- `core/autonomous_controls.py` — persistent pause/emergency-stop state and transition guards.
- `core/durable_events.py` — transactional outbox/inbox storage and replay.
- `core/recovery_contracts.py` — backup bundle schema and runtime reconstruction result.
- `learning/feature_contract.py` — versioned feature schema and completeness validation.
- `learning/model_artifacts.py` — manifest staging, hashing, activation, and exact rollback.
- `learning/autonomous_decision.py` — ML decision construction and provenance.
- `paper_trading/accounting.py` — immutable fill events and canonical final-result reconciliation.
- `market/freshness.py` — operation-specific freshness/completeness evaluation.
- `tests/test_desktop_autonomous_beta.py` — deterministic end-to-end lifecycle suite.
- `tests/test_release_desktop_only.py` — web-removal and desktop-boundary regression suite.
- `tests/test_model_artifact_governance.py` — manifest, activation, rollback, and provenance tests.
- `tests/test_effective_risk_policy.py` — strictest-limit and mutation-policy tests.
- `tests/test_durable_trading_lifecycle.py` — decision/order/position/fill idempotency tests.
- `tests/test_coherent_restore.py` — interrupted restore and runtime reconstruction tests.
- `tests/test_terminal_dashboard.py` — Textual pilot regression tests.
- `scripts/verify_desktop_only.py` — repository-wide executable web-reference scan.
- `scripts/verify_release_provenance.py` — commit/artifact/model/evidence provenance verifier.
- `release-output/` — generated, untracked unsigned release evidence.

### Existing modules modified by responsibility

- `config.py` — canonical timeframe, market, freshness, and risk defaults.
- `core/runtime_settings_store.py`, `core/intelligence_config.py`, `core/orchestrator.py` — settings, autonomous controls, model gate, decision lifecycle, status.
- `core/event_bus.py`, `core/disaster_recovery.py`, `src_tauri/backend/realtime_intelligence.py` — durable events, coherent recovery, persistent monitoring.
- `market/data_reliability.py`, `market/candle_manager.py`, `market/scanner.py`, exchange clients — symbol/timeframe validation and candle provenance.
- `paper_trading/simulator.py`, `paper_trading/risk_manager.py` — effective policy, idempotency, accounting, mark price, filters.
- `database/models.py`, `database/repositories.py`, `database/connection.py` — schema, uniqueness, migrations, first-class audit records.
- `learning/feature_engine.py`, `learning/dataset_builder.py`, `learning/live_service.py`, `learning/predictor.py`, `learning/trainer.py`, `learning/walkforward_validator.py`, `learning/confidence_gate.py` — aligned training/serving and governed activation.
- `learning/backtest_engine.py`, `learning/strategy_lab.py`, `learning/strategy_evolution.py` — causal research and deployed experiment parameters.
- `src_tauri/backend/main.py`, `src_tauri/backend/api/routes/*.py` — CORS, health, async boundaries, controls, backup/restore, mutation validation.
- `src_tauri/backend/bridge/orchestrator_bridge.py`, `src_tauri/backend/assistant_planning.py`, assistant/community/research modules — bridge contracts and retained-feature fixes.
- `notifications/telegram_client.py` — delivery-aware deduplication.
- `terminal/dashboard.py`, `main.py` — terminal controls and deterministic refresh.
- `blackmarket-desktop/src/services/backendClient.ts`, `websocket.ts`, `api.ts`, `frontendDiagnostics.ts`, `stores/marketStore.ts`, `screens/DashboardScreens.tsx`, panels — typed errors, stale-response protection, behavior/accessibility only.
- `blackmarket-desktop/src-tauri/src/backend.rs`, `lib.rs` — full-lifetime supervision and restart generations.
- `.gitignore`, `README.md`, `docs/*`, `SECURITY.md`, `scripts/build_windows_installer.ps1`, `scripts/verify_release_version.py`, `.github/workflows/*.yml` — desktop-only scope and reproducible release gates.

---

## Ordered Work Packages

### Task 0: Establish the isolated baseline and verification ledger

**Files:**
- Create: `docs/superpowers/verification/2026-11-28-desktop-autonomous-beta-ledger.md`
- Copy: `docs/superpowers/specs/2026-11-28-desktop-autonomous-beta-design.md`
- Copy: this plan

**Interfaces:**
- Consumes: baseline commit `4281df1d0ea6d80bab2c4f3e4d6f7cdd11706c8b`.
- Produces: isolated worktree path, unchanged primary-tree status, and empty verification ledger.

- [ ] **Step 1: Confirm primary-tree state**

```bash
git status --short
git rev-parse HEAD
git worktree list
```

Expected: primary branch `Black-Market-AI-Beta-1.0.1` at the recorded baseline, with the known dirty runtime/audit files and no stabilization worktree.

- [ ] **Step 2: Create a named worktree outside the primary tree**

```bash
git worktree add "../BlackMarket-AI-Beta-stabilization" 4281df1d0ea6d80bab2c4f3e4d6f7cdd11706c8b
```

Expected: a clean worktree at the exact baseline. If the path exists, choose a new unique path; do not delete or overwrite it.

- [ ] **Step 3: Copy only the approved planning documents**

```bash
mkdir -p "../BlackMarket-AI-Beta-stabilization/docs/superpowers/specs" "../BlackMarket-AI-Beta-stabilization/docs/superpowers/plans" "../BlackMarket-AI-Beta-stabilization/docs/superpowers/verification"
cp "docs/superpowers/specs/2026-11-28-desktop-autonomous-beta-design.md" "../BlackMarket-AI-Beta-stabilization/docs/superpowers/specs/"
cp "docs/superpowers/plans/2026-11-28-desktop-autonomous-beta.md" "../BlackMarket-AI-Beta-stabilization/docs/superpowers/plans/"
```

- [ ] **Step 4: Record baseline verification commands**

```bash
python -m pytest -q -m "not live"
npm --prefix blackmarket-desktop test
npm --prefix blackmarket-desktop run lint
npm --prefix blackmarket-desktop run build
cargo test --manifest-path blackmarket-desktop/src-tauri/Cargo.toml --locked --offline --lib
```

Expected before later changes: Python `713 passed, 3 deselected`; desktop tests `23/23`; lint/build pass; Rust `6/6`. Preserve any new failure as a blocker; do not hide it with the historical result.

- [ ] **Step 5: Record baseline hashes and dirty-file inventory**

```bash
git status --short
sha256sum data/blackmarket.db logs/blackmarket.log models/validation/validation_20261127_182025.json
```

Store hashes in the ledger only. Do not stage or copy these files.

---

### Task 1: Remove the complete legacy web application

**Files:**
- Delete: entire `blackmarket-web/` tree, including tracked `.next`, lockfiles, local configuration, and ignored secrets without printing their contents.
- Modify: `scripts/verify_release_version.py:22-26`
- Modify: `.gitignore`
- Modify: `README.md`, `SECURITY.md`, `docs/RELEASING_AND_HOSTING.md`, `docs/RELEASE_READINESS.md`, `docs/PROJECT_STATUS.md`, and other current product docs that describe hosted/web operation.
- Create: `scripts/verify_desktop_only.py`
- Test: `tests/test_release_desktop_only.py`

**Interfaces:**
- Consumes: repository-relative root and approved desktop-only product boundary.
- Produces: `verify_desktop_only(root: Path = Path.cwd()) -> list[str]` returning forbidden executable references; empty list means pass.

- [ ] **Step 1: Write the failing desktop-only regression tests**

```python
from pathlib import Path
from scripts.verify_desktop_only import find_forbidden_web_references

def test_web_tree_is_absent():
    assert not (Path.cwd() / "blackmarket-web").exists()

def test_executable_web_reference_is_reported(tmp_path: Path):
    script = tmp_path / "scripts/build.py"
    script.parent.mkdir()
    script.write_text('package = "blackmarket-web/package.json"', encoding="utf-8")
    assert find_forbidden_web_references(tmp_path) == ["scripts/build.py: blackmarket-web/package.json"]

def test_version_verifier_does_not_read_hosted_web(tmp_path: Path):
    verifier = (tmp_path / "scripts/verify_release_version.py").read_text()
    assert "blackmarket-web/package.json" not in verifier
```

Run: `python -m pytest tests/test_release_desktop_only.py -v`
Expected: FAIL because `blackmarket-web/` exists and the verifier reads its package metadata.

- [ ] **Step 2: Implement the repository scanner**

```python
FORBIDDEN_EXECUTABLE_PATTERNS = (
    "blackmarket-web/package.json",
    "blackmarket-web/next.config",
    "npm --prefix blackmarket-web",
    "cd blackmarket-web",
    "hosted web package",
)
EXECUTABLE_SUFFIXES = {".py", ".rs", ".ts", ".tsx", ".js", ".mjs", ".json", ".yml", ".yaml", ".ps1", ".sh"}
HISTORICAL_DOCUMENTS = {
    "docs/BlackMarket-AI-Full-Audit-Report.md",
    "docs/superpowers/specs/2026-11-28-desktop-autonomous-beta-design.md",
    "docs/superpowers/plans/2026-11-28-desktop-autonomous-beta.md",
    "docs/diagrams/current-state-architecture.dot",
}

def find_forbidden_web_references(root: Path) -> list[str]:
    findings: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or any(part in {".git", "node_modules", ".venv", "venv", "target", ".next"} for part in path.parts):
            continue
        relative = path.relative_to(root).as_posix()
        if relative in HISTORICAL_DOCUMENTS or path.suffix not in EXECUTABLE_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern in FORBIDDEN_EXECUTABLE_PATTERNS:
            if pattern in text:
                findings.append(f"{relative}: {pattern}")
    return findings
```

Historical audit/spec references are evidence, not executable dependencies. Classify them explicitly rather than blindly deleting history.

- [ ] **Step 3: Remove the web package and executable references**

```diff
-    "hosted web package": read_json("blackmarket-web/package.json").get("version", ""),
```

Remove web-specific build/workflow/script steps and `.gitignore` entries. Preserve the desktop window label `blackmarket-webview-dev`; it is not a Next.js service reference.

- [ ] **Step 4: Delete the web directory without exposing ignored secrets**

```bash
rm -rf blackmarket-web
```

This deletion is explicitly authorized by the user's desktop-only scope. Do not print, copy, stage, or commit `.env.local`.

- [ ] **Step 5: Verify no executable web dependency remains**

```bash
python scripts/verify_desktop_only.py
python scripts/verify_release_version.py
python -m pytest tests/test_release_desktop_only.py -v
```

Expected: no forbidden executable references; version check reads only Tauri, Cargo, desktop npm, lockfile, and backend version; tests pass.

---

### Task 2: Unify runtime settings, symbols, timeframes, and contracts

**Files:**
- Create: `core/runtime_settings.py`, `core/trading_contracts.py`
- Modify: `core/runtime_settings_store.py`, `core/intelligence_config.py`, `config.py`, `src_tauri/backend/api/routes/schemas.py:565-626`, `src_tauri/backend/api/routes/settings.py`, `core/orchestrator.py`
- Modify: `market/data_reliability.py`, `market/candle_manager.py:15-19,79-91`, exchange clients, scanner
- Test: extend `tests/test_runtime_settings.py`, `tests/test_desktop_settings.py`, `tests/test_config.py`, `tests/test_market_data_reliability.py`, `tests/test_market_timeframes.py`

**Interfaces:**
- Consumes: existing settings file and legacy intelligence keys.
- Produces: `RuntimeSettingsV2`, `load_runtime_settings() -> RuntimeSettingsV2`, `update_runtime_settings(mutator: Callable[[RuntimeSettingsV2], None]) -> RuntimeSettingsV2`, `normalize_symbol(symbol: str) -> str`, `is_supported_timeframe(value: str) -> bool`.
- Canonical timeframes: `("1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d", "1w")`.

- [ ] **Step 1: Add failing settings and contract tests**

```python
from core.runtime_settings import RuntimeSettingsV2, update_runtime_settings

def test_intelligence_settings_survive_general_update(tmp_path, monkeypatch):
    monkeypatch.setenv("BLACKMARKET_CONFIG_DIR", str(tmp_path))
    settings = update_runtime_settings(lambda value: setattr(value.intelligence, "mode", "hybrid"))
    settings = update_runtime_settings(lambda value: setattr(value.general, "autonomous_enabled", True))
    assert settings.intelligence.mode == "hybrid"
    assert settings.general.autonomous_enabled is True

def test_unsupported_timeframe_is_rejected():
    assert is_supported_timeframe("2h") is False
```

Run: `python -m pytest tests/test_runtime_settings.py tests/test_market_timeframes.py -v`
Expected: FAIL because general saves collide with intelligence keys and timeframe sets diverge.

- [ ] **Step 2: Define one versioned settings model**

```python
class RuntimeSettingsV2(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[2] = 2
    general: GeneralSettings
    intelligence: IntelligenceSettings
    assistant: AssistantSettings
    evolution: EvolutionSettings
    notifications: NotificationSettings
```

Load legacy flat settings deterministically: preserve known general fields, move `intelligence_mode`/`intelligence_config` into `intelligence`, preserve assistant/evolution/notification fields, reject unknown keys with an actionable error, and write the migrated file atomically.

- [ ] **Step 3: Serialize read-modify-write operations**

```python
_SETTINGS_LOCK = threading.RLock()

def update_runtime_settings(mutator):
    with _SETTINGS_LOCK:
        settings = load_runtime_settings()
        mutator(settings)
        validated = RuntimeSettingsV2.model_validate(settings.model_dump(mode="json"))
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(validated.model_dump_json(indent=2), encoding="utf-8")
        temporary.replace(path)
        return validated
```

- [ ] **Step 4: Make symbol and timeframe validation shared**

```python
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}(?:USDT|USDC|BUSD|FDUSD|TUSD|BTC|ETH|BNB)$")

def normalize_symbol(symbol: str) -> str:
    normalized = symbol.strip().upper()
    if not SYMBOL_PATTERN.fullmatch(normalized):
        raise ValueError("unsupported_symbol_format")
    return normalized
```

Use the canonical timeframe tuple in `CandleManager`, scanner, API schemas, feature engine, and outcome labeler. Do not infer additional timeframes from exchange capabilities.

- [ ] **Step 5: Verify migration and restart**

```bash
python -m pytest tests/test_runtime_settings.py tests/test_desktop_settings.py tests/test_config.py tests/test_market_data_reliability.py tests/test_market_timeframes.py -v
```

Expected: PASS, including migration of a legacy fixture containing both flat and intelligence settings.

---

### Task 3: Enforce operation-specific market-data freshness and completeness

**Files:**
- Create: `market/freshness.py`
- Modify: `market/candle_manager.py`, `market/data_reliability.py`, exchange REST/WebSocket adapters, `core/orchestrator.py:481-647`, `paper_trading/simulator.py`, `src_tauri/backend/api/routes/trades.py`, `positions.py`
- Test: create `tests/test_market_freshness_gate.py`; extend `tests/test_market_data_reliability.py`, `tests/test_manual_paper_trading.py`, `tests/test_paper_trading_phase5.py`

**Interfaces:**
- Consumes: candle OHLCV plus `event_time_ms`, `received_time_ms`, `source`, `is_closed`.
- Produces: `assess_market_data(operation: Operation, symbol: str, market: Market, candles: Mapping[Timeframe, Sequence[Candle]], now_ms: int, required_timeframes: tuple[Timeframe, ...]) -> MarketDataAssessment`.
- Default maximum ages: entry 30s; exit/stop/take-profit 15s; liquidation 5s; funding 60s; limit fill 15s. Administrator configuration may only lower these values.

- [ ] **Step 1: Write failing freshness tests**

```python
def test_entry_rejects_forming_candle():
    candles = {"15m": [candle(close_time=now + 1, event_time=now, received_time=now)]}
    result = assess_market_data("ENTRY", "BTCUSDT", "SPOT", candles, now, ("15m",))
    assert result.accepted is False
    assert result.reason == "incomplete_closed_candles"

def test_stop_rejects_stale_mark():
    candles = {"1m": [candle(close_time=now - 60_000, event_time=now - 45_000, received_time=now - 45_000)]}
    result = assess_market_data("STOP", "BTCUSDT", "FUTURES", candles, now, ("1m",))
    assert result.accepted is False
    assert result.reason == "stale_market_data"
```

Run: `python -m pytest tests/test_market_freshness_gate.py -v`
Expected: FAIL because no shared assessment exists.

- [ ] **Step 2: Extend candle provenance**

```python
candle = {
    "open_time": open_time,
    "open": open_,
    "high": high,
    "low": low,
    "close": close,
    "volume": volume,
    "close_time": close_time,
    "event_time_ms": event_time_ms,
    "received_time_ms": received_time_ms,
    "source": source,
    "is_closed": is_closed,
}
```

Reject non-finite OHLCV, future event/receipt skew above 5 seconds, negative volume, invalid OHLC ordering, and candles whose `close_time` exceeds `now_ms`.

- [ ] **Step 3: Implement the fail-closed assessment**

```python
def assess_market_data(operation, symbol, market, candles, now_ms, required_timeframes):
    max_age_ms = MAX_AGE_MS[operation]
    missing = tuple(tf for tf in required_timeframes if not candles.get(tf))
    if missing:
        return MarketDataAssessment(False, operation, "missing_timeframes", symbol, market, required_timeframes[0], 0, now_ms, 0.0, required_timeframes, missing, ())
    stale = []
    for tf in required_timeframes:
        latest = max(candles[tf], key=lambda item: item["close_time"])
        if not latest["is_closed"] or latest["close_time"] > now_ms:
            return MarketDataAssessment(False, operation, "incomplete_closed_candles", symbol, market, tf, latest["event_time_ms"], latest["received_time_ms"], 0.0, required_timeframes, (), ())
        if now_ms - latest["event_time_ms"] > max_age_ms:
            stale.append(tf)
    if stale:
        return MarketDataAssessment(False, operation, "stale_market_data", symbol, market, stale[0], 0, now_ms, max_age_ms / 1000.0, required_timeframes, (), stale)
    return MarketDataAssessment(True, operation, "accepted", symbol, market, required_timeframes[0], now_ms, now_ms, 0.0, required_timeframes, (), ())
```

- [ ] **Step 4: Gate every execution path**

Before entry, close, partial close, stop, take-profit, liquidation, funding, and limit fill, call `assess_market_data` with the operation-specific age. A rejected assessment raises a typed domain error and records the rejection; it never falls back to an old snapshot or entry price.

- [ ] **Step 5: Verify stale/incomplete data cannot mutate the simulator**

```bash
python -m pytest tests/test_market_freshness_gate.py tests/test_manual_paper_trading.py tests/test_paper_trading_phase5.py -v
```

Expected: PASS; no order, balance, position, or trade-history mutation occurs in rejection tests.

---

### Task 4: Implement effective risk policy and persistent autonomous controls

**Files:**
- Create: `core/effective_risk.py`, `core/autonomous_controls.py`
- Modify: `paper_trading/risk_manager.py`, `paper_trading/simulator.py:207-258,389-472`, `src_tauri/backend/api/routes/autonomous.py`, `schemas.py`, `positions.py`, `settings.py`, `core/orchestrator.py`
- Test: create `tests/test_effective_risk_policy.py`, `tests/test_autonomous_controls.py`; extend `tests/test_adaptive_risk_phase19.py`, `tests/test_stage6_paper_trading_risk.py`, `tests/test_backend_api.py`

**Interfaces:**
- Consumes: static `RiskManager` limits, adaptive limits, administrator settings, current portfolio, and control state.
- Produces: `compute_effective_policy(static_limits, adaptive_limits, administrator_limits, policy_version) -> EffectiveRiskPolicy`; `validate_portfolio_mutation(portfolio, proposed_change, policy, equity_baseline) -> RiskDecision`; `set_autonomous_control(enabled: bool, emergency_stop: bool) -> AutonomousControlState`; `assert_autonomous_mutation_allowed(state) -> None`.

- [ ] **Step 1: Write failing strictest-limit and emergency-stop tests**

```python
def test_adaptive_leverage_cannot_overwrite_static_cap():
    policy = compute_effective_policy(
        {"max_leverage": 3.0},
        {"max_leverage": 5.0},
        {"max_leverage": 4.0},
        "test",
    )
    assert policy.max_leverage == 3.0

def test_emergency_stop_blocks_new_autonomous_entries():
    state = set_autonomous_control(enabled=True, emergency_stop=True)
    with pytest.raises(AutonomousStopped):
        assert_autonomous_mutation_allowed(state)
```

Run: `python -m pytest tests/test_effective_risk_policy.py tests/test_autonomous_controls.py -v`
Expected: FAIL because adaptive leverage overwrites static validation and emergency stop is not a separate persistent state.

- [ ] **Step 2: Compute minima for caps and maxima for minima**

```python
CAP_FIELDS = ("max_risk_pct", "max_position_size_pct", "max_leverage", "max_daily_loss_pct", "max_open_risk_pct", "max_asset_exposure_pct", "max_spot_positions", "max_futures_positions")

def compute_effective_policy(static_limits, adaptive_limits, administrator_limits, policy_version):
    values = {
        field: min(float(static_limits[field]), float(adaptive_limits.get(field, static_limits[field])), float(administrator_limits.get(field, static_limits[field])))
        for field in CAP_FIELDS
    }
    return EffectiveRiskPolicy(**values, policy_version=policy_version, static_limits=static_limits, adaptive_limits=adaptive_limits, administrator_limits=administrator_limits)
```

- [ ] **Step 3: Remove the simulator's second leverage validation**

```diff
 qty, leverage = self._calculate_order_quantity(signal, balance)
-leverage = self.risk_manager.validate_leverage(
-    market, signal.get("leverage", 1.0)
-)
+if leverage > self._effective_policy.max_leverage:
+    raise RiskLimitExceeded("effective_leverage_limit")
```

Use the same policy for quantity, per-trade risk, aggregate risk, exposure, position counts, daily loss, and manual/autonomous entries.

- [ ] **Step 4: Persist explicit control transitions**

```python
class AutonomousControlState(BaseModel):
    enabled: bool = False
    emergency_stopped: bool = False
    open_position_behavior: Literal["manage", "close_at_next_valid_price"] = "manage"
    updated_at: datetime
    generation: int
```

Pause disables new entries immediately while open positions continue to be managed under fresh-data and risk rules. Emergency stop disables new entries and records the configured deterministic open-position behavior; it never silently deletes positions. Resume is rejected until readiness and control state are valid.

- [ ] **Step 5: Revalidate position PATCH and close paths**

Replace direct stop/take-profit mutation with a proposed-copy, full portfolio risk validation, persistence, and only then in-memory replacement. Close and partial-close operations must honor the global paper switch, emergency-stop behavior, and current effective policy.

- [ ] **Step 6: Verify API and simulator controls**

```bash
python -m pytest tests/test_effective_risk_policy.py tests/test_autonomous_controls.py tests/test_adaptive_risk_phase19.py tests/test_stage6_paper_trading_risk.py tests/test_backend_api.py -v
```

Expected: PASS; resume with emergency stop returns 409; no mutation bypasses policy.

---

### Task 5: Add durable decision/order/position idempotency and recovery claims

**Files:**
- Modify: `database/models.py`, `database/repositories.py`, `database/connection.py`
- Modify: `core/orchestrator.py:604-842`, `paper_trading/simulator.py:389-472`
- Modify: `src_tauri/backend/api/routes/trades.py`, `schemas.py`, `positions.py`
- Test: create `tests/test_durable_trading_lifecycle.py`; extend `tests/test_manual_paper_trading.py`, `tests/test_paper_trading_persistence.py`, `tests/test_core_audit_fixes.py`

**Interfaces:**
- Consumes: `DecisionIdentity`, signal payload, model evidence, proposed order.
- Produces: `decision_identity_from_signal(signal: Mapping[str, Any]) -> DecisionIdentity`; `claim_decision(identity: DecisionIdentity, payload: dict) -> DecisionClaim`; `claim_order(order_id: str, decision_id: str, payload: dict) -> OrderClaim`; `complete_order_claim(order_id: str, result: dict, generation: int) -> None`; `resolve_recovery_review(order_id: str, resolution: Literal["retry", "cancel", "reconcile"], evidence: dict) -> OrderClaim`.
- Idempotency behavior: duplicate request returns the original decision/order/position result and creates no new mutation.

- [ ] **Step 1: Add failing uniqueness and duplicate-delivery tests**

```python
async def test_duplicate_signal_creates_one_order_and_position(simulator, repo, signal):
    first = await simulator.execute_signal(dict(signal))
    second = await simulator.execute_signal(dict(signal))
    assert first["order_id"] == second["order_id"]
    assert first["position_id"] == second["position_id"]
    assert len(repo.get_paper_orders()) == 1
    assert len(repo.get_open_positions()) == 1
```

Run: `python -m pytest tests/test_durable_trading_lifecycle.py -v`
Expected: FAIL because current duplicate checks are in-memory and decision persistence is best-effort.

- [ ] **Step 2: Add schema constraints and migrations**

```python
class PaperOrderModel(Base):
    __table_args__ = (
        UniqueConstraint("order_id", name="uq_paper_order_order_id"),
        Index("uq_paper_order_active_claim", "active_claim_key", unique=True, sqlite_where=text("active_claim_key IS NOT NULL")),
    )
    active_claim_key = Column(String(128), nullable=True)
    claim_generation = Column(Integer, nullable=False, default=0)
    recovery_status = Column(String(32), nullable=False, default="NONE")
```

Add `AutonomousDecisionModel` with unique `decision_id`, model/artifact/feature-snapshot identity, risk decision, order ID, position ID, status, reason, and timestamps. Add a migration that validates existing rows before creating unique indexes; fail startup rather than silently deleting duplicates.

- [ ] **Step 3: Claim before execution**

```python
async def execute_signal(self, signal):
    identity = decision_identity_from_signal(signal)
    with self._account_lock:
        claim = self.repo.claim_order(signal["order_id"], identity.decision_id, signal)
        if claim.duplicate:
            return claim.original_result
        if claim.recovery_status == "RECOVERY_REVIEW":
            raise RecoveryReviewRequired(signal["order_id"])
        result = await self._execute_claimed_signal_locked(signal, claim)
        self.repo.complete_order_claim(signal["order_id"], result, claim.generation)
        return result
```

The database claim is authoritative across process restarts; in-memory dictionaries are an optimization only.

- [ ] **Step 4: Require manual idempotency keys**

Add `idempotency_key: str` to manual order requests. Reject missing keys with 422 and reuse the same durable claim path as autonomous orders.

- [ ] **Step 5: Resolve `RECOVERY_REVIEW` explicitly**

A recovery-review order cannot execute automatically. The resolution endpoint requires evidence, increments `claim_generation`, and either retries the same order ID, cancels it, or reconciles it against persisted fills/positions. Ambiguous evidence remains blocked.

- [ ] **Step 6: Verify crash windows**

```bash
python -m pytest tests/test_durable_trading_lifecycle.py tests/test_paper_trading_persistence.py tests/test_manual_paper_trading.py -v
```

Expected: PASS for duplicate delivery, crash after claim, crash after fill before response, and ambiguous recovery review.

---

### Task 6: Correct simulator accounting, daily equity, mark price, filters, and final results

**Files:**
- Create: `paper_trading/accounting.py`
- Modify: `paper_trading/simulator.py:37-258`, `paper_trading/fee_calculator.py`, `database/models.py`, `database/repositories.py:315-384`, `src_tauri/backend/api/routes/portfolio.py`, `risk.py`
- Test: create `tests/test_canonical_trade_accounting.py`; extend `tests/test_paper_trading_persistence.py`, `tests/test_stage6_paper_trading_risk.py`, `tests/test_adaptive_risk_phase19.py`, `tests/test_manual_paper_trading.py`

**Interfaces:**
- Consumes: immutable `FillEvent`, position, exchange filters, current mark price, UTC day.
- Produces: `record_fill(fill: FillEvent) -> FillEvent`; `reconcile_position(position_id: str) -> PositionReconciliation`; `roll_daily_equity(now: datetime, equity: float) -> DailyEquityState`; `normalize_order_for_filters(order: dict, filters: dict) -> dict`.

- [ ] **Step 1: Add failing accounting and rollover tests**

```python
def test_partial_close_has_one_canonical_final_result(repo, position):
    repo.record_fill(make_fill(position["position_id"], quantity=0.5, is_final=False))
    repo.record_fill(make_fill(position["position_id"], quantity=0.5, is_final=True))
    repo.record_fill(make_fill(position["position_id"], quantity=0.5, is_final=True))
    results = repo.get_final_trade_results(position["position_id"])
    assert len(results) == 1

def test_daily_baseline_uses_mark_to_market_equity():
    state = roll_daily_equity(datetime(2026, 11, 29, tzinfo=timezone.utc), equity=1025.0)
    assert state.baseline_equity == 1025.0
```

Run: `python -m pytest tests/test_canonical_trade_accounting.py -v`
Expected: FAIL because canonical fill uniqueness and eager equity rollover do not exist.

- [ ] **Step 2: Create immutable fill records and one final-result constraint**

```python
class FillEventModel(Base):
    __tablename__ = "fill_events"
    __table_args__ = (
        UniqueConstraint("fill_id", name="uq_fill_event_fill_id"),
        UniqueConstraint("position_id", "sequence", name="uq_fill_event_position_sequence"),
        Index("uq_fill_event_final", "position_id", unique=True, sqlite_where=text("is_final = 1")),
    )
```

Keep partial-close synthetic history IDs for compatibility, but persist `source_position_id` and link every fill to the canonical position. Aggregate final PnL from immutable fills; never append another final trade row for the same position.

- [ ] **Step 3: Make daily equity eager and reconstructable**

```python
def roll_daily_equity(now, equity):
    day = now.astimezone(timezone.utc).date()
    if self.daily_pnl_date == day:
        return self.daily_equity_state
    self.daily_equity_state = DailyEquityState(day, float(equity), now.isoformat())
    self.daily_pnl_date = day
    self.daily_start_equity = float(equity)
    self.repo.save_daily_equity_state(self.daily_equity_state)
    return self.daily_equity_state
```

Call rollover before the first account mutation of a new UTC day and during startup reconstruction. Persist baseline and mark timestamp. Prior-day unrealized PnL becomes part of the new baseline rather than being misreported as new-day loss.

- [ ] **Step 4: Use mark price consistently for Futures**

Fetch one validated mark-price snapshot per evaluation. Use it for unrealized PnL, equity, daily loss, liquidation, stops/take-profit, and exposure. Last trade may be displayed separately but cannot silently substitute for mark price.

- [ ] **Step 5: Enforce exchange filters locally**

```python
def normalize_order_for_filters(order, filters):
    quantity = math.floor(order["quantity"] / filters["step_size"]) * filters["step_size"]
    price = round(order["price"] / filters["tick_size"]) * filters["tick_size"]
    notional = quantity * price
    if quantity <= 0 or notional < filters["min_notional"]:
        raise ExchangeFilterRejected("quantity_or_notional_below_exchange_minimum")
    if quantity > filters["max_quantity"] or notional > filters["max_notional"]:
        raise ExchangeFilterRejected("quantity_or_notional_above_exchange_maximum")
    return {**order, "quantity": quantity, "price": price, "notional": notional}
```

Recheck the effective risk policy after rounding; reject rather than silently widening risk.

- [ ] **Step 6: Verify accounting and equity invariants**

```bash
python -m pytest tests/test_canonical_trade_accounting.py tests/test_paper_trading_persistence.py tests/test_stage6_paper_trading_risk.py tests/test_adaptive_risk_phase19.py tests/test_manual_paper_trading.py -v
```

Expected: PASS; balances, reserved assets, equity, fills, and one final result reconcile exactly.

---

### Task 7: Make events durable and separate snapshots from actionable history

**Files:**
- Create: `core/durable_events.py`
- Modify: `core/event_bus.py`, `core/disaster_recovery.py`, `core/orchestrator.py:1088-1143`, `database/models.py`, `database/repositories.py`, `src_tauri/backend/realtime_intelligence.py`
- Test: create `tests/test_durable_event_delivery.py`; extend `tests/test_event_bus.py`, `tests/test_realtime_intelligence.py`, `tests/test_observability.py`

**Interfaces:**
- Consumes: domain event and transaction session.
- Produces: `enqueue_event(session, event: DomainEvent) -> OutboxRecord`; `claim_pending_events(limit: int) -> list[OutboxRecord]`; `mark_delivered(event_id: str, consumer: str) -> None`; `replay_events(consumer: str, after_sequence: int = 0) -> ReplayResult`.

- [ ] **Step 1: Add failing durability tests**

```python
async def test_event_is_not_lost_when_queue_is_full(event_bus, repo):
    for index in range(10_000):
        await event_bus.publish(DomainEvent(f"test.{index}", {"index": index}))
    assert repo.count_undelivered_events() > 0
    replayed = await replay_events("test-consumer")
    assert replayed.delivered == replayed.pending

async def test_snapshots_do_not_crowd_decision_history(repo):
    for index in range(1_000):
        repo.save_market_snapshot_event(index)
    repo.save_autonomous_decision({"decision_id": "d1"})
    assert repo.get_autonomous_decisions(limit=10)[0]["decision_id"] == "d1"
```

Run: `python -m pytest tests/test_durable_event_delivery.py -v`
Expected: FAIL because queue overflow drops events and decision history is reconstructed from capped mixed system events.

- [ ] **Step 2: Implement transactional outbox/inbox tables**

```python
class EventOutboxModel(Base):
    __tablename__ = "event_outbox"
    __table_args__ = (UniqueConstraint("event_id", name="uq_event_outbox_event_id"),)
    sequence = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(64), nullable=False)
    event_type = Column(String(64), nullable=False)
    payload = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    delivered_at = Column(DateTime(timezone=True), nullable=True)

class EventInboxModel(Base):
    __tablename__ = "event_inbox"
    __table_args__ = (UniqueConstraint("consumer", "event_id", name="uq_event_inbox_consumer_event"),)
```

Persist the outbox row in the same database transaction as the domain mutation. In-memory queues may dispatch quickly, but persistence failure must fail the operation visibly.

- [ ] **Step 3: Replace drop-on-overflow behavior**

When the queue is full, leave the durable event pending and schedule replay; do not increment a silent dropped counter as success. Consumers acknowledge only after successful handling. Replay is idempotent through inbox uniqueness.

- [ ] **Step 4: Store snapshots separately**

Persist `MARKET_SNAPSHOT` in a bounded snapshot store or dedicated table with retention. Keep actionable events and autonomous decisions in first-class tables. Do not delete actionable history to make room for snapshots.

- [ ] **Step 5: Persist realtime monitoring state**

Persist task owner, state, started/finished timestamps, generation, result, and error. Publish completion/failure events so terminal and desktop clients refresh without relying on process-local flags.

- [ ] **Step 6: Verify replay and monitoring recovery**

```bash
python -m pytest tests/test_durable_event_delivery.py tests/test_event_bus.py tests/test_realtime_intelligence.py tests/test_observability.py -v
```

Expected: PASS; no durable event loss; duplicate consumer delivery is harmless; snapshots do not displace decisions.

---

### Task 8: Implement coherent backup/restore, notification delivery, and recovery workflows

**Files:**
- Create: `core/recovery_contracts.py`
- Modify: `core/disaster_recovery.py`, `database/connection.py`, `database/repositories.py`, `src_tauri/backend/api/routes/backup.py`, `schemas.py`, `notifications/telegram_client.py`, `src_tauri/backend/realtime_intelligence.py`
- Test: create `tests/test_coherent_restore.py`; extend `tests/test_disaster_recovery_phase21.py`, `tests/test_security_recovery_hardening.py`, `tests/test_backup_api.py`, `tests/test_phase7_dashboard_telegram.py`

**Interfaces:**
- Consumes: quiesced runtime state, database, settings, daily-equity state, model manifest.
- Produces: `create_backup_bundle(destination: Path) -> BackupBundleManifest`; `validate_backup_bundle(path: Path) -> BackupBundleManifest`; `restore_backup_bundle(path: Path, expected_manifest: BackupBundleManifest) -> RuntimeReconstructionResult`; `mark_notification_delivered(notification_id: str) -> None`.

- [ ] **Step 1: Add failing interrupted-restore and Telegram tests**

```python
def test_restore_failure_preserves_current_database(tmp_path, monkeypatch):
    original = current_db.read_bytes()
    monkeypatch.setattr(Path, "replace", fail_second_replace)
    with pytest.raises(RestoreFailed):
        restore_backup_bundle(bundle, expected_manifest)
    assert current_db.read_bytes() == original

def test_failed_telegram_delivery_is_not_deduplicated(monkeypatch):
    monkeypatch.setattr(telegram, "send", raise_timeout)
    telegram.send_once("same-message")
    with pytest.raises(TimeoutError):
        telegram.send_once("same-message")
```

Run: `python -m pytest tests/test_coherent_restore.py tests/test_phase7_dashboard_telegram.py -v`
Expected: FAIL because restore can delete WAL/SHM before activation and dedup is recorded before delivery.

- [ ] **Step 2: Define a versioned bundle**

```text
backup.zip
  manifest.json
  database.sqlite3
  runtime-settings.json
  daily-equity.json
  model-manifest.json
  runtime-state.json
```

Hash every member and verify hashes, schema version, application version, and SQLite integrity before staging. Reject unknown or missing members.

- [ ] **Step 3: Make restore staged and failure-safe**

1. Set the application to maintenance mode and stop autonomous mutations.
2. Wait for active transactions and checkpoint SQLite successfully; failure aborts restore.
3. Validate the bundle and extract to a unique staging directory.
4. Copy current database/WAL/SHM to a rollback directory.
5. Activate staged files with tracked replacements.
6. Reopen the database, rebuild simulator balances/positions/reservations, daily equity, settings consumers, monitoring state, and predictor identity.
7. Run integrity and reconciliation checks.
8. Delete staging only; retain rollback until reconciliation succeeds, then archive it according to policy.

Never delete WAL/SHM before a successful checkpoint. A failed checkpoint is a hard restore blocker.

- [ ] **Step 4: Add an authenticated restore endpoint**

`POST /api/backup/restore` accepts a validated bundle reference and expected manifest hash. It runs blocking backup work in a worker thread and returns explicit `RESTORING`, `RESTORED`, or `RESTORE_FAILED` states.

- [ ] **Step 5: Make Telegram dedup delivery-aware**

```python
def send_once(self, text: str) -> None:
    digest = self._make_hash(text)
    if self._delivered_hashes.get(digest, 0) >= time.time() - self._dedup_ttl_seconds:
        return
    response = self._send_with_retry(text)
    self._delivered_hashes[digest] = time.time()
    self.repo.mark_notification_delivered(response.notification_id)
```

Persist delivered state after a confirmed successful response. Failed delivery remains retryable.

- [ ] **Step 6: Verify interruption and reconstruction**

```bash
python -m pytest tests/test_coherent_restore.py tests/test_disaster_recovery_phase21.py tests/test_security_recovery_hardening.py tests/test_backup_api.py tests/test_phase7_dashboard_telegram.py -v
```

Expected: PASS for checkpoint failure, checksum failure, interrupted activation, post-activation reconstruction failure, successful restart, and duplicate Telegram retry.

---

### Task 9: Align features, labels, timestamps, and isolate River

**Files:**
- Create: `learning/feature_contract.py`
- Modify: `intelligence/feature_engine.py`, `learning/dataset_builder.py`, `learning/live_service.py:181-221,581-701`, `learning/predictor.py:73-86`, `learning/outcome_labeler.py`, `learning/trainer.py`, `learning/walkforward_validator.py`
- Test: create `tests/test_feature_contract.py`; extend `tests/test_dataset_builder_alignment.py`, `tests/test_walkforward_validation.py`, `tests/test_outcome_labeler_direction.py`, `tests/test_learning_orchestrator_promotion.py`

**Interfaces:**
- Consumes: OHLC mapping for `15m`, `1h`, `4h`, `1d`, closed candles only.
- Produces: `FEATURE_SCHEMA_VERSION = "1"`; `validate_feature_input(symbol, market, ohlc, now_ms) -> FeatureInputAssessment`; `feature_snapshot_sha256(features: np.ndarray, schema_version: str) -> str`; `purge_training_rows(timestamps, label_end_timestamps, test_start_ms) -> np.ndarray`.

- [ ] **Step 1: Add failing feature-completeness and River tests**

```python
def test_missing_15m_block_is_not_zero_padded():
    assessment = validate_feature_input("BTCUSDT", "SPOT", {"1h": ohlc(50), "4h": ohlc(50), "1d": ohlc(50)}, now)
    assert assessment.accepted is False
    assert "15m" in assessment.missing_timeframes

def test_inactive_river_cannot_influence_predictor(monkeypatch):
    predictor.river_model = object_with_probabilities()
    result = predictor.predict(valid_features)
    assert result["model_sources"] == ["rf", "xgb"]
```

Run: `python -m pytest tests/test_feature_contract.py tests/test_dataset_builder_alignment.py -v`
Expected: FAIL because FeatureEngine pads missing blocks with zero and Predictor includes any non-None River model.

- [ ] **Step 2: Define a strict versioned feature input contract**

```python
@dataclass(frozen=True)
class FeatureInputAssessment:
    accepted: bool
    schema_version: str
    missing_timeframes: tuple[str, ...]
    short_timeframes: tuple[str, ...]
    stale_timeframes: tuple[str, ...]
    reason: str
```

```python
# learning/feature_contract.py
import hashlib
import numpy as np

def feature_snapshot_sha256(features: np.ndarray, schema_version: str) -> str:
    array = np.ascontiguousarray(features, dtype="<f4")
    digest = hashlib.sha256()
    digest.update(schema_version.encode("ascii"))
    digest.update(repr(array.shape).encode("ascii"))
    digest.update(array.tobytes())
    return digest.hexdigest()
```

Require at least 50 closed candles for each of `15m`, `1h`, `4h`, `1d`; require chronological order, finite values, and the shared freshness assessment. Reject missing blocks instead of fabricating zeros.

- [ ] **Step 3: Use identical temporal semantics in bootstrap, dataset builder, and live inference**

Bootstrap features use candles through `index`; the label uses the completed next candle and its close time; metadata timestamps use label completion. Historical reconstruction uses `close_time <= decision_timestamp_ms`. Live inference uses only candles closed by `now_ms`.

- [ ] **Step 4: Correct the dataset minimum block size**

```diff
-if len(candles) >= 20:  # Minimum for indicators
+if len(candles) >= 50:  # Feature schema requires 50 closed candles
```

Apply the same 50-candle requirement to all four timeframe blocks.

- [ ] **Step 5: Purge by label completion time, not only row count**

```python
def purge_training_rows(timestamps, label_end_timestamps, test_start_ms):
    timestamps = np.asarray(timestamps)
    label_end_timestamps = np.asarray(label_end_timestamps)
    return np.flatnonzero(label_end_timestamps < test_start_ms)
```

Retain the existing row gap as an additional safeguard, but elapsed-time label overlap is authoritative. Add multi-symbol same-timestamp tests.

- [ ] **Step 6: Isolate River challengers**

Only models listed as active ensemble members in the validated manifest may participate in `Predictor.predict`. River remains a registered inactive candidate and cannot be assigned directly to `predictor.river_model` by the online learner.

- [ ] **Step 7: Verify alignment and isolation**

```bash
python -m pytest tests/test_feature_contract.py tests/test_dataset_builder_alignment.py tests/test_walkforward_validation.py tests/test_outcome_labeler_direction.py tests/test_learning_orchestrator_promotion.py -v
```

Expected: PASS; no zero-padded missing block, no same-timestamp leakage, no inactive River inference.

---

### Task 10: Unify model promotion state and implement atomic activation/rollback

**Files:**
- Create: `learning/model_artifacts.py`
- Modify: `learning/trainer.py`, `learning/model_lifecycle.py`, `learning/predictor.py`, `learning/live_service.py`, `database/models.py`, `database/repositories.py:443-498`
- Test: create `tests/test_model_artifact_governance.py`; extend `tests/test_promotion_activation_gate.py`, `tests/test_model_manager_phase17.py`, `tests/test_stage8_ml_lifecycle.py`, `tests/test_learning_orchestrator_promotion.py`

**Interfaces:**
- Consumes: trained RF/XGB artifacts, scaler, validation evidence, dataset snapshot hash, prior manifest.
- Produces: `sha256_file(path: Path) -> str`; `stage_model_bundle(candidate: CandidateBundle, previous_manifest: ModelManifest | None) -> StagedModelBundle`; `reload_predictor(manifest: ModelManifest) -> str`; `activate_staged_bundle(staged: StagedModelBundle) -> ModelActivationResult`; `rollback_to_manifest(manifest: ModelManifest) -> ModelActivationResult`; `load_active_manifest(model_dir: Path) -> ModelManifest`; repository `get_active_champion() -> list[ModelRegistryModel]`, `get_active_model_version() -> str | None`, and `promote_models(versions: list[str]) -> bool`.

- [ ] **Step 1: Add failing first-champion and rollback tests**

```python
def test_first_champion_does_not_require_incumbent(repo, passing_evidence):
    for model_type in ("random_forest", "xgboost"):
        repo.save_model_registry({
            "version": f"{model_type}-v1",
            "bundle_version": "v1",
            "model_type": model_type,
            "metrics": "{}",
            "file_path": f"/models/{model_type}-v1",
            "status": "VALIDATED",
            "is_active": False,
            "is_champion": False,
            "evaluation_data": json.dumps({"promotion_gate": passing_evidence}),
        })
    assert repo.promote_models(["random_forest-v1", "xgboost-v1"]) is True
    assert len(repo.get_active_champion()) == 2
    assert repo.get_active_model_version() is None

def test_activation_failure_restores_exact_previous_manifest(tmp_path, monkeypatch):
    def reload_or_fail(manifest):
        if manifest.model_version == "v2":
            raise ActivationFailed("reload_failed")
        return manifest.model_version

    monkeypatch.setattr("learning.model_artifacts.reload_predictor", reload_or_fail)
    previous = stage_model_bundle(write_candidate(tmp_path, "v1"), None)
    assert activate_staged_bundle(previous).activated is True
    previous_manifest = load_active_manifest(tmp_path)
    candidate = stage_model_bundle(write_candidate(tmp_path, "v2"), previous_manifest)
    with pytest.raises(ActivationFailed):
        activate_staged_bundle(candidate)
    assert load_active_manifest(tmp_path) == previous_manifest


def write_candidate(tmp_path, version):
    paths = {}
    for kind, suffix in (("rf", ".pkl"), ("xgb", ".json"), ("scaler", ".pkl")):
        path = tmp_path / f"{kind}_{version}{suffix}"
        path.write_bytes(f"{kind}-{version}".encode("ascii"))
        paths[f"{kind}_path"] = path
    validation_path = tmp_path / f"validation_{version}.json"
    validation_path.write_text('{"passes_all_gates": true}', encoding="utf-8")
    return CandidateBundle(
        version=version,
        validation_path=validation_path,
        training_snapshot_sha256="a" * 64,
        feature_schema_version=FEATURE_SCHEMA_VERSION,
        hyperparameters={},
        seed=42,
        **paths,
    )
```

Run: `python -m pytest tests/test_model_artifact_governance.py -v`
Expected: FAIL because repository first-champion evidence requires incumbent statuses and activation/rollback is not atomic.

- [ ] **Step 2: Define one state machine**

```text
CANDIDATE -> VALIDATED -> CHAMPION -> ACTIVE
     |            |           |
     +------------+-----------+-> REJECTED
ACTIVE -> ROLLED_BACK -> previous ACTIVE manifest
```

Allowed transitions are repository-enforced. `VALIDATED` requires complete evidence; `CHAMPION` requires gate passage; `ACTIVE` additionally requires artifact verification and predictor reload. Add a non-null `bundle_version` column to `ModelRegistryModel`; migrate legacy rows to their existing version only when the corresponding complete bundle can be verified, otherwise keep them inactive.

```python
# database/repositories.py
def get_active_champion(self) -> list[ModelRegistryModel]:
    return [
        item for item in self.get_model_registry()
        if item.is_active and item.is_champion and item.status in {"CHAMPION", "ACTIVE"}
    ]


def get_active_model_version(self) -> str | None:
    active = [item for item in self.get_active_champion() if item.status == "ACTIVE"]
    bundles = {item.bundle_version for item in active}
    families = {item.model_type for item in active}
    if len(bundles) != 1 or families != {"random_forest", "xgboost"}:
        return None
    return next(iter(bundles))
```

`promote_models` sets both rows to `CHAMPION` in one transaction; `activate_staged_bundle` changes that exact bundle to `ACTIVE` only after manifest publication and predictor verification. A partial family or mixed bundle is never reported as active.

- [ ] **Step 3: Fix first-champion evidence semantics**

```python
incumbent_ok = not champions or all(
    champion.get("status") == "ok" for champion in champions.values()
)
first_champion_ok = not repo.get_active_champion() and candidate.get("first_champion_evidence", {}).get("status") == "ok"
if not (incumbent_ok or first_champion_ok):
    return False
```

Absolute gates remain unchanged. Later champions still require complete incumbent comparison evidence.

- [ ] **Step 4: Stage and hash the complete artifact set**

```python
# learning/model_artifacts.py
import hashlib

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
```

```python
manifest = ModelManifest(
    schema_version=1,
    model_version=candidate.version,
    status="VALIDATED",
    feature_schema_version=FEATURE_SCHEMA_VERSION,
    artifact_sha256={
        "rf": sha256_file(candidate.rf_path),
        "xgb": sha256_file(candidate.xgb_path),
        "scaler": sha256_file(candidate.scaler_path),
    },
    artifact_paths={"rf": candidate.rf_path.name, "xgb": candidate.xgb_path.name, "scaler": candidate.scaler_path.name},
    training_snapshot_sha256=candidate.training_snapshot_sha256,
    validation_evidence_sha256=sha256_file(candidate.validation_path),
    required_timeframes=("15m", "1h", "4h", "1d"),
    created_at=datetime.now(timezone.utc).isoformat(),
    previous_model_version=previous.model_version if previous else None,
)
```

Write successful validation evidence to disk as well as SQLite. Include feature names/order, data snapshot identity, hyperparameters, seed, library versions, and gate results.

- [ ] **Step 5: Activate through a recovery journal**

1. Verify staged hashes and complete evidence.
2. Write `activation.journal` containing previous and candidate manifest hashes.
3. Atomically publish `active-model.json`.
4. Reload the predictor from the manifest, never from newest-file mtime.
5. Verify loaded artifact hashes, feature schema, and model version.
6. Update registry status in one transaction.
7. Mark the journal committed.

Any failure restores the exact previous pointer, artifacts, registry state, and predictor. Startup detects an incomplete journal and completes rollback before serving predictions.

- [ ] **Step 6: Verify activation and rollback**

```bash
python -m pytest tests/test_model_artifact_governance.py tests/test_promotion_activation_gate.py tests/test_model_manager_phase17.py tests/test_stage8_ml_lifecycle.py tests/test_learning_orchestrator_promotion.py -v
```

Expected: PASS for first champion, failed incumbent comparison, corrupt artifact, reload failure, registry failure, interrupted activation, and exact rollback.

---

### Task 11: Make research causal and deploy strategy evolution safely

**Files:**
- Modify: `learning/backtest_engine.py:231-340`, `learning/strategy_lab.py`, `learning/strategy_evolution.py`, `src_tauri/backend/api/routes/research.py`, `evolution.py`, `schemas.py`
- Test: create `tests/test_backtest_causality.py`; extend `tests/test_backtest_phase16.py`, `tests/test_strategy_lab_stage7.py`, `tests/test_strategy_comparison.py`, `tests/test_strategy_evolution_phase18.py`, `tests/test_controlled_evolution_stage10.py`

**Interfaces:**
- Consumes: historical closed candles, strategy parameters, cost model, risk policy.
- Produces: `run_causal_backtest(candles, strategy, config) -> BacktestResult`; `compare_strategies(request: StrategyComparisonRequest) -> StrategyComparisonResult`; `deploy_experiment(experiment_id: str, evidence: dict) -> DeploymentResult`.

- [ ] **Step 1: Add failing causality and deployment tests**

```python
def test_forming_candle_cannot_affect_same_bar_decision():
    result = run_causal_backtest(candles, strategy, config)
    mutated = deepcopy(candles)
    mutated[10]["close"] = 999999
    changed = run_causal_backtest(mutated, strategy, config)
    assert result.trades[:10] == changed.trades[:10]

def test_evolution_parameters_are_injected_into_backtest(monkeypatch):
    captured = {}
    monkeypatch.setattr(backtester, "run_backtest", lambda config: captured.update(config=strategy_parameter_snapshot(config)) or result)
    evolution.run_experiment("exp-1")
    assert captured["config"]["fast_period"] == 12
```

Run: `python -m pytest tests/test_backtest_causality.py tests/test_strategy_evolution_phase18.py -v`
Expected: FAIL because legacy backtest admits forming candles and evolution does not inject changed parameters.

- [ ] **Step 2: Quarantine or repair the legacy engine**

Remove its use as validated performance evidence. Repair the loop so exits are processed before skip conditions, signal history uses `close_time <= decision_time`, and fills use the next bar's executable open with spread/slippage/fees. If full repair cannot be completed safely, raise `LegacyBacktestUnavailable` in production APIs and retain only explicitly research-only fixtures.

- [ ] **Step 3: Preserve and harden Strategy Lab**

Retain completed-bar signal evaluation and next-bar-open fills. Add explicit cost/timeframe/unit metadata, bounded historical loading, server-side comparison limits, mark-to-market equity, and final end-of-test close at the executable exit price rather than entry price.

- [ ] **Step 4: Compute historical regimes causally**

Replace live trend-analyzer calls with a historical regime function evaluated only on candles available at the decision timestamp. Persist regime metadata with each trade.

- [ ] **Step 5: Deploy approved evolution parameters durably**

```python
def deploy_experiment(experiment_id, evidence):
    experiment = repo.get_experiment(experiment_id)
    if not evidence.get("passes_gate") or not evidence.get("shadow_window_complete"):
        raise EvolutionGateFailed("experiment_not_eligible")
    deployment = repo.create_deployment(experiment.parameter_changes, evidence)
    runtime_settings.update_runtime_settings(lambda value: setattr(value.evolution, "active_parameters", experiment.parameter_changes))
    event_bus.publish(DomainEvent("evolution.deployed", {"experiment_id": experiment_id, "deployment_id": deployment.id}))
    return deployment
```

Promotion requires the same causal backtest and simulator evidence used in validation. In-memory baseline mutation alone is not deployment.

- [ ] **Step 6: Verify research contracts**

```bash
python -m pytest tests/test_backtest_causality.py tests/test_backtest_phase16.py tests/test_strategy_lab_stage7.py tests/test_strategy_comparison.py tests/test_strategy_evolution_phase18.py tests/test_controlled_evolution_stage10.py -v
```

Expected: PASS; no same-bar fill, no skipped exit, no live-regime leakage, no undeployed experiment.

---

### Task 12: Run corrected model validation and bootstrap the first champion

**Files:**
- Modify: `learning/trainer.py`, `learning/confidence_gate.py`, `learning/walkforward_validator.py`, `learning/live_service.py`
- Create: `scripts/run_model_validation.py`
- Create: `models/validation/<version>/` outputs in the isolated runtime only, never as committed release inputs.
- Test: extend `tests/test_confidence_gate_costs.py`, `tests/test_walkforward_validation.py`, `tests/test_promotion_activation_gate.py`

**Interfaces:**
- Consumes: aligned dataset from Task 9, causal cost/regime metadata, unchanged hard gates.
- Produces: `LiveLearningService.bootstrap_once() -> dict[str, Any]`; immutable validation bundle containing dataset hash, feature schema, fold metrics, OOF predictions, calibration, economic metrics, regime/symbol coverage, comparison evidence, and artifact hashes.

- [ ] **Step 1: Freeze the gate configuration**

Record the exact current thresholds before experiments:

```text
min_samples = WALK_FORWARD_MIN_SAMPLES
min_folds = 3
min_mean_accuracy = MIN_VALIDATION_ACCURACY
min_mean_f1 = MIN_VALIDATION_F1
max_fold_degradation = 0.12
min_net_expectancy = 0.0001
max_drawdown_pct = 10.0
min_calibration_score = 0.68
min_stability_score = 0.60
min_positive_net_folds = 2
min_regime_coverage = 2
min_regime_samples = 30
min_improvement_over_champion = 0.02
min_net_expectancy_improvement = 0.0001
futures_funding_rate_per_8h = 0.0001
```

Do not change these values to make a candidate pass.

- [ ] **Step 2: Execute the experiment matrix**

| Experiment | Change | Required evidence | Stop condition |
|---|---|---|---|
| E0 baseline replay | Existing dataset with corrected timestamps/features | Reproduce prior metrics and explain deltas | Unexplained metric movement or leakage |
| E1 data correction | 50-candle complete blocks, closed candles, aligned label ends | Sample counts, missing/short/stale rejection counts | Incomplete features or unresolved timestamp overlap |
| E2 cost realism | Current fee/slippage/funding contract | Net expectancy and drawdown after costs | Negative net expectancy |
| E3 RF tuning | Bounded depth/leaf/class-weight grid | Fold, regime, symbol stability | Any unchanged hard gate fails |
| E4 XGB tuning | Bounded depth/learning-rate/regularization grid | Fold, calibration, economic stability | Any unchanged hard gate fails |
| E5 calibration | Fit calibrator on training-only data; evaluate OOF | Calibration score and reliability data | Calibration below 0.68 |
| E6 first-champion bundle | Best passing RF/XGB pair and scaler | Complete absolute gates and artifact hashes | Missing evidence or repository rejection |

Run experiments sequentially and preserve every failed bundle. Do not select a model using the final holdout repeatedly.

- [ ] **Step 3: Require chronological separation and purged folds**

Use label completion timestamps for purging. Every training label must end before its test fold starts. Test folds must remain chronological, and all symbols at a timestamp are handled consistently.

- [ ] **Step 4: Produce a complete immutable validation bundle**

```json
{
  "schema_version": 1,
  "dataset_sha256": "...",
  "feature_schema_version": "1",
  "seed": 42,
  "folds": [],
  "out_of_fold": [],
  "calibration": {},
  "economic": {},
  "regimes": {},
  "symbols": {},
  "thresholds": {},
  "artifact_sha256": {},
  "passes_all_gates": true
}
```

- [ ] **Step 5: Activate only a passing first champion**

```bash
python -m pytest tests/test_confidence_gate_costs.py tests/test_walkforward_validation.py tests/test_promotion_activation_gate.py tests/test_model_artifact_governance.py -v
```

Add an `asyncio.Lock` named `_bootstrap_lock` to `LiveLearningService.__init__` and a public `bootstrap_once()` wrapper around the existing `_bootstrap()` path. The wrapper resets prior-cycle status, runs exactly one bootstrap, and requires both a passing current-run gate and a complete active RF/XGB bundle:

```python
# learning/live_service.py
async def bootstrap_once(self) -> dict[str, Any]:
    async with self._bootstrap_lock:
        self.last_training_result = None
        self.state = "bootstrapping"
        self.last_cycle_status = "running"
        try:
            await self._bootstrap()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("Manual model bootstrap failed")
            self.state = "error"
            self.last_training_result = {"status": "error", "reason": str(exc)}
        result = self.last_training_result or {
            "status": "validation_failed",
            "reason": self.last_cycle_status,
        }
        validation = result.get("validation") or {}
        gate = (validation.get("promotion_gate") or {}).get("passes") is True
        active = self.repo.get_active_model_version()
        passes = result.get("status") == "trained" and gate and active is not None
        return {
            **result,
            "state": self.state,
            "active_model_version": active,
            "passes_all_gates": passes,
        }
```

Create a CLI that performs public discovery, runs one bootstrap, prints the validation summary, and exits nonzero unless that validated bundle is active:

```python
# scripts/run_model_validation.py
import asyncio
import json
from config import DATABASE_URL
from core.orchestrator import Orchestrator
from database.connection import Database

async def main() -> int:
    db = Database(DATABASE_URL)
    db.init_db()
    orchestrator = Orchestrator(db)
    try:
        await orchestrator._discovery.discover_all()
        result = await orchestrator.learning_service.bootstrap_once()
        print(json.dumps(result, indent=2, default=str))
        return 0 if result.get("passes_all_gates") is True else 2
    finally:
        await orchestrator.spot_client.close()
        await orchestrator.futures_client.close()
        db.engine.dispose()

if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
```

Run: `python scripts/run_model_validation.py`
Expected: `passes_all_gates: true`, repository promotion succeeds, manifest is active, predictor reload verifies hashes, and no River candidate is in the ensemble. Exit code 2 is a blocker, not a reason to weaken gates.

- [ ] **Step 6: Hard stop on failure**

If any gate fails, write a blocker report containing the exact metric, threshold, fold/regime/symbol, sample count, likely cause, and next experiment. Do not activate a model, enable autonomous entries, weaken thresholds, or proceed to release acceptance.

---

### Task 13: Implement ML-generated autonomous decisions with complete provenance

**Files:**
- Create: `learning/autonomous_decision.py`
- Modify: `core/orchestrator.py:481-842`, `database/models.py`, `database/repositories.py`, `learning/predictor.py`, `learning/live_service.py`, `src_tauri/backend/api/routes/autonomous.py`
- Test: create `tests/test_autonomous_decision_provenance.py`; extend `tests/test_scanning_learning_integration.py`, `tests/test_decision_engine.py`, `tests/test_promotion_activation_gate.py`

**Interfaces:**
- Consumes: active `ModelManifest`, validated features, strategy context, market assessment, effective policy.
- Produces: `build_decision_identity(context: DecisionContext, prediction: dict[str, Any]) -> DecisionIdentity`; `build_autonomous_decision(context: DecisionContext) -> AutonomousDecision`; `record_autonomous_decision(decision: AutonomousDecision) -> AutonomousDecision`; `record_rejected_decision(context: DecisionContext, reason: str) -> DecisionIdentity`; `decision_history(limit: int) -> list[AutonomousDecision]`.

- [ ] **Step 1: Add failing provenance and ML-decision tests**

```python
from dataclasses import replace

def test_decision_records_exact_model_and_feature_identity(context):
    decision = build_autonomous_decision(context)
    assert decision.identity.model_version == context.manifest.model_version
    assert decision.identity.artifact_sha256 == context.manifest.artifact_sha256
    assert decision.identity.feature_snapshot_sha256 == feature_snapshot_sha256(context.features, "1")
    assert decision.reasoning_evidence["probabilities"] == decision.probabilities

def test_unvalidated_model_cannot_generate_decision(context):
    invalid = replace(context, manifest=replace(context.manifest, status="VALIDATED"))
    with pytest.raises(ModelNotActive):
        build_autonomous_decision(invalid)
```

Run: `python -m pytest tests/test_autonomous_decision_provenance.py -v`
Expected: FAIL because current signals are strategy-driven with an ML agreement gate and decision evidence lacks exact hashes/schema/snapshot identity.

- [ ] **Step 2: Generate the primary trade direction from the active ML prediction**

```python
# learning/autonomous_decision.py
def build_decision_identity(context: DecisionContext, prediction: dict[str, Any]) -> DecisionIdentity:
    if (
        prediction.get("model_version") != context.manifest.model_version
        or prediction.get("artifact_sha256") != context.manifest.artifact_sha256
    ):
        raise ModelNotActive("prediction_manifest_mismatch")
    snapshot_hash = feature_snapshot_sha256(context.features, context.manifest.feature_schema_version)
    return make_decision_identity(
        signal_id=context.signal_id,
        model_version=context.manifest.model_version,
        artifact_sha256=context.manifest.artifact_sha256,
        feature_schema_version=context.manifest.feature_schema_version,
        feature_snapshot_sha256=snapshot_hash,
        decision_epoch=context.decision_epoch,
    )


def build_autonomous_decision(context):
    assert_autonomous_mutation_allowed(context.control_state)
    if context.manifest.status != "ACTIVE":
        raise ModelNotActive(context.manifest.status)
    assessment = assess_market_data("ENTRY", context.symbol, context.market, context.candles, context.now_ms, context.manifest.required_timeframes)
    if not assessment.accepted:
        raise MarketDataRejected(assessment.reason)
    prediction = context.predictor.predict(context.features)
    direction = prediction["predicted_class"]
    if direction == "FLAT" or prediction["confidence"] < context.calibrated_min_confidence:
        raise DecisionRejected("model_direction_or_confidence")
    if context.strategy_direction not in (None, direction):
        raise DecisionRejected("strategy_model_disagreement")
    policy = compute_effective_policy(context.static_limits, context.adaptive_limits, context.administrator_limits, context.policy_version)
    risk_decision = validate_portfolio_mutation(context.portfolio, context.proposed_change, policy, context.equity_baseline)
    if not risk_decision.accepted:
        raise RiskLimitExceeded(risk_decision.reason)
    identity = build_decision_identity(context, prediction)
    reasoning_evidence = {
        "probabilities": prediction,
        "predicted_class": direction,
        "calibrated_confidence": prediction["confidence"],
        "calibration_version": context.calibration_version,
        "strategy": context.strategy_name,
        "strategy_direction": context.strategy_direction,
        "regime": context.regime,
        "feature_summary": context.feature_summary,
        "feature_schema_version": identity.feature_schema_version,
        "feature_snapshot_sha256": identity.feature_snapshot_sha256,
        "market_data_assessment": assessment.model_dump(mode="json"),
        "risk_policy": policy.model_dump(mode="json"),
        "risk_decision": risk_decision.model_dump(mode="json"),
    }
    return AutonomousDecision(
        identity=identity,
        direction=direction,
        probabilities=prediction,
        reasoning_evidence=reasoning_evidence,
        market_assessment=assessment,
        risk_policy=policy,
        risk_decision=risk_decision,
        status="PROPOSED",
    )
```

The strategy may veto or provide context, but it cannot replace the ML prediction as the autonomous trade direction. `FLAT` creates no order. Every rejection is durably recorded with its reason.

- [ ] **Step 3: Persist decisions and rejections before order claim**

```python
def record_rejected_decision(context: DecisionContext, reason: str) -> DecisionIdentity:
    identity = make_decision_identity(
        signal_id=context.signal_id,
        model_version=context.manifest.model_version,
        artifact_sha256=context.manifest.artifact_sha256,
        feature_schema_version=context.manifest.feature_schema_version,
        feature_snapshot_sha256=feature_snapshot_sha256(context.features, context.manifest.feature_schema_version),
        decision_epoch=context.decision_epoch,
    )
    claim = context.repo.claim_decision(identity, {
        "status": "REJECTED",
        "reason": reason,
        "symbol": context.symbol,
        "market": context.market,
    })
    if not claim.duplicate and claim.original_result is not None:
        raise RuntimeError("new decision claim unexpectedly returned a prior result")
    return identity
```

Add `repo: Repository` to `DecisionContext`. The orchestrator catches `AutonomousStopped`, `MarketDataRejected`, `DecisionRejected`, `RiskLimitExceeded`, and `ModelNotActive`, records the rejection through this function, and never creates an order. Write accepted decisions and their model/feature/risk evidence in the same transaction as the order claim. If persistence fails, execution fails visibly; do not log and continue.

- [ ] **Step 4: Link the complete lifecycle**

Populate `order_id`, `position_id`, fill IDs, final trade result, and outcome label as each stage completes. Decision history reads the first-class decision table, not capped mixed system events.

- [ ] **Step 5: Record reasoning evidence**

```python
from dataclasses import asdict

payload = asdict(decision)
assert payload["identity"]["model_version"] == context.manifest.model_version
assert payload["identity"]["artifact_sha256"] == context.manifest.artifact_sha256
assert payload["reasoning_evidence"]["feature_snapshot_sha256"] == payload["identity"]["feature_snapshot_sha256"]
assert payload["reasoning_evidence"]["market_data_assessment"]["accepted"] is True
assert payload["reasoning_evidence"]["risk_decision"]["accepted"] is True
```

Persist this complete payload in the decision row before creating the order claim. Rejections use the same identity and store the precise failure reason without an order or position.

- [ ] **Step 6: Verify provenance**

```bash
python -m pytest tests/test_autonomous_decision_provenance.py tests/test_scanning_learning_integration.py tests/test_decision_engine.py tests/test_promotion_activation_gate.py -v
```

Expected: PASS; no active-model bypass, no missing provenance, no strategy-only autonomous direction.

---

### Task 14: Prove the full autonomous lifecycle, restart, pause, and emergency stop

**Files:**
- Create: `tests/test_desktop_autonomous_beta.py`
- Modify: `core/orchestrator.py`, `paper_trading/simulator.py`, `core/autonomous_controls.py`, `database/repositories.py`
- Test: `tests/test_desktop_autonomous_beta.py`

**Interfaces:**
- Consumes: Tasks 3–13 contracts and deterministic market/model fixtures.
- Produces: `AutonomousLifecycleHarness` with `step()`, `restart()`, `pause()`, `resume()`, `emergency_stop()`, and `snapshot()`.

- [ ] **Step 1: Build deterministic fixtures**

Use a validated fake active model manifest with known probabilities, closed candles for all required timeframes, fixed fee/slippage/funding/filter settings, a temporary SQLite database, and an injected clock. Do not use network data in lifecycle tests.

- [ ] **Step 2: Write the golden-path failing test**

```python
async def test_complete_autonomous_lifecycle(harness):
    initial = harness.snapshot()
    harness.step()  # analyze -> predict -> decide -> claim -> fill -> position
    opened = harness.snapshot()
    assert len(opened.positions) == 1
    assert opened.decisions[-1].model_version == harness.manifest.model_version
    assert opened.orders[0].decision_id == opened.decisions[-1].decision_id
    harness.advance_to_stop()
    harness.step()
    stopped = harness.snapshot()
    assert stopped.positions == []
    assert len(stopped.final_trade_results) == 1
    assert stopped.equity == initial.equity + stopped.realized_pnl
```

Run: `python -m pytest tests/test_desktop_autonomous_beta.py -v`
Expected: FAIL until all prior lifecycle tasks are integrated.

- [ ] **Step 3: Add the mandatory lifecycle matrix**

| Scenario | Expected result |
|---|---|
| Valid ML decision | One decision, one order, one position, exact provenance |
| Duplicate signal | Original IDs returned; no second order/position |
| Stale entry data | Rejected decision; no mutation |
| Missing timeframe | Rejected decision; no mutation |
| Unvalidated model | Entry blocked; readiness reason visible |
| Risk limit reached | No new position; rejection recorded |
| Leverage/position/exposure cap | Strictest effective cap enforced |
| Stop-loss | Fresh mark closes at simulated stop with costs |
| Take-profit | Fresh mark closes at simulated target with costs |
| Partial close then final close | Immutable fills; one final result |
| Daily loss boundary | New entries stop at configured limit |
| Pause | No new entries; existing management policy applies |
| Emergency stop | Immediate no-new-entry state; deterministic open-position behavior |
| Restart with `FILLING` order | Same claim recovered; no duplicate fill |
| Restart with open position | Position/reservations/equity reconstructed |
| Restart during activation journal | Exact rollback before predictions resume |
| Persistence failure | Execution fails visibly; no silent continuation |

- [ ] **Step 4: Reconcile every snapshot**

```python
def assert_reconciled(snapshot):
    assert snapshot.spot_equity == snapshot.spot_available + snapshot.spot_reserved + snapshot.spot_unrealized
    assert snapshot.futures_equity == snapshot.futures_available + snapshot.futures_margin + snapshot.futures_unrealized
    assert snapshot.total_equity == snapshot.spot_equity + snapshot.futures_equity
    assert len(snapshot.final_trade_results) == len({item.position_id for item in snapshot.final_trade_results})
    assert all(order.decision_id for order in snapshot.autonomous_orders)
```

- [ ] **Step 5: Run lifecycle and neighboring suites**

```bash
python -m pytest tests/test_desktop_autonomous_beta.py tests/test_durable_trading_lifecycle.py tests/test_canonical_trade_accounting.py tests/test_autonomous_controls.py tests/test_market_freshness_gate.py tests/test_model_artifact_governance.py -v
```

Expected: PASS for every matrix row. Any unresolved failure is a release blocker.

---

### Task 15: Harden backend API health, CORS, async boundaries, and restore contracts

**Files:**
- Modify: `src_tauri/backend/main.py:471-511`, `src_tauri/backend/api/routes/schemas.py:637`, `backup.py`, `positions.py`, `trades.py`, `settings.py`, `autonomous.py`
- Modify: `src_tauri/backend/bridge/orchestrator_bridge.py`
- Test: extend `tests/test_backend_api.py`, `tests/test_backup_api.py`, `tests/test_backend_error_handling.py`, `tests/test_desktop_settings.py`

**Interfaces:**
- Consumes: orchestrator component health, database check, durable event backlog, model status, market freshness.
- Produces: `GET /health` liveness; `GET /ready` readiness; `GET /api/system/status` degraded details; `POST /api/backup/restore`; typed mutation errors.

- [ ] **Step 1: Add failing CORS and health tests**

```python
def test_put_preflight_allowed(test_client):
    response = test_client.options("/api/settings", headers={"Origin": "tauri://localhost", "Access-Control-Request-Method": "PUT"})
    assert response.status_code == 200
    assert "PUT" in response.headers["access-control-allow-methods"]

def test_ready_reports_degraded_without_fresh_market_data(test_client):
    response = test_client.get("/ready")
    assert response.status_code == 503
    assert response.json()["reasons"] == ["fresh_market_data_unavailable"]
```

Run: `python -m pytest tests/test_backend_api.py tests/test_backup_api.py -v`
Expected: FAIL because PUT is omitted and readiness is conflated with liveness.

- [ ] **Step 2: Split liveness, readiness, and degraded status**

```python
@app.get("/health")
async def health_check():
    return {"status": "ok", "backend_ready": orchestrator is not None, ...}

@app.get("/ready")
async def readiness_check():
    reasons = orchestrator.get_readiness_reasons()
    if reasons:
        return JSONResponse(status_code=503, content={"ready": False, "reasons": reasons})
    return {"ready": True, "reasons": []}
```

Readiness includes database integrity/connectivity, orchestrator workers, required market data, durable-event backlog health, and autonomous-specific model/control conditions. Liveness must not report WebSocket readiness merely because a manager object is running.

- [ ] **Step 3: Add PUT to CORS and mutation preflight tests**

```python
allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
```

Test every mutation method and allowed header.

- [ ] **Step 4: Move blocking work off async loops**

Use `await asyncio.to_thread(...)` for SQLite file backup/restore, model load/train calls, large serialization, and filesystem scans. Keep short repository operations on the established async session path. Add a regression test that a blocked backup call does not block `/health`.

- [ ] **Step 5: Verify backend contracts**

```bash
python -m pytest tests/test_backend_api.py tests/test_backup_api.py tests/test_backend_error_handling.py tests/test_desktop_settings.py -v
```

Expected: PASS; explicit 409/422/503 errors; no silent null mutation; no event-loop blockage.

---

### Task 16: Stabilize desktop supervisor, restart generations, and frontend state

**Files:**
- Modify: `blackmarket-desktop/src-tauri/src/backend.rs:69-556`, `lib.rs`
- Modify: `blackmarket-desktop/src/services/backendClient.ts`, `websocket.ts`, `api.ts`, `frontendDiagnostics.ts`, `stores/marketStore.ts`, `screens/DashboardScreens.tsx`
- Test: Rust tests in `backend.rs`; `blackmarket-desktop/src/services/backendClient.test.ts`, `websocket.integration.test.ts`, `frontendDiagnostics.test.ts`, `marketData.test.ts`

**Interfaces:**
- Consumes: backend `/health`, `/ready`, local API token, app data directory.
- Produces: `BackendSupervisor` generation-aware `start`, `retry`, `status`, `shutdown`; typed `BackendError`; request-generation guards; `BackendRuntimeState`.

- [ ] **Step 1: Add failing Rust generation/supervision tests**

```rust
#[test]
fn stale_startup_generation_cannot_mark_new_generation_ready() {
    let supervisor = BackendSupervisor::new_for_test();
    let first = supervisor.begin_generation_for_test();
    supervisor.retry();
    supervisor.complete_generation_for_test(first, Probe::Ready);
    assert_eq!(supervisor.status().state, "checking");
}

#[test]
fn owned_backend_exit_after_readiness_schedules_bounded_restart() {
    let supervisor = BackendSupervisor::new_for_test();
    supervisor.simulate_owned_exit_for_test(1);
    assert_eq!(supervisor.status().state, "restarting");
    assert!(supervisor.next_restart_delay_for_test() <= MAX_RESTART_BACKOFF);
}
```

Run: `cargo test --manifest-path blackmarket-desktop/src-tauri/Cargo.toml --lib`
Expected: FAIL because startup/retry generations are not isolated and monitoring ends after readiness.

- [ ] **Step 2: Add explicit runtime generations**

```rust
struct Runtime {
    generation: u64,
    restart_count: u32,
    next_restart_at: Option<Instant>,
    monitoring: bool,
    ...
}
```

Every asynchronous completion checks its generation and ownership before changing status or stopping a child. `retry()` invalidates older work. Use bounded exponential backoff and a visible degraded state after the retry budget.

- [ ] **Step 3: Supervise for the full process lifetime**

After readiness, continue monitoring the owned child and `/ready`. On unexpected exit, stop stale log readers, invalidate the generation, restart with backoff, reauthenticate, and wait for readiness. On shutdown, set `shutting_down`, invalidate all generations, request graceful backend shutdown, wait, then terminate only the owned child if necessary.

- [ ] **Step 4: Add typed frontend errors and stale-response protection**

```typescript
export class BackendError extends Error {
  constructor(public readonly status: number, public readonly code: string, message: string) {
    super(message);
  }
}

let requestGeneration = 0;
export async function refreshDashboard(signal?: AbortSignal): Promise<void> {
  const generation = ++requestGeneration;
  const response = await backendClient.get('/api/system/status', { signal });
  if (generation !== requestGeneration) return;
  store.applyStatus(response.data);
}
```

Failed requests set explicit error state; they do not silently convert to `null`. Abort or ignore stale responses. WebSocket reconnect uses one generation and resubscribes only after authentication.

- [ ] **Step 5: Preserve visual design**

Change state handling, data binding, focus/keyboard behavior, and accessibility attributes only. Do not edit colors, typography, spacing scale, layout structure, or component visual style.

- [ ] **Step 6: Verify desktop runtime and UI build**

```bash
cargo test --manifest-path blackmarket-desktop/src-tauri/Cargo.toml --locked --offline --lib
npm --prefix blackmarket-desktop test
npm --prefix blackmarket-desktop run lint
npm --prefix blackmarket-desktop run build
```

Expected: all pass; no theme/layout diffs; no stale response overwrites.

---

### Task 17: Fix and automate the terminal dashboard

**Files:**
- Modify: `terminal/dashboard.py`, `main.py`
- Create: `tests/test_terminal_dashboard.py`
- Test: `tests/test_terminal_dashboard.py`

**Interfaces:**
- Consumes: orchestrator status, drift monitor, autonomous controls, recovery state.
- Produces: `BlackMarketDashboard` with deterministic refresh and pause/resume/emergency-stop actions; `run_dashboard()` entry point.

- [ ] **Step 1: Add failing Textual pilot tests**

```python
async def test_dashboard_refresh_does_not_pass_unsupported_limit():
    app = BlackMarketDashboard()
    async with app.run_test() as pilot:
        await pilot.press("r")
        assert app.drift_alerts == []

async def test_emergency_stop_is_visible_and_persisted():
    app = BlackMarketDashboard()
    async with app.run_test() as pilot:
        await pilot.press("e")
        assert app.autonomous_state.emergency_stopped is True
        assert "EMERGENCY STOP" in app.query_one("#autonomous-status").render().plain
```

Run: `python -m pytest tests/test_terminal_dashboard.py -v`
Expected: FAIL because `get_recent_alerts(limit=8)` is invalid and emergency-stop controls are absent.

- [ ] **Step 2: Fix the drift API call**

```diff
-recent_alerts = drift_monitor.get_recent_alerts(limit=8)
+recent_alerts = drift_monitor.get_recent_alerts()[-8:]
```

- [ ] **Step 3: Add deterministic refresh and controls**

Use request generations or cancellation so slow refreshes cannot overwrite newer state. Add clearly labeled keys for pause (`p`), resume (`r` only when safe), and emergency stop (`e`). Display control state, readiness reasons, model version, freshness, open risk, and last decision provenance.

- [ ] **Step 4: Add refresh/error/empty-state tests**

Cover scanner, symbols, candles, signals, predictions, model status, risk, orders, positions, trades, equity, events, health, drift, recovery, assistant, and settings views with empty, loading, error, and populated fixtures.

- [ ] **Step 5: Verify terminal tests**

```bash
python -m pytest tests/test_terminal_dashboard.py -v
python main.py --help
```

Expected: pilot tests pass; `--tui` remains available.

---

### Task 18: Repair retained assistant, community, research, analytics, and notification behavior

**Files:**
- Modify: `src_tauri/backend/assistant_planning.py`, assistant runtime/tool modules, community routes/services, research routes, `market/volume_analyzer.py`, `market/analytics.py`, `strategies/` RSI implementation, `src_tauri/backend/api/routes/community.py`, browser owner-header handling.
- Test: extend `tests/test_assistant_planning.py`, `tests/test_assistant_runtime.py`, `tests/test_assistant_constraints.py` if present, `tests/test_community_library_stage14.py`, `tests/test_research_persistence.py`, `tests/test_market_analytics.py`, `tests/test_strategies_and_simulator.py`

**Interfaces:**
- Consumes: user constraints, community ownership token/header, public research data, volume state.
- Produces: constraint-preserving assistant plans; expiring owner authorization; provenance-validated community imports; consistent RSI/volume semantics.

- [ ] **Step 1: Add failing retained-feature regressions**

```python
def test_assistant_plan_preserves_user_constraints():
    plan = build_plan("analyze BTC", constraints={"read_only": True, "max_tools": 2})
    assert all(step.read_only for step in plan.steps)
    assert len(plan.steps) <= 2

def test_community_owner_token_expiry_is_enforced():
    with pytest.raises(OwnerTokenExpired):
        authorize_owner(token=expired_token, now=fixed_now)

def test_rsi_uses_the_documented_period():
    assert calculate_rsi(closes, period=14) == reference_rsi_14
```

Run the named assistant/community/research/analytics/strategy suites.
Expected: FAIL on the audited constraint, expiry, provenance, RSI, or volume-state defect reproduced by each test.

- [ ] **Step 2: Preserve assistant constraints through planning and execution**

Carry constraints in the plan object and validate each tool call against them. Do not merely recognize constraints in natural language and drop them afterward.

- [ ] **Step 3: Harden community ownership and provenance**

Require expiring owner tokens, browser-supplied owner headers where applicable, bounded scans, source attribution, and rejection of malformed/untrusted imports. Do not broaden authorization.

- [ ] **Step 4: Align RSI and volume analytics**

Use one documented RSI period/seed convention across strategy, analytics, and UI. Connect volume analyzer state to the same market snapshot/store consumed by analytics.

- [ ] **Step 5: Verify retained features**

```bash
python -m pytest tests/test_assistant_planning.py tests/test_assistant_runtime.py tests/test_community_library_stage14.py tests/test_research_persistence.py tests/test_market_analytics.py tests/test_strategies_and_simulator.py -v
```

Expected: PASS with existing feature placement and design unchanged.

---

### Task 19: Verify accessibility and visual regression without redesign

**Files:**
- Modify: `blackmarket-desktop/src/components/ui/TerminalPrimitives.tsx`, panels, charts, `screens/DashboardScreens.tsx`, `App.tsx`
- Create: `blackmarket-desktop/src/accessibility.test.tsx` only if the existing test toolchain can execute it without adding a redesign framework; otherwise add accessibility assertions to existing service/browser smoke scripts.
- Modify: `scripts/responsive_smoke.mjs`
- Test: desktop lint/build/tests and responsive browser smoke.

**Interfaces:**
- Consumes: current desktop build screenshots and WCAG 2.2 AA checks.
- Produces: visual baseline hashes/screenshots and accessibility report with zero release-blocking issues.

- [ ] **Step 1: Capture the pre-change desktop baseline**

```bash
npm --prefix blackmarket-desktop run build
node scripts/responsive_smoke.mjs
```

Store screenshots and hashes in untracked verification output. Do not alter design tokens to make tests pass.

- [ ] **Step 2: Add failing accessibility checks**

Check keyboard operation, visible focus, labels, table semantics, chart text alternatives, status announcements, and contrast. Use the existing browser smoke runner where possible.

- [ ] **Step 3: Apply behavior-only corrections**

Add semantic labels, focus management, keyboard handlers, table headers, and text alternatives. Preserve colors, typography, spacing, layout, navigation, and feature placement.

- [ ] **Step 4: Compare screenshots**

Run the same viewport matrix and compare against the baseline. Any visual difference requires evidence that it is an accessibility/behavior correction, not a redesign.

- [ ] **Step 5: Verify**

```bash
npm --prefix blackmarket-desktop test
npm --prefix blackmarket-desktop run lint
npm --prefix blackmarket-desktop run build
node scripts/responsive_smoke.mjs
```

Expected: PASS; original look/theme retained; no blocking accessibility findings.

---

### Task 20: Make dependencies, repository hygiene, CI, and release provenance reproducible

**Files:**
- Modify: `.gitignore`, `.github/workflows/desktop-ui-checks.yml`, `.github/workflows/desktop-release.yml`, `.github/workflows/assistant-outcome-benchmark.yml`, `scripts/build_windows_installer.ps1`, `scripts/write_release_manifest.ps1`, `scripts/verify_release_version.py`
- Create: `scripts/verify_release_provenance.py`, `RELEASE_NOTES.md`, `release-output/` generated evidence.
- Test: create `tests/test_release_scripts.py`; extend `tests/test_config.py`, `tests/test_release_desktop_only.py`.

**Interfaces:**
- Consumes: exact git commit, clean tracked source state, lockfiles, unsigned installer, active model manifest, validation ledger.
- Produces: `verify_release_provenance(commit: str, installer: Path, model_manifest: Path, ledger: Path) -> ProvenanceReport`; unsigned manifest containing hashes and explicit signing status.

- [ ] **Step 1: Add failing release-script tests**

```python
def test_tagged_release_requires_main_verification(tmp_path):
    workflow = (tmp_path / ".github/workflows/desktop-release.yml").read_text()
    assert "workflow_run" in workflow or "verify-main" in workflow

def test_manifest_marks_unsigned_artifact(tmp_path):
    manifest = build_manifest(commit="abc", installer=tmp_path / "setup.exe")
    assert manifest["signing_status"] == "unsigned_deferred"
    assert manifest["installer_sha256"]
```

Run: `python -m pytest tests/test_release_scripts.py -v`
Expected: FAIL because tag builds do not require main verification and provenance is incomplete.

- [ ] **Step 2: Remove tracked runtime/generated artifacts from release inputs**

Add precise ignores for local databases, logs, validation outputs, model binaries, release output, and generated bundles. Audit currently tracked artifacts and remove them only through an explicit reviewed change; never delete user runtime data from the primary tree.

- [ ] **Step 3: Gate tagged releases on verified main**

Build release candidates only from a commit whose required CI verification succeeded on `main`. A tag alone must not bypass Python, desktop, Rust, installer, or provenance gates. Pin third-party actions to reviewed immutable commits and preserve lock integrity.

- [ ] **Step 4: Make installer smoke network-independent**

The install/start/shutdown/uninstall smoke must validate local backend readiness and process cleanup without requiring Binance network access. Live public-data acceptance is a separate, explicit gate. Do not report WebSocket readiness from manager existence.

- [ ] **Step 5: Harden packaging scripts**

Use quoted paths, strict error handling, no destructive recursive cleanup outside known build directories, no license overwrite, and verified Python/Node versions. Test wrappers on supported Python versions.

- [ ] **Step 6: Revoke the historical Telegram token**

Token revocation is a user-owned external action. The implementation must remove the historical value from tracked/current configuration, provide a clear setup path for a new token, and record revocation as a release prerequisite. Never print the old or new token.

- [ ] **Step 7: Generate exact provenance**

```bash
python scripts/verify_release_provenance.py --commit "$(git rev-parse HEAD)" --installer "<unsigned-installer>" --model-manifest "<active-model.json>" --ledger "docs/superpowers/verification/2026-11-28-desktop-autonomous-beta-ledger.md"
```

Expected: report includes exact commit, tracked-source cleanliness, installer SHA-256, unsigned status, active model/artifact hashes, validation evidence hash, and test-ledger hash.

- [ ] **Step 8: Verify release tooling**

```bash
python -m pytest tests/test_release_scripts.py tests/test_release_desktop_only.py -v
python scripts/verify_release_version.py
python scripts/verify_desktop_only.py
pip check
npm --prefix blackmarket-desktop audit --audit-level=high
```

Expected: PASS; no executable web references; no broken Python requirements; no high-severity desktop dependency findings.

---

### Task 21: Run final automated, live-terminal, desktop, and unsigned-installer acceptance

**Files:**
- Modify: verification ledger and final report only.
- Create: `docs/superpowers/verification/2026-11-28-final-verification.md`
- Generate: untracked live-terminal logs/screenshots and unsigned release evidence.

**Interfaces:**
- Consumes: all prior task outputs.
- Produces: final pass/blocker report with exact evidence and no unresolved P0/P1 release blocker.

- [ ] **Step 1: Run the full non-live Python suite**

```bash
python -m compileall -q core exchange market intelligence strategies learning paper_trading database src_tauri/backend terminal
python -m pytest -q -m "not live"
```

Expected: zero failures and no unexplained skips. Preserve full output.

- [ ] **Step 2: Run desktop and Rust verification**

```bash
npm --prefix blackmarket-desktop ci
npm --prefix blackmarket-desktop test
npm --prefix blackmarket-desktop run lint
npm --prefix blackmarket-desktop run build
cargo check --manifest-path blackmarket-desktop/src-tauri/Cargo.toml --locked
cargo test --manifest-path blackmarket-desktop/src-tauri/Cargo.toml --locked --lib
```

Expected: all pass. The existing production-build chunk-size warning may remain only if documented and non-blocking.

- [ ] **Step 3: Run database and model integrity checks**

```bash
python -c "from database.connection import get_session_maker; from sqlalchemy import text; s=get_session_maker()(); print(s.execute(text('PRAGMA integrity_check')).scalar()); print(s.execute(text('PRAGMA foreign_key_check')).all())"
python scripts/verify_release_provenance.py --help
```

Expected: integrity `ok`; no foreign-key violations; active manifest hashes verify.

- [ ] **Step 4: Launch the real-time terminal dashboard**

```bash
python main.py --tui
```

Use public Spot/Futures data only. Exercise every dashboard view and refresh path. Verify scanner, symbols, candles, signals, predictions, active model, risk, orders, positions, trades, equity, events, health, drift, recovery, assistant, and settings. Trigger pause, resume, emergency stop, stale-data blocking, duplicate delivery, stop/take-profit exit, and restart recovery using safe fixtures where destructive scenarios require isolation.

Expected: no tracebacks, repeated refresh errors, dropped durable events, stale readiness, or unhandled task failures. If public data cannot supply complete required timeframes, record the exact blocker and stop.

- [ ] **Step 5: Verify the desktop golden path**

Launch the Tauri desktop app in the available environment. Confirm unchanged theme/layout, backend readiness, WebSocket resubscription, settings, manual paper trade, autonomous controls, position management, error states, restart recovery, and shutdown. Use browser/UI automation where available; if desktop behavior cannot be exercised, report it unverified and stop release acceptance.

- [ ] **Step 6: Build and smoke-test the unsigned installer**

```powershell
./scripts/build_windows_installer.ps1
```

Run silent install, startup without Python on PATH, readiness, graceful shutdown, reinstall preservation, uninstall, and backend-process cleanup. Record installer SHA-256 and `signing_status=unsigned_deferred`. If installer verification cannot run in the environment, report it unverified rather than passed.

- [ ] **Step 7: Apply the release stop conditions**

Stop if any of the following remains true:

```text
corrected model fails any required validation gate
real-time public data cannot support complete required timeframes
autonomous lifecycle tests fail without weakening safety invariants
persistence/recovery cannot reconcile exactly
a required test suite fails with unresolved root cause
desktop behavior cannot be verified
installer verification cannot be performed and is required for the candidate
any P0/P1 release blocker remains
```

- [ ] **Step 8: Write the final verification report**

Include passed gates, exact commands/results, active model identity, autonomous lifecycle evidence, live-terminal evidence, desktop evidence, installer/provenance evidence, deferred signing, and every remaining blocker. Never describe autonomous trading as functional if it is disabled or unvalidated.

---

## Autonomous Lifecycle Acceptance Matrix

| ID | Stage | Required assertion | Primary tests |
|---|---|---|---|
| A01 | Discovery | Supported symbol format accepted; invalid symbol rejected | Task 2 |
| A02 | Ingestion | Candle provenance recorded; forming candle excluded | Task 3 |
| A03 | Freshness | Entry/exit/stop/liquidation/funding ages enforced | Task 3 |
| A04 | Features | Four required blocks, 50 closed candles each, finite 36 features | Task 9 |
| A05 | Prediction | Only active manifest RF/XGB ensemble used | Tasks 9, 10 |
| A06 | Decision | ML direction, confidence, agreement, provenance persisted | Task 13 |
| A07 | Risk | Strictest size/leverage/loss/exposure policy applied | Task 4 |
| A08 | Idempotency | Duplicate delivery returns original IDs | Task 5 |
| A09 | Execution | Filters, fees, spread, slippage, funding applied | Task 6 |
| A10 | Position | Balance/collateral reservation persisted | Task 6 |
| A11 | Management | Fresh mark drives stop/take-profit/funding/liquidation | Tasks 3, 6 |
| A12 | Close | Partial/full fills immutable; one final result | Task 6 |
| A13 | Accounting | Equity and daily baseline reconcile exactly | Task 6 |
| A14 | Restart | Claims, positions, settings, model identity reconstructed | Tasks 5, 8, 10, 14 |
| A15 | Pause | Immediate no-new-entry state | Tasks 4, 14 |
| A16 | Emergency stop | Persistent state and deterministic open-position behavior | Tasks 4, 14 |
| A17 | Audit | Decision→order→fill→position→outcome chain complete | Tasks 5, 13, 14 |
| A18 | Live verification | Public-data terminal lifecycle observed | Task 21 |

## Model Validation Acceptance Matrix

| Gate | Passing condition | Evidence |
|---|---|---|
| Data completeness | No missing/short/stale required feature block | Feature assessment counts |
| Temporal separation | Every training label ends before test start | Purged fold timestamps |
| Fold count | At least 3 valid folds | Fold report |
| Accuracy | Mean accuracy ≥ `MIN_VALIDATION_ACCURACY` | Aggregate metrics |
| F1 | Mean macro F1 ≥ `MIN_VALIDATION_F1` | Aggregate metrics |
| Weak-fold degradation | No fold degradation beyond 0.12 | Per-fold metrics |
| Calibration | Score ≥ 0.68 | OOF calibration report |
| Net expectancy | ≥ 0.0001 after realistic costs | Economic report |
| Drawdown | ≤ 10.0% | Equity curve |
| Stability | Score ≥ 0.60 | Fold/regime/symbol report |
| Positive-net folds | At least 2 | Fold economic report |
| Regime coverage | At least 2 regimes and 30 samples per regime | Regime report |
| Champion comparison | First champion: absolute gates; later champion: ≥0.02 metric and ≥0.0001 net-expectancy improvement | Comparison report |
| Artifacts | RF/XGB/scaler hashes and feature schema reproducible | Manifest and validation bundle |
| Activation | Atomic manifest publication, reload, registry update, journal commit | Activation test evidence |
| Rollback | Exact previous model/artifact/version restored | Rollback test evidence |

## Backup/Restore Interruption Matrix

| Interruption point | Required behavior |
|---|---|
| Before checkpoint | Restore aborts; current DB/WAL/SHM untouched |
| Checkpoint failure | Restore aborts; no WAL/SHM deletion |
| Checksum failure | No activation; current runtime unchanged |
| Extraction failure | Staging cleaned; current runtime unchanged |
| Database replacement failure | Rollback copy restores current database |
| Settings replacement failure | Full rollback; no mixed settings |
| Model manifest replacement failure | Full rollback; predictor identity unchanged |
| Runtime reconstruction failure | Maintenance state retained; rollback available; no trading |
| Reconciliation failure | Restore reported failed; autonomous trading remains stopped |
| Successful restore | DB, settings, equity, positions, reservations, model, and monitoring agree |

## Web Removal Acceptance

- `blackmarket-web/` does not exist.
- No package, script, workflow, Rust command, TypeScript import, or desktop build invokes web code.
- `scripts/verify_release_version.py` reads only desktop/backend/Cargo metadata.
- `.gitignore` contains no web-specific service rules.
- Product documentation describes desktop-only operation.
- Historical audit/spec references remain clearly labeled as historical evidence.
- Desktop window label `blackmarket-webview-dev` is retained unless separately proven to be a service dependency.
- Backend wheel, desktop build, installer, and tests pass without the web tree.

## Audit Finding Coverage

| Finding | Primary task(s) | Verification |
|---|---|---|
| F-01 settings collision | 2 | Settings migration/restart tests |
| F-02 stale/incomplete execution and exits | 3, 4, 6 | Freshness mutation tests |
| F-03 adaptive/static risk divergence | 4 | Effective-policy tests |
| F-04 River in live inference | 9 | Predictor source isolation test |
| F-05 non-atomic activation/rollback | 10 | Manifest journal/rollback tests |
| F-06 legacy backtester leakage/fills | 11 | Causality/fill tests |
| F-07 partial/final result duplication | 6 | Canonical fill uniqueness |
| F-08 incoherent backup/restore | 8 | Interruption/reconstruction matrix |
| F-09 no post-ready backend recovery | 16 | Rust lifetime supervision tests |
| F-10 retry generation race | 16 | Stale-generation Rust test |
| F-11 unvalidated workspace restore | 8, 16 | Bundle/workspace schema tests |
| F-12 CORS PUT omission | 15 | Preflight test |
| F-13 position PATCH risk widening | 4 | Portfolio mutation validation |
| F-14 Unicode discovery/validator mismatch | 2 | Shared symbol contract tests |
| F-15 regime/trend control-flow coupling | 11 | Historical regime tests |
| F-16 dashboard drift API TypeError | 17 | Textual pilot test |
| F-17 WebSocket churn/health | 15, 16 | Reconnect/readiness tests |
| F-18 EventBus loss/no replay | 7 | Outbox/inbox replay tests |
| F-19 snapshot event crowding | 7, 13 | Snapshot retention/decision history tests |
| F-20 first-champion gate conflict | 10, 12 | First-champion promotion test |
| F-21 volatile realtime monitoring | 7 | Persistent task state tests |
| F-22 manual trading bypasses global switch | 4 | Manual mutation control tests |
| F-23 shared-token remote authorization | 15, 16, 20 | Local bind/token/origin security tests |
| F-24 frontend silent failures/races | 16 | Typed error/generation tests |
| F-25 legacy web TypeScript failure | 1 | Web tree absent |
| F-26 Rust compile/full bundle evidence | 16, 20, 21 | Cargo and installer evidence |
| F-27 unsigned local-uncommitted artifact | 20, 21 | Exact commit/artifact manifest |
| F-28 dependency reproducibility | 20 | Lock/install/audit checks |
| F-29 tracked artifacts/CI branch mismatch | 20 | Hygiene and main-gated CI |
| F-30 historical Telegram token | 8, 20 | Revocation prerequisite and secret scan |
| F-31 superficial health checks | 15 | Liveness/readiness/degraded tests |
| F-32 blocking async work | 15 | Event-loop responsiveness test |
| F-33 timeframe contract divergence | 2 | Shared canonical tuple tests |
| F-34 missing per-timeframe freshness | 3, 9 | Feature/data freshness tests |
| F-35 strategy evolution not deployed | 11 | Durable deployment test |
| F-36 Strategy Lab/research defects | 11 | Contract/causality tests |
| F-37 assistant constraints ignored | 18 | Constraint-preserving plan test |
| F-38 community scanning/provenance gaps | 18 | Provenance/authorization tests |
| F-39 daily-equity rollover/reconstruction | 6, 8 | UTC rollover/restore tests |
| F-40 last-trade versus mark inconsistency | 6 | Mark-price consistency tests |
| F-41 exchange filters not enforced | 6 | Filter normalization tests |
| F-42 unresolved `RECOVERY_REVIEW` | 5 | Explicit resolution workflow tests |
| F-43 Telegram dedup before delivery | 8 | Failed-delivery retry test |
| F-44 browser owner header omission | 18 | Owner authorization test |
| F-45 absolute-URL auth hazard | 16, 20 | Backend client URL/token tests |
| F-46 RSI semantics mismatch | 18 | Reference RSI test |
| F-47 volume analytics state disconnect | 18 | Shared snapshot/state test |
| F-48 accessibility gaps | 19 | Accessibility/browser checks |
| F-49 complexity/dead code | 1, 20 plus task-local cleanup | Reference scan/reviewer findings |
| F-50 flaky/weak tests | All; especially 14, 16, 21 | Deterministic fixtures and repeated runs |
| F-51 missing release-notes path | 20 | `RELEASE_NOTES.md` exists |
| F-52 tagged release bypasses gates | 20 | Main-verification workflow test |
| F-53 legacy privileged web proxy | 1 | Web tree absent |
| F-54 network-dependent installer smoke | 20, 21 | Offline local readiness smoke |
| R-01 unsafe packaging/license overwrite | 20 | Script review and installer smoke |
| R-02 Python/install/test wrapper defects | 20 | Supported-version wrapper tests |
| R-03 unpinned actions/provenance/SBOM/audits | 20 | Workflow pinning and manifest/SBOM evidence |
| R-04 legacy proxy size/SSE defects | 1 | Web tree absent |
| R-05 spoofable proxy rate-limit key | 1 | Web tree absent |
| R-06 community-owner token expiry | 18 | Expiry enforcement test |
| R-07 legacy web security headers | 1 | Web tree absent |
| R-08 incomplete version/metadata | 20 | Version/provenance verifier |

## Review Checkpoints

### Checkpoint A — Desktop-only baseline (after Task 2)

- Web tree absent; no executable web references.
- Settings migration and shared market contracts pass.
- Primary dirty runtime tree unchanged.
- No model or trading activation attempted.

### Checkpoint B — Safety and persistence (after Task 8)

- Freshness, effective risk, controls, idempotency, accounting, durable events, and restore tests pass.
- No real-order/private-exchange path introduced.
- Recovery reconciliation is exact under interruption tests.

### Checkpoint C — Model governance and research (after Task 12)

- Training/serving contracts align.
- Causal research outputs are usable evidence.
- A model either passes every unchanged gate and is atomically active, or development stops with the exact validation blocker.

### Checkpoint D — Autonomous lifecycle (after Task 14)

- Deterministic lifecycle matrix passes end to end.
- Every decision has complete provenance.
- Pause, emergency stop, duplicate delivery, stale data, risk limits, and restart are proven.

### Checkpoint E — Desktop and release (after Task 21)

- Full automated suites pass.
- Live public-data terminal acceptance passes.
- Desktop behavior and unchanged theme are verified.
- Unsigned installer and exact provenance are verified, or explicitly reported unverified as a blocker.
- No unresolved P0/P1 release blocker remains.

## Final Self-Review Checklist

- [ ] Every approved specification section maps to at least one task.
- [ ] Every safety invariant has a failing-first regression test and a passing verification command.
- [ ] No task weakens model thresholds, skips failing tests, or silently disables autonomous trading.
- [ ] Interface names and types are consistent across tasks.
- [ ] No commit, push, tag, release, or primary-tree integration step is implied without explicit approval.
- [ ] Web-specific findings are eliminated by complete removal, not repaired in retained web code.
- [ ] The existing desktop architecture, UI theme, layout, and working Strategy Lab are preserved.
- [ ] Model-validation failure and lifecycle-safety failure are explicit release stop conditions.
- [ ] Live terminal, desktop, installer, and provenance evidence are distinguished from deterministic test evidence.
- [ ] Final claims are limited to observed verification results.
