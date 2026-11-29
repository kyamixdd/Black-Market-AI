# Machine Learning Pipeline

<cite>
**Referenced Files in This Document**
- [predictor.py](file://learning/predictor.py)
- [trainer.py](file://learning/trainer.py)
- [walkforward_validator.py](file://learning/walkforward_validator.py)
- [performance_analyzer.py](file://learning/performance_analyzer.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
- [dataset_builder.py](file://learning/dataset_builder.py)
- [feature_engine.py](file://learning/feature_engine.py)
- [confidence_gate.py](file://learning/confidence_gate.py)
- [model_manager.py](file://learning/model_manager.py)
- [config.py](file://config.py)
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
10. [Appendices](#appendices)

## Introduction
This document describes the machine learning pipeline that powers prediction, model training, validation, monitoring, and promotion for a hybrid ML system. The system combines:
- Random Forest
- XGBoost
- River online learning algorithms

The pipeline is designed to prevent lookahead bias through chronological walk-forward validation, enforce economic realism with transaction costs and funding estimates, and gate promotions behind strict out-of-sample criteria. It also includes performance analysis, drift monitoring, model versioning, artifact management, and retraining triggers based on age, performance decay, or drift detection.

## Project Structure
The ML pipeline lives primarily under `learning`, with operational monitoring under `monitoring`. Key responsibilities:
- `learning.predictor`: Loads and runs an ensemble of trained models.
- `learning.trainer`: Orchestrates dataset preparation, validation, training, registration, and promotion.
- `learning.walkforward_validator`: Implements time-series-aware validation with purge gaps.
- `learning.performance_analyzer`: Aggregates prediction accuracy and generates improvement proposals.
- `monitoring.drift_monitor`: Detects prediction, calibration, strategy, feature, regime, data quality, and system resource drift.
- `learning.dataset_builder` and `learning.feature_engine`: Build features and targets from historical predictions and OHLC data.
- `learning.confidence_gate`: Enforces classification, calibration, economic, stability, regime, and champion-comparison gates.
- `learning.model_manager`: Manages challenger/champion lifecycle, artifact verification, and rollback.
- `config.py`: Central configuration for ML thresholds, paths, horizons, and runtime behavior.

```mermaid
graph TB
DB["Database<br/>Predictions, Candles, Registry"] --> DatasetBuilder["DatasetBuilder"]
MarketData["Market Data<br/>OHLC, Timeframes"] --> FeatureEngine["FeatureEngine"]
DatasetBuilder --> Trainer["ModelTrainer"]
FeatureEngine --> DatasetBuilder
Trainer --> Validator["WalkForwardValidator"]
Trainer --> Gate["ModelPromotionGate"]
Trainer --> Manager["ModelManager"]
Trainer --> Predictor["Predictor"]
Analyzer["PerformanceAnalyzer"] --> DB
DriftMonitor["DriftMonitor"] --> DB
Predictor --> |Ensemble Predictions| StrategyLayer["Strategy / Trading Layer"]
```

**Diagram sources**
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [feature_engine.py:15-18](file://learning/feature_engine.py#L15-L18)
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [model_manager.py:127-155](file://learning/model_manager.py#L127-L155)
- [predictor.py:21-33](file://learning/predictor.py#L21-L33)
- [performance_analyzer.py:21-78](file://learning/performance_analyzer.py#L21-L78)
- [drift_monitor.py:136-190](file://monitoring/drift_monitor.py#L136-L190)

**Section sources**
- [config.py:69-113](file://config.py#L69-L113)
- [config.py:122-131](file://config.py#L122-L131)

## Core Components
- **Predictor**: Loads Random Forest, XGBoost, and optional River models; averages class probabilities across available models; returns predicted class, confidence, and model version.
- **ModelTrainer**: Builds datasets, validates via purged walk-forward, evaluates economic evidence, trains final models only after passing the promotion gate, registers candidates, and promotes validated versions.
- **WalkForwardValidator**: Chronological splits with configurable gap and purge gap; computes accuracy, precision, recall, F1, per-class metrics, calibration scores, and fold-level diagnostics.
- **PerformanceAnalyzer**: Computes overall and segmented accuracy, identifies failure patterns, and proposes actionable improvements.
- **DriftMonitor**: Tracks rolling baselines for accuracy, calibration, strategy Sharpe, feature PSI, regime stability, data quality, and system resources; emits structured alerts with recovery recommendations.
- **DatasetBuilder**: Converts resolved predictions into aligned feature/target arrays with timestamps and metadata.
- **FeatureEngine**: Wraps intelligence feature engineering to produce numeric vectors from multi-timeframe OHLC data.
- **ModelPromotionGate**: Fail-closed gate requiring valid folds, thresholds, calibration, economic edge, stability, regime coverage, and champion comparison.
- **ModelManager**: Registers challengers, evaluates them with identical chronological evidence, verifies artifacts, promotes champions, and supports rollback.

**Section sources**
- [predictor.py:21-118](file://learning/predictor.py#L21-L118)
- [trainer.py:27-339](file://learning/trainer.py#L27-L339)
- [walkforward_validator.py:25-299](file://learning/walkforward_validator.py#L25-L299)
- [performance_analyzer.py:15-258](file://learning/performance_analyzer.py#L15-L258)
- [drift_monitor.py:136-792](file://monitoring/drift_monitor.py#L136-L792)
- [dataset_builder.py:20-188](file://learning/dataset_builder.py#L20-L188)
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [confidence_gate.py:67-215](file://learning/confidence_gate.py#L67-L215)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)

## Architecture Overview
The end-to-end flow connects market data, historical predictions, and model lifecycle operations:

```mermaid
sequenceDiagram
participant Repo as "Repository"
participant Builder as "DatasetBuilder"
participant FE as "FeatureEngine"
participant Trainer as "ModelTrainer"
participant WFV as "WalkForwardValidator"
participant Gate as "ModelPromotionGate"
participant Manager as "ModelManager"
participant Predictor as "Predictor"
Repo->>Builder : "Resolved predictions + outcomes"
Builder->>FE : "Build features per prediction"
FE-->>Builder : "Numeric feature vector"
Builder-->>Trainer : "X, y, timestamps, metadata"
Trainer->>WFV : "Validate RF/XGB with purge gap"
WFV-->>Trainer : "Fold metrics, OOF rows"
Trainer->>Gate : "Evaluate classification + economics"
Gate-->>Trainer : "Pass/Fail with reasons"
alt Promotion passes
Trainer->>Manager : "Register candidate with evidence"
Manager-->>Trainer : "Candidate stored"
Trainer->>Repo : "Promote exact validated versions"
Repo-->>Predictor : "Latest model files updated"
Predictor->>Predictor : "Load latest RF/XGB/River"
else Promotion fails
Trainer->>Repo : "Save validation record"
end
```

**Diagram sources**
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [feature_engine.py:15-18](file://learning/feature_engine.py#L15-L18)
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [walkforward_validator.py:271-299](file://learning/walkforward_validator.py#L271-L299)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [model_manager.py:300-385](file://learning/model_manager.py#L300-L385)
- [predictor.py:34-53](file://learning/predictor.py#L34-L53)

## Detailed Component Analysis

### Predictor System
The predictor implements a hybrid ensemble:
- Random Forest classifier
- XGBoost classifier
- Optional River online learner

It loads persisted models and scaler, normalizes inputs, obtains per-model class probabilities, averages across models, selects the highest probability class, and returns calibrated outputs including confidence and model version. If no models are loaded, it returns neutral defaults.

```mermaid
classDiagram
class Predictor {
-Path model_dir
-RandomForestClassifier rf_model
-XGBClassifier xgb_model
-StandardScaler scaler
-Any river_model
-bool is_trained
-string version
+__init__(model_dir)
-_load_latest() void
+predict(features) dict
+save(version) void
}
```

**Diagram sources**
- [predictor.py:21-118](file://learning/predictor.py#L21-L118)

Key behaviors:
- Model loading checks for RF, XGB, and scaler files; sets `is_trained` accordingly.
- Prediction aggregates probabilities from RF and XGB; optionally adds River probabilities if present.
- Class mapping uses indices 0=DOWN, 1=FLAT, 2=UP.
- Saving writes versioned artifacts and atomically updates latest aliases.

**Section sources**
- [predictor.py:21-118](file://learning/predictor.py#L21-L118)

### Trainer and Learning Orchestration
The trainer coordinates:
- Dataset construction
- Validation with purged walk-forward
- Economic evidence evaluation
- Final model fitting only after passing the promotion gate
- Candidate registration and promotion

The `LearningOrchestrator` wraps outcome labeling, retraining checks, and promotion logic.

```mermaid
flowchart TD
Start([Start Training]) --> Build["Build Dataset<br/>X, y, timestamps, metadata"]
Build --> Validate["Walk-Forward Validation<br/>RF + XGB"]
Validate --> GateCheck{"Promotion Gate Pass?"}
GateCheck --> |No| SaveVal["Save Validation Record"]
SaveVal --> EndFail([Return Validation Result])
GateCheck --> |Yes| TrainFinal["Train RF + XGB on Full Data"]
TrainFinal --> Register["Register Candidates with Evidence"]
Register --> Promote["Promote Validated Versions"]
Promote --> UpdateAliases["Update Latest Model Aliases"]
UpdateAliases --> EndSuccess([Return Trained Result])
```

**Diagram sources**
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [trainer.py:154-205](file://learning/trainer.py#L154-L205)
- [trainer.py:251-276](file://learning/trainer.py#L251-L276)
- [trainer.py:379-394](file://learning/trainer.py#L379-L394)

Important details:
- Timestamps are required for leakage-safe chronological validation.
- Metadata must include aligned return percentages, transaction costs, regimes, markets, and horizon minutes.
- Champion comparison is performed on identical chronological folds when active champions exist.
- Promotion requires complete out-of-sample evidence; otherwise, training is blocked.

**Section sources**
- [trainer.py:27-339](file://learning/trainer.py#L27-L339)

### Walk-Forward Validator
The validator enforces temporal integrity:
- Uses `TimeSeriesSplit` with configurable splits, test size, max train size, and gap.
- Normalizes timestamps to milliseconds and enforces chronological order.
- Applies label horizon and purge gap to avoid lookahead bias.
- Computes accuracy, precision, recall, F1, per-class metrics, and calibration score when probabilities are available.
- Aggregates fold results and compares against configured thresholds.

```mermaid
flowchart TD
Entry([validate(X, y, model_factory)]) --> CheckInput["Validate shapes and alignment"]
CheckInput --> NormalizeTS["Normalize timestamps to ms"]
NormalizeTS --> Split["Create chronological splits"]
Split --> Purge["Apply label horizon and purge gap"]
Purge --> FitEval["Fit model (optional) and predict"]
FitEval --> Metrics["Compute accuracy, precision, recall, F1"]
Metrics --> Calib["Extract probabilities and compute calibration"]
Calib --> FoldRecord["Record fold metrics and OOF rows"]
FoldRecord --> Aggregate["Aggregate metrics across folds"]
Aggregate --> Threshold{"Primary metric >= threshold?"}
Threshold --> |Yes| ReturnValid["Return valid result"]
Threshold --> |No| ReturnInvalid["Return invalid result"]
```

**Diagram sources**
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)

Validation thresholds come from configuration:
- Accuracy threshold: `MIN_VALIDATION_ACCURACY`
- F1/precision/recall threshold: `MIN_VALIDATION_F1`
- Minimum samples: `WALK_FORWARD_MIN_SAMPLES`

**Section sources**
- [walkforward_validator.py:15-20](file://learning/walkforward_validator.py#L15-L20)
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)
- [config.py:107-113](file://config.py#L107-L113)

### Performance Analyzer
The analyzer summarizes recent prediction performance:
- Filters evaluated predictions by date window.
- Computes overall accuracy and segmented metrics by strategy, market, symbol, timeframe, regime, model version, and confidence range.
- Identifies systematic failures such as low strategy/regime accuracy, high-confidence wrong predictions, and symbol-specific underperformance.
- Generates improvement proposals including strategy weight adjustments, regime handling, confidence recalibration, symbol exclusion, and model rollback.
- Persists reports as learning runs.

```mermaid
flowchart TD
Load([Load Recent Predictions]) --> Filter["Filter Evaluated Predictions"]
Filter --> GroupBy["Group by Dimensions"]
GroupBy --> Metrics["Compute Accuracy, Confidence, Returns"]
Metrics --> Patterns["Identify Failure Patterns"]
Patterns --> Proposals["Generate Improvement Proposals"]
Proposals --> Report["Assemble Report"]
Report --> Persist["Persist Report"]
```

**Diagram sources**
- [performance_analyzer.py:21-78](file://learning/performance_analyzer.py#L21-L78)
- [performance_analyzer.py:123-240](file://learning/performance_analyzer.py#L123-L240)
- [performance_analyzer.py:242-258](file://learning/performance_analyzer.py#L242-L258)

**Section sources**
- [performance_analyzer.py:15-258](file://learning/performance_analyzer.py#L15-L258)

### Drift Monitor
The drift monitor tracks multiple dimensions of operational health:
- Prediction accuracy degradation
- Model calibration deterioration (Brier score increase)
- Strategy performance decline (Sharpe ratio drop)
- Feature distribution shifts (PSI)
- Market regime instability or adverse regime persistence
- Data quality degradation
- System resource exhaustion (CPU, memory, disk)

It maintains rolling windows, establishes baselines after sufficient history, and emits alerts with severity levels and recovery recommendations.

```mermaid
flowchart TD
Input([Metrics Input]) --> Accuracy["Check Accuracy Drift"]
Input --> Calibration["Check Calibration Drift"]
Input --> Strategy["Check Strategy Drift"]
Input --> Features["Check Feature Distribution Shift"]
Input --> Regime["Check Regime Shift"]
Input --> Quality["Check Data Quality"]
Input --> Resources["Check System Resources"]
Accuracy --> AlertAcc["Emit Alert if Thresholds Breached"]
Calibration --> AlertCal["Emit Alert if Thresholds Breached"]
Strategy --> AlertStrat["Emit Alerts per Strategy"]
Features --> AlertFeat["Emit Alerts per Feature"]
Regime --> AlertRegime["Emit Alert for Instability/Adverse Regime"]
Quality --> AlertQuality["Emit Alert for Low Quality"]
Resources --> AlertRes["Emit Alerts for High Usage"]
AlertAcc --> Store["Store Alerts"]
AlertCal --> Store
AlertStrat --> Store
AlertFeat --> Store
AlertRegime --> Store
AlertQuality --> Store
AlertRes --> Store
```

**Diagram sources**
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [drift_monitor.py:280-736](file://monitoring/drift_monitor.py#L280-L736)

Alert types and severities:
- `PREDICTION_ACCURACY`, `MODEL_CALIBRATION`, `STRATEGY_PERFORMANCE`, `FEATURE_DISTRIBUTION`, `MARKET_REGIME_SHIFT`, `DATA_QUALITY`, `SYSTEM_RESOURCES`
- Severity: `INFO`, `WARNING`, `CRITICAL`

**Section sources**
- [drift_monitor.py:21-30](file://monitoring/drift_monitor.py#L21-L30)
- [drift_monitor.py:39-75](file://monitoring/drift_monitor.py#L39-L75)
- [drift_monitor.py:136-190](file://monitoring/drift_monitor.py#L136-L190)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [drift_monitor.py:280-736](file://monitoring/drift_monitor.py#L280-L736)

### Dataset Builder and Feature Engineering
The dataset builder constructs training data from resolved predictions:
- Sorts resolved predictions chronologically.
- Reconstructs feature vectors using saved features or OHLC-based reconstruction.
- Aligns timestamps, actual returns, regimes, horizons, transaction costs, and markets.
- Ensures chronological ordering and metadata alignment.

The feature engine delegates to the intelligence feature engine to build numeric vectors from multi-timeframe OHLC data.

```mermaid
flowchart TD
Preds["Resolved Predictions"] --> Sort["Sort by created_at"]
Sort --> Iterate["Iterate Predictions"]
Iterate --> Features["Reconstruct or Load Features"]
Features --> Targets["Map Outcome to Class Index"]
Targets --> Meta["Attach Timestamps, Returns, Regimes, Costs, Markets"]
Meta --> Align["Align and Sort by Timestamps"]
Align --> Output["Return X, y, timestamps, metadata"]
```

**Diagram sources**
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [dataset_builder.py:116-125](file://learning/dataset_builder.py#L116-L125)
- [feature_engine.py:15-18](file://learning/feature_engine.py#L15-L18)

**Section sources**
- [dataset_builder.py:20-188](file://learning/dataset_builder.py#L20-L188)
- [feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)

### Confidence Gate and Promotion Criteria
The promotion gate enforces fail-closed criteria:
- Classification thresholds: minimum mean accuracy and F1, minimum folds, fold degradation limits.
- Calibration: Brier-derived score above a minimum.
- Economics: net expectancy above a minimum, drawdown below a maximum, stability score, positive net folds, regime coverage.
- Champion comparison: relative F1 and net expectancy improvement over active champion when available.

Confidence threshold selection optimizes historical net expectancy after fees, with tie-breaking on drawdown and coverage.

```mermaid
flowchart TD
Val["Validation Results"] --> SampleCheck{"Sample count >= min_samples?"}
SampleCheck --> |No| FailSamples["Fail: insufficient samples"]
SampleCheck --> |Yes| FoldChecks["Check folds, thresholds, degradation"]
FoldChecks --> Calib["Compute calibration score"]
Calib --> Econ["Compute economic evidence"]
Econ --> Champ["Compare with champion (if exists)"]
Champ --> Decision{"All checks pass?"}
Decision --> |Yes| Pass["Pass promotion gate"]
Decision --> |No| FailReasons["Fail with reasons"]
```

**Diagram sources**
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [confidence_gate.py:236-338](file://learning/confidence_gate.py#L236-L338)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)

**Section sources**
- [confidence_gate.py:67-215](file://learning/confidence_gate.py#L67-L215)
- [confidence_gate.py:236-338](file://learning/confidence_gate.py#L236-L338)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)

### Model Manager and Lifecycle
The model manager provides:
- Challenger registration with artifact SHA-256.
- Evaluation using identical chronological folds and shared promotion gate.
- Promotion only when all evidence is complete and artifact verified.
- Rollback to previous checkpoint with artifact verification.
- History retrieval and evaluation storage.

```mermaid
classDiagram
class ModelManager {
-Repository repo
-WalkForwardValidator validator
-PromotionCriteria criteria
-ModelRegistryModel _champion
+get_champion(model_type) ModelRegistryModel?
+register_challenger(version, model_type, file_path, metrics) ModelRegistryModel
+evaluate_challenger(challenger, X, y, ...) EvaluationResult
+promote_challenger(challenger_version, evaluation) bool
+rollback_champion(model_type, target_version) bool
+get_model_history(model_type) list
}
```

**Diagram sources**
- [model_manager.py:73-155](file://learning/model_manager.py#L73-L155)
- [model_manager.py:157-258](file://learning/model_manager.py#L157-L258)
- [model_manager.py:300-431](file://learning/model_manager.py#L300-L431)

**Section sources**
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)

## Dependency Analysis
The ML pipeline has clear layering:
- Data layer: database repositories, candle and prediction models.
- Feature layer: intelligence feature engine wrapper.
- Validation layer: walk-forward validator with time-aware splits.
- Gate layer: confidence gate enforcing classification, calibration, economic, and champion criteria.
- Training layer: model trainer orchestrating dataset building, validation, and final model fitting.
- Inference layer: predictor ensemble.
- Monitoring layer: performance analyzer and drift monitor.

```mermaid
graph LR
Config["config.py"] --> Trainer["trainer.py"]
Config --> Validator["walkforward_validator.py"]
Config --> Gate["confidence_gate.py"]
Repo["database.repositories"] --> DatasetBuilder["dataset_builder.py"]
Repo --> Trainer
Repo --> PerformanceAnalyzer["performance_analyzer.py"]
Repo --> DriftMonitor["drift_monitor.py"]
IntelligenceFE["intelligence.feature_engine"] --> LearningFE["learning.feature_engine.py"]
LearningFE --> DatasetBuilder
DatasetBuilder --> Trainer
Trainer --> Validator
Trainer --> Gate
Trainer --> ModelManager["model_manager.py"]
Trainer --> Predictor["predictor.py"]
PerformanceAnalyzer --> Repo
DriftMonitor --> Repo
```

**Diagram sources**
- [config.py:69-113](file://config.py#L69-L113)
- [dataset_builder.py:1-15](file://learning/dataset_builder.py#L1-L15)
- [feature_engine.py:1-18](file://learning/feature_engine.py#L1-L18)
- [trainer.py:1-23](file://learning/trainer.py#L1-L23)
- [walkforward_validator.py:1-20](file://learning/walkforward_validator.py#L1-L20)
- [confidence_gate.py:1-8](file://learning/confidence_gate.py#L1-L8)
- [model_manager.py:1-23](file://learning/model_manager.py#L1-L23)
- [performance_analyzer.py:1-11](file://learning/performance_analyzer.py#L1-L11)
- [drift_monitor.py:1-17](file://monitoring/drift_monitor.py#L1-L17)
- [predictor.py:1-18](file://learning/predictor.py#L1-L18)

**Section sources**
- [config.py:69-113](file://config.py#L69-L113)
- [dataset_builder.py:1-15](file://learning/dataset_builder.py#L1-L15)
- [feature_engine.py:1-18](file://learning/feature_engine.py#L1-L18)
- [trainer.py:1-23](file://learning/trainer.py#L1-L23)
- [walkforward_validator.py:1-20](file://learning/walkforward_validator.py#L1-L20)
- [confidence_gate.py:1-8](file://learning/confidence_gate.py#L1-L8)
- [model_manager.py:1-23](file://learning/model_manager.py#L1-L23)
- [performance_analyzer.py:1-11](file://learning/performance_analyzer.py#L1-L11)
- [drift_monitor.py:1-17](file://monitoring/drift_monitor.py#L1-L17)
- [predictor.py:1-18](file://learning/predictor.py#L1-L18)

## Performance Considerations
- **Chronological Integrity**: All validation and training require strictly ordered timestamps; any overlap between training and test windows raises errors.
- **Purge Gap**: A one-hour purge gap prevents leakage from adjacent labels and aligns with the live target horizon.
- **Probability Extraction**: Missing or malformed probabilities are logged and treated as unavailable rather than fabricated, protecting calibration evidence.
- **Economic Realism**: Transaction costs and futures funding rates are applied to realized returns; FLAT predictions do not incur entry/exit costs.
- **Stability and Regime Coverage**: Net-return stability and positive-net regime coverage guard against overfitting to specific market conditions.
- **Champion Comparison**: Relative improvement thresholds ensure new models meaningfully outperform active champions when available.
- **Artifact Verification**: Model promotion and rollback verify SHA-256 digests to prevent tampering or corruption.
- **Rolling Baselines**: Drift monitor baselines are established after sufficient history to reduce false positives during warm-up.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- **Insufficient Data**: Ensure enough resolved predictions meet minimum sample requirements; rebuild datasets with appropriate lookbacks.
- **Timestamp Misalignment**: Verify that timestamps, returns, costs, regimes, markets, and horizons are aligned and chronological.
- **Missing Probabilities**: Models without `predict_proba` will lack calibration evidence; use classifiers that expose probabilities.
- **Promotion Blocked**: Review gate failure reasons; ensure both RF and XGB pass thresholds, calibration, economic evidence, and champion comparison.
- **River Model Not Loaded**: River models are not auto-loaded; promote through the repository’s complete out-of-sample gate before enabling ensemble averaging.
- **Drift Alerts**: Investigate data quality, feature pipelines, regime detection, and system resources; reset baselines after model retraining.
- **Model Version Mismatch**: Ensure live confidence thresholds match the exact active model version; mismatch blocks signals.

**Section sources**
- [trainer.py:38-63](file://learning/trainer.py#L38-L63)
- [walkforward_validator.py:63-98](file://learning/walkforward_validator.py#L63-L98)
- [walkforward_validator.py:145-170](file://learning/walkforward_validator.py#L145-L170)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [predictor.py:55-57](file://learning/predictor.py#L55-L57)
- [drift_monitor.py:781-792](file://monitoring/drift_monitor.py#L781-L792)
- [confidence_gate.py:401-416](file://learning/confidence_gate.py#L401-L416)

## Conclusion
The ML pipeline integrates robust data preparation, time-aware validation, economic realism, and strict promotion criteria to support reliable production models. The hybrid ensemble leverages Random Forest, XGBoost, and River online learning, while the promoter ensures only models with proven out-of-sample value are activated. Operational monitoring through performance analysis and drift detection enables proactive retraining and risk mitigation. Artifact verification and rollback mechanisms provide safety and auditability throughout the model lifecycle.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Example Training Workflow
- Prepare dataset with timestamps and metadata.
- Run walk-forward validation for RF and XGB.
- Evaluate economic evidence and champion comparison.
- If promotion gate passes, fit final models and register candidates.
- Promote validated versions and update latest model aliases.

**Section sources**
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [trainer.py:154-205](file://learning/trainer.py#L154-L205)
- [trainer.py:379-394](file://learning/trainer.py#L379-L394)

### Model Selection Criteria
- Mean F1 and accuracy thresholds.
- Minimum folds and fold degradation limits.
- Calibration score threshold.
- Net expectancy and drawdown constraints.
- Stability and regime coverage thresholds.
- Relative improvement over active champion.

**Section sources**
- [confidence_gate.py:67-84](file://learning/confidence_gate.py#L67-L84)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)

### Operational Monitoring
- Track prediction accuracy, calibration, strategy Sharpe, feature PSI, regime stability, data quality, and system resources.
- Emit alerts with severity and recovery recommendations.
- Reset baselines after retraining.

**Section sources**
- [drift_monitor.py:136-190](file://monitoring/drift_monitor.py#L136-L190)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [drift_monitor.py:781-792](file://monitoring/drift_monitor.py#L781-L792)

### Model Versioning and Artifact Management
- Versioned model files for RF, XGB, and scaler.
- SHA-256 artifact digests recorded in registry.
- Atomic alias updates for latest models.
- Rollback to previous checkpoints with artifact verification.

**Section sources**
- [predictor.py:102-118](file://learning/predictor.py#L102-L118)
- [trainer.py:207-223](file://learning/trainer.py#L207-L223)
- [model_manager.py:127-155](file://learning/model_manager.py#L127-L155)
- [model_manager.py:300-431](file://learning/model_manager.py#L300-L431)

### Retraining Triggers
- Age-based retraining: retrain if active model exceeds configured days.
- Performance decay: performance analyzer identifies underperforming models and suggests rollback.
- Drift detection: drift monitor alerts on accuracy, calibration, feature, regime, data quality, or system resource issues.

**Section sources**
- [trainer.py:313-339](file://learning/trainer.py#L313-L339)
- [performance_analyzer.py:183-240](file://learning/performance_analyzer.py#L183-L240)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)