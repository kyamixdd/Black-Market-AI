# Training & Validation Pipeline

<cite>
**Referenced Files in This Document**
- [trainer.py](file://learning/trainer.py)
- [walkforward_validator.py](file://learning/walkforward_validator.py)
- [dataset_builder.py](file://learning/dataset_builder.py)
- [feature_engine.py](file://learning/feature_engine.py)
- [intelligence_feature_engine.py](file://intelligence/feature_engine.py)
- [confidence_gate.py](file://learning/confidence_gate.py)
- [config.py](file://config.py)
- [test_walkforward_validation.py](file://tests/test_walkforward_validation.py)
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
This document explains the training and validation pipeline that supports robust model development for market prediction. The system builds datasets from historical predictions and outcomes, engineers features across multiple timeframes, validates models using a purged walk-forward procedure to prevent lookahead bias, trains candidate Random Forest and XGBoost models, evaluates economic performance, and promotes only models that pass strict out-of-sample gates. It also documents an online River learning path and the orchestration loop that labels outcomes, triggers retraining, and promotes validated candidates.

## Project Structure
The training and validation logic is centered under the `learning` package, with feature engineering reused from the `intelligence` package:

```mermaid
graph TB
subgraph "Learning"
DB["DatasetBuilder<br/>Builds X, y, timestamps, metadata"]
FE["FeatureEngine<br/>Wraps intelligence feature engine"]
WFV["WalkForwardValidator<br/>Purged temporal validation"]
TR["ModelTrainer<br/>Validation → fit → register"]
CG["ModelPromotionGate<br/>Classification + economic gate"]
LO["LearningOrchestrator<br/>Label → retrain → promote"]
end
subgraph "Intelligence"
IFE["intelligence.FeatureEngine<br/>Multi-timeframe indicators"]
end
subgraph "Market"
MA["MomentumAnalyzer"]
VA["VolatilityAnalyzer"]
VOA["VolumeAnalyzer"]
end
DB --> FE
FE --> IF
IFE --> MA
IFE --> VA
IFE --> VOA
TR --> WFV
TR --> CG
LO --> TR
```

**Diagram sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)
- [dataset_builder.py:20-188](file://learning/dataset_builder.py#L20-L188)
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [intelligence_feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)
- [confidence_gate.py:86-215](file://learning/confidence_gate.py#L86-L215)

**Section sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)
- [dataset_builder.py:20-188](file://learning/dataset_builder.py#L20-L188)
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [intelligence_feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)
- [confidence_gate.py:86-215](file://learning/confidence_gate.py#L86-L215)
- [config.py:69-113](file://config.py#L69-L113)

## Core Components
- DatasetBuilder: Builds chronological training data from resolved predictions, OHLC candles, and metadata. It handles missing or invalid features, sorts by timestamp, and returns aligned arrays for X, y, timestamps, and economic metadata.
- FeatureEngine (learning): A thin wrapper around the intelligence feature engine.
- Intelligence FeatureEngine: Computes multi-timeframe technical features such as RSI, MACD, Bollinger position, ATR, volume trend/expansion, short returns, MACD crossover, and SMA ratio.
- WalkForwardValidator: Implements purged walk-forward validation with label horizon protection, timestamp ordering checks, per-fold metrics, calibration evidence, and configurable thresholds.
- ModelTrainer: Orchestrates dataset building, ensemble validation, champion comparison, promotion gating, final model fitting, persistence, and database registration. It also supports online River training and scheduled retraining.
- ModelPromotionGate: Applies classification, calibration, stability, regime coverage, drawdown, net expectancy, and champion-comparison criteria before allowing model promotion.
- LearningOrchestrator: Runs the full cycle: label unresolved outcomes, check retraining conditions, train if needed, and promote only when complete OOF evidence exists.

**Section sources**
- [dataset_builder.py:20-188](file://learning/dataset_builder.py#L20-L188)
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [intelligence_feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [confidence_gate.py:86-215](file://learning/confidence_gate.py#L86-L215)

## Architecture Overview
The training and validation pipeline enforces chronological integrity at every stage. Data is built from resolved predictions and historical candles, engineered into features, validated through purged walk-forward folds, and only then used to fit final models. Promotion requires both classification quality and realistic economic performance.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Trainer as "ModelTrainer"
participant Builder as "DatasetBuilder"
participant Validator as "WalkForwardValidator"
participant Gate as "ModelPromotionGate"
participant Repo as "Repository"
Caller->>Trainer : train_and_validate(X?, y?, timestamps?, metadata?)
alt Missing X/y
Trainer->>Builder : build_dataset(include_timestamps=True, include_metadata=True)
Builder-->>Trainer : X, y, timestamps, metadata
end
Trainer->>Validator : validate_ensemble(X, y, timestamps, purge_gap_ms=3600000)
Validator-->>Trainer : rf/xgb fold results + OOF rows
Trainer->>Gate : evaluate(validation, sample_count, economic_metadata, champion_validation)
Gate-->>Trainer : promotion_gate(passes, reasons, evidence)
alt passes
Trainer->>Repo : save_model_registry(CANDIDATE, evaluation_data)
Trainer-->>Caller : status="trained", version, metrics, paths
else fails
Trainer->>Repo : save validation record
Trainer-->>Caller : status="validation_failed", validation
end
```

**Diagram sources**
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [walkforward_validator.py:271-299](file://learning/walkforward_validator.py#L271-L299)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)

## Detailed Component Analysis

### DatasetBuilder
Responsibilities:
- Retrieve resolved predictions from the repository.
- Sort predictions chronologically by creation time.
- Build or recover feature vectors per prediction.
- Map outcomes to classes: DOWN=0, FLAT=1, UP=2.
- Align timestamps, actual returns, regimes, horizons, transaction costs, and markets.
- Return either `(X, y)` or `(X, y, timestamps, metadata)` depending on flags.

Key behaviors:
- If saved features are invalid or missing, it rebuilds features using OHLC data up to the prediction time.
- It queries multiple supported timeframes and requires a minimum number of candles to compute indicators.
- It sorts all outputs by timestamps to guarantee chronological order.
- It persists datasets to disk with optional timestamps for reproducibility.

```mermaid
flowchart TD
Start(["build_dataset"]) --> LoadPredictions["Load resolved predictions"]
LoadPredictions --> SortChronological["Sort by created_at"]
SortChronological --> CheckMinSamples{"samples >= WALK_FORWARD_MIN_SAMPLES?"}
CheckMinSamples --> |No| ReturnEmpty["Return empty arrays"]
CheckMinSamples --> |Yes| IteratePreds["Iterate resolved predictions"]
IteratePreds --> HasFeatures{"Saved features valid?"}
HasFeatures --> |Yes| UseSaved["Use saved feature vector"]
HasFeatures --> |No| RebuildFeatures["Query OHLC and build features"]
RebuildFeatures --> AppendRow["Append X, y, timestamps, metadata"]
UseSaved --> AppendRow
AppendRow --> NextPred{"More predictions?"}
NextPred --> |Yes| IteratePreds
NextPred --> |No| SortByTime["Sort by timestamps"]
SortByTime --> AssembleMetadata["Assemble aligned metadata"]
AssembleMetadata --> ReturnData["Return X, y[, timestamps, metadata]"]
```

**Diagram sources**
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [dataset_builder.py:116-157](file://learning/dataset_builder.py#L116-L157)
- [dataset_builder.py:159-188](file://learning/dataset_builder.py#L159-L188)

**Section sources**
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [dataset_builder.py:116-157](file://learning/dataset_builder.py#L116-L157)
- [dataset_builder.py:159-188](file://learning/dataset_builder.py#L159-L188)

### Feature Engineering
The learning feature engine delegates to the intelligence feature engine, which computes nine features per timeframe:
- Normalized RSI
- MACD histogram
- Bollinger Band position
- Normalized ATR
- Volume expansion flag
- Volume trend indicator
- Short return over five candles
- MACD crossover flag
- SMA 20 vs SMA 50 ratio

It iterates over configured timeframes, padding with zeros when data is insufficient, and ensures a minimum lookback for moving averages.

```mermaid
classDiagram
class LearningFeatureEngine {
+build_features(symbol, market, ohlc_data) ndarray
}
class IntelligenceFeatureEngine {
+build_features(symbol, market, ohlc_data) ndarray
}
class MomentumAnalyzer {
+rsi(closes) float
+macd(closes) dict
+sma(closes, period) float
}
class VolatilityAnalyzer {
+bollinger_bands(closes) dict
+atr(highs, lows, closes) float
}
class VolumeAnalyzer {
+volume_trend(volumes) str
+volume_expansion(volumes) bool
}
LearningFeatureEngine --> IntelligenceFeatureEngine : "wraps"
IntelligenceFeatureEngine --> MomentumAnalyzer : "uses"
IntelligenceFeatureEngine --> VolatilityAnalyzer : "uses"
IntelligenceFeatureEngine --> VolumeAnalyzer : "uses"
```

**Diagram sources**
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [intelligence_feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)

**Section sources**
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [intelligence_feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)

### WalkForwardValidator
Responsibilities:
- Validate any scikit-learn-compatible model factory using chronological splits.
- Enforce non-negative label horizon and purge gap.
- Normalize timestamps and reject NaT or non-chronological sequences.
- Split data using `TimeSeriesSplit`, mapping test windows back to row indices.
- Purge training rows overlapping the label horizon and enforce elapsed-time purge gaps.
- Compute per-fold accuracy, precision, recall, F1, per-class metrics, and calibration scores when probabilities are available.
- Aggregate metrics and compare against configured thresholds.

Temporal safeguards:
- Timestamps must be monotonically non-decreasing; equal timestamps across symbols are allowed but still require strict separation between training and test windows.
- Label horizon purges the last `label_horizon` training rows to avoid target leakage.
- Elapsed-time purge removes training samples within `purge_gap_ms` of the test start.

```mermaid
flowchart TD
Entry(["validate(X, y, model_factory, timestamps, ...)"]) --> ValidateInputs["Validate shapes, label_horizon, purge_gap_ms"]
ValidateInputs --> NormalizeTS["Normalize timestamps if provided"]
NormalizeTS --> ChronologyCheck{"Timestamps chronological?"}
ChronologyCheck --> |No| RaiseError["Raise ValueError"]
ChronologyCheck --> |Yes| MinSamples{"len(X) >= min_train_size * 2?"}
MinSamples --> |No| Insufficient["Return valid=False, reason='insufficient_data'"]
MinSamples --> |Yes| CreateSplits["Create TimeSeriesSplit with effective_gap"]
CreateSplits --> ForEachFold["For each fold"]
ForEachFold --> MapIndices["Map test window to row indices"]
MapIndices --> PurgeTrain["Purge last label_horizon rows and purge_gap_ms rows"]
PurgeTrain --> FitModel["Fit model on train_idx"]
FitModel --> Predict["Predict on test_idx"]
Predict --> ExtractProbs["Extract predict_proba if available"]
ExtractProbs --> RecordOOF["Record index, y_true, y_pred, probabilities"]
RecordOOF --> Metrics["Compute per-fold metrics"]
Metrics --> Aggregate["Aggregate mean/std metrics"]
Aggregate --> Threshold{"primary_metric >= threshold?"}
Threshold --> |Yes| Pass["Return valid=True, passes_threshold=True"]
Threshold --> |No| Fail["Return valid=True, passes_threshold=False"]
```

**Diagram sources**
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)

**Section sources**
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)
- [test_walkforward_validation.py:16-100](file://tests/test_walkforward_validation.py#L16-L100)

### ModelTrainer
Responsibilities:
- Build dataset if not provided.
- Require timestamps and aligned economic metadata for leakage-safe validation.
- Run ensemble walk-forward validation for RF and XGBoost.
- Evaluate active champions on identical chronological folds.
- Apply promotion gate combining classification, calibration, stability, regime coverage, drawdown, net expectancy, and champion improvement.
- Fit final models only after passing the gate.
- Persist models and scaler, calculate in-sample diagnostics, and register candidates as inactive.
- Support online River training and scheduled retraining based on model age.

Training workflow highlights:
- Uses StandardScaler with both RF and XGBoost.
- Saves RF as pickle, XGBoost as JSON, and scaler as pickle.
- Registers models with status `CANDIDATE`; activation occurs later via promotion.
- Updates latest aliases atomically after successful promotion.

```mermaid
sequenceDiagram
participant T as "ModelTrainer"
participant D as "DatasetBuilder"
participant V as "WalkForwardValidator"
participant G as "ModelPromotionGate"
participant R as "Repository"
T->>D : build_dataset(include_timestamps=True, include_metadata=True)
D-->>T : X, y, timestamps, metadata
T->>V : validate_ensemble(X, y, timestamps, purge_gap_ms=3600000)
V-->>T : rf_result, xgb_result
T->>T : _validate_active_champions(X, y, timestamps)
T->>G : evaluate(validation, sample_count, economic_metadata, champion_validation)
G-->>T : promotion_gate
alt passes
T->>T : _train_final_models(X, y, version, promotion_gate)
T->>R : save_model_registry(CANDIDATE)
T-->>Caller : trained, version, metrics, paths
else fails
T->>T : _save_validation_record(version, validation)
T-->>Caller : validation_failed, version, validation
end
```

**Diagram sources**
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [trainer.py:105-152](file://learning/trainer.py#L105-L152)
- [trainer.py:154-205](file://learning/trainer.py#L154-L205)
- [trainer.py:251-276](file://learning/trainer.py#L251-L276)

**Section sources**
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [trainer.py:105-152](file://learning/trainer.py#L105-L152)
- [trainer.py:154-205](file://learning/trainer.py#L154-L205)
- [trainer.py:207-276](file://learning/trainer.py#L207-L276)
- [trainer.py:278-339](file://learning/trainer.py#L278-L339)

### ModelPromotionGate
Responsibilities:
- Enforce minimum samples, folds, accuracy, F1, calibration score, stability, regime coverage, drawdown, and net expectancy.
- Compare challenger economics and F1 against the active champion where available.
- Produce detailed failure reasons and structured evidence for both RF and XGBoost.

Gate inputs:
- Walk-forward validation results for RF and XGBoost.
- Sample count.
- Economic metadata: timestamps, actual returns, transaction costs, regimes, markets, horizons.
- Champion validation results for the same chronological folds.

Gate outputs:
- Boolean pass/fail.
- Per-model results including mean F1, accuracy, calibration score, fold count, and failure reasons.
- Economic evidence including net expectancy, drawdown, stability, regime performance, and cost attribution.
- Champion evidence including relative F1 improvement and net expectancy delta.

```mermaid
flowchart TD
Start(["evaluate(validation, sample_count, economic_metadata, champion_validation)"]) --> Checks["Apply absolute gates:<br/>samples, folds, accuracy, F1, calibration, stability, drawdown, regime coverage"]
Checks --> EconEvidence["Compute economic evidence per model"]
EconEvidence --> ChampionCompare{"Active champion available?"}
ChampionCompare --> |No| SkipChampion["Skip relative improvement checks"]
ChampionCompare --> |Yes| RelativeChecks["Compare F1 and net expectancy vs champion"]
RelativeChecks --> Combine["Combine failures across models"]
SkipChampion --> Combine
Combine --> Result{"Any failures?"}
Result --> |Yes| Fail["passes=False, reasons populated"]
Result --> |No| Pass["passes=True, evidence attached"]
```

**Diagram sources**
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [confidence_gate.py:236-338](file://learning/confidence_gate.py#L236-L338)

**Section sources**
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [confidence_gate.py:236-338](file://learning/confidence_gate.py#L236-L338)

### LearningOrchestrator
Responsibilities:
- Label outcomes for resolved predictions.
- Decide whether retraining is needed based on model age.
- Trigger training and validation.
- Promote models only when complete OOF gate evidence is present.
- Update runtime aliases and reload the predictor.

```mermaid
sequenceDiagram
participant Orchestrator as "LearningOrchestrator"
participant Labeler as "OutcomeLabeler"
participant Trainer as "ModelTrainer"
participant Predictor as "Predictor"
Orchestrator->>Labeler : evaluate_unresolved()
Labeler-->>Orchestrator : labeled_outcomes
Orchestrator->>Trainer : retrain_if_needed(predictor)
alt Needs retraining
Trainer-->>Orchestrator : trained, version, validation
Orchestrator->>Orchestrator : _promote_model(version, validation)
Orchestrator->>Predictor : _load_latest()
else Current
Trainer-->>Orchestrator : model_current
end
```

**Diagram sources**
- [trainer.py:342-395](file://learning/trainer.py#L342-L395)

**Section sources**
- [trainer.py:342-395](file://learning/trainer.py#L342-L395)

## Dependency Analysis
Key dependencies and relationships:
- `ModelTrainer` depends on `DatasetBuilder`, `WalkForwardValidator`, `ModelPromotionGate`, and `Repository`.
- `DatasetBuilder` depends on `FeatureEngine` (learning), database repositories, and SQLAlchemy models.
- `FeatureEngine` (learning) wraps `intelligence.FeatureEngine`.
- `intelligence.FeatureEngine` depends on market analyzers for momentum, volatility, and volume.
- `WalkForwardValidator` uses scikit-learn components and configuration constants.
- `ModelPromotionGate` reads configuration thresholds and produces structured evidence consumed by `ModelTrainer`.

```mermaid
graph LR
TR["ModelTrainer"] --> DB["DatasetBuilder"]
TR --> WFV["WalkForwardValidator"]
TR --> CG["ModelPromotionGate"]
TR --> REPO["Repository"]
DB --> FE["FeatureEngine (learning)"]
FE --> IFE["intelligence.FeatureEngine"]
IFE --> MA["MomentumAnalyzer"]
IFE --> VA["VolatilityAnalyzer"]
IFE --> VOA["VolumeAnalyzer"]
WFV --> CFG["config.py thresholds"]
CG --> CFG
```

**Diagram sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [dataset_builder.py:20-188](file://learning/dataset_builder.py#L20-L188)
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [intelligence_feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)
- [walkforward_validator.py:15-20](file://learning/walkforward_validator.py#L15-L20)
- [confidence_gate.py:7-8](file://learning/confidence_gate.py#L7-L8)
- [config.py:105-113](file://config.py#L105-L113)

**Section sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)
- [dataset_builder.py:20-188](file://learning/dataset_builder.py#L20-L188)
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [intelligence_feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)
- [walkforward_validator.py:15-20](file://learning/walkforward_validator.py#L15-L20)
- [confidence_gate.py:7-8](file://learning/confidence_gate.py#L7-L8)
- [config.py:105-113](file://config.py#L105-L113)

## Performance Considerations
- Dataset construction queries multiple timeframes per symbol and may be I/O-bound. Ensure sufficient historical candles are available to meet the minimum requirements for indicators.
- Walk-forward validation fits models repeatedly across folds; use appropriate `n_splits`, `min_train_size`, and `test_size` to balance computational cost and validation reliability.
- Probability extraction during validation is optional; models without `predict_proba` will skip calibration evidence, which can cause promotion to fail due to missing calibration score.
- Economic evidence computation aggregates simultaneous symbols by timestamp and computes equity curves and drawdowns; large OOF sets increase memory usage.
- Final model fitting uses standard scaling and parallelization settings defined in the trainer; tune estimators and depth according to dataset size and latency constraints.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Insufficient resolved samples: Increase historical prediction volume or adjust `WALK_FORWARD_MIN_SAMPLES`.
- Invalid or single-class dataset: Ensure outcome labeling covers at least two classes; verify `_outcome_to_class` mapping and prediction resolution.
- Missing timestamps or misaligned metadata: Provide timestamps and ensure economic metadata arrays align with X and y lengths.
- Non-chronological timestamps: Sort timestamps and remove or correct NaT values; allow equal timestamps across symbols but maintain overall non-decreasing order.
- Overlapping train/test windows: Adjust `label_horizon` and `purge_gap_ms` to prevent leakage; tests assert purged samples and time boundaries.
- Calibration evidence unavailable: Use models exposing `predict_proba`; otherwise, calibration score will be missing and promotion may fail.
- Promotion blocked: Review failure reasons from `ModelPromotionGate`; check mean F1, accuracy, calibration score, drawdown, stability, regime coverage, and champion comparison deltas.

**Section sources**
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [walkforward_validator.py:43-101](file://learning/walkforward_validator.py#L43-L101)
- [walkforward_validator.py:114-179](file://learning/walkforward_validator.py#L114-L179)
- [test_walkforward_validation.py:16-100](file://tests/test_walkforward_validation.py#L16-L100)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)

## Conclusion
The training and validation pipeline enforces strict chronological integrity, purged walk-forward validation, and comprehensive economic evaluation before promoting models. DatasetBuilder prepares aligned features and metadata, WalkForwardValidator prevents lookahead bias, ModelTrainer coordinates validation and fitting, and ModelPromotionGate applies fail-closed criteria. This design ensures that only models demonstrating robust out-of-sample classification performance and realistic economic behavior are activated, supporting reliable model development and deployment.

[No sources needed since this section summarizes without analyzing specific files]