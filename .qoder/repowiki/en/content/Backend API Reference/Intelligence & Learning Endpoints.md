# Intelligence & Learning Endpoints

<cite>
**Referenced Files in This Document**   
- [intelligence.py](file://src_tauri/backend/api/routes/intelligence.py)
- [learning.py](file://src_tauri/backend/api/routes/learning.py)
- [evolution.py](file://src_tauri/backend/api/routes/evolution.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [intelligence_core.py](file://intelligence/intelligence_core.py)
- [decision_engine.py](file://intelligence/decision_engine.py)
- [feature_engine.py](file://intelligence/feature_engine.py)
- [strategy_selector.py](file://intelligence/strategy_selector.py)
- [trainer.py](file://learning/trainer.py)
- [walkforward_validator.py](file://learning/walkforward_validator.py)
- [orchestrator.py](file://core/orchestrator.py)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Dependency Analysis](#dependency-analysis)
7. [Performance Considerations](#performance-considerations)
8. [Troubleshooting Guide](#troubleshooting-guide)
9. [Conclusion](#conclusion)

## Introduction
This document describes the REST endpoints that expose intelligence and machine learning capabilities for Black Market AI. It covers:

- Decision engine operations through intelligence endpoints.
- Feature engineering inputs and outputs used by ML models.
- Strategy selection and strategy lab backtesting.
- Model training, walk-forward validation, and model registry queries.
- Controlled evolution operations for proposals, approvals, versions, and rollbacks.
- Asynchronous job processing patterns for long-running ML tasks.
- Model versioning, promotion, and performance tracking.
- Monitoring guidance for ML jobs and model performance metrics.

The API is implemented with FastAPI routes under `src_tauri/backend/api/routes`. Business logic is delegated to an orchestrator bridge and domain modules such as `intelligence`, `learning`, and `core`.

## Project Structure
The intelligence and learning endpoints are organized into three route groups:

| Route Group | Purpose | Key Files |
|---|---|---|
| `/intelligence` | Strategy metrics, weights, market regime, and evidence-based market analysis | `intelligence.py`, `orchestrator_bridge.py`, `intelligence_core.py` |
| `/learning` | Predictions, performance, strategy lab, model registry, and learning status | `learning.py`, `trainer.py`, `walkforward_validator.py`, `orchestrator_bridge.py` |
| `/evolution` | Controlled evolution proposals, weaknesses, approvals, versions, and rollbacks | `evolution.py`, `core.controlled_evolution` (imported) |

```mermaid
graph TB
Client["Client"]
Routes["FastAPI Routes"]
Bridge["OrchestratorBridge"]
Intelligence["Intelligence Core"]
Learning["Learning Pipeline"]
Evolution["Controlled Evolution"]
DB["Repository / Database"]
Exchange["Exchange Clients"]
Client --> Routes
Routes --> Bridge
Bridge --> Intelligence
Bridge --> Learning
Bridge --> DB
Bridge --> Exchange
Routes --> Evolution
Evolution --> DB
```

**Diagram sources**
- [intelligence.py:15-142](file://src_tauri/backend/api/routes/intelligence.py#L15-L142)
- [learning.py:24-374](file://src_tauri/backend/api/routes/learning.py#L24-L374)
- [evolution.py:8-80](file://src_tauri/backend/api/routes/evolution.py#L8-L80)
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)

**Section sources**
- [intelligence.py:1-142](file://src_tauri/backend/api/routes/intelligence.py#L1-L142)
- [learning.py:1-374](file://src_tauri/backend/api/routes/learning.py#L1-L374)
- [evolution.py:1-80](file://src_tauri/backend/api/routes/evolution.py#L1-L80)

## Core Components
The core runtime components behind these endpoints are:

- **OrchestratorBridge**: Reads live state from the orchestrator, exchange clients, candle manager, simulator, and repository. It normalizes data for API responses.
- **IntelligenceCore**: Coordinates strategies, feature engineering, decision engine, strategy selector, predictor, and trend analysis.
- **DecisionEngine**: Validates signals, computes confidence, and publishes validated or rejected events.
- **FeatureEngine**: Builds multi-timeframe features for ML prediction.
- **StrategySelector**: Adjusts strategy weights by regime and recent performance.
- **ModelTrainer**: Builds datasets, validates with purged walk-forward folds, trains Random Forest and XGBoost, registers candidates, and supports River online training.
- **WalkForwardValidator**: Performs chronological time-series validation with purge gaps and calibration evidence.
- **LiveLearningService and LearningOrchestrator**: Label outcomes, trigger retraining, promote validated models, and update runtime aliases.

**Section sources**
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [intelligence_core.py:29-56](file://intelligence/intelligence_core.py#L29-L56)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [trainer.py:27-104](file://learning/trainer.py#L27-L104)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)

## Architecture Overview
The request flow for intelligence and learning endpoints follows a consistent pattern:

1. The client calls a FastAPI route.
2. The route validates the request schema.
3. The route delegates to `OrchestratorBridge` or a direct module.
4. The bridge reads live state from the orchestrator, exchange clients, candle manager, simulator, and database.
5. Domain logic runs in `intelligence` or `learning`.
6. Responses are returned using Pydantic schemas.

```mermaid
sequenceDiagram
participant C as "Client"
participant R as "FastAPI Route"
participant B as "OrchestratorBridge"
participant I as "IntelligenceCore"
participant L as "Learning Pipeline"
participant D as "Repository"
C->>R : GET /intelligence/... or POST /learning/...
R->>B : get_strategy_metrics(), get_candles(), get_model_registry()
B->>I : read strategy selector, predictor, candles
B->>D : read predictions, trades, registry
I-->>B : strategy metrics, regime, analytics
L-->>B : learning status, predictions, model list
B-->>R : normalized response
R-->>C : JSON response
```

**Diagram sources**
- [intelligence.py:18-43](file://src_tauri/backend/api/routes/intelligence.py#L18-L43)
- [learning.py:78-100](file://src_tauri/backend/api/routes/learning.py#L78-L100)
- [orchestrator_bridge.py:630-753](file://src_tauri/backend/bridge/orchestrator_bridge.py#L630-L753)

## Detailed Component Analysis

### Intelligence Endpoints

#### GET `/intelligence`
- **Purpose**: Return strategy evaluations and current strategy weights.
- **Response Schema**: `IntelligenceSummaryResponse` containing:
  - `strategies`: list of `StrategyMetricsResponse`.
  - `strategy_weights`: mapping of strategy name to `StrategyWeightResponse`.
- **Processing Workflow**:
  - Route calls `bridge.get_strategy_metrics()` and `bridge.get_strategy_weights()`.
  - Bridge reads strategy metrics from the repository and strategy selector weights from `IntelligenceCore.strategy_selector`.
  - Response is wrapped in Pydantic models.

**Section sources**
- [intelligence.py:18-28](file://src_tauri/backend/api/routes/intelligence.py#L18-L28)
- [orchestrator_bridge.py:630-662](file://src_tauri/backend/bridge/orchestrator_bridge.py#L630-L662)
- [schemas.py:306-338](file://src_tauri/backend/api/routes/schemas.py#L306-L338)

#### GET `/intelligence/strategies`
- **Purpose**: Return strategy performance metrics.
- **Response Schema**: `StrategyMetricsListResponse`.
- **Processing Workflow**: Delegates to `bridge.get_strategy_metrics()` and wraps results.

**Section sources**
- [intelligence.py:31-36](file://src_tauri/backend/api/routes/intelligence.py#L31-L36)
- [orchestrator_bridge.py:630-648](file://src_tauri/backend/bridge/orchestrator_bridge.py#L630-L648)
- [schemas.py:321-322](file://src_tauri/backend/api/routes/schemas.py#L321-L322)

#### GET `/intelligence/weights`
- **Purpose**: Return strategy weights by regime.
- **Response Schema**: Dictionary mapping strategy names to `StrategyWeightResponse`.
- **Processing Workflow**:
  - Bridge reads current regime from orchestrator state.
  - Applies regime preferences from `StrategySelector.regime_prefs`.

**Section sources**
- [intelligence.py:39-43](file://src_tauri/backend/api/routes/intelligence.py#L39-L43)
- [orchestrator_bridge.py:650-662](file://src_tauri/backend/bridge/orchestrator_bridge.py#L650-L662)
- [strategy_selector.py:9-30](file://intelligence/strategy_selector.py#L9-L30)

#### GET `/intelligence/regime/{symbol}`
- **Purpose**: Rule-based market regime classification with evidence and sample sufficiency.
- **Query Parameters**:
  - `market`: `SPOT` or `FUTURES`.
  - `timeframe`: Valid timeframe string.
  - `limit`: Number of candles, between 50 and 1000.
- **Response Fields**:
  - Regime classification result plus `data_age_seconds` and `data_freshness`.
- **Processing Workflow**:
  - Fetches candles via bridge.
  - Classifies regime using market regime logic.
  - Computes freshness based on last candle timestamp.

**Section sources**
- [intelligence.py:45-75](file://src_tauri/backend/api/routes/intelligence.py#L45-L75)
- [orchestrator_bridge.py:142-216](file://src_tauri/backend/bridge/orchestrator_bridge.py#L142-L216)

#### GET `/intelligence/market-analysis/{symbol}`
- **Purpose**: Aggregate observed market state and calculated evidence without prediction.
- **Query Parameters**:
  - `market`: `SPOT` or `FUTURES`.
  - `timeframe`: Valid timeframe string.
- **Response Fields**:
  - `status`, `observed`, `calculated`, `regime`, `supporting_evidence`, `conflicting_evidence`, `risk_factors`, `invalidation_conditions`, `interpretation`.
- **Processing Workflow**:
  - Reads market snapshot and symbol analytics.
  - Combines regime classification and risk factors.
  - Returns descriptive evidence only; not a forecast.

**Section sources**
- [intelligence.py:78-142](file://src_tauri/backend/api/routes/intelligence.py#L78-L142)
- [orchestrator_bridge.py:65-107](file://src_tauri/backend/bridge/orchestrator_bridge.py#L65-L107)
- [orchestrator_bridge.py:218-266](file://src_tauri/backend/bridge/orchestrator_bridge.py#L218-L266)

### Learning Endpoints

#### GET `/learning` and GET `/learning/status`
- **Purpose**: Get learning engine status.
- **Response Schema**: `LearningStatusResponse`.
- **Fields Include**:
  - `model_status`, `rf_loaded`, `xgb_loaded`, `river_available`, `version`.
  - `predictions_total`, `predictions_resolved`, `accuracy`.
  - `recent_predictions`, `training_state`, `training_samples`, `last_training_at`, `last_cycle_status`, `last_training_result`, `river_updates`.
- **Processing Workflow**:
  - Bridge reads predictor state, prediction history, and learning service state.

**Section sources**
- [learning.py:78-83](file://src_tauri/backend/api/routes/learning.py#L78-L83)
- [orchestrator_bridge.py:666-692](file://src_tauri/backend/bridge/orchestrator_bridge.py#L666-L692)
- [schemas.py:373-389](file://src_tauri/backend/api/routes/schemas.py#L373-L389)

#### GET `/learning/predictions`
- **Purpose**: Get recent predictions with outcomes and accuracy summary.
- **Query Parameters**:
  - `limit`: Between 1 and 1000.
- **Response Schema**: `PredictionListResponse`.
- **Processing Workflow**:
  - Reads predictions from repository via bridge.
  - Computes resolved count and accuracy.

**Section sources**
- [learning.py:86-100](file://src_tauri/backend/api/routes/learning.py#L86-L100)
- [orchestrator_bridge.py:694-723](file://src_tauri/backend/bridge/orchestrator_bridge.py#L694-L723)
- [schemas.py:340-370](file://src_tauri/backend/api/routes/schemas.py#L340-L370)

#### GET `/learning/performance`
- **Purpose**: Return classification metrics and closed paper-trade performance.
- **Response Fields**:
  - Prediction accuracy, macro precision, macro recall.
  - Trade count, profit factor, win rate, max drawdown, Sharpe ratio.
  - Sources for classification and trade metrics.
- **Processing Workflow**:
  - Aggregates resolved predictions and closed trades.
  - Computes daily returns and annualized Sharpe ratio.

**Section sources**
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)
- [orchestrator_bridge.py:514-626](file://src_tauri/backend/bridge/orchestrator_bridge.py#L514-L626)

#### GET `/learning/strategy-comparison`
- **Purpose**: Compare five strategies on an identical historical out-of-sample period.
- **Query Parameters**:
  - `symbol`, `market`, `timeframe`, `limit`.
- **Behavior**:
  - Uses in-memory cache keyed by parameters.
  - Fetches historical candles and runs strategy comparison.
  - Limits cached entries to prevent unbounded memory growth.

**Section sources**
- [learning.py:172-216](file://src_tauri/backend/api/routes/learning.py#L172-L216)

#### GET `/learning/strategy-dna`
- **Purpose**: Build auditable strategy profiles from saved backtests and closed paper trades.
- **Processing Workflow**:
  - Reads backtest reports from repository.
  - Reads recent trades and simulator capital from bridge.
  - Builds strategy DNA profiles.

**Section sources**
- [learning.py:220-234](file://src_tauri/backend/api/routes/learning.py#L220-L234)

#### GET `/learning/models`
- **Purpose**: Get model registry.
- **Response Schema**: `ModelRegistryListResponse`.
- **Processing Workflow**:
  - Bridge decodes persisted model metadata and returns normalized records.

**Section sources**
- [learning.py:236-241](file://src_tauri/backend/api/routes/learning.py#L236-L241)
- [orchestrator_bridge.py:725-753](file://src_tauri/backend/bridge/orchestrator_bridge.py#L725-L753)
- [schemas.py:391-409](file://src_tauri/backend/api/routes/schemas.py#L391-L409)

#### POST `/learning/strategy-lab`
- **Purpose**: Run a deterministic historical simulation using completed candle data.
- **Request Schema**: `StrategyLabRequest`.
- **Key Request Fields**:
  - `strategy_id`, `symbol`, `market`, `timeframe`, `strategy`.
  - `start_date`, `end_date`, `initial_capital`.
  - `sizing_mode`, `risk_per_trade_pct`, `fixed_notional`, `max_position_pct`.
  - Optional cost fields: `fee_rate`, `slippage_bps`, `spread_bps`, `funding_rate`.
  - `strategy_parameters`.
- **Response**:
  - Backtest report including trades, regime-conditioned performance, and `report_id`.
- **Processing Workflow**:
  - Validates symbol, strategy, and date range.
  - Fetches historical candles backward across multiple pages.
  - Runs strategy lab simulation.
  - Adds regime performance using prior completed candles.
  - Persists report to repository.

**Section sources**
- [learning.py:32-75](file://src_tauri/backend/api/routes/learning.py#L32-L75)
- [learning.py:264-354](file://src_tauri/backend/api/routes/learning.py#L264-L354)

#### POST `/learning/strategy-lab/compare`
- **Purpose**: Compare selected strategies on the same symbol, timeframe, and candle window.
- **Request Schema**: `StrategyLabCompareRequest`.
- **Behavior**:
  - Reuses `run_strategy_lab` for each selected strategy.
  - Saves comparison report with `report_id`.

**Section sources**
- [learning.py:357-373](file://src_tauri/backend/api/routes/learning.py#L357-L373)

### Controlled Evolution Endpoints

All evolution endpoints require a Bearer token in the `Authorization` header.

#### POST `/evolution/weaknesses`
- **Purpose**: Detect weaknesses in a report.
- **Request Schema**: `WeaknessRequest`.
- **Response**: Weakness list derived from the provided report.

**Section sources**
- [evolution.py:23-46](file://src_tauri/backend/api/routes/evolution.py#L23-L46)

#### POST `/evolution/proposals`
- **Purpose**: Create an improvement proposal.
- **Request Schema**: `ProposalRequest`.
- **Fields**:
  - `patch`: Change description.
  - `candidate_report`: Candidate evaluation report.
  - `baseline_report`: Optional baseline report.
  - `rationale`: Human-readable justification.
- **Response**: Proposal record.

**Section sources**
- [evolution.py:10-21](file://src_tauri/backend/api/routes/evolution.py#L10-L21)
- [evolution.py:48-53](file://src_tauri/backend/api/routes/evolution.py#L48-L53)

#### GET `/evolution/proposals`
- **Purpose**: List proposals.

**Section sources**
- [evolution.py:55-58](file://src_tauri/backend/api/routes/evolution.py#L55-L58)

#### POST `/evolution/proposals/{proposal_id}/approve`
- **Purpose**: Approve a proposal.
- **Request Schema**: `ApprovalRequest`.
- **Response**: Approval result.
- **Error Mapping**:
  - `403`: Permission denied.
  - `404`: Proposal not found.
  - `409`: Conflict.

**Section sources**
- [evolution.py:33-35](file://src_tauri/backend/api/routes/evolution.py#L33-L35)
- [evolution.py:60-66](file://src_tauri/backend/api/routes/evolution.py#L60-L66)

#### GET `/evolution/versions`
- **Purpose**: List model or strategy versions.

**Section sources**
- [evolution.py:68-71](file://src_tauri/backend/api/routes/evolution.py#L68-L71)

#### POST `/evolution/versions/{version_id}/rollback`
- **Purpose**: Rollback to a previous version.
- **Request Schema**: `ApprovalRequest`.
- **Error Mapping**: Same as approval endpoint.

**Section sources**
- [evolution.py:73-79](file://src_tauri/backend/api/routes/evolution.py#L73-L79)

## Dependency Analysis

### Intelligence Processing Flow
The intelligence pipeline combines rule-based strategies, feature engineering, strategy weighting, and ML-assisted confidence gating.

```mermaid
flowchart TD
Start(["Signal Input"]) --> Integrity["Data Integrity Check"]
Integrity --> OHLC["Build Multi-Timeframe OHLC"]
OHLC --> Strategies["Run Strategies"]
Strategies --> Regime["Compute Market Regime"]
Regime --> Selector["Apply Strategy Selector Weight"]
Selector --> Decision["Decision Engine Validation"]
Decision --> Confidence["Confidence Gate"]
Confidence --> Outcome{"Directional and Calibrated?"}
Outcome --> |Yes| Execute["Paper Execution Path"]
Outcome --> |No| Reject["Reject or Pause"]
```

**Diagram sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)

**Section sources**
- [intelligence_core.py:29-209](file://intelligence/intelligence_core.py#L29-L209)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)

### Learning and Training Flow
Model training uses a strict validation gate before any candidate becomes deployable.

```mermaid
flowchart TD
Data["Dataset Builder"] --> Validate["Walk-Forward Validator"]
Validate --> Gate["Model Promotion Gate"]
Gate --> Pass{"Promotion Evidence Passes?"}
Pass --> |Yes| Train["Train RF and XGBoost"]
Train --> Register["Register CANDIDATE Models"]
Register --> Promote["Learning Orchestrator Promotes"]
Promote --> Active["Active Model Aliases Updated"]
Pass --> |No| Record["Save Validation Record"]
```

**Diagram sources**
- [trainer.py:38-104](file://learning/trainer.py#L38-L104)
- [trainer.py:154-205](file://learning/trainer.py#L154-L205)
- [trainer.py:342-395](file://learning/trainer.py#L342-L395)
- [walkforward_validator.py:271-300](file://learning/walkforward_validator.py#L271-L300)

**Section sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)

### Class Relationships
```mermaid
classDiagram
class OrchestratorBridge {
+get_strategy_metrics()
+get_strategy_weights()
+get_learning_status()
+get_recent_predictions(limit)
+get_model_registry()
+get_candles(symbol, market, timeframe, limit, end_time)
}
class IntelligenceCore {
+analyze_symbol(symbol, market)
+process_signals(signals)
+strategy_selector
+predictor
}
class DecisionEngine {
+evaluate_signal(signal)
}
class FeatureEngine {
+build_features(symbol, market, ohlc_data)
}
class StrategySelector {
+get_weight(strategy, regime)
+update_performance(strategy, win, pnl_pct)
}
class ModelTrainer {
+train_and_validate(X, y, timestamps, metadata)
+retrain_if_needed(predictor)
}
class WalkForwardValidator {
+validate(X, y, model_factory, metric, timestamps, purge_gap_ms)
+validate_ensemble(X, y, timestamps, purge_gap_ms)
}
OrchestratorBridge --> IntelligenceCore : "reads"
IntelligenceCore --> DecisionEngine : "uses"
IntelligenceCore --> FeatureEngine : "uses"
IntelligenceCore --> StrategySelector : "uses"
ModelTrainer --> WalkForwardValidator : "validates"
```

**Diagram sources**
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [intelligence_core.py:29-56](file://intelligence/intelligence_core.py#L29-L56)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [trainer.py:27-104](file://learning/trainer.py#L27-L104)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)

## Performance Considerations
- **Candle fetching**: Historical candle requests use bounded limits and page-by-page retrieval to avoid unbounded work.
- **Analytics caching**: Candle refresh and analytics caches reduce repeated exchange and computation costs.
- **Strategy comparison cache**: In-memory cache prevents repeated expensive comparisons within a short time window.
- **Validation thresholds**: Walk-forward validation enforces minimum samples and configurable metric thresholds.
- **Model training**: Final model fitting occurs only after complete out-of-sample promotion evidence passes.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Intelligence Issues
- **Insufficient candles**: If no valid closed candles exist, signal analysis returns empty results. Ensure at least 50 closed candles per configured timeframe.
- **Stale market data**: Market snapshots include `data_age_seconds` and `data_freshness`. Stale or unknown freshness can block autonomous execution.
- **Low confidence**: Signals below the decision threshold are rejected. Check strategy rules, regime alignment, and ML confidence gate.

**Section sources**
- [intelligence_core.py:75-89](file://intelligence/intelligence_core.py#L75-L89)
- [intelligence_core.py:128-150](file://intelligence/intelligence_core.py#L128-L150)
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)

### Common Learning Issues
- **Insufficient data**: Training returns `insufficient_data` when dataset size or class balance is invalid.
- **Missing timestamps**: Walk-forward validation requires aligned timestamps.
- **Validation failure**: If promotion gate fails, validation results are saved but models are not registered as deployable.
- **Champion comparison unavailable**: First promoted models may have no active champion to compare against; absolute gates still apply.

**Section sources**
- [trainer.py:40-63](file://learning/trainer.py#L40-L63)
- [trainer.py:86-104](file://learning/trainer.py#L86-L104)
- [trainer.py:105-152](file://learning/trainer.py#L105-L152)
- [walkforward_validator.py:99-101](file://learning/walkforward_validator.py#L99-L101)

### Evolution Authentication and Errors
- **Authentication required**: Missing or malformed Bearer token returns `401`.
- **Permission errors**: Approval and rollback return `403` when authorization fails.
- **Not found**: Unknown proposal or version returns `404`.
- **Conflict**: Invalid state transitions return `409`.

**Section sources**
- [evolution.py:37-40](file://src_tauri/backend/api/routes/evolution.py#L37-L40)
- [evolution.py:60-79](file://src_tauri/backend/api/routes/evolution.py#L60-L79)

## Conclusion
The intelligence and learning endpoints provide a structured interface for strategy evaluation, feature engineering, model training, validation, and controlled evolution. Requests are validated, routed through a bridge layer, and executed against live market data, simulated trading state, and persistent repositories. Long-running ML tasks rely on explicit validation gates, versioned artifacts, and asynchronous lifecycle management rather than blocking synchronous endpoints. Operators should monitor learning status, prediction accuracy, model registry state, and evolution proposals to maintain reliable, auditable ML-driven decisions.

[No sources needed since this section summarizes without analyzing specific files]