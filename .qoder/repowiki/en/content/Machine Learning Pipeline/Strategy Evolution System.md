# Strategy Evolution System

<cite>
**Referenced Files in This Document**
- [strategy_evolution.py](file://learning/strategy_evolution.py)
- [evolution_service.py](file://learning/evolution_service.py)
- [backtest_engine.py](file://learning/backtest_engine.py)
- [strategy_lab.py](file://learning/strategy_lab.py)
- [strategy_dna.py](file://learning/strategy_dna.py)
- [base_strategy.py](file://strategies/base_strategy.py)
- [strategy_selector.py](file://intelligence/strategy_selector.py)
- [controlled_evolution.py](file://core/control led_evolution.py)
- [evolution.py](file://src_tauri/backend/api/routes/evolution.py)
</cite>

## Table of Contents
1. Introduction
2. Project Structure
3. Core Components
4. Architecture Overview
5. Detailed Component Analysis
6. Dependency Analysis
7. Performance Considerations
8. Troubleshooting Guide
9. Conclusion

## Introduction
This document explains the Strategy Evolution System: a controlled, safety-first mechanism that continuously experiments with strategy parameters, validates them through historical backtesting and shadow testing, promotes only safe improvements to live paper trading, and automatically rolls them back if post-promotion performance degrades. It also documents related components such as deterministic strategy lab backtesting, behavioral DNA diagnostics, and the human-approved assistant configuration evolution subsystem.

The system is designed for non-expert users while remaining precise enough for engineers. It emphasizes:
- Safety boundaries that cannot be modified by evolution.
- Strict acceptance criteria across backtests and shadow tests.
- Out-of-sample validation and walk-forward checks.
- Automatic rollback on degradation.
- Auditable experiment registry and proposal lifecycle.

## Project Structure
The Strategy Evolution System spans several modules:

- Learning layer:
  - `learning/strategy_evolution.py`: Experiment engine, acceptance gates, promotion/rollback.
  - `learning/evolution_service.py`: Always-on background loop orchestrating experiments.
  - `learning/backtest_engine.py`: Historical backtester with realistic costs and out-of-sample evaluation.
  - `learning/strategy_lab.py`: Deterministic single-strategy lab backtesting.
  - `learning/strategy_dna.py`: Behavioral drift diagnostics between backtests and paper trading.

- Strategy runtime:
  - `strategies/base_strategy.py`: Base class exposing tunable parameter overrides.
  - `intelligence/strategy_selector.py`: Adaptive weighting by regime and performance.

- Human-controlled evolution:
  - `core/controlled_evolution.py`: Proposal, approval, versioning, and rollback for assistant intelligence settings.
  - `src_tauri/backend/api/routes/evolution.py`: Authenticated API endpoints for proposals and versions.

```mermaid
graph TB
subgraph "Learning"
SE["StrategyEvolutionEngine"]
ES["StrategyEvolutionService"]
BE["HistoricalBacktester"]
SL["StrategyLab"]
SD["StrategyDNA"]
end
subgraph "Strategies"
BS["BaseStrategy"]
SS["StrategySelector"]
end
subgraph "Controlled Evolution"
CE["ControlledEvolution"]
EA["Evolution API Routes"]
end
ES --> SE
SE --> BE
BE --> BS
SS --> BS
SL --> BS
SD --> SL
EA --> CE
```

**Diagram sources**
- [strategy_evolution.py:134-168](file://learning/strategy_evolution.py#L134-L168)
- [evolution_service.py:57-84](file://learning/evolution_service.py#L57-L84)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_lab.py:159-176](file://learning/strategy_lab.py#L159-L176)
- [strategy_dna.py:224-279](file://learning/strategy_dna.py#L224-L279)
- [base_strategy.py:12-23](file://strategies/base_strategy.py#L12-L23)
- [strategy_selector.py:9-30](file://intelligence/strategy_selector.py#L9-L30)
- [controlled_evolution.py:114-163](file://core/controlled_evolution.py#L114-L163)
- [evolution.py:42-79](file://src_tauri/backend/api/routes/evolution.py#L42-L79)

**Section sources**
- [strategy_evolution.py:1-168](file://learning/strategy_evolution.py#L1-L168)
- [evolution_service.py:1-84](file://learning/evolution_service.py#L1-L84)
- [backtest_engine.py:1-149](file://learning/backtest_engine.py#L1-L149)
- [strategy_lab.py:1-176](file://learning/strategy_lab.py#L1-L176)
- [strategy_dna.py:1-79](file://learning/strategy_dna.py#L1-L79)
- [base_strategy.py:1-23](file://strategies/base_strategy.py#L1-L23)
- [strategy_selector.py:1-30](file://intelligence/strategy_selector.py#L1-L30)
- [controlled_evolution.py:1-67](file://core/controlled_evolution.py#L1-L67)
- [evolution.py:1-41](file://src_tauri/backend/api/routes/evolution.py#L1-L41)

## Core Components
- StrategyEvolutionEngine: Creates experiments, runs backtests, evaluates acceptance criteria, starts shadow tests, promotes accepted experiments, and supports rollback.
- StrategyEvolutionService: Background loop that samples tunable parameters, triggers experiments, manages shadow testing windows, applies promotions to live strategies, and observes post-promotion accuracy.
- HistoricalBacktester: Chronological simulation with realistic fees, slippage, spread, funding, liquidation, drawdowns, Sharpe/Sortino/Calmar ratios, and out-of-sample holdout evaluation.
- StrategyLab: Deterministic single-strategy backtesting over completed bars with conservative stop-first intrabar logic.
- StrategyDNA: Compares historical backtest behavior with recent paper-trading behavior and flags statistically meaningful degradation.
- BaseStrategy: Exposes a flat parameter override interface used by evolution to tune indicators without changing source code.
- ControlledEvolution: Human-approved proposal workflow for assistant intelligence configuration changes, including benchmark gating and versioned rollbacks.
- Evolution API Routes: Authenticated FastAPI endpoints for weakness detection, proposal creation, listing, approval, version listing, and rollback.

**Section sources**
- [strategy_evolution.py:134-168](file://learning/strategy_evolution.py#L134-L168)
- [evolution_service.py:57-84](file://learning/evolution_service.py#L57-L84)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_lab.py:159-176](file://learning/strategy_lab.py#L159-L176)
- [strategy_dna.py:157-222](file://learning/strategy_dna.py#L157-L222)
- [base_strategy.py:12-23](file://strategies/base_strategy.py#L12-L23)
- [controlled_evolution.py:114-163](file://core/controlled_evolution.py#L114-L163)
- [evolution.py:42-79](file://src_tauri/backend/api/routes/evolution.py#L42-L79)

## Architecture Overview
The evolution pipeline enforces strict safety and evidence-based promotion:

```mermaid
sequenceDiagram
participant Orchestrator as "Orchestrator"
participant Service as "StrategyEvolutionService"
participant Engine as "StrategyEvolutionEngine"
participant Backtester as "HistoricalBacktester"
participant Strategies as "Live Strategies"
participant Registry as "ExperimentRegistry"
Orchestrator->>Service : run()
Service->>Service : _sample_changes()
Service->>Engine : generate_experiment()
Service->>Engine : run_backtest(lookback_days)
Engine->>Backtester : set_strategy_params(changes)
Backtester-->>Engine : BacktestResult
Engine->>Engine : compare vs baseline
Engine->>Engine : evaluate_backtest_criteria()
alt Passed
Service->>Engine : start_shadow_test()
Service->>Service : state = shadow_testing
Service->>Engine : evaluate_shadow_test(days, perf)
alt Accepted
Service->>Engine : promote_experiment()
Service->>Strategies : apply params
Service->>Service : state = observing
Service->>Service : monitor labeled accuracy
alt Accuracy drops
Service->>Engine : rollback_experiment()
Service->>Strategies : clear params
end
else Rejected
Service->>Service : state = idle
end
else Failed
Service->>Service : state = idle
end
Service->>Registry : save_experiment(config, result)
```

**Diagram sources**
- [evolution_service.py:87-121](file://learning/evolution_service.py#L87-L121)
- [evolution_service.py:125-183](file://learning/evolution_service.py#L125-L183)
- [evolution_service.py:207-275](file://learning/evolution_service.py#L207-L275)
- [evolution_service.py:279-310](file://learning/evolution_service.py#L279-L310)
- [evolution_service.py:313-356](file://learning/evolution_service.py#L313-L356)
- [strategy_evolution.py:206-236](file://learning/strategy_evolution.py#L206-L236)
- [strategy_evolution.py:264-329](file://learning/strategy_evolution.py#L264-L329)
- [strategy_evolution.py:331-412](file://learning/strategy_evolution.py#L331-L412)
- [strategy_evolution.py:548-562](file://learning/strategy_evolution.py#L548-L562)
- [strategy_evolution.py:414-429](file://learning/strategy_evolution.py#L414-L429)
- [backtest_engine.py:151-162](file://learning/backtest_engine.py#L151-L162)

## Detailed Component Analysis

### StrategyEvolutionEngine
Responsibilities:
- Define immutable safety boundaries and an evolution space of tunable parameters.
- Generate experiments with lineage and baseline hashing.
- Run backtests with optional lookback anchoring to present.
- Compare test results against baseline metrics.
- Enforce backtest acceptance criteria (Sharpe improvement, drawdown limits, win rate, OOS consistency).
- Start shadow testing and evaluate rolling out-of-sample evidence.
- Promote accepted experiments into baseline configurations.
- Rollback accepted experiments when production degrades.

Key data structures:
- ExperimentConfig: experiment identity, type, name, description, baseline hash, parameter changes, status, version, parent lineage, testing thresholds, acceptance criteria.
- ExperimentResult: backtest/shadow results, comparison deltas, acceptance flag, rejection reason, evaluation timestamp.

Safety guarantees:
- Never rewrites source code.
- Never disables security controls.
- Never modifies SAFETY_BOUNDARIES.
- Minimum sample sizes enforced.
- Overfitting safeguards via out-of-sample and walk-forward checks.
- Automatic rollback on degradation.

```mermaid
classDiagram
class StrategyEvolutionEngine {
+generate_experiment(experiment_type, name, description, parameter_changes, parent_experiment_id)
+run_backtest(experiment_id, lookback_days)
+start_shadow_test(experiment_id)
+evaluate_shadow_test(experiment_id, days_completed, shadow_perf, baseline_perf)
+rollback_experiment(experiment_id) bool
+get_experiment_registry() list
-_validate_parameters(params)
-_apply_changes(changes) dict
-_run_baseline_backtest(lookback_days) dict
-_evaluate_backtest_criteria(result) bool
-_evaluate_shadow_criteria(result) bool
-_promote_experiment(experiment_id)
-_restore_baseline()
-_serialize_backtest_result(result) dict
-_compare_results(test, baseline) dict
-_get_shadow_performance(experiment_id) dict
-_get_baseline_shadow_performance(days) dict
-_compare_shadow_results(test, baseline) dict
}
class ExperimentConfig {
+experiment_id str
+experiment_type enum
+name str
+description str
+base_config_hash str
+parameter_changes dict
+created_at datetime
+status enum
+version int
+parent_experiment_id str
+min_backtest_trades int
+min_shadow_days int
+min_sample_size int
+min_sharpe_improvement float
+max_drawdown_degradation float
+min_win_rate_improvement float
+require_regime_consistency bool
}
class ExperimentResult {
+experiment_id str
+backtest_result dict
+shadow_result dict
+comparison dict
+accepted bool
+rejection_reason str
+evaluated_at datetime
}
StrategyEvolutionEngine --> ExperimentConfig : "creates"
StrategyEvolutionEngine --> ExperimentResult : "produces"
```

**Diagram sources**
- [strategy_evolution.py:96-132](file://learning/strategy_evolution.py#L96-L132)
- [strategy_evolution.py:134-168](file://learning/strategy_evolution.py#L134-L168)
- [strategy_evolution.py:206-236](file://learning/strategy_evolution.py#L206-L236)
- [strategy_evolution.py:264-329](file://learning/strategy_evolution.py#L264-L329)
- [strategy_evolution.py:331-412](file://learning/strategy_evolution.py#L331-L412)
- [strategy_evolution.py:548-562](file://learning/strategy_evolution.py#L548-L562)
- [strategy_evolution.py:414-429](file://learning/strategy_evolution.py#L414-L429)

**Section sources**
- [strategy_evolution.py:50-93](file://learning/strategy_evolution.py#L50-L93)
- [strategy_evolution.py:96-168](file://learning/strategy_evolution.py#L96-L168)
- [strategy_evolution.py:206-329](file://learning/strategy_evolution.py#L206-L329)
- [strategy_evolution.py:331-429](file://learning/strategy_evolution.py#L331-L429)
- [strategy_evolution.py:548-562](file://learning/strategy_evolution.py#L548-L562)

### StrategyEvolutionService
Responsibilities:
- Run an always-on background loop that periodically generates experiments.
- Sample tunable parameters from EVOLUTION_SPACE scalar keys.
- Trigger backtests and shadow testing; persist experiment state.
- Apply promoted parameters to live strategies via orchestrator bridge.
- Observe post-promotion labeled prediction accuracy and trigger automatic rollback if accuracy drops beyond threshold.

State machine:
- idle / waiting_for_history / shadow_testing / observing / error.

```mermaid
flowchart TD
Start(["Start cycle"]) --> CheckState{"State?"}
CheckState --> |shadow_testing| AdvanceShadow["Advance shadow window"]
CheckState --> |observing| ObservePromotion["Observe promotion accuracy"]
CheckState --> |idle/waiting/error| StartExperiment["Sample changes and start experiment"]
StartExperiment --> GenerateExp["Generate experiment"]
GenerateExp --> RunBT["Run backtest with lookback"]
RunBT --> BTPassed{"Backtest passed?"}
BTPassed --> |No| Reject["Reject experiment"]
BTPassed --> |Yes| ShadowTest["Start shadow test"]
ShadowTest --> WaitDays["Wait min_shadow_days"]
WaitDays --> EvaluateShadow["Evaluate shadow A/B"]
EvaluateShadow --> ShadowAccepted{"Shadow accepted?"}
ShadowAccepted --> |No| Reject
ShadowAccepted --> |Yes| Promote["Promote to live strategies"]
Promote --> Observe["Observe labeled accuracy"]
Observe --> Degradation{"Accuracy drop > threshold?"}
Degradation --> |Yes| Rollback["Rollback and clear params"]
Degradation --> |No| Continue["Continue observing"]
Reject --> Idle(["Return to idle"])
Rollback --> Idle
Continue --> End(["Next cycle"])
```

**Diagram sources**
- [evolution_service.py:87-121](file://learning/evolution_service.py#L87-L121)
- [evolution_service.py:125-183](file://learning/evolution_service.py#L125-L183)
- [evolution_service.py:184-203](file://learning/evolution_service.py#L184-L203)
- [evolution_service.py:207-275](file://learning/evolution_service.py#L207-L275)
- [evolution_service.py:279-310](file://learning/evolution_service.py#L279-L310)
- [evolution_service.py:313-356](file://learning/evolution_service.py#L313-L356)

**Section sources**
- [evolution_service.py:28-54](file://learning/evolution_service.py#L28-L54)
- [evolution_service.py:57-84](file://learning/evolution_service.py#L57-L84)
- [evolution_service.py:87-121](file://learning/evolution_service.py#L87-L121)
- [evolution_service.py:125-183](file://learning/evolution_service.py#L125-L183)
- [evolution_service.py:184-203](file://learning/evolution_service.py#L184-L203)
- [evolution_service.py:207-275](file://learning/evolution_service.py#L207-L275)
- [evolution_service.py:279-356](file://learning/evolution_service.py#L279-L356)

### HistoricalBacktester
Responsibilities:
- Validate historical data coverage before simulating.
- Isolate out-of-sample periods to prevent leakage.
- Simulate trades chronologically using closed candles only.
- Compute comprehensive metrics, drawdowns, risk ratios, and attribution.
- Support parameter sensitivity analysis and walk-forward validation.

Key behaviors:
- set_strategy_params applies flat evolution-space overrides to all strategies.
- _load_historical_data raises ValueError if no series covers at least 50% of the requested window.
- _simulate_backtest ensures entries are halted under daily loss or position caps, but exit management continues.
- _check_exit uses conservative stop-first intrabar logic.

```mermaid
flowchart TD
Start(["run_backtest(config)"]) --> LoadData["_load_historical_data()"]
LoadData --> CoverageOK{"Coverage OK?"}
CoverageOK --> |No| RaiseError["Raise ValueError"]
CoverageOK --> |Yes| OOSCheck{"Holdout period?"}
OOSCheck --> |Yes| RunOOS["_run_out_of_sample()"]
OOSCheck --> |No| MainSim["_simulate_backtest()"]
RunOOS --> MainSim
MainSim --> Metrics["_calculate_metrics()"]
Metrics --> Attribution["_attribute_by_dimension()"]
Attribution --> Drawdown["_calculate_drawdown()"]
Drawdown --> Ratios["_calculate_daily_returns + Sharpe/Sortino/Calmar"]
Ratios --> Result(["BacktestResult"])
```

**Diagram sources**
- [backtest_engine.py:163-233](file://learning/backtest_engine.py#L163-L233)
- [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)
- [backtest_engine.py:271-356](file://learning/backtest_engine.py#L271-L356)
- [backtest_engine.py:509-548](file://learning/backtest_engine.py#L509-L548)
- [backtest_engine.py:594-624](file://learning/backtest_engine.py#L594-L624)
- [backtest_engine.py:672-731](file://learning/backtest_engine.py#L672-L731)

**Section sources**
- [backtest_engine.py:42-110](file://learning/backtest_engine.py#L42-L110)
- [backtest_engine.py:113-162](file://learning/backtest_engine.py#L113-L162)
- [backtest_engine.py:163-233](file://learning/backtest_engine.py#L163-L233)
- [backtest_engine.py:235-356](file://learning/backtest_engine.py#L235-L356)
- [backtest_engine.py:509-548](file://learning/backtest_engine.py#L509-L548)
- [backtest_engine.py:594-624](file://learning/backtest_engine.py#L594-L624)
- [backtest_engine.py:672-731](file://learning/backtest_engine.py#L672-L731)

### StrategyLab
Responsibilities:
- Deterministic single-strategy backtesting over completed bars.
- Conservative intrabar handling: stop-loss checked before take-profit.
- Realistic cost modeling: fees, spread, slippage, optional funding.
- Produces trades, equity curve, and detailed metrics.

Usage:
- Accepts OHLC rows and LabConfig; returns structured report with execution model notes.

**Section sources**
- [strategy_lab.py:1-6](file://learning/strategy_lab.py#L1-L6)
- [strategy_lab.py:31-48](file://learning/strategy_lab.py#L31-L48)
- [strategy_lab.py:70-100](file://learning/strategy_lab.py#L70-L100)
- [strategy_lab.py:102-156](file://learning/strategy_lab.py#L102-L156)
- [strategy_lab.py:159-301](file://learning/strategy_lab.py#L159-L301)

### StrategyDNA
Responsibilities:
- Build auditable strategy profiles with known limitations.
- Compare historical backtest behavior with recent paper-trading behavior.
- Flag statistically significant degradation in win rate, drawdown expansion, frequency/holding shifts, slippage increase, and regime mix changes.
- Returns inconclusive results for low sample sizes rather than false warnings.

Key outputs:
- Profiles per strategy with historical/current behavior and behavioral differences.
- Evaluation status: INSUFFICIENT_DATA, STABLE, DEGRADATION_DETECTED.

**Section sources**
- [strategy_dna.py:1-21](file://learning/strategy_dna.py#L1-L21)
- [strategy_dna.py:22-58](file://learning/strategy_dna.py#L22-L58)
- [strategy_dna.py:60-94](file://learning/strategy_dna.py#L60-L94)
- [strategy_dna.py:96-147](file://learning/strategy_dna.py#L96-L147)
- [strategy_dna.py:149-222](file://learning/strategy_dna.py#L149-L222)
- [strategy_dna.py:224-279](file://learning/strategy_dna.py#L224-L279)

### BaseStrategy and StrategySelector
BaseStrategy:
- Provides a flat parameter override interface (`params`) consumed by evolution.
- `_p(key, default)` reads tunable parameters with fallback to shipped defaults.
- `analyze` is implemented by concrete strategies.

StrategySelector:
- Maintains adaptive weights per strategy and regime preferences.
- Updates weights based on outcomes to favor better-performing strategies.

**Section sources**
- [base_strategy.py:12-23](file://strategies/base_strategy.py#L12-L23)
- [base_strategy.py:25-50](file://strategies/base_strategy.py#L25-L50)
- [strategy_selector.py:9-30](file://intelligence/strategy_selector.py#L9-L30)
- [strategy_selector.py:32-38](file://intelligence/strategy_selector.py#L32-L38)

### ControlledEvolution and Evolution API Routes
ControlledEvolution:
- Detects weaknesses from benchmark reports.
- Creates improvement proposals bounded to allowed fields and validated intelligence configs.
- Requires explicit human approval to apply or rollback versions.
- Persists proposals and versions safely with atomic file operations.

Evolution API Routes:
- Authenticated endpoints for weaknesses, proposals, approvals, versions, and rollbacks.
- Validates payload size and structure.

```mermaid
sequenceDiagram
participant Client as "Client"
participant Router as "Evolution API"
participant CE as "ControlledEvolution"
Client->>Router : POST /evolution/proposals
Router->>CE : create_improvement_proposal(patch, candidate_report, baseline_report, rationale)
CE-->>Router : proposal
Router-->>Client : 201 Created
Client->>Router : POST /evolution/proposals/{id}/approve
Router->>CE : approve_proposal(id, explicit_approval=True)
CE-->>Router : version
Router-->>Client : 200 OK
Client->>Router : POST /evolution/versions/{version_id}/rollback
Router->>CE : rollback_version(version_id, explicit_approval=True)
CE-->>Router : rollback_record
Router-->>Client : 200 OK
```

**Diagram sources**
- [evolution.py:42-79](file://src_tauri/backend/api/routes/evolution.py#L42-L79)
- [controlled_evolution.py:114-163](file://core/controlled_evolution.py#L114-L163)
- [controlled_evolution.py:170-194](file://core/controlled_evolution.py#L170-L194)
- [controlled_evolution.py:201-222](file://core/controlled_evolution.py#L201-L222)

**Section sources**
- [controlled_evolution.py:26-77](file://core/controlled_evolution.py#L26-L77)
- [controlled_evolution.py:79-113](file://core/controlled_evolution.py#L79-L113)
- [controlled_evolution.py:114-163](file://core/controlled_evolution.py#L114-L163)
- [controlled_evolution.py:170-222](file://core/controlled_evolution.py#L170-L222)
- [evolution.py:1-41](file://src_tauri/backend/api/routes/evolution.py#L1-L41)
- [evolution.py:42-79](file://src_tauri/backend/api/routes/evolution.py#L42-L79)

## Dependency Analysis
Coupling and cohesion:
- StrategyEvolutionEngine depends on HistoricalBacktester and ModelManager (optional), and uses Repository for persistence via ExperimentRegistry.
- StrategyEvolutionService depends on orchestrator to access strategies and repository for prediction history; it coordinates engine and backtester.
- HistoricalBacktester depends on CandleManager, RegimeDetector, TrendAnalyzer, FeeCalculator, FundingCalculator, LiquidationEngine, RiskManager, Simulator, and strategy implementations.
- BaseStrategy exposes a flat parameter interface consumed by evolution; concrete strategies implement analyze.
- ControlledEvolution depends on IntelligenceConfig, runtime settings, and benchmark evaluation gate.

External integration points:
- Exchange market data via CandleManager.
- Paper trading simulator for shadow testing and live strategy application.
- Database repositories for experiment and prediction history.

Potential circular dependencies:
- None detected among core evolution modules; dependencies are layered (service -> engine -> backtester -> strategies/market/paper-trading).

```mermaid
graph LR
ES["StrategyEvolutionService"] --> SE["StrategyEvolutionEngine"]
SE --> BE["HistoricalBacktester"]
BE --> CM["CandleManager"]
BE --> RD["RegimeDetector"]
BE --> TA["TrendAnalyzer"]
BE --> FC["FeeCalculator"]
BE --> FNC["FundingCalculator"]
BE --> LE["LiquidationEngine"]
BE --> RM["RiskManager"]
BE --> SIM["Simulator"]
BE --> STRAT["Strategies"]
SE --> REG["ExperimentRegistry"]
REG --> DB["Repository"]
CE["ControlledEvolution"] --> IC["IntelligenceConfig"]
EA["Evolution API"] --> CE
```

**Diagram sources**
- [evolution_service.py:57-84](file://learning/evolution_service.py#L57-L84)
- [strategy_evolution.py:134-168](file://learning/strategy_evolution.py#L134-L168)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_evolution.py:667-728](file://learning/strategy_evolution.py#L667-L728)
- [controlled_evolution.py:17-24](file://core/controlled_evolution.py#L17-L24)
- [evolution.py:1-8](file://src_tauri/backend/api/routes/evolution.py#L1-L8)

**Section sources**
- [evolution_service.py:57-84](file://learning/evolution_service.py#L57-L84)
- [strategy_evolution.py:134-168](file://learning/strategy_evolution.py#L134-L168)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_evolution.py:667-728](file://learning/strategy_evolution.py#L667-L728)
- [controlled_evolution.py:17-24](file://core/controlled_evolution.py#L17-L24)
- [evolution.py:1-8](file://src_tauri/backend/api/routes/evolution.py#L1-L8)

## Performance Considerations
- Data coverage enforcement prevents expensive simulations on insufficient data; the service transitions to waiting_for_history until candles are collected.
- Walk-forward validation and out-of-sample isolation reduce overfitting risk and improve generalization.
- Conservative stop-first intrabar exits avoid optimistic assumptions and reduce unrealistic PnL inflation.
- Parameter sensitivity analysis is limited to in-sample windows to avoid leakage.
- Post-promotion observation uses labeled prediction accuracy to detect degradation early and trigger rollback.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Backtest aborted due to insufficient data:
  - Ensure candle collection covers at least 50% of the requested window for each symbol/market/timeframe.
  - The service will remain in waiting_for_history until coverage improves.
- Shadow test rejected after minimum days:
  - Review P&L ratio, drawdown ratio, and trade count thresholds; adjust experiment parameters or wait for more evidence.
- Promotion rolled back:
  - Labeled prediction accuracy dropped below threshold; live parameters restored to defaults automatically.
- Evolution API authentication failures:
  - Provide Bearer token in Authorization header; ensure payload size and schema are valid.

**Section sources**
- [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)
- [evolution_service.py:125-183](file://learning/evolution_service.py#L125-L183)
- [evolution_service.py:207-275](file://learning/evolution_service.py#L207-L275)
- [evolution_service.py:313-356](file://learning/evolution_service.py#L313-L356)
- [evolution.py:37-41](file://src_tauri/backend/api/routes/evolution.py#L37-L41)

## Conclusion
The Strategy Evolution System provides a robust, safety-first framework for continuous strategy improvement. It combines strict safety boundaries, multi-stage validation (backtest and shadow), out-of-sample checks, and automatic rollback to ensure only beneficial parameter changes reach live strategies. Related tools like StrategyLab and StrategyDNA offer deterministic backtesting and behavioral diagnostics, while ControlledEvolution adds a human-gated process for assistant intelligence configuration changes. Together, these components form a comprehensive evolution ecosystem suitable for both research and production environments.

[No sources needed since this section summarizes without analyzing specific files]