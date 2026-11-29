# BlackMarket AI — Full-Stack Current-State Audit Report

- **Audit date:** 2026-11-28
- **Product version:** 1.0.0
- **Branch:** `Black-Market-AI-Beta-1.0.1`
- **Baseline commit:** `4281df1d0ea6d80bab2c4f3e4d6f7cdd11706c8b`
- **Classification:** Functional local-research beta; **not ready for public or validated autonomous-trading release**
- **Audit mode:** Read-only application audit; documentation and audit diagrams added, no application source changed

---

## 1. Executive summary

BlackMarket AI is a substantial local-first cryptocurrency market-analysis and paper-trading application. It has a coherent high-level architecture: a Tauri desktop shell supervises a bundled Python backend; FastAPI exposes a loopback API; an orchestrator coordinates public Binance market data, signal generation, model inference, risk controls, a Spot/Futures paper simulator, learning, monitoring, notifications, and SQLite persistence. The repository also contains a deterministic local assistant, community/research surfaces, strategy evolution facilities, backup/recovery tools, a terminal dashboard, and a legacy Next.js wrapper.

The implementation is much more complete than the previous audit report described, and several previously reported defects are fixed. However, the current project is not release-ready. The most important conclusion is not that every subsystem is absent; it is that **code presence exceeds proven end-to-end behavior**. The live database contains extensive market, prediction, and event history, but no paper orders, positions, or completed trades. There is no active validated RF/XGB champion, and the autonomous paper-entry gate therefore fails closed. Model validation artifacts consistently fail promotion criteria. The product currently demonstrates research infrastructure more strongly than a validated trading or learning product.

### Overall status by area

| Area | Current status | Evidence-based conclusion |
|---|---|---|
| Repository and architecture | Amber | Large, understandable module structure; several oversized files, dormant facilities, and duplicated contracts |
| Backend API | Amber/Red | Broad route coverage and meaningful tests; release-blocking settings persistence collision, CORS gap, risk-policy gap, and durability weaknesses |
| Desktop/Tauri | Amber | Production frontend build and Rust compile pass; no post-readiness backend recovery and unsafe workspace restore |
| Market ingestion | Amber/Red | Public-only integration is correctly bounded; symbol/timeframe/freshness contracts diverge and WebSocket health is weak |
| Signal generation | Amber/Red | Multiple strategy families exist; an unbound local, ineffective weighting, and pre-validation dedup undermine correctness |
| Paper trading | Red for validated use | Simulator has substantial lifecycle math, but risk limits diverge, stale data can drive exits, accounting/recovery defects remain, and runtime has zero trades |
| Machine learning | Red | Training/validation infrastructure exists, but first-champion activation conflicts, River bypasses promotion, and validation artifacts fail gates |
| Backtesting/Strategy Lab | Red for decision use | Lookahead, same-bar fills, metric/unit/timeframe/cost defects, and weak comparison semantics can materially mislead |
| Assistant | Amber | Useful deterministic tools and safety controls; recognized constraints are dropped, async tasks are volatile, and small benchmarks do not prove broad capability |
| Monitoring/recovery | Amber/Red | Components exist; health is shallow, events can be lost, monitoring is volatile, backup/restore is incoherent, and several recovery facilities are dormant |
| Security | Amber | No authenticated exchange trading found; strong loopback/token/CSP controls; historical Telegram token, conditional web-proxy exposure, local artifact trust, and release provenance require action |
| Tests | Amber | 713 selected backend tests passed on a clean rerun; desktop tests/build/lint and Rust compile pass; one earlier watchdog failure proves flakiness; legacy web type-check fails |
| Release engineering | Red | Local artifact is unsigned and `local-uncommitted`; current branch does not trigger main CI; tagged release bypasses main gates and references a missing root notes file |

### Immediate decision

**Do not publish the current build as a validated trading system, autonomous paper-trading product, or production web service.** It can be used locally as a supervised research prototype only if the historical Telegram token is revoked, runtime data is backed up, real-money configuration remains disabled, and the P0 safety defects in section 8 are addressed before relying on paper-trading results.

### Highest-priority findings

1. **F-01:** Saving intelligence settings can make the next backend startup fail schema validation; ordinary general-settings saves can delete intelligence configuration.
2. **F-02:** Stale or incomplete market data can still reach autonomous entries and, more seriously, exits, liquidation, funding, and limit-order processing.
3. **F-03:** Adaptive risk limits are calculated but overwritten or replaced by static limits at critical execution points.
4. **F-04:** An inactive River candidate is inserted directly into the production ensemble without the RF/XGB promotion, calibration, and economic gates.
5. **F-06:** The legacy backtester uses lookahead/same-bar execution and should not be used to judge strategy quality.
6. **F-07/F-08:** Partial-trade history duplication and incoherent backup/restore can corrupt accounting and recovery.
7. **F-09/F-10:** The desktop does not recover a backend crash after readiness, and startup retry generations can race.
8. **F-20:** A valid first ML candidate can pass trainer checks yet be unable to become champion because repository activation requires existing champions.
9. **F-27/F-29/F-30:** The local installer is unsigned and not tied to a commit/run; generated/runtime artifacts are tracked; a historical Telegram token must be treated as compromised.
10. **F-51/F-52/F-53:** Tagged release creation has a missing notes path, bypasses main verification gates, and the retained legacy web proxy would expose shared privileged backend access if deployed.

---

## 2. Scope, method, evidence, and limitations

### 2.1 Scope

The audit covered the repository rather than only Markdown documents:

- Python core, exchange, market, intelligence, learning, paper trading, risk, database, monitoring, assistant, terminal, and backend API code.
- React/TypeScript desktop application, service layer, stores, components, styling, and accessibility behavior.
- Tauri/Rust supervisor, configuration, capabilities, packaging, and resource paths.
- Legacy Next.js source, proxy, session/community helpers, tests, and TypeScript configuration.
- SQLite schema/data, runtime logs, model validation artifacts, model registry, settings/equity state, and release manifest.
- Unit, integration, benchmark, security, responsive-smoke, CI, build, installer, and release configuration.
- Critical function paths and integrations, including startup, ingestion, scanning, signal generation, model promotion/inference, paper execution, exits, persistence, backup/restore, assistant tools, notifications, community/research/evolution, and release.

### 2.2 Method

- Built a repository inventory and source-size profile.
- Read code, configuration, tests, migrations, workflows, scripts, and prior reports.
- Traced important call paths across module boundaries instead of treating a file or UI control as proof of behavior.
- Inspected the live SQLite database read-only, including integrity and foreign-key checks.
- Parsed runtime logs and grouped recurring errors/warnings.
- Inspected all model-validation JSON artifacts and the active model registry state.
- Ran deterministic verification in an isolated temporary copy where tests/builds could mutate files.
- Used scoped read-only audit agents for backend/API, core/runtime, trading/risk, learning/model, desktop, and release areas; highest-impact claims were checked directly against current source.
- Separated confirmed code, confirmed runtime observations, inference, and unknowns.

### 2.3 Safety constraints observed

- No application source was modified.
- Existing modified `data/blackmarket.db` and `logs/blackmarket.log` were preserved.
- Existing untracked `models/validation/validation_20261127_182025.json` was preserved.
- No `.env` values or credentials were reproduced.
- No live Binance calls, Telegram messages, real orders, or external notifications were made.
- No real-money trading path was enabled.
- Build/test mutations were confined to a temporary isolated copy where practical.
- No commit or push was created.

### 2.4 Limitations and unknowns

The following are not claimed as verified:

- Interactive desktop feature behavior in a real browser/WebView session.
- Sustained public Binance REST/WebSocket quality over production time windows.
- A remote GitHub Actions result for the exact current commit.
- A clean-machine installer, upgrade, reinstall, or uninstall matrix.
- Authenticode signing and signer trust.
- A full PyInstaller backend bundle or NSIS installer produced during this audit.
- Graphviz syntax/visual rendering: neither a Graphviz executable nor a DOT parser was available locally.
- Economic validity of any strategy, model, signal, or historical result.
- Security of local files against malware or another process with the same user privileges.

These gaps are release evidence requirements, not evidence of success.

---

## 3. Repository inventory and current runtime state

### 3.1 Source inventory

| Metric | Current result |
|---|---:|
| Tracked files | 550 |
| Files found before generated/dependency exclusions | 1,960 |
| Tracked source/test/desktop files | 247 |
| Approximate scoped source lines | 58,002 |
| Python | 41,391 |
| Tests | 13,822 |
| Desktop TypeScript/CSS | 15,945 |
| `src_tauri` backend | 6,880 |
| Learning | 5,782 |
| Core | 3,758 |

The largest maintenance hotspots are:

| File | Approximate lines | Concern |
|---|---:|---|
| `blackmarket-desktop/src/App.css` | 7,148 | Heavy override layering and UI contract complexity |
| `blackmarket-desktop/src/screens/DashboardScreens.tsx` | 2,576 | Large mixed-responsibility screen surface |
| `blackmarket-desktop/src/App.tsx` | 1,781 | Root orchestration and many concerns in one file |
| `terminal/dashboard.py` | 1,561 | Terminal state and refresh logic |
| `paper_trading/simulator.py` | 1,361 | Critical execution/accounting logic with concentrated risk |
| `core/disaster_recovery.py` | 1,315 | Recovery, queues, watchdog, retry, and backup responsibilities |
| `core/orchestrator.py` | 1,252 | Central coordinator with many side effects |
| `blackmarket-desktop/src-tauri/src/backend.rs` | 1,153 | Process supervision, health, logs, token handling |
| `src_tauri/backend/bridge/orchestrator_bridge.py` | 1,137 | Broad API-to-runtime translation surface |
| `database/repositories.py` | 1,112 | Persistence, promotion, rollback, community, and recovery queries |

