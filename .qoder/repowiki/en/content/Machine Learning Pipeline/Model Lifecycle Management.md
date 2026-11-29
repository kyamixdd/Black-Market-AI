# Model Lifecycle Management

<cite>
**Referenced Files in This Document**
- [model_lifecycle.py](file://learning/model_lifecycle.py)
- [model_manager.py](file://learning/model_manager.py)
- [strategy_evolution.py](file://learning/strategy_evolution.py)
- [performance_analyzer.py](file://learning/performance_analyzer.py)
- [trainer.py](file://learning/trainer.py)
- [backtest_engine.py](file://learning/backtest_engine.py)
- [confidence_gate.py](file://learning/confidence_gate.py)
- [walkforward_validator.py](file://learning/walkforward_validator.py)
- [simulator.py](file://paper_trading/simulator.py)
- [models.py](file://database/models.py)
- [repositories.py](file://database/repositories.py)
</cite>

## Update Summary
**Changes Made**
- Enhanced backtesting infrastructure with proper chronological simulation and data validation
- Added intraday price simulation with realistic stop-loss/take-profit handling
- Implemented mark-to-market equity tracking for accurate performance measurement
- Improved parameter sensitivity analysis for robust model optimization
- Enhanced data integrity checks and historical data validation

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Enhanced Backtesting Infrastructure](#enhanced-backtesting-infrastructure)
7. [Dependency Analysis](#dependency-analysis)
8. [Performance Considerations](#performance-considerations)
9. [Troubleshooting Guide](#troubleshooting-guide)
10. [Conclusion](#conclusion)

## Introduction
This document explains the model lifecycle management system that handles model versions, promotion, and retirement across development, validation, production deployment, and rollback. It covers:

- The **Model Lifecycle Coordinator**, which orchestrates training, validation, promotion, and safe activation.
- The **Model Manager**, which stores, retrieves, compares, and promotes model versions with strict criteria and artifact integrity checks.
- The **Strategy Evolution System**, which generates experiments, runs historical backtests, performs shadow testing, and automatically promotes or rolls back strategies based on continuous evaluation.
- Integration points with the broader trading system, including paper trading, live prediction outcomes, A/B-style comparisons, and regression detection.

The system is designed to be fail-closed: models are never promoted unless they pass chronological walk-forward validation, cost-adjusted economic evidence, calibration checks, stability requirements, regime coverage, and champion comparison where applicable.

## Project Structure
The lifecycle spans several modules under `learning` and persists state through `database`.

```mermaid
graph TB
subgraph "Learning"
Trainer["ModelTrainer<br/>Training + Validation"]
Orchestrator["LearningOrchestrator<br/>Lifecycle Coordinator"]
Manager["ModelManager<br/>Champion/Challenger"]
Evolution["StrategyEvolutionEngine<br/>Experimentation"]
Backtester["HistoricalBacktester<br/>Simulation"]
Gate["ModelPromotionGate<br/>Safety Gate"]
Analyzer["PerformanceAnalyzer<br/>Regression Detection"]
Lifecycle["ModelLifecycle<br/>Metrics + Integrity"]
WalkForward["WalkForwardValidator<br/>Chronological Validation"]
end
subgraph "Paper Trading"
Simulator["PaperTradingSimulator<br/>Mark-to-Market Equity"]
end
subgraph "Database"
Registry["ModelRegistryModel"]
Repo["Repository<br/>Promote/Rollback"]
end
Trainer --> Gate
Trainer --> Orchestrator
Trainer --> WalkForward
Orchestrator --> Repo
Manager --> Repo
Evolution --> Backtester
Evolution --> Manager
Analyzer --> Repo
Manager --> Lifecycle
Backtester --> Simulator
```

**Diagram sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)
- [strategy_evolution.py:134-728](file://learning/strategy_evolution.py#L134-L728)
- [backtest_engine.py:113-899](file://learning/backtest_engine.py#L113-L899)
- [confidence_gate.py:86-338](file://learning/confidence_gate.py#L86-L338)
- [performance_analyzer.py:15-258](file://learning/performance_analyzer.py#L15-L258)
- [model_lifecycle.py:15-112](file://learning/model_lifecycle.py#L15-L112)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)
- [simulator.py:78-162](file://paper_trading/simulator.py#L78-L162)
- [models.py:243-258](file://database/models.py#L243-L258)
- [repositories.py:426-542](file://database/repositories.py#L426-L542)

**Section sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)
- [strategy_evolution.py:134-728](file://learning/strategy_evolution.py#L134-L728)
- [backtest_engine.py:113-899](file://learning/backtest_engine.py#L113-L899)
- [confidence_gate.py:86-338](file://learning/confidence_gate.py#L86-L338)
- [performance_analyzer.py:15-258](file://learning/performance_analyzer.py#L15-L258)
- [model_lifecycle.py:15-112](file://learning/model_lifecycle.py#L15-L112)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)
- [simulator.py:78-162](file://paper_trading/simulator.py#L78-L162)
- [models.py:243-258](file://database/models.py#L243-L258)
- [repositories.py:426-542](file://database/repositories.py#L426-L542)

## Core Components
- **Model Lifecycle Coordinator (LearningOrchestrator)**: Coordinates labeling outcomes, checking retraining needs, validating promotion evidence, promoting candidates, updating runtime aliases, and reloading predictors.
- **Model Manager**: Manages champion/challenger relationships, registers challengers with artifact digests, evaluates against walk-forward validation and economic evidence, compares with champions, promotes only when all criteria pass, and supports rollback to verified checkpoints.
- **Strategy Evolution Engine**: Generates parameterized experiments, validates them within allowed evolution space, runs historical backtests with holdout isolation, performs shadow testing against baseline, and promotes accepted experiments while restoring baselines on rollback.
- **Historical Backtester**: Provides realistic simulation with fees, slippage, funding, liquidation, drawdown, risk ratios, out-of-sample evaluation, and enhanced chronological data validation.
- **Model Promotion Gate**: Enforces classification thresholds, calibration, net expectancy, drawdown, stability, regime coverage, and champion comparison.
- **Performance Analyzer**: Detects performance regressions by strategy, regime, symbol, confidence miscalibration, and model version; proposes corrective actions.
- **Model Lifecycle Utilities**: Computes SHA-256 artifact digests, verifies artifacts, and calculates classification and trading metrics for honest reporting.
- **WalkForward Validator**: Ensures chronological data integrity with purged timestamps and prevents look-ahead bias.

**Section sources**
- [trainer.py:342-395](file://learning/trainer.py#L342-L395)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)
- [strategy_evolution.py:134-728](file://learning/strategy_evolution.py#L134-L728)
- [backtest_engine.py:113-899](file://learning/backtest_engine.py#L113-L899)
- [confidence_gate.py:86-338](file://learning/confidence_gate.py#L86-L338)
- [performance_analyzer.py:15-258](file://learning/performance_analyzer.py#L15-L258)
- [model_lifecycle.py:15-112](file://learning/model_lifecycle.py#L15-L112)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)

## Architecture Overview
The lifecycle follows a strict sequence from data preparation through validation, promotion, and activation.

```mermaid
sequenceDiagram
participant Data as "DatasetBuilder"
participant Trainer as "ModelTrainer"
participant WFV as "WalkForwardValidator"
participant Gate as "ModelPromotionGate"
participant Repo as "Repository"
participant Orchestrator as "LearningOrchestrator"
participant Predictor as "Predictor"
Data->>Trainer : Build dataset with timestamps + metadata
Trainer->>WFV : Validate with purged timestamps
WFV-->>Trainer : Chronological validation results
Trainer->>Gate : Evaluate OOF + economic evidence
alt Gate passes
Trainer->>Repo : Register candidate with complete gate evidence
Orchestrator->>Repo : promote_models([rf_version, xgb_version])
Repo-->>Orchestrator : Atomic activation success
Orchestrator->>Trainer : Update latest symlinks
Orchestrator->>Predictor : Reload latest
else Gate fails
Trainer->>Repo : Save validation record
Orchestrator-->>Data : No promotion
end
```

**Diagram sources**
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [trainer.py:154-205](file://learning/trainer.py#L154-L205)
- [trainer.py:251-268](file://learning/trainer.py#L251-L268)
- [trainer.py:379-395](file://learning/trainer.py#L379-L395)
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)
- [repositories.py:487-511](file://database/repositories.py#L487-L511)

**Section sources**
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [trainer.py:154-205](file://learning/trainer.py#L154-L205)
- [trainer.py:251-268](file://learning/trainer.py#L251-L268)
- [trainer.py:379-395](file://learning/trainer.py#L379-L395)
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)
- [repositories.py:487-511](file://database/repositories.py#L487-L511)

## Detailed Component Analysis

### Model Lifecycle Coordinator (LearningOrchestrator)
Responsibilities:
- Label unresolved predictions using realized outcomes.
- Check whether retraining is needed based on active model age.
- If new models are trained and validated, verify complete promotion evidence before activation.
- Promote both RF and XGB candidates atomically via repository.
- Update file-level aliases and reload predictor after successful database promotion.

Key behaviors:
- Uses `_promotion_evidence_passes` to enforce purged timestamp walk-forward provenance, OOF counts, model gates, economic status, and champion evidence constraints.
- Calls `promote_models` with exact candidate versions carrying complete gate evidence.
- Updates latest symlinks only after atomic promotion succeeds.

```mermaid
flowchart TD
Start(["Start Learning Cycle"]) --> Label["Label Outcomes"]
Label --> RetrainCheck["Check Retraining Need"]
RetrainCheck --> |Needs Training| Train["Train + Validate"]
RetrainCheck --> |Current| End(["No Change"])
Train --> GatePass{"Complete Promotion Evidence?"}
GatePass --> |No| Block["Promotion Blocked"]
GatePass --> |Yes| Promote["promote_models()"]
Promote --> Symlinks["Update Latest Symlinks"]
Symlinks --> Reload["Reload Predictor"]
Reload --> End
Block --> End
```

**Diagram sources**
- [trainer.py:342-395](file://learning/trainer.py#L342-L395)

**Section sources**
- [trainer.py:342-395](file://learning/trainer.py#L342-L395)

### Model Manager (Champion/Challenger)
Responsibilities:
- Store challenger models with immutable artifact digests.
- Evaluate challengers using walk-forward validation and economic evidence aligned with timestamps, returns, costs, regimes, markets, and horizons.
- Compare challengers with current champions on identical data.
- Promote only if all criteria pass and artifact verification succeeds.
- Support rollback to previous verified checkpoint.

Key behaviors:
- `register_challenger` computes and records `artifact_sha256`.
- `evaluate_challenger` uses `WalkForwardValidator`, builds champion factory, applies `ModelPromotionGate`, and stores evaluation results.
- `compare_with_champion` measures improvement percentage over champion F1.
- `promote_challenger` verifies artifact digest, demotes current champion, sets challenger as CHAMPION, and persists evaluation evidence.
- `rollback_champion` resolves target version, verifies artifact, flips roles, and marks old champion as ROLLED_BACK.

```mermaid
classDiagram
class ModelManager {
+get_champion(model_type)
+get_challengers(model_type)
+register_challenger(version, model_type, file_path, metrics, parent_version)
+evaluate_challenger(challenger, X, y, regime_labels, cost_per_trade, economic_metadata, timestamps)
+compare_with_champion(challenger, X, y, regime_labels)
+promote_challenger(challenger_version, evaluation)
+rollback_champion(model_type, target_version)
+get_model_history(model_type)
}
class EvaluationResult {
+model_version
+model_type
+net_expectancy
+max_drawdown_pct
+calibration_score
+stability_score
+regime_performance
+total_samples
+primary_metric
+primary_value
+passes_criteria
+failure_reasons
+evaluated_at
+promotion_evidence
}
class PromotionCriteria {
+min_net_expectancy
+max_drawdown_pct
+min_calibration_score
+min_stability_score
+min_regime_coverage
+min_samples
+min_improvement_over_champion
}
ModelManager --> EvaluationResult : "produces"
ModelManager --> PromotionCriteria : "uses"
```

**Diagram sources**
- [model_manager.py:27-71](file://learning/model_manager.py#L27-L71)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)

**Section sources**
- [model_manager.py:27-71](file://learning/model_manager.py#L27-L71)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)

### Strategy Evolution Engine
Responsibilities:
- Generate experiments within an allowed evolution space while enforcing immutable safety boundaries.
- Run historical backtests with optional lookback windows and holdout isolation.
- Perform shadow testing against baseline performance.
- Accept or reject experiments based on Sharpe improvement, drawdown degradation, win rate, and out-of-sample consistency.
- Promote accepted experiments to baseline; restore baseline on rollback.

Key behaviors:
- `_validate_parameters` rejects changes to safety boundaries and enforces evolution ranges.
- `run_backtest` applies experiment parameters, runs simulation, compares with baseline, and serializes results.
- `start_shadow_test` ensures minimum days and backtest acceptance before shadow evaluation.
- `evaluate_shadow_test` compares shadow vs baseline PnL, drawdown, and trade count; accepts and promotes or rejects.
- `_promote_experiment` updates baseline configs safely; `_restore_baseline` resets to approved defaults.

```mermaid
flowchart TD
Gen["Generate Experiment"] --> ValidateParams["Validate Parameters"]
ValidateParams --> Backtest["Run Historical Backtest"]
Backtest --> Compare["Compare With Baseline"]
Compare --> AcceptBT{"Backtest Criteria Pass?"}
AcceptBT --> |No| Reject["Reject Experiment"]
AcceptBT --> |Yes| Shadow["Start Shadow Test"]
Shadow --> EvalShadow["Evaluate Shadow Results"]
EvalShadow --> AcceptShadow{"Shadow Criteria Pass?"}
AcceptShadow --> |No| Reject
AcceptShadow --> |Yes| Promote["Promote to Baseline"]
```

**Diagram sources**
- [strategy_evolution.py:206-329](file://learning/strategy_evolution.py#L206-L329)
- [strategy_evolution.py:331-412](file://learning/strategy_evolution.py#L331-L412)
- [strategy_evolution.py:489-557](file://learning/strategy_evolution.py#L489-L557)

**Section sources**
- [strategy_evolution.py:206-329](file://learning/strategy_evolution.py#L206-L329)
- [strategy_evolution.py:331-412](file://learning/strategy_evolution.py#L331-L412)
- [strategy_evolution.py:489-557](file://learning/strategy_evolution.py#L489-L557)

### Historical Backtester
Responsibilities:
- Provide realistic simulation with fees, slippage, spread, funding, and liquidation.
- Ensure no look-ahead by reading only closed candles at simulated time.
- Isolate out-of-sample evaluation window.
- Compute comprehensive metrics, drawdown, risk ratios, and performance attribution.
- Validate historical data coverage and abort if insufficient.

Key behaviors:
- `_load_historical_data` validates candle coverage and aborts if insufficient.
- `_simulate_backtest` iterates chronologically, manages open positions, and closes trades conservatively.
- `_run_out_of_sample` evaluates holdout period separately.
- `_calculate_metrics` aggregates PnL, drawdown, Sharpe, Sortino, Calmar, and average costs.

```mermaid
flowchart TD
Load["Load Historical Data"] --> ValidateCoverage["Validate Candle Coverage"]
ValidateCoverage --> Simulate["Simulate Trades Chronologically"]
Simulate --> OOS["Run Out-of-Sample Window"]
OOS --> Metrics["Calculate Metrics + Risk Ratios"]
Metrics --> Attribution["Attribute by Strategy/Market/Symbol/Regime"]
```

**Diagram sources**
- [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)
- [backtest_engine.py:271-356](file://learning/backtest_engine.py#L271-L356)
- [backtest_engine.py:594-624](file://learning/backtest_engine.py#L594-L624)
- [backtest_engine.py:672-731](file://learning/backtest_engine.py#L672-L731)

**Section sources**
- [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)
- [backtest_engine.py:271-356](file://learning/backtest_engine.py#L271-L356)
- [backtest_engine.py:594-624](file://learning/backtest_engine.py#L594-L624)
- [backtest_engine.py:672-731](file://learning/backtest_engine.py#L672-L731)

### Model Promotion Gate
Responsibilities:
- Enforce fail-closed promotion criteria across classification quality, calibration, economic evidence, stability, regime coverage, and champion comparison.
- Compute Brier-based calibration score.
- Derive net expectancy, drawdown, stability, and regime performance from OOF predictions and aligned metadata.

Key behaviors:
- Validates sample size, fold structure, F1/accuracy thresholds, calibration score, net expectancy, drawdown, stability, positive net folds, and regime coverage.
- Compares challenger economics with active champion when available; allows first champion without comparator.
- Produces detailed failure reasons and policy documentation.

```mermaid
flowchart TD
Input["Validation + Economic Metadata"] --> Checks["Classification + Calibration Checks"]
Checks --> Econ["Net Expectancy + Drawdown + Stability"]
Econ --> Regime["Regime Coverage"]
Regime --> Champion{"Active Champion Exists?"}
Champion --> |Yes| Compare["F1 + Net Expectancy Improvement"]
Champion --> |No| FirstChamp["Allow First Champion"]
Compare --> Decision{"All Criteria Pass?"}
FirstChamp --> Decision
Decision --> |Yes| Pass["Promotion Approved"]
Decision --> |No| Fail["Promotion Blocked"]
```

**Diagram sources**
- [confidence_gate.py:86-338](file://learning/confidence_gate.py#L86-L338)

**Section sources**
- [confidence_gate.py:86-338](file://learning/confidence_gate.py#L86-L338)

### Performance Analyzer
Responsibilities:
- Analyze recent prediction outcomes across dimensions.
- Identify systematic failures and propose corrective actions.
- Suggest model rollback when model version accuracy degrades.

Key behaviors:
- Groups predictions by strategy, market, symbol, timeframe, regime, model version, and confidence range.
- Identifies low-accuracy patterns and confidence miscalibration.
- Generates proposals such as strategy weight adjustment, regime handling review, confidence recalibration, symbol exclusion, and model rollback.

```mermaid
flowchart TD
Fetch["Fetch Predictions History"] --> Filter["Filter Recent + Resolved"]
Filter --> Group["Group by Dimensions"]
Group --> Patterns["Identify Failure Patterns"]
Patterns --> Proposals["Generate Improvement Proposals"]
Proposals --> Save["Save Report"]
```

**Diagram sources**
- [performance_analyzer.py:21-78](file://learning/performance_analyzer.py#L21-L78)
- [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181)
- [performance_analyzer.py:183-258](file://learning/performance_analyzer.py#L183-L258)

**Section sources**
- [performance_analyzer.py:21-78](file://learning/performance_analyzer.py#L21-L78)
- [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181)
- [performance_analyzer.py:183-258](file://learning/performance_analyzer.py#L183-L258)

### Model Lifecycle Utilities
Responsibilities:
- Set RNG seeds for reproducibility.
- Compute and verify SHA-256 artifact digests.
- Calculate classification metrics and net trading metrics.

Key behaviors:
- `sha256_file` streams file content for efficient hashing.
- `verify_model_artifact` fails closed if digest missing, invalid, mismatched, or unreadable.
- `classification_metrics` computes accuracy, precision/recall/F1 macro, Brier score, and ECE.
- `net_trading_metrics` computes net return, expectancy, max drawdown, profit factor, risk-adjusted performance, and total transaction costs.

**Section sources**
- [model_lifecycle.py:15-112](file://learning/model_lifecycle.py#L15-L112)

## Enhanced Backtesting Infrastructure

### Chronological Simulation with Data Validation
The enhanced backtesting engine provides rigorous chronological simulation with comprehensive data validation:

- **Historical Data Validation**: Validates that cached candles cover the requested simulation window, aborting if insufficient data exists rather than simulating on unrelated live data.
- **Closed Candle Enforcement**: Only reads fully closed candles at or before the simulated clock, preventing look-ahead bias.
- **Timeframe Resolution**: Automatically determines primary timeframe for iteration and handles multiple timeframes simultaneously.

```mermaid
flowchart TD
Config["Backtest Configuration"] --> ValidateData["Validate Historical Data Coverage"]
ValidateData --> CheckCoverage["Check 50% Window Coverage"]
CheckCoverage --> |Insufficient| Abort["Abort Backtest"]
CheckCoverage --> |Sufficient| Simulate["Chronological Simulation"]
Simulate --> ClosedCandles["Read Only Closed Candles"]
ClosedCandles --> SignalGen["Generate Signals Without Look-Ahead"]
SignalGen --> TradeExec["Execute Trades With Realistic Costs"]
TradeExec --> ExitMgmt["Manage Exits Conservatively"]
ExitMgmt --> EquityCalc["Calculate Mark-to-Market Equity"]
```

**Diagram sources**
- [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)
- [backtest_engine.py:358-369](file://learning/backtest_engine.py#L358-L369)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)

### Intraday Price Simulation
The enhanced simulation includes sophisticated intraday price handling:

- **Stop-Loss/Take-Profit Logic**: Uses conservative stop-first rule, checking intrabar high/low touches against stops and targets.
- **Liquidation Handling**: Properly handles futures liquidation scenarios with realistic margin calls.
- **Position Management**: Maintains open positions even during entry halts, ensuring stops and targets continue to execute.

Key features:
- `_check_exit` evaluates one bar, returning mark price, exit price, and exit reason using only closed candles.
- Conservative stop-first rule ensures stops fill when market could have reached them.
- Liquidation checks for futures positions with proper margin calculations.

**Section sources**
- [backtest_engine.py:509-548](file://learning/backtest_engine.py#L509-L548)

### Mark-to-Market Equity Tracking
The system implements comprehensive mark-to-market equity tracking:

- **Real-Time Unrealized PnL**: Calculates unrealized PnL for all open positions at each simulation step.
- **Equity Curve Generation**: Records marked-to-market equity (realized balance + unrealized PnL) throughout simulation.
- **Final Position Reconciliation**: Closes remaining positions at last observed simulated price, not entry price.

Implementation details:
- `_unrealized_pnl` calculates gross unrealized PnL for mark-to-market equity.
- Equity curve includes both realized and unrealized components.
- Final position closure ensures accurate end-of-test equity values.

**Section sources**
- [backtest_engine.py:342-356](file://learning/backtest_engine.py#L342-L356)
- [backtest_engine.py:371-376](file://learning/backtest_engine.py#L371-L376)

### Improved Parameter Sensitivity Analysis
The enhanced parameter sensitivity analysis provides robust optimization capabilities:

- **Grid-Based Testing**: Tests multiple parameter values systematically across the defined grid.
- **Isolated Runs**: Each parameter combination runs independently with consistent base configuration.
- **Comprehensive Metrics**: Tracks Sharpe ratio, return, drawdown, and trade count for each parameter set.

Key benefits:
- Prevents overfitting by testing parameters in isolation.
- Provides clear sensitivity curves for critical parameters.
- Supports automated parameter selection based on performance metrics.

**Section sources**
- [backtest_engine.py:626-670](file://learning/backtest_engine.py#L626-L670)

### WalkForward Validator Enhancements
The walk-forward validator has been enhanced with improved chronological integrity:

- **Timestamp Validation**: Ensures timestamps are in chronological order and properly aligned with features/targets.
- **Purge Gap Enforcement**: Applies configurable purge gaps to prevent data leakage between train/test splits.
- **Multi-Symbol Support**: Handles multiple symbols sharing the same candle close time while maintaining chronological integrity.

Critical validations:
- Rejects out-of-order timestamps with clear error messages.
- Validates alignment between features, targets, and timestamps.
- Supports both datetime objects and millisecond timestamps.

**Section sources**
- [walkforward_validator.py:73-98](file://learning/walkforward_validator.py#L73-L98)
- [walkforward_validator.py:99-134](file://learning/walkforward_validator.py#L99-L134)

## Dependency Analysis
The lifecycle components depend on each other and on persistent storage.

```mermaid
graph LR
Dataset["DatasetBuilder"] --> Trainer["ModelTrainer"]
Trainer --> Gate["ModelPromotionGate"]
Trainer --> Repo["Repository"]
Trainer --> WFV["WalkForwardValidator"]
Orchestrator["LearningOrchestrator"] --> Repo
Manager["ModelManager"] --> Repo
Evolution["StrategyEvolutionEngine"] --> Backtester["HistoricalBacktester"]
Backtester --> Simulator["PaperTradingSimulator"]
Evolution --> Manager
Analyzer["PerformanceAnalyzer"] --> Repo
Lifecycle["ModelLifecycle"] --> Manager
```

**Diagram sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)
- [strategy_evolution.py:134-728](file://learning/strategy_evolution.py#L134-L728)
- [backtest_engine.py:113-899](file://learning/backtest_engine.py#L113-L899)
- [confidence_gate.py:86-338](file://learning/confidence_gate.py#L86-L338)
- [performance_analyzer.py:15-258](file://learning/performance_analyzer.py#L15-L258)
- [model_lifecycle.py:15-112](file://learning/model_lifecycle.py#L15-L112)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)
- [simulator.py:78-162](file://paper_trading/simulator.py#L78-L162)

**Section sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)
- [strategy_evolution.py:134-728](file://learning/strategy_evolution.py#L134-L728)
- [backtest_engine.py:113-899](file://learning/backtest_engine.py#L113-L899)
- [confidence_gate.py:86-338](file://learning/confidence_gate.py#L86-L338)
- [performance_analyzer.py:15-258](file://learning/performance_analyzer.py#L15-L258)
- [model_lifecycle.py:15-112](file://learning/model_lifecycle.py#L15-L112)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)
- [simulator.py:78-162](file://paper_trading/simulator.py#L78-L162)

## Performance Considerations
- Use purged timestamp walk-forward validation to prevent leakage and ensure chronological integrity.
- Require aligned economic metadata (returns, costs, regimes, markets, horizons) for robust net expectancy and drawdown estimation.
- Enforce minimum sample sizes, fold counts, and regime coverage to avoid overfitting and spurious promotions.
- Verify model artifacts with SHA-256 digests before promotion or rollback.
- Limit evolution-space modifications and protect safety boundaries to maintain system stability.
- Separate in-sample and out-of-sample evaluation windows to avoid optimistic bias.
- **New**: Validate historical data coverage before running backtests to prevent simulation on incomplete datasets.
- **New**: Use mark-to-market equity tracking for accurate performance measurement during simulation.
- **New**: Apply conservative stop-first rules for intraday price simulation to prevent unrealistic fills.
- **New**: Conduct parameter sensitivity analysis to identify robust parameter ranges and avoid overfitting.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- **Insufficient data or single-class dataset**: Ensure dataset has multiple classes and sufficient samples; check timestamps alignment and metadata completeness.
  - See: [trainer.py:41-63](file://learning/trainer.py#L41-L63)

- **Timestamps required for walk-forward**: Provide chronological timestamps aligned with labels and metadata.
  - See: [trainer.py:51-56](file://learning/trainer.py#L51-L56)

- **Missing economic metadata**: Supply `timestamps`, `actual_return_pct`, `transaction_costs`, `regimes`, `markets`, and `horizon_minutes`.
  - See: [trainer.py:58-62](file://learning/trainer.py#L58-L62)

- **Promotion gate failures**: Review classification thresholds, calibration score, net expectancy, drawdown, stability, regime coverage, and champion comparison reasons.
  - See: [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)

- **Artifact verification failed**: Confirm model files exist and SHA-256 digests match registry records.
  - See: [model_manager.py:345-350](file://learning/model_manager.py#L345-L350), [model_manager.py:416-421](file://learning/model_manager.py#L416-L421)

- **Rollback blocked**: Ensure target version exists, matches model type, has artifact digest, and is not the same as current champion.
  - See: [model_manager.py:398-421](file://learning/model_manager.py#L398-L421)

- **Shadow test not started**: Ensure experiment passed backtest acceptance and minimum shadow days.
  - See: [strategy_evolution.py:331-357](file://learning/strategy_evolution.py#L331-L357), [strategy_evolution.py:359-380](file://learning/strategy_evolution.py#L359-L380)

- **Performance regression detected**: Review analyzer reports for strategy/regime/symbol/model failures and follow proposed actions.
  - See: [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181), [performance_analyzer.py:183-258](file://learning/performance_analyzer.py#L183-L258)

- **Backtest aborted due to insufficient data**: Ensure historical candles are collected for the requested time window and symbol/market/timeframe combinations.
  - See: [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)

- **Chronological validation errors**: Verify timestamps are in chronological order and properly aligned with features and targets.
  - See: [walkforward_validator.py:73-98](file://learning/walkforward_validator.py#L73-L98)

- **Look-ahead bias detected**: Ensure only closed candles are used for signal generation and exits use conservative stop-first logic.
  - See: [backtest_engine.py:358-369](file://learning/backtest_engine.py#L358-L369), [backtest_engine.py:509-548](file://learning/backtest_engine.py#L509-L548)

**Section sources**
- [trainer.py:41-63](file://learning/trainer.py#L41-L63)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [model_manager.py:345-350](file://learning/model_manager.py#L345-L350)
- [model_manager.py:398-421](file://learning/model_manager.py#L398-L421)
- [strategy_evolution.py:331-380](file://learning/strategy_evolution.py#L331-L380)
- [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181)
- [performance_analyzer.py:183-258](file://learning/performance_analyzer.py#L183-L258)
- [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)
- [walkforward_validator.py:73-98](file://learning/walkforward_validator.py#L73-L98)
- [backtest_engine.py:358-369](file://learning/backtest_engine.py#L358-L369)
- [backtest_engine.py:509-548](file://learning/backtest_engine.py#L509-L548)

## Conclusion
The model lifecycle management system provides a rigorous, fail-closed pathway from development through production deployment and eventual rollback. It combines:

- Chronological walk-forward validation with purged timestamps.
- Cost-aware economic evidence and calibration checks.
- Strict champion/challenger promotion criteria.
- Artifact integrity verification.
- Controlled strategy experimentation with safety boundaries.
- Continuous performance analysis and regression detection.
- **Enhanced**: Robust backtesting infrastructure with proper chronological simulation, data validation, intraday price simulation, mark-to-market equity tracking, and improved parameter sensitivity analysis.

This design ensures that only models demonstrating robust out-of-sample performance, stability, and economic viability are activated, while preserving the ability to roll back safely when performance degrades. The enhanced backtesting infrastructure further strengthens the system by providing more realistic simulations, better data integrity checks, and more reliable parameter optimization capabilities.

[No sources needed since this section summarizes without analyzing specific files]