Large files are not inherently defective, but these concentrations increase regression risk and make the safety-critical paths harder to review.

### 3.2 Tracked generated/runtime artifacts

Tracked content includes:

- 92 files under `blackmarket-web/.next`, approximately 92 MB.
- Tracked `blackmarket-web/tsconfig.tsbuildinfo`.
- `data/blackmarket.db`, `data/daily_equity_state.json`, and 26 backup-manifest JSON files.
- `logs/blackmarket.log`.
- 66 model artifacts, including pickles and validation reports.
- Five `blackmarket_ai.egg-info` files.
- `release-output/installer.sha256` and `release-output/release-manifest.json`.

This creates repository-hygiene, confidentiality, artifact-trust, and provenance risk. Removing files from the index should be done only after backup and explicit approval; working copies must not be deleted as an audit shortcut.

### 3.3 SQLite runtime state

Read-only integrity results:

- `PRAGMA integrity_check`: `ok`.
- Foreign-key violations: 0.
- 25 tables.
- Four recorded schema migrations.

| Data area | Observed state |
|---|---:|
| Symbols | 2,200 |
| Spot symbols | 1,381 |
| Futures symbols | 819 |
| Candles | 204 |
| Spot candles | 99 |
| Futures candles | 105 |
| Predictions | 65 |
| Fallback predictions | 26 |
| Evaluated predictions | 59 |
| Predictions marked correct | 53 |
| System events | 11,320 |
| Paper orders | 0 |
| Paper positions | 0 |
| Trade-history rows | 0 |
| Backtest reports | 0 |
| Learning runs | 0 |
| Notifications | 0 |

Community, workspace, and assistant tables are also empty. All 2,200 symbols are currently marked eligible. All 204 candles are 1-hour candles for 12 symbols per market; this is not evidence of complete multi-timeframe coverage for the full universe.

System-event composition:

| Event | Count |
|---|---:|
| `AUTONOMOUS_DECISION` | 5,581 |
| `SIGNAL_REJECTED` | 5,306 |
| `SIGNAL_VALIDATED` | 276 |
| `MARKET_SNAPSHOT` | 151 |
| `SYSTEM_HEALTH` | 6 |

The database is structurally healthy, but its contents demonstrate **blocked autonomous decisions rather than a completed paper-trading lifecycle**.

### 3.4 Model state and validation evidence

The model registry contains only `river_live`:

- Status: `CANDIDATE`.
- Inactive.
- Not champion.
- Six online updates.
- 5,688 samples.

Nine validation JSON artifacts exist. Every artifact has `ensemble_passes: false`. The latest untracked validation reports approximately:

| Model | Accuracy | F1 | Drawdown | Result |
|---|---:|---:|---:|---|
| RF | 0.3797 | 0.3449 | 83.92% | Failed stability/regime/fold/economic gates |
| XGB | 0.4044 | 0.3715 | 78.62% | Failed stability/regime/fold/economic gates |

An earlier best XGB result reached approximately 0.5226 accuracy, 0.4711 F1, and 46.53% drawdown, but still failed promotion. These results do not support a claim of validated predictive or economic performance.

### 3.5 Runtime log state

The inspected log has 10,785 lines:

- INFO: 7,114.
- WARNING: 3,537.
- ERROR: 134.

Recurring errors:

| Message | Count | Root cause |
|---|---:|---|
| `market.scanner scanner_candle_refresh_failed` | 98 | ASCII-only symbol validator rejects some discovered Unicode Futures symbols |
| `terminal.dashboard Dashboard refresh error: DriftMonitor.get_recent_alerts() got an unexpected keyword argument 'limit'` | 36 | Caller passes `limit`; method accepts `severity`, `drift_type`, and `hours` |

Recurring warnings include 3,122 paper-trading decision warnings, 136 health transitions, 55 Futures WebSocket disconnects, 33 Futures connection errors, 23 Spot disconnects, four candle-manager tracebacks, ten integrity-blocked signals, and repeated model-promotion warnings caused by no active champion.

---

## 4. Current architecture and how it works

### 4.1 System boundary

BlackMarket AI runs primarily as a single-user Windows desktop application. Its confirmed exchange integration is public market data only. No Binance order endpoint, API-key authentication header, request signing, private account stream, or real-order execution path was found. `core/config_validator.py` rejects real-trading configuration.

The application is local-first:

- Desktop WebView calls a loopback FastAPI service.
- FastAPI calls an orchestrator bridge.
- The bridge calls the Python orchestrator and domain services.
- SQLite, JSON settings/equity state, model files, logs, and backups remain on the local machine.
- Public HTTPS/WSS is used for Binance market data.
- Telegram is optional and credential-gated.

### 4.2 Desktop and process topology

`blackmarket-desktop/src-tauri/src/backend.rs` owns the bundled backend process. It starts Python, waits for health readiness, writes bounded/redacted logs, stores a per-launch bearer token, and stops the child on shutdown. The React application uses `127.0.0.1:8765` for HTTP, WebSocket, and SSE.

Important current defects:

- No restart/recovery exists after the backend becomes ready and later crashes.
- Retry/startup generations are not isolated, so a stale thread can act on the current child.
- The native health probe lacks robust response-size and total-duration bounds.
- Shutdown targets the direct child only.
- Release Rust logging is disabled by configuration.

### 4.3 Backend and orchestration

`core/orchestrator.py:57-136` constructs the runtime graph:

- Repository and EventBus.
- Rate limiter, symbol registry/cache.
- Public Spot and Futures clients.
- WebSocket manager.
- Candle manager and integrity guardian.
- Intelligence core and predictor.
- Simulator and adaptive risk engine.
- Scanner.
- Optional Telegram.
- Live learning, drift monitoring, health monitoring, and recovery.

The current source does instantiate adaptive risk and drift monitoring. This corrects stale claims in the previous report, although important defects remain in how their outputs are consumed.

### 4.4 Market ingestion

Confirmed subscriptions are:

- Spot: `<symbol>@ticker`.
- Futures: `<symbol>@bookTicker`.

The scanner also polls public REST tickers and historical candles. Validated WebSocket payloads enrich the price cache and publish `MARKET_DATA`; they do not directly update candles or trigger strategy analysis. The REST scan loop is approximately 30 seconds plus the time required to process its batch.

Discovery registers symbols, the scanner ranks eligible symbols, the candle manager maintains history, and the integrity guardian determines whether analysis may proceed. Contract mismatches exist between discovery, symbol validation, timeframe configuration, scanner behavior, intelligence feature requirements, API schemas, and UI labels.

### 4.5 Signal and decision path

The intelligence core runs multiple strategy families, derives a trend/regime summary, deduplicates proposals, validates fields and stop/target geometry, and evaluates confidence. Validated signals are published through the EventBus and consumed by the orchestrator’s autonomous paper-trading gate.

Current defects include:

- `trend` can be unbound when earlier strategies return no signal and a later strategy does.
- A computed `_weight` is attached but not used in confidence, ranking, or selection.
- Rejected signals enter the dedup cache before validation.
- Dedup keys omit timeframe and changed entry/price state.
- Feature and timestamp semantics are not consistently aligned.

### 4.6 Model and learning path

The repository supports:

- Dataset construction and outcome labeling.
- RF/XGB training.
- Timestamp-purged walk-forward validation.
- Calibration and economic gates.
- Registry promotion.
- Drift monitoring and rollback.
- River online learning.

Current defects include:

- Inactive River candidates are injected directly into live inference.
- First-champion trainer and repository gates conflict.
- Activation is not atomic across registry state, alias files, and runtime reload.
- Rollback does not restore prior champion state and aliases coherently.
- Predictor version identification may not describe the actual ensemble composition.
- Training and serving feature semantics differ.
- Production drift monitoring does not receive a complete model/strategy/data-quality metric set.

### 4.7 Paper execution and persistence

The simulator supports Spot and Futures paper positions, market/limit execution, fees, spread, slippage, funding, leverage, liquidation, stops, take-profit, and partial/full closes. SQLite uses WAL, `synchronous=FULL`, foreign keys, a busy timeout, and a startup quick check. Durable `FILLING` order claims and atomic full/partial-close persistence are meaningful strengths.

Current defects include:

- Adaptive leverage and risk limits are overwritten by static limits.
- Effective daily-loss and total-open limits are not consistently consumed.
- Exit, liquidation, funding, and limit-fill paths lack uniform data-freshness enforcement.
- Partial-trade history can create duplicate rows for one position.
- Backup/restore omits or fails to reload coherent runtime state.
- Tick size, step size, precision, and minimum-notional constraints are loaded but not enforced.
- Futures equity and risk paths mix last-trade and mark-price inputs.

### 4.8 Assistant and secondary features

The assistant has deterministic NLU, planning, allowlisted read-only tools, memory, preferences, feedback, monitoring, and async task support. Safety strengths include schema validation, read-only tools, timeouts, and restricted provider redirects.

The backend also exposes substantial community, research, strategy-evolution, diagnostics, activity, settings, and backup functionality. Many tables and routes are present but currently empty. Several features are partial, process-local, client-evidenced, or not wired into the orchestrator.

### 4.9 Legacy web surface

`blackmarket-web` is a legacy Next.js wrapper that imports the desktop React application. It is not part of the supported desktop release path and its source is tracked despite documentation describing it as working-tree-only.

If deployed with backend credentials, its catch-all proxy injects a shared privileged bearer token into requests without end-user authentication or tenant isolation. It must not be publicly deployed in its current form.

---

## 5. Feature-by-feature status matrix

| Feature | What is implemented | Current behavior/status | Main upgrade need |
|---|---|---|---|
| Desktop launch and UI | Tauri shell, Vite React app, dashboard, settings, markets, intelligence, trading, assistant, community/research screens | Builds; runtime UI not interactively verified | Recover backend crashes; validate restore; fix silent failures and accessibility |
| Backend startup/auth | FastAPI, loopback binding, per-launch bearer token, WS auth, rate limits | Meaningful controls and tests | Fix settings startup collision; bound early-failure cleanup and remote authorization model |
| Public market discovery | Spot/Futures metadata discovery and registry | Runs; Unicode symbols can be registered then rejected | One symbol contract; reconcile delisted/suspended symbols |
| Candles/integrity | History cache, closed-candle counts, continuity/freshness | Partial; only 1h is checked for analysis eligibility | Per-timeframe freshness and coverage; bounded atomic history |
| WebSocket | Spot ticker and Futures bookTicker, reconnect, cache updates | Churn and misleading health possible | Backoff clean closes; event-time freshness; health from accepted recent payloads |
| Scanner | Ranked eligible batches, REST loop, retries, integrity checks | Repeated Unicode candle failures | Apply eligibility consistently; endpoint-aware weights; deterministic tests |
| Intelligence | Momentum, breakout, trend, mean-reversion, reversal, regime, validator | Partial; unbound `trend`, weighting/dedup defects | Fix control flow and use weights; shared timeframe/feature contracts |
| Predictor | RF/XGB/River ensemble and confidence gate | Autonomous gate blocked; River bypass | Unified promotion/calibration; atomic activation; ensemble identity |
| Trainer/validation | Purged walk-forward, calibration, economic gates | Artifacts fail gates; first champion cannot activate | Align trainer/repository gates; fix challenger evaluation fit behavior |
| Live learning | Outcome labels, River updates, candidate persistence | Candidate enters inference without promotion | Offline candidate evaluation before production use |
| Drift monitoring | Regime/system monitoring and alerts | Instantiated; dashboard call broken; metric coverage narrow | Correct API; model/data/strategy drift inputs; durable alerts |
| Paper simulator | Spot/Futures orders, positions, stops, TP, funding, liquidation | Structurally substantial; zero runtime trades; safety defects | Uniform freshness, effective risk, market constraints, accounting fixes |
| Risk engine | Static limits, adaptive engine, daily equity | Adaptive output diverges from enforcement | Single effective-limit policy consumed everywhere |
| Portfolio/trade API | Manual orders, close/partial close, PATCH, history | Works in unit paths; global switch and PATCH risk gaps | Enforce policy at every mutation; idempotency; resolve recovery orders |
| Backtester | Fixed-rule historical simulation and reports | Not reliable for decisions | Remove lookahead/same-bar fills; executable next-open model; correct metrics |
| Strategy Lab/evolution | Strategy parameters, comparison, DNA, regime returns, approval | Multiple metric/cost/timeframe defects; evolution not deployed | Correct research semantics; server-side validation; atomic deployment |
| Assistant | NLU, tools, memory, feedback, tasks | Useful but constraints dropped; tasks volatile | Pass constraints; durable task lifecycle; broader benchmarks |
| Telegram | Notifications and exact-chat commands | Optional; retry/dedup defects | Deliver-before-dedup; queue retry manager; escape HTML |
| Backup/recovery | Compressed verified backups, watchdog, queues, recovery | Incoherent restore and dormant components | One recovery point; pause/reload runtime; wire durable queues |
| Community/research | Strategies, favorites, reports, sharing, workspaces | API breadth present; runtime empty; provenance/security gaps | Validate payloads/provenance; concurrency; do not expose web proxy |
| Terminal | Textual dashboard | Repeated drift API TypeError; accounting displays differ | Fix API and MTM/equity presentation |
| Release/CI | Two workflows, version check, NSIS scripts, manifest | Local compile/build evidence; remote release not proven | Required gates, notes path, signing, hermetic smoke, exact provenance |

---

## 6. Function-level critical-flow traces

### 6.1 Startup and shutdown

1. Tauri starts the bundled Python backend and waits for readiness.
2. Python loads configuration and constructs the orchestrator.
3. Orchestrator initialization performs symbol discovery, which contacts public Binance metadata.
4. FastAPI starts on loopback and uses the desktop bearer token.
5. The React client loads runtime settings and dashboard state.
6. Shutdown stops the direct backend child and waits for exit.

**Current blockers/defects:** settings schema collision can prevent startup; discovery makes installer smoke network-dependent; early lifespan failures can occur before cleanup; no post-ready crash recovery; retry generation race.

### 6.2 Market-data path

1. Discovery upserts Spot and Futures symbols.
2. The registry marks symbols eligible.
3. WebSocket payloads are validated and update the shared price cache.
4. The scanner polls REST data and refreshes candles.
5. The integrity guardian checks 1-hour freshness and continuity.
6. Intelligence receives market/candle data.

**Current blockers/defects:** discovery does not consistently apply the ASCII-only symbol validator; non-1h stale data can remain labeled live; WebSocket health may outlive valid payloads; history updates are non-atomic and memory is unbounded.

### 6.3 Signal-generation path

1. Strategy families inspect market and candle data.
2. The first returned signal triggers trend/regime summarization.
3. Signals are deduplicated and annotated.
4. Validator checks fields, finite prices, stop/target geometry, and risk/reward.
5. Confidence is calculated and compared with the threshold.
6. Validated/rejected events are published.

**Current blockers/defects:** `trend` may be unbound; `_weight` is not consumed; rejected signals pollute dedup; keys omit timeframe/state; overlapping prediction windows can be treated as independent evidence.

### 6.4 Autonomous paper-entry path

1. Orchestrator consumes a validated signal.
2. The live model gate checks registry identity, calibration, snapshot freshness, closed-candle coverage, finite features, and directional agreement.
3. Risk validation and sizing determine quantity and leverage.
4. Simulator claims an order durably, applies fees/spread/slippage, and creates a position.
5. Events and balances are persisted.

**Current runtime:** blocked at the model gate because no active validated RF/XGB champion or calibrated threshold exists. There are zero paper orders.

**Latent blockers after model activation:** static/adaptive limit divergence, overwritten leverage cap, incomplete freshness policy, absent market precision/min-notional checks, and non-unique trade history.

### 6.5 Exit and lifecycle path

1. Market data updates cached prices.
2. Simulator updates positions and checks limit orders, stops, take-profit, liquidation, and funding.
3. Full/partial close calculates PnL, fees, and collateral.
4. Repository persists order/position/history changes.
5. Learning consumes outcomes.

**Current blockers/defects:** exit paths accept any finite positive price without uniform age/event-time checks; funding settles only the current eight-hour boundary; last-trade and mark-price semantics differ; partial-close history duplication can corrupt recovery totals.

### 6.6 Training, promotion, and online learning

1. Trainer builds datasets and labels.
2. RF/XGB are trained and evaluated with purged walk-forward folds.
3. Calibration/economic/champion evidence is generated.
4. Repository promotion checks evidence.
5. Alias files are copied and predictor reloads.
6. River learns online and is persisted as a candidate.

**Current blockers/defects:** first-champion status accepted by trainer is rejected by repository; challenger evaluation may refit inside validation; activation is sequential rather than transactional; rollback is incomplete; River enters live inference without these gates.

### 6.7 Settings update path

1. API validates a settings request.
2. Runtime settings are loaded.
3. Intelligence update adds `intelligence_mode` and `intelligence_config`.
4. The combined object is saved.
5. On next startup, `SettingsRequest.model_validate(saved)` rejects the extra intelligence keys.

General-settings updates use a filtered save path and can silently discard intelligence keys. This is a direct startup-availability defect, not merely an API inconsistency.

### 6.8 Position-edit path

1. API loads the position and current price.
2. It validates stop/target direction relative to current price.
3. It persists the new bracket.

It does not recompute trade risk, aggregate exposure, position size, or revalidate unchanged bracket legs after market movement. A user can therefore widen risk through a PATCH even when new-order risk controls would reject the resulting state.

### 6.9 Assistant path

1. NLU identifies intent, symbol, market, timeframe, and constraints.
2. Runtime plans allowlisted read-only tools.
3. Tools query the orchestrator/repositories.
4. Deterministic or provider-backed interpretation formats the result.
5. Memory/feedback/preferences may be updated.

Recognized constraints are not passed into tool execution. Async tasks are process-local and less capable than synchronous queries. Small benchmark suites are useful but do not establish broad assistant reliability.

### 6.10 Backup and restore path

1. Backup creates a SQLite copy, compresses it, hashes it, and verifies integrity.
2. Runtime settings are included in some paths.
3. Restore validates checksum/integrity and stages the database.
4. Runtime files/database are replaced.

The daily-equity baseline is omitted from backup. Restore does not pause and reload simulator orders, positions, balances, caches, settings, or predictor state. WAL checkpoint failure is ignored before WAL/SHM deletion, and rollback copy semantics are incomplete.

### 6.11 Release path

1. A `v*` tag starts `desktop-release.yml`.
2. Version/tag metadata is checked.
3. Backend, frontend, and Rust installer are built.
4. Installer is silently installed and started with restricted PATH.
5. Health/shutdown/uninstall smoke runs.
6. Checksum and manifest are generated.
7. Artifact is uploaded and a draft release is created.

**Current blockers/defects:** missing root `RELEASE_NOTES.md`; main tests/lint/audits are not required by this workflow; smoke depends on Binance metadata and `websocket_connected` does not prove fresh exchange data; signing is not enforced; current branch does not trigger the main branch-filtered CI workflow.

---

## 7. Verification results

### 7.1 Automated verification

| Check | Result | Interpretation |
|---|---|---|
| Product-version consistency | Pass, `1.0.0` | Tauri/desktop/web/Cargo/backend metadata agree |
| Python `compileall` | Pass | Source compiles; not behavioral proof |
| Backend pytest, earlier full run | 1 failed, 712 passed, 3 deselected, 1 warning in 665.95s | Intermittent watchdog timing failure under full-suite load |
| Backend pytest, later clean full run | 713 passed, 3 deselected, 1 warning in 150.23s | Clean pass, but does not erase the earlier flake |
| Watchdog isolated rerun | Pass | Failure is timing/load-sensitive, not a consistently broken heartbeat |
| Desktop service tests | 23/23 passed | Good mocked service coverage |
| Desktop Oxlint | 0 warnings/errors across 28 files | Static lint passes |
| Desktop production build | Pass; 2,109 modules; main JS 604.83 kB | Build passes with chunk-size warning |
| Rust `cargo check --locked --offline` | Pass after creating isolated empty `resources/backend` path | Rust compiles; full backend resource bundling not tested |
| Rust `cargo test --locked --offline --lib` | 6 passed, 0 failed | Current Rust unit tests pass in the isolated copy |
| Legacy web security tests | 3/3 passed | Narrow core tests only |
| Legacy web TypeScript lint | Fail: two TS5097 errors | Shared imports use `.ts` extensions without `allowImportingTsExtensions` |
| Desktop npm audit | 0 known vulnerabilities across 154 dependencies | Audit-time result, not a guarantee |
| Web npm audit | 0 known vulnerabilities across 91 dependencies | Lockfile integrity metadata remains weak |
| Python dependency audit | No known vulnerabilities found | Direct pinned dependency scope; transitive coverage varies by invocation |
| `pip check` | No broken requirements | Environment consistency only |
| SQLite integrity | `ok`; zero foreign-key violations | Structural health, not business correctness |
| Graphviz rendering | Not performed | DOT syntax/visual layout unverified |

### 7.2 Rust unit tests

The current Rust source contains six unit tests in `blackmarket-desktop/src-tauri/src/backend.rs:1061-1153`. The audit ran `cargo test --locked --offline --lib` in the isolated desktop copy and observed **6 passed, 0 failed**. This verifies the unit tests, not full backend-resource bundling, installer behavior, or post-ready process recovery.

### 7.3 Test-quality assessment

Strengths:

- Broad backend unit/API coverage.
- Authentication, CORS, remote binding, shutdown, configuration rejection, recovery, and persistence hardening have meaningful tests.
- Desktop service tests cover important mocked behaviors.
- Assistant safety/benchmark tests are deterministic and transparent.

Weaknesses:

- The watchdog test is timing-sensitive under full-suite load.
- Some assertions are weak, including `assert len(signals) >= 0`.
- A scanner failure-path test does not enter its intended failure path.
- Browser smoke checks rendering/navigation, not complete backend workflows, accessibility, console errors, or failed requests.
- Legacy web tests do not cover proxy buffering, SSE, identity, spoofing, or eviction.
- No enforced coverage threshold was found.
- Main CI runs `cargo check` but not the six Rust unit tests.
- No clean-machine, upgrade, sustained-stream, or full paper-lifecycle acceptance suite was verified.

---

## 8. P0 detailed findings — release and safety blockers

Severity reflects impact; confidence reflects evidence strength. “Critical if deployed/used” is conditional on the stated exposure, not a claim that public deployment occurred.

### F-01 — Critical — Settings schema collision can brick startup

**Confidence:** High.

**Evidence:** `core/intelligence_config.py:79-85`; `src_tauri/backend/api/routes/schemas.py:565-566`; `core/orchestrator.py:138-145,208-211`.

**Mechanism:** Intelligence updates add `intelligence_mode` and `intelligence_config` to runtime settings, while `SettingsRequest` forbids extra fields. Startup validates the saved object with that model. Ordinary general-settings saves write only the filtered general object and can silently remove intelligence keys. Controlled evolution uses the same persistence path.

**Impact:** A successful settings request can cause the next backend startup to fail; another request can silently destroy configuration. Failure occurs early in lifespan initialization.

**Required fix:** Define one versioned settings document with explicit sections and a single serialization/validation boundary. Use a serialized read-modify-write transaction. Preserve unknown sections or migrate them deliberately; never save a partial object over the complete document.

**Acceptance:** Save intelligence settings, restart, and load identical values. Save general settings and prove intelligence values remain unchanged. Concurrent updates do not lose sections. Malformed/legacy settings produce a controlled migration or error, not an unrecoverable startup loop.

### F-02 — High — Stale/incomplete data can drive entries and exits

**Confidence:** High.

**Evidence:** `core/orchestrator.py:849-891`; `paper_trading/simulator.py:620-691`; `src_tauri/backend/api/routes/trades.py:19-37`; `market/data_integrity.py:98-108`.

**Mechanism:** Entry has a partial 30-second cache-age check, but there is no signal expiry or entry-price drift limit. Position updates and exit logic accept any finite positive price. Manual orders accept `LIVE` with missing age or `LIVE`/`DELAYED` up to 300 seconds. Integrity eligibility checks only 1-hour data. REST snapshot timestamps represent local receipt time, not exchange event time.

**Impact:** Stale or partial data can trigger stops, take-profit, liquidation, funding, limit fills, or autonomous entries. A single-user paper simulator can therefore report invalid lifecycle outcomes.

**Required fix:** Introduce one market-data freshness policy with exchange event time, local receipt time, per-timeframe coverage, and allowed age by operation. Entries require fresh signal and price alignment; exits and liquidation fail closed when required data is stale. Do not label incomplete multi-timeframe data as live.

**Acceptance:** Tests prove stale, missing-age, future-skewed, and incomplete-timeframe data cannot enter or close positions. A stale feed leaves positions unchanged and emits a visible blocked-state event. Manual and autonomous paths use the same policy.

### F-03 — High — Adaptive and static risk limits diverge

**Confidence:** High.

**Evidence:** `paper_trading/simulator.py:425-426`; adaptive-risk orchestration and runtime-settings paths; daily-loss/open-limit validation paths.

**Mechanism:** The simulator calculates adaptive-capped leverage and then overwrites it with static `RiskManager.validate_leverage`. Slippage/final checks and daily-loss gates use static maxima. Effective daily-loss and total-open limits are not consumed consistently. Runtime settings update static risk but not the adaptive engine. The adaptive 0.1% floor can exceed a configured maximum below 0.1%.

**Impact:** Displayed or intended adaptive protection may not be the protection actually enforced. A lower admin limit can be silently exceeded.

**Required fix:** Compute one immutable effective risk policy per decision and pass it through sizing, execution, daily-loss, exposure, and UI. Runtime updates must reconfigure or explicitly restart both engines. Admin maxima must dominate adaptive floors.

**Acceptance:** Property tests demonstrate effective leverage never exceeds the minimum of static, adaptive, and admin limits. Reduced daily-loss and open-position limits block new risk immediately. UI, API, and simulator report the same effective values.

### F-04 — High — Inactive River candidate enters live inference

**Confidence:** High.

**Evidence:** `learning/live_service.py:670-718`; `learning/predictor.py:73-86`.

**Mechanism:** Live learning calls `learn_one`, assigns the River model directly to `predictor.river_model`, and persists it as inactive `CANDIDATE`. Predictor includes any non-`None` River model in an equal-weight RF/XGB/River ensemble.

**Impact:** Production inference changes without walk-forward validation, calibration, economic gates, champion promotion, or coherent model-version identity.

**Required fix:** Online updates must remain challengers until the same governance pipeline approves them. The predictor must load only the active registry composition and record a hash/version for every ensemble member.

**Acceptance:** An inactive River candidate cannot alter predictions. Promotion requires complete evidence and atomic activation. Prediction records identify the exact RF/XGB/River artifact hashes and weights used.

### F-05 — High — Model activation and rollback are not atomic or evidence-complete

**Confidence:** High.

**Evidence:** `learning/live_service.py:494-507`; `learning/trainer.py:211-223`; `learning/predictor.py:45-50`; `database/repositories.py:504-529`.

**Mechanism:** Database state is promoted before alias files and predictor reload. Three alias files are copied sequentially. Version is derived from newest RF file mtime. Rollback does not clear the old champion, select proven prior champions, mark the replacement, update aliases, and reload as one operation.

**Impact:** A crash or reload failure can leave registry, files, and runtime disagreeing. Rollback may restore an unproven model or fail to restore the prior champion.

**Required fix:** Stage artifacts, validate them, atomically publish one manifest/pointer, then reload. Persist a recovery journal with prior and candidate hashes. Rollback must select only records with complete prior promotion evidence.

**Acceptance:** Fault injection at every publication step leaves either the old or new complete ensemble active. Restart after interruption recovers deterministically. Rollback restores the exact prior registry, aliases, predictor, and version identity.

### F-06 — High — Legacy backtester has lookahead and non-executable fills

**Confidence:** High.

**Evidence:** `learning/backtest_engine.py:255-314`.

**Mechanism:** Historical selection includes the candle forming at simulated decision time. Signals use that candle’s close/high/low and fill at the same timestamp rather than the next executable open. Risk-limit `continue` statements can skip exit checks. Remaining positions close at entry price while costs are charged. Equity/daily loss exclude unrealized P&L. Regime comes from the live analyzer. Historical-data loading is effectively a no-op. “Out-of-sample” is another fixed-rules simulation, not a trained/optimized holdout.

**Impact:** Reported returns, drawdown, win rate, and strategy comparisons can be materially misleading.

**Required fix:** Mark legacy outputs research-only immediately. Implement next-bar executable pricing, chronological state, correct risk/exit ordering, MTM equity, historical regime, real data loading, and a genuine train/validation/holdout split.

**Acceptance:** Deterministic fixture tests prove no future candle influences a decision, fills occur only at executable timestamps, costs are symmetric, and equity includes unrealized P&L. Strategy Lab cannot present legacy outputs as validated performance.

### F-07 — High — Partial-trade history duplication corrupts recovery/accounting

**Confidence:** High.

**Evidence:** `database/repositories.py` trade-history persistence/recovery paths; `paper_trading/simulator.py` close paths.

**Mechanism:** `trade_history.position_id` is not unique. Full persistence updates the first matching row; partial/completed flows insert additional rows. Recovery sums raw rows.

**Impact:** One position can be counted multiple times, distorting realized PnL, fees, recovery balances, and performance metrics.

**Required fix:** Use one canonical position close record plus separate immutable partial-fill events, or enforce a unique position-close key and store partials separately. Recompute aggregates from canonical events.

**Acceptance:** Partial/full close sequences produce exactly one final position result. Recovery and analytics match simulator balances under randomized close sequences. Database constraints prevent duplicate final closes.

### F-08 — High — Backup and restore do not form one coherent recovery point

**Confidence:** High.

**Evidence:** `core/disaster_recovery.py`; `paper_trading` daily-equity persistence; `database/repositories.py` restore paths.

**Mechanism:** Backups omit `daily_equity_state.json`. Restore replaces the database without pausing/reloading orders, positions, balances, caches, settings, or predictor. WAL checkpoint failure is ignored before WAL/SHM deletion. Rollback copy semantics are incomplete. Atomic writers fsync files but not parent directories. Unmanifested legacy backups are accepted.

**Impact:** A “successful” restore can combine an old database with current runtime memory and current equity state, producing incorrect balances, risk limits, and positions.

**Required fix:** Define a versioned recovery bundle containing database, equity baseline, settings, model manifest, and checksums. Quiesce writes, checkpoint, validate, stage, atomically activate, then rebuild all runtime state from the bundle.

**Acceptance:** Restore is tested before/after activity, partial closes, open positions, and interruption. Post-restore balances, positions, daily baseline, settings, and model identity exactly match the captured point. Failed checkpoint aborts without deleting WAL.

### F-09 — High — Backend crashes after readiness are not recovered

**Confidence:** High.

**Evidence:** `blackmarket-desktop/src-tauri/src/backend.rs`.

**Mechanism:** Startup health supervision exists, but no post-ready monitor restarts a failed child or updates the UI to a recoverable error state.

**Impact:** A Python crash leaves the desktop open but nonfunctional, potentially with stale portfolio and market data.

**Required fix:** Supervise the full process lifetime with bounded restart/backoff, generation identity, health-based UI state, and a visible recovery action.

**Acceptance:** Kill the backend after readiness; the desktop detects it, shows unavailable state, restarts within policy, reauthenticates, and resynchronizes without duplicate orders.

### F-10 — High — Startup retry generations can race

**Confidence:** High.

**Evidence:** `blackmarket-desktop/src-tauri/src/backend.rs` startup/retry logic.

**Mechanism:** Retry threads are not generation-isolated. A stale thread can stop or replace the current child or token.

**Impact:** Recovery can terminate the healthy replacement backend or leave client/server authentication inconsistent.

**Required fix:** Use one supervisor task with generation IDs and cancellation. Only the current generation may mutate child state, token, or health.

**Acceptance:** Delayed stale startup callbacks cannot stop a newer child. Concurrent start/stop/recovery tests preserve one active generation and one valid token.

### F-11 — High — Workspace restore trusts unvalidated nested state

**Confidence:** High.

**Evidence:** desktop workspace persistence/restore code in `blackmarket-desktop/src`.

**Mechanism:** Nested dashboard state is blindly merged from local storage without schema, type, range, or version validation.

**Impact:** Malformed or stale state can break rendering, hide panels, or present invalid settings/trading state.

**Required fix:** Version the workspace schema, validate at the boundary, discard or migrate invalid fields explicitly, and keep security/risk settings server-authoritative.

**Acceptance:** Fuzzed/corrupt workspace files do not crash the app and cannot alter backend risk policy. Valid older versions migrate deterministically.

### F-12 — High — CORS omits PUT

**Confidence:** High.

**Evidence:** `src_tauri/backend/main.py:471-478`.

**Mechanism:** The allowlist omits `PUT`, while intelligence settings, assistant preferences, community edit, and research update routes use it.

**Impact:** Browser preflight fails for those operations even when the origin is allowed.

**Required fix:** Derive allowed methods from the actual route set or explicitly include required methods. Add preflight integration tests for every mutating route family.

**Acceptance:** Allowed-origin PUT preflight succeeds; disallowed origins and credentials remain rejected.

### F-13 — High — Position PATCH can widen risk without portfolio revalidation

**Confidence:** High.

**Evidence:** `src_tauri/backend/api/routes/positions.py:74-112`.

**Mechanism:** PATCH validates only the edited stop/target side relative to current price. It does not recompute trade risk, exposure, size, or unchanged bracket legs after market movement.

**Impact:** Users can create a position state that new-order controls would reject, undermining the risk invariant.

**Required fix:** Load the complete proposed position state and run the same effective risk, exposure, collateral, and bracket validation used for new orders under the simulator lock.

**Acceptance:** Any PATCH result that violates current risk policy is rejected atomically. Unchanged legs are revalidated against current mark price and effective limits.

### F-20 — High — First-champion gate conflict prevents ML bootstrap

**Confidence:** High.

**Evidence:** `learning/trainer.py:120-126,247-248`; `database/repositories.py:466-467`.

**Mechanism:** Trainer accepts `not_applicable_no_active_champion` as valid first-candidate evidence. Repository activation requires existing RF and XGB champions with status `ok`. A valid first candidate therefore passes trainer validation but cannot be activated.

**Impact:** The system cannot bootstrap the champion state required for autonomous inference.

**Required fix:** Define one promotion state machine. First-champion activation must require absolute validation/calibration/economic criteria but no nonexistent incumbent comparison. Later promotions require champion comparison.

**Acceptance:** A qualifying first candidate activates; a failing first candidate does not. Tests cover no incumbent, one incumbent, two incumbents, incomplete evidence, and rollback.

### F-27 — High release blocker — Local installer is unsigned and not release-bound

**Confidence:** High.

**Evidence:** `release-output/release-manifest.json`; `scripts/write_release_manifest.ps1:19-36`.

**Observed artifact:**

- Version: 1.0.0.
- Bytes: 110,870,138.
- SHA-256: `559f9cde6a2299ad2cfd8e96dd9e69e2cbdf1bd4aa82c617b5d279ffaaa1f6b5`.
- Source commit: `local-uncommitted`.
- Source branch: `local`.
- Workflow run: null.
- Signature: `NotSigned`.

**Impact:** The artifact cannot be tied to a reviewed commit or trusted publisher, and users cannot verify an Authenticode signer.

**Required fix:** Produce the candidate from a clean tagged commit in CI, require signing policy, fail manifest generation on unexpected unsigned status, and publish exact hash/run/signature provenance.

**Acceptance:** Manifest identifies immutable commit, tag, workflow run, toolchain, and valid signer. Hash matches the published artifact. Publication fails if signature or provenance is missing.

### F-29 — High — Runtime artifacts and CI trigger mismatch undermine provenance

**Confidence:** High.

**Evidence:** tracked `.next`, `data`, `logs`, `models`, `release-output`, build-info, and egg-info; `.github/workflows/desktop-ui-checks.yml:3-11`.

**Mechanism:** Main CI runs only for pushes/PRs targeting `black-market-ai-beta` and `main`. The current branch is `Black-Market-AI-Beta-1.0.1`, so pushes to it do not trigger that workflow. Generated and user/runtime artifacts are tracked.

**Impact:** Current-branch changes can appear untested, and releases can include stale generated content or sensitive local data.

**Required fix:** Align branch policy with the actual release branch, require checks before merge/release, add ignore rules, and untrack runtime/generated content safely after backup.

**Acceptance:** A push/PR to the active release branch runs all required checks. A clean checkout contains no user DB/log/model/backup/build output. Release artifacts are built only from tracked source and locked inputs.

### F-30 — Critical if not revoked — Historical Telegram token exposure

**Confidence:** High.

**Evidence:** `SECURITY.md:14` records a non-placeholder token in `.env.example` at historical commit `0415b531e14efa7e03c932a6c1e7ee8492105179`.

**Impact:** Anyone with repository history may possess a credential that can control the associated bot. Current `.env.example` is clean, but cleaning the current file does not revoke the historical token.

**Required fix:** Revoke the token, inspect bot activity and published artifacts/history, rotate any replacement, and add secret scanning to CI. Do not reproduce the value in reports or tickets.

**Acceptance:** Revocation is confirmed by the bot owner; no active credential remains in history accessible to untrusted users; CI blocks new high-confidence secret patterns.

### F-51 — High — Tagged release references a missing root release-notes file

**Confidence:** High.

**Evidence:** `.github/workflows/desktop-release.yml:113`; only `docs/RELEASE_NOTES.md` exists.

**Mechanism:** The final `gh release create` command uses `--notes-file RELEASE_NOTES.md` from repository root.

**Impact:** The workflow can complete expensive build/smoke/upload steps and then fail at draft-release creation.

**Required fix:** Use the tracked `docs/RELEASE_NOTES.md` path or deliberately add a root file. Validate release inputs before building.

**Acceptance:** A dry-run/tagged test proves notes exist and are read before build; release creation succeeds with the intended notes.

### F-52 — High — Tagged releases bypass main verification gates

**Confidence:** High.

**Evidence:** `.github/workflows/desktop-release.yml:40-52`; `.github/workflows/desktop-ui-checks.yml`.

**Mechanism:** The release workflow checks version metadata and builds/install-smokes, but does not run backend tests, desktop tests/lint, dependency audits, Rust unit tests, or responsive smoke. Those are in a separate branch-filtered workflow.

**Impact:** A tag can produce a draft release without current-head regression/security evidence.

**Required fix:** Reuse a required verification workflow or repeat critical gates in the release job. Require successful checks for the exact commit/tag before artifact creation.

**Acceptance:** Release cannot start or publish when any required test, lint, audit, compile, or smoke gate is missing/failed. CI displays the exact checked commit.

### F-53 — Critical if deployed — Legacy web proxy exposes shared privileged backend access

**Confidence:** High.

**Evidence:** `blackmarket-web/app/api/backend/[...path]/route.ts:68-70`; `blackmarket-web/app/api/identity/route.ts:12-25`; `blackmarket-web/lib/community-owner.ts:11-29`.

**Mechanism:** Any visitor can call the proxy, which injects the server-side backend bearer token. The identity cookie is an anonymous HMAC-signed UUID, not an account login or tenant boundary. Same-origin mutation checks and rate limiting do not provide user authentication.

**Impact:** If the legacy web app is deployed with backend credentials, visitors can exercise privileged local/backend APIs under the shared token.

**Required fix:** Do not deploy this proxy. If web access is required, design real authentication, per-user authorization, tenant isolation, token scoping/revocation, and a separate least-privilege backend boundary.

**Acceptance:** No public deployment exists without account authentication and authorization tests. The shared backend token is never exposed through an anonymous proxy. Unauthenticated requests cannot read or mutate privileged state.

### F-54 — Medium — Installer smoke is network-dependent and overstates readiness

**Confidence:** High for call path; medium for observed CI behavior because CI was not run.

**Evidence:** `core/orchestrator.py:257-295`; `exchange/market_discovery.py:22-23,180-192`; `.github/workflows/desktop-release.yml:66-77`; `src_tauri/backend/main.py:498-504`.

**Mechanism:** Startup calls public Binance metadata discovery. Smoke accepts `websocket_connected`, which means the internal manager is running, not that a Binance stream is connected or fresh.

**Impact:** Packaging tests can fail because of external availability, while passing smoke does not prove market-data readiness.

**Required fix:** Add a hermetic fixture/mock startup mode for packaging tests. Run live public-stream acceptance separately and require event-time freshness.

**Acceptance:** Clean install/start/shutdown/uninstall passes without network. A separate explicit live test proves recent accepted Spot/Futures payloads and fails on stale data.

---

## 9. P1/P2/P3 consolidated finding register

### 9.1 P1 — correctness, reliability, and data contracts

| ID | Severity | Finding and evidence | Impact | Required acceptance |
|---|---|---|---|---|
| F-14 | Medium | Unicode symbols are discovered/registered but rejected by ASCII-only `valid_symbol`; `exchange/market_discovery.py:123-125,168-170`; `market/data_reliability.py:12` | Repeated candle failures and incomplete coverage | One symbol contract applied at discovery, registry, scanner, API, and UI |
| F-15 | High | `trend` can be unbound when a later strategy returns a signal; `intelligence/intelligence_core.py:97-99` | Runtime exception and lost scan results | Initialize/compute regime independently of first-signal control flow; branch tests |
| F-16 | Medium | Dashboard calls `get_recent_alerts(limit=8)`; method accepts other args; `terminal/dashboard.py:1367`; `monitoring/drift_monitor.py:738-743` | Repeated dashboard refresh errors | Correct API and a dashboard refresh test |
| F-17 | Medium | Clean WS disconnect reconnects without backoff; health can survive rejected payloads; timestamps update before dispatch | Churn, false health, hidden stalls | Backoff all reconnect paths; health from recent accepted event-time payloads |
| F-18 | Medium | EventBus overflow drops with no caller-visible failure/backpressure/retry; persisted events are not replayed | Silent event loss and incomplete recovery | Durable outbox/inbox, explicit overflow state, replay/resume |
| F-19 | Medium | Two snapshots/minute imply about 5,760 rows/day; 1,000 events represent roughly 8.7 hours before other traffic | Actionable history is crowded out | Retention/aggregation policy and separate snapshot storage |
| F-21 | Medium | Realtime intelligence records are process-local; task status changes do not publish/persist/notify | Monitoring disappears on restart and is invisible to clients | Durable task/event lifecycle with notifications |
| F-22 | High | Manual order creation and close/partial-close do not check `PAPER_TRADING_ENABLED`; autonomous execution does | Global paper-trading disable can be bypassed through manual API paths | Enforce the same switch under the simulator lock for every mutation |
| F-23 | High conditional | Shared-token remote mode has no per-user scopes or revocation | Appropriate only for trusted single-user use | Do not expose as multi-user; add identity/scopes/revocation if remote users are supported |
| F-24 | Medium | `requestJson` swallows failures as null; analytics can mark loaded despite partial failures; overlapping refreshes overwrite newer results; health flaps tear down UI | Stale/incorrect UI with hidden errors | Typed error states, request generation IDs, cancellation, coherent readiness |
| F-26 | Verification gap closed for compile | Rust compile passed in isolation after creating required resource path; full bundle not produced | Packaging remains unverified | Produce real backend resources and NSIS candidate in clean CI |
| F-28 | Medium | Root requirements omit FastAPI/Starlette/Uvicorn/HTTPX; pyproject ranges differ; Python dependencies are not fully hash-locked; web lock has 57/91 records missing `resolved`/`integrity` | Non-reproducible environments and weaker download integrity | One canonical fully resolved/hash-locked dependency set; regenerate web lock |
| F-31 | Medium | Health checks omit queue drops, task crashes, backup freshness, learning liveness, and data quality | Green health can hide degraded operation | Readiness/liveness separated; component SLOs and synthetic checks |
| F-32 | Medium | Synchronous SQLite/model/backup work runs inside async loops; backup copy/gzip/hash/integrity can block event processing | Latency spikes and watchdog/health instability | Move blocking work to bounded workers; measure event-loop lag |
| F-33 | High | Timeframe allowlists/contracts diverge across config, schema, candle manager, scanner, intelligence, API, and UI | Wrong data horizons and misleading analytics | One shared timeframe enum/contract with boundary tests |
| F-34 | High | Integrity checks only 1h freshness/continuity before analysis; other timeframes may be stale/failed but labeled live | Invalid multi-timeframe signals | Per-timeframe completeness/freshness gate before inference |
| F-35 | Medium | Strategy evolution calculates changed parameters but does not inject them into backtester or deploy them; safety validation is mutable/bypassable | “Evolution” does not affect production behavior | Server-owned immutable candidate config and atomic approved deployment |
| F-36 | High | Strategy Lab/comparison/DNA/regime-return modules contain metric, timeframe, cost, and unit defects; comparison can multiply fetch work | Incorrect research conclusions and API amplification | Correct metric contracts, shared cost model, bounded comparison, fixture tests |
| F-37 | Medium | NLU recognizes constraints but runtime passes only symbol/market/timeframe to tools; `assistant_nlu.py:173-176`; `assistant_runtime.py:139-143` | Assistant silently ignores user requirements | Pass validated constraints end-to-end and test them |
| F-38 | Medium | Community secret scan checks keys but not credential-like values; shared-analysis scan differs; backtest provenance is not bound to published rules/config | Data exposure and untrustworthy shared evidence | Recursive value scanning and signed/server-verifiable provenance |
| F-39 | High | Lazy UTC-day rollover can exclude already-occurred activity; missing-baseline reconstruction ignores today’s movement on positions opened yesterday | Incorrect daily-loss gating and equity | Eager day rollover and complete MTM baseline reconstruction |
| F-40 | Medium | Futures equity uses last trade while funding/liquidation use mark | Inconsistent PnL, margin, and risk | One mark-price source for MTM, funding, liquidation, and equity |
| F-41 | Medium | Tick/step/precision/min-notional are loaded but not enforced | Impossible or misleading simulated fills | Enforce exchange filters before persistence and execution |
| F-42 | Medium | `RECOVERY_REVIEW` orders have no API resolution workflow | Permanent stuck orders and unclear balances | Explicit review/cancel/resolve actions with audit events |
| F-43 | Medium | Telegram dedup hash is recorded before successful delivery; retry manager is not fed | Lost notifications after transient failure | Commit dedup after delivery or use durable retry state |
| F-44 | Medium | Browser-mode community requests omit required owner header | Browser community mutations fail or lose ownership | Shared client applies owner header consistently with tests |
| F-45 | Medium latent | `backendClient.ts:115` accepts absolute URLs while attaching desktop auth | Latent token-exfiltration hazard if an absolute untrusted URL is supplied | Reject non-loopback/absolute URLs whenever desktop auth is attached |
| F-46 | Medium | UI labels Cutler RSI as “RSI (14)” | Indicator semantics differ from user expectation | Implement Wilder RSI or label Cutler RSI explicitly |
| F-47 | Medium | Analysis volume is fetched into `data.volume`; UI reads `data.volumeAnalytics` | Volume panel does not reflect fetched data | One response contract and integration test |
| F-48 | Medium | Dialogs lack focus trap/restore; invalid nested tables; mouse-only rows; missing captions/scope; chart lacks text equivalent; color/title reliance; tiny type/controls | Accessibility and usability failures | WCAG-oriented keyboard/focus/semantic/contrast review and tests |
| F-49 | Low | God files, unreachable panels, dead `MarketChart`/`marketStore`, unused React Query, duplicate local-auth TS/JS | Maintenance burden and false coverage | Remove unreachable code or document ownership; consolidate contracts |
| F-50 | Medium | Watchdog flake; weak assertions; scanner failure test misses failure path; sparse integration/E2E/accessibility tests | Regressions can pass CI | Deterministic timing tests, mutation/branch coverage, end-to-end gates |

### 9.2 Additional release and legacy-web findings

| ID | Severity | Finding | Required action |
|---|---|---|---|
| R-01 | High if scripts used | `build_release.sh` can include generated/private content and deletes `dist`; PowerShell variant misses some exclusions; both overwrite packaged proprietary license | Quarantine from supported release path; explicit allowlist packaging; never overwrite license |
| R-02 | Medium | Install helpers accept Python 3.10 while project requires 3.12+; test wrappers run live tests and some do not propagate failure | Standardize Python 3.12+ and `.venv`; non-live defaults; reliable exit codes |
| R-03 | Medium | Release actions are tag-pinned; runners/toolchain/Playwright float; no protected environment, SBOM, provenance attestation, Cargo audit, secret job, or signing gate | Pin by commit SHA where practical; protected release environment; SBOM/attestation/audits/signing |
| R-04 | Medium | Legacy proxy defines `readResponseLimited` but buffers `upstream.text()` before enforcing 2 MiB; SSE bypasses limit and shares 15s timeout | Streaming bounded reader and separate SSE timeout if source is retained |
| R-05 | Medium conditional | Proxy rate-limit key trusts spoofable forwarding headers and evicts active buckets at cap | Trusted-proxy configuration and safe bucket policy |
| R-06 | Low/medium conditional | Community-owner token has no server-side expiry | Add signed expiry and replay policy if retained |
| R-07 | Medium conditional | Legacy web lacks explicit CSP/frame/HSTS/referrer policy | Add security headers or remove deployment path |
| R-08 | Low | Version checker omits some manifests/docs; legacy scripts retain 1.0.0 defaults; Cargo metadata has placeholder author/license/repository | Complete metadata and one version source |

---

## 10. Security assessment

### 10.1 Confirmed safety boundaries

The audit found no evidence of:

- Binance order endpoints.
- Binance API-key authentication.
- Request signing for private exchange endpoints.
- Private account streams.
- Automatic real-money execution.
- Model-controlled mutation of hard risk limits.
- Direct SQL injection, arbitrary restore endpoint, or confirmed RCE in the audited paths.
- `dangerouslySetInnerHTML`, direct `innerHTML`, or unguarded `target="_blank"` in the scanned desktop source.

Positive controls include:

- Constant-time bearer comparison.
- Remote-mode token length and loopback/wildcard binding validation.
- Per-IP HTTP/WebSocket attempt limiting.
- WebSocket authentication before manager registration.
- Explicit CORS origin allowlist and disabled credentials.
- Pydantic extra-field rejection in important request models.
- SQLite WAL/FULL synchronization/foreign keys.
- Atomic runtime-settings file replacement with fsync.
- Backup gzip/integrity/SHA-256.
- Allowlisted read-only assistant tools.
- Token-derived community ownership.
- Restrictive desktop CSP.
- No custom shell/filesystem Tauri permissions.
- Desktop token kept in memory; Vite proxy strips incoming auth and injects token under strict checks.
- Frontend/backend diagnostics redaction.

### 10.2 Security risks requiring action

1. Historical Telegram credential exposure: revoke before any release.
2. Conditional legacy web privileged proxy: do not deploy.
3. Local model artifact loading via `joblib.load`: treat local files as trusted-code boundaries; verify hashes/provenance and restrict write access.
4. Shared-token remote mode: suitable only for a trusted single user, not multi-user authorization.
5. Absolute-URL auth attachment in desktop client: close the latent exfiltration path.
6. Community/shared-analysis scanning and provenance: validate values, not only keys; bind evidence to exact strategy/config.
7. Runtime settings concurrency: serialize read-modify-write and use one schema.
8. WebSocket controls: add Origin validation, heartbeat/pong deadline, frame-size/global connection limits, and replay/resume semantics.
9. HTTP controls: add global body-size limits and explicit loopback enforcement for internal shutdown.
10. Provider redirects: retain and test SSRF checks at every redirect.

### 10.3 Data protection and privacy

The local database, logs, models, settings, equity state, and backups are not application-encrypted. This can be acceptable for a single-user local tool, but it must be stated clearly. These artifacts should not be committed, bundled into source archives, or uploaded to diagnostics without explicit redaction and consent.

---

## 11. Upgrade roadmap and acceptance gates

### Phase 0 — Containment and evidence preservation

**Goal:** Prevent credential/release exposure and preserve a trustworthy baseline.

1. Revoke the historical Telegram token and inspect bot activity.
2. Freeze public release and legacy web deployment.
3. Back up database, logs, models, settings, equity state, and current installer outside the repository.
4. Record exact HEAD, dirty-state inventory, artifact hash, and dependency versions.
5. Add secret scanning and required branch checks.

**Exit criteria:** No active historical credential; no public privileged proxy; exact baseline and backups exist; active branch runs required CI.

### Phase 1 — Runtime safety and startup reliability

**Goal:** Make startup, settings, data freshness, risk, and desktop recovery fail closed.

1. Fix F-01 settings schema/persistence.
2. Implement one freshness policy for entries, exits, funding, liquidation, and limits.
3. Implement one effective risk policy and remove adaptive-cap overwrites.
4. Revalidate complete position state on PATCH.
5. Add post-ready backend supervision and generation isolation.
6. Fix CORS PUT and workspace schema validation.
7. Make readiness/liveness reflect real data and worker health.

**Exit criteria:** Gate A tests pass; stale data cannot trade; effective limits cannot be exceeded; settings survive restart; backend crash recovery is demonstrated.

### Phase 2 — Model, backtest, and accounting integrity

**Goal:** Ensure research and learning outputs are trustworthy and recoverable.

1. Resolve first-champion activation state machine.
2. Keep River inactive until promoted.
3. Make activation/rollback atomic and manifest-identified.
4. Correct challenger validation fit behavior and feature/timestamp semantics.
5. Replace or quarantine legacy backtester outputs.
6. Correct partial-trade history and daily-equity rollover/reconstruction.
7. Build a coherent versioned backup/restore bundle and runtime reload.
8. Enforce Futures mark price and exchange market filters.

**Exit criteria:** Gate B tests pass; no inactive model affects inference; no future data affects backtests; randomized close/recovery sequences reconcile exactly; restore reproduces a complete recovery point.

### Phase 3 — Feature completion and user correctness

**Goal:** Make retained features coherent, observable, and accessible.

1. Unify symbol/timeframe contracts and scanner eligibility.
2. Fix intelligence control flow, weighting, and dedup.
3. Add durable event outbox/inbox, replay, and retention.
4. Fix dashboard drift API, realtime task durability, Telegram retry/dedup, and recovery-review workflow.
5. Correct Strategy Lab/evolution/assistant/community/research contracts.
6. Fix frontend silent failures, refresh races, volume state, owner headers, and RSI labeling.
7. Complete keyboard/focus/table/chart/contrast accessibility.
8. Remove dead code and split oversized safety-critical modules without changing behavior.

**Exit criteria:** Gate C tests pass; retained APIs/UI agree; events are durable; assistant constraints are honored; accessibility acceptance is documented.

### Phase 4 — Reproducible signed release

**Goal:** Produce a release that can be independently verified and safely installed.

1. Create one canonical hash-locked Python dependency set and regenerate the web lockfile.
2. Pin CI actions/toolchains and add Cargo tests/audit, secret scanning, SBOM, and provenance.
3. Fix release-notes path and require main verification gates.
4. Make installer smoke hermetic; add separate live-data acceptance.
5. Build real backend resources and NSIS candidate from a clean tagged commit.
6. Require Authenticode signing and exact manifest provenance.
7. Test clean install, upgrade, reinstall, uninstall, data preservation, and crash recovery on supported Windows versions.
8. Rebuild documentation from the accepted commit and artifact only.

**Exit criteria:** Gate D passes; signed installer hash/commit/run/signer match; clean-machine matrix passes; no unresolved P0/P1 release blocker remains.

### Release gates

| Gate | Required evidence |
|---|---|
| A — Runtime safety | Startup/settings, freshness, effective risk, position PATCH, desktop supervision, CORS/workspace tests |
| B — Data/model integrity | Promotion/rollback, backtest causality, trade accounting, daily equity, backup/restore, event durability |
| C — Feature quality | API/UI contracts, assistant/Strategy Lab/community correctness, accessibility, performance, observability |
| D — Release | Signed clean-CI artifact, exact provenance, hermetic install smoke, live-data acceptance, upgrade/uninstall matrix |

---

## 12. Release-readiness decision

### Current verdict

**No-Go for public release, validated trading claims, or legacy web deployment.**

The project has meaningful engineering assets and a credible path to improvement, but current evidence does not support a claim that the complete product works safely end-to-end. The decisive issues are:

- Startup can be broken by a valid settings update.
- Market-data freshness is not uniformly enforced at execution/exit boundaries.
- Effective risk limits diverge from intended adaptive limits.
- Model governance is bypassed by River and cannot bootstrap a first champion cleanly.
- Backtest and Strategy Lab outputs have decision-critical semantic defects.
- Trade history, daily equity, and restore can produce inconsistent accounting.
- Desktop backend failures are not recovered after readiness.
- Release provenance/signing/CI are incomplete.
- A historical Telegram token and conditional privileged web proxy create security exposure.

### Conditional local-research use

Local supervised research use may continue only if:

- Real-money configuration remains rejected.
- The historical Telegram token is revoked.
- Runtime data is backed up.
- Legacy/backtest metrics are treated as unvalidated research output.
- Autonomous paper trading is not represented as validated while no active champion exists.
- Users do not rely on stale/incomplete data or unresolved recovery states.

---

## 13. Unknowns and next validation work

| Unknown | Why it matters | Next evidence |
|---|---|---|
| Exact remote CI status for HEAD | Local tests do not prove configured runners/workflows | Run required workflows on the active branch and exact commit |
| Clean Windows install/upgrade/uninstall | Packaging can fail despite compile success | Automated clean-VM matrix with data preservation checks |
| Authenticode trust | Users cannot verify publisher | Signed candidate and signature validation |
| Full backend bundle contents | Empty resource-path compile does not prove PyInstaller output | Inspect bundle, imports, models, and restricted-PATH startup |
| Sustained Binance stream quality | Short/static evidence cannot prove reliability | Explicit live soak test with event-time freshness metrics |
| Interactive UI behavior | Build/tests do not prove feature correctness | Browser/WebView golden-path and edge-case session |
| Model economic validity | Current artifacts fail gates | Corrected walk-forward/calibration/economic evaluation and holdout |
| Recovery under interruption | Current tests do not prove every crash point | Fault injection across DB/files/runtime activation |
| Multi-user remote security | Current token model is single-user | Threat model and identity/scope/revocation design before exposure |
| Performance under load | Blocking async work is visible but not quantified | Event-loop lag, DB latency, memory, queue, and scan-duration benchmarks |

---

## 14. Appendix A — module and function coverage map

| Area | Key files | Responsibility and audit focus |
|---|---|---|
| Entry/orchestration | `core/orchestrator.py`; `src_tauri/backend/main.py`; `src_tauri/backend/bridge/orchestrator_bridge.py` | Runtime composition, lifespan, API translation, signal/event handling |
| Events/scheduling | `core/event_bus.py`; `core/scheduler.py`; `core/disaster_recovery.py` | Dispatch, durability, watchdog, retries, queues, backup/recovery |
| Exchange | `exchange/market_discovery.py`; `exchange/symbol_registry.py`; `exchange/websocket_manager.py`; public clients | Discovery, subscriptions, payload validation, reconnect, rate limits |
| Market data | `market/scanner.py`; `market/candle_manager.py`; `market/data_integrity.py`; `market/data_reliability.py`; analytics | Scanning, history, freshness, continuity, analytics |
| Intelligence | `intelligence/intelligence_core.py`; `intelligence/decision_engine.py`; validator/confidence/regime modules | Strategy generation, validation, ranking, regime |
| Learning | `learning/trainer.py`; `learning/live_service.py`; `learning/predictor.py`; `learning/model_manager.py`; `learning/backtest_engine.py` | Training, validation, promotion, inference, online learning, backtests |
| Trading/risk | `paper_trading/simulator.py`; `risk/*`; `src_tauri/backend/api/routes/trades.py`; `positions.py` | Sizing, execution, exits, accounting, manual/autonomous policy |
| Persistence | `database/connection.py`; `database/models.py`; `database/repositories.py` | Schema, transactions, event/prediction/trade/model/community persistence |
| Monitoring | `monitoring/drift_monitor.py`; `monitoring/health_monitor.py`; `core/observability.py` | Drift, health, structured logs, alerts |
| Assistant | `src_tauri/backend/assistant_*.py`; `assistant_tool_registry.py`; benchmarks | NLU, planning, tools, memory, feedback, provider interpretation |
| Notifications | `notifications/*`; Telegram/recovery helpers | Delivery, command authorization, retry/dedup |
| API routes | `src_tauri/backend/api/routes/*.py`; `schemas.py`; `realtime_intelligence.py`; WebSocket manager | Feature endpoints, validation, streaming, settings, community/research/evolution |
| Desktop services | `blackmarket-desktop/src/services/*` | API/WS clients, auth, diagnostics, market data, reconnect |
| Desktop UI | `blackmarket-desktop/src/App.tsx`; screens/components/stores; `App.css` | User workflows, state, charts, tables, settings, accessibility |
| Tauri | `blackmarket-desktop/src-tauri/src/*`; `tauri.conf.json`; capabilities | Process supervision, token, logs, health, window, packaging |
| Legacy web | `blackmarket-web/app/api/*`; `lib/*`; `next.config.ts` | Proxy, identity, community, rate limiting, retained wrapper |
| Release | `.github/workflows/*`; `scripts/*`; `pyproject.toml`; requirements; package manifests | Build, test, audit, package, sign, manifest, publish |
| Runtime evidence | `data/blackmarket.db`; `logs/blackmarket.log`; `models/validation/*.json`; `release-output/*` | Actual persisted state and artifact provenance |

---

## 15. Appendix B — stale claims corrected

The previous report at this path was dated 2026-11-26 and used baseline `466dbc7`. It must not be read as current-head status.

| Previous claim | Current evidence |
|---|---|
| 684/684 backend tests pass | Earlier current-source run had one watchdog failure; later clean run passed 713 selected tests |
| AdaptiveRiskEngine never instantiated | Current orchestrator instantiates and attaches it; enforcement divergence remains |
| DriftMonitor disconnected | Current orchestrator instantiates it; dashboard API and metric coverage remain defective |
| EventBus persistence failure kills bus loop | Current source catches persistence failure; overflow loss/no replay remain |
| Scanner never removes handler on stop | Current scanner removes the handler |
| Assistant tools endpoint lacks import | Current route imports `create_default_registry` |
| Market-analysis evidence allowlist strips all analytics | Current route uses actual analytics keys |
| Profit factor returns non-JSON infinity | Current bridge returns `None` |
| Non-ASCII shutdown token raises TypeError | Current shutdown path guards ASCII |
| Frontend WebSocket callbacks never fire | Current service callback handling is fixed |
| Health always reports paper trading active | Current health path is dynamic |
| Trade/activity limits lack lower bounds | Current `trades.py` uses `Query(100, ge=1, le=1000)` |
| Market updates never check limit orders | Current orchestrator calls `check_limit_orders()`; freshness remains defective |
| Adaptive regime is always UNKNOWN | Current live learning records a classified regime |
| Next.js source exists only in working tree | Source is tracked; “legacy/reference source excluded from supported workflows” is accurate |
| Historical installer/test counts describe current source | Documents conflict on artifact hashes/sizes and test counts; use this report’s observed evidence |

---

## 16. Appendix C — finding index

| ID | Short title | Primary gate |
|---|---|---|
| F-01 | Settings schema collision | A |
| F-02 | Stale/incomplete execution and exits | A |
| F-03 | Adaptive/static risk divergence | A |
| F-04 | Inactive River in live inference | A/B |
| F-05 | Non-atomic activation/rollback | B |
| F-06 | Backtester lookahead/fills | B |
| F-07 | Duplicate partial-trade history | B |
| F-08 | Incoherent backup/restore | B |
| F-09 | No post-ready backend recovery | A |
| F-10 | Retry generation race | A |
| F-11 | Unvalidated workspace restore | A |
| F-12 | CORS PUT omission | A |
| F-13 | Position PATCH risk widening | A |
| F-14 | Unicode discovery/validator mismatch | B |
| F-15 | Unbound `trend` | B |
| F-16 | Dashboard drift API TypeError | C |
| F-17 | WebSocket churn/health | B/C |
| F-18 | EventBus loss/no replay | B |
| F-19 | Snapshot event crowding | B/C |
| F-20 | First-champion gate conflict | A/B |
| F-21 | Volatile realtime monitoring | C |
| F-22 | Manual trading bypasses global switch | A |
| F-23 | Shared-token remote authorization | C |
| F-24 | Frontend silent failures/races | C |
| F-25 | Legacy web TypeScript failure | C |
| F-26 | Rust compile/full bundle evidence | D |
| F-27 | Unsigned local artifact | D |
| F-28 | Dependency reproducibility | D |
| F-29 | Tracked artifacts/CI branch mismatch | D |
| F-30 | Historical Telegram token | A/D |
| F-31 | Superficial health checks | C |
| F-32 | Blocking async work | C |
| F-33 | Timeframe contract divergence | B |
| F-34 | Per-timeframe freshness missing | A/B |
| F-35 | Evolution not deployed | C |
| F-36 | Strategy Lab semantic defects | B/C |
| F-37 | Assistant constraints ignored | C |
| F-38 | Community scanning/provenance | C |
| F-39 | Daily-equity rollover/reconstruction | B |
| F-40 | Last-trade vs mark inconsistency | B |
| F-41 | Market filters not enforced | B |
| F-42 | Unresolved recovery-review orders | C |
| F-43 | Telegram dedup before delivery | C |
| F-44 | Browser owner header omission | C |
| F-45 | Absolute-URL auth hazard | C |
| F-46 | RSI semantic mismatch | C |
| F-47 | Volume analytics state disconnect | C |
| F-48 | Accessibility gaps | C |
| F-49 | Complexity/dead code | C |
| F-50 | Flaky/weak tests | D |
| F-51 | Missing release-notes path | D |
| F-52 | Tagged release bypasses gates | D |
| F-53 | Legacy privileged web proxy | A/D |
| F-54 | Network-dependent installer smoke | D |

---

## 17. Appendix D — diagram index

Canonical Graphviz sources and evidence notes are in `docs/diagrams/`:

- [Current-state architecture](diagrams/current-state-architecture.dot).
- [Market-to-paper-trade flow](diagrams/market-to-paper-trade-flow.dot).
- [Deployment and release topology](diagrams/deployment-release-topology.dot).
- [Risk and remediation priority map](diagrams/risk-priority-map.dot).
- [Evidence and regeneration notes](diagrams/README.md).

The diagrams separate confirmed source/runtime evidence from unverified release or runtime branches. No rendered SVG/PNG is included because Graphviz was unavailable locally.

---

## 18. Disclaimer

This is a software-engineering audit, not financial advice, an investment recommendation, a guarantee of profitability, or a certification of trading safety. Market data, model predictions, backtests, and paper-trading results may be wrong or incomplete. The application should remain limited to public market data and simulated activity until independent validation and release gates are satisfied.
