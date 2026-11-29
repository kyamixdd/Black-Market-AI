# Prediction Models & Algorithms

<cite>
**Referenced Files in This Document**   
- [predictor.py](file://learning/predictor.py)
- [trainer.py](file://learning/trainer.py)
- [model_manager.py](file://learning/model_manager.py)
- [confidence_gate.py](file://learning/confidence_gate.py)
- [walkforward_validator.py](file://learning/walkforward_validator.py)
- [dataset_builder.py](file://learning/dataset_builder.py)
- [feature_engine.py](file://intelligence/feature_engine.py)
- [intelligence_core.py](file://intelligence/intelligence_core.py)
- [live_service.py](file://learning/live_service.py)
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
This document explains the machine learning pipeline that produces market movement predictions for three classes: DOWN, FLAT, and UP. The system implements a hybrid architecture combining:

- Random Forest (sklearn)
- XGBoost
- River online learning using Hoeffding trees

The pipeline is designed around safety-first promotion criteria: models are trained on historical data, validated with purged walk-forward evaluation, evaluated with cost-adjusted economic evidence, and only promoted to active status when they pass strict classification, calibration, stability, regime coverage, and champion-comparison gates.

At inference time, the predictor averages probabilities from available model sources. If no trained models are loaded, it returns neutral defaults. River models are treated as shadow or candidate models and are not automatically injected into live inference unless explicitly promoted through the repository’s promotion gate.

## Project Structure
The prediction system spans several modules:

| Area | Responsibility | Key Files |
|---|---|---|
| Feature engineering | Converts OHLC data into multi-timeframe feature vectors | `intelligence/feature_engine.py` |
| Dataset construction | Builds chronological training datasets from resolved predictions | `learning/dataset_builder.py` |
| Validation | Performs purged walk-forward validation with per-fold metrics | `learning/walkforward_validator.py` |
| Promotion gate | Applies fail-closed classification, calibration, economic, and champion comparison rules | `learning/confidence_gate.py` |
| Training | Trains Random Forest, XGBoost, and River models after passing the gate | `learning/trainer.py` |
| Model management | Registers challengers, evaluates them, promotes champions, and supports rollbacks | `learning/model_manager.py` |
| Inference | Loads latest models and generates averaged probability predictions | `learning/predictor.py` |
| Live learning | Applies resolved outcomes to an online River model and persists candidates | `learning/live_service.py` |
| Signal orchestration | Integrates ML predictions with strategy signals and decision logic | `intelligence/intelligence_core.py` |

```mermaid
graph TB
subgraph "Signal Pipeline"
IC["IntelligenceCore<br/>analyze_symbol()"]
FE["FeatureEngine<br/>build_features()"]
PM["Predictor<br/>predict()"]
end
subgraph "Training Pipeline"
DB["DatasetBuilder<br/>build_dataset()"]
WFV["WalkForwardValidator<br/>validate_ensemble()"]
CG["ModelPromotionGate<br/>evaluate()"]
TR["ModelTrainer<br/>train_and_validate()"]
MM["ModelManager<br/>evaluate_challenger()/promote_challenger()"]
end
subgraph "Live Learning"
LS["LiveService<br/>_learn_resolved_predictions()"]
end
IC --> FE
IC --> PM
DB --> WFV
WFV --> CG
CG --> TR
TR --> MM
LS --> TR
```

**Diagram sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [predictor.py:21-100](file://learning/predictor.py#L21-L100)
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [walkforward_validator.py:271-299](file://learning/walkforward_validator.py#L271-L299)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [model_manager.py:157-258](file://learning/model_manager.py#L157-L258)
- [live_service.py:673-720](file://learning/live_service.py#L673-L720)

**Section sources**
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [predictor.py:21-33](file://learning/predictor.py#L21-L33)
- [trainer.py:27-36](file://learning/trainer.py#L27-L36)
- [model_manager.py:73-90](file://learning/model_manager.py#L73-L90)

## Core Components
The core components form a layered pipeline:

1. **FeatureEngine**: Produces a fixed-size feature vector per symbol by computing RSI, MACD, Bollinger position, ATR, volume trend, volume expansion, short return, MACD crossover signal, and SMA alignment across multiple timeframes.
2. **DatasetBuilder**: Retrieves resolved predictions, reconstructs features if needed, aligns timestamps chronologically, and outputs X, y, timestamps, and metadata required for safe promotion evaluation.
3. **WalkForwardValidator**: Splits data chronologically, trains fresh model instances per fold, records out-of-fold predictions and probabilities, and aggregates accuracy, precision, recall, and F1.
4. **ModelPromotionGate**: Enforces minimum samples, fold count, F1, accuracy, calibration score, net expectancy, drawdown, stability, regime coverage, and optional champion improvement thresholds.
5. **ModelTrainer**: Builds datasets, validates ensembles, compares against active champions, trains final Random Forest and XGBoost models only after passing the gate, and optionally trains a River online model.
6. **ModelManager**: Registers challenger artifacts, evaluates them with the same promotion gate, compares with the current champion, and promotes or rolls back versions with full audit evidence.
7. **Predictor**: Loads latest Random Forest, XGBoost, and scaler files; optionally uses a River model; averages probabilities across sources; returns class and confidence.
8. **LiveService**: Applies resolved prediction outcomes to an online River model, persists it as a candidate, and logs updates without automatically activating it.

**Section sources**
- [feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [trainer.py:38-205](file://learning/trainer.py#L38-L205)
- [model_manager.py:127-258](file://learning/model_manager.py#L127-L258)
- [predictor.py:21-100](file://learning/predictor.py#L21-L100)
- [live_service.py:673-720](file://learning/live_service.py#L673-L720)

## Architecture Overview
The hybrid ML architecture separates offline training and promotion from online inference and incremental learning.

```mermaid
sequenceDiagram
participant Market as "Market Data"
participant IC as "IntelligenceCore"
participant FE as "FeatureEngine"
participant PM as "Predictor"
participant DB as "DatasetBuilder"
participant WFV as "WalkForwardValidator"
participant CG as "ModelPromotionGate"
participant TR as "ModelTrainer"
participant MM as "ModelManager"
participant LS as "LiveService"
Market->>IC : Candles and symbols
IC->>FE : Build multi-timeframe features
FE-->>IC : Feature vector
IC->>PM : Predict outcome
PM-->>IC : Probabilities, class, confidence
DB->>WFV : Chronological X, y, timestamps, metadata
WFV->>WFV : Purged walk-forward folds
WFV-->>CG : RF/XGB OOF results
CG-->>TR : Promotion decision
TR->>MM : Register trained candidates
MM->>MM : Evaluate challenger vs champion
MM-->>DB : Promote or reject version
LS->>LS : Learn resolved outcomes
LS->>TR : Persist River candidate
```

**Diagram sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [predictor.py:59-100](file://learning/predictor.py#L59-L100)
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)
- [walkforward_validator.py:271-299](file://learning/walkforward_validator.py#L271-L299)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [model_manager.py:157-258](file://learning/model_manager.py#L157-L258)
- [live_service.py:673-720](file://learning/live_service.py#L673-L720)

## Detailed Component Analysis

### Predictor System
The predictor manages Random Forest, XGBoost, and optional River models. It loads the latest model artifacts at startup when ML is enabled. During prediction, it:

- Reshapes input features into a single-row matrix.
- Applies the saved StandardScaler.
- Calls `predict_proba` on Random Forest and XGBoost.
- Optionally calls River’s `predict_proba_one`.
- Averages probabilities across available sources.
- Normalizes probabilities so they sum to one.
- Selects the class with the highest probability.
- Returns predicted class, confidence, and model version.

If no trained models are loaded, it returns neutral default probabilities and zero confidence.

```mermaid
flowchart TD
Start(["predict(features)"]) --> CheckTrained{"is_trained?"}
CheckTrained --> |No| DefaultReturn["Return neutral probabilities<br/>FLAT class, zero confidence"]
CheckTrained --> |Yes| PrepareX["Reshape to 1-row array"]
PrepareX --> Scale["Apply StandardScaler"]
Scale --> Ensemble["Run Random Forest and XGBoost predict_proba"]
Ensemble --> RiverCheck{"River model available?"}
RiverCheck --> |Yes| RiverProb["River predict_proba_one"]
RiverCheck --> |No| AverageSources["Average available sources"]
RiverProb --> AverageSources
AverageSources --> Normalize["Normalize probabilities"]
Normalize --> ClassSelect["Select max-probability class"]
ClassSelect --> ReturnResult["Return prob_up/prob_down/prob_flat,<br/>predicted_class, confidence, model_version"]
```

**Diagram sources**
- [predictor.py:34-58](file://learning/predictor.py#L34-L58)
- [predictor.py:59-100](file://learning/predictor.py#L59-L100)

**Section sources**
- [predictor.py:21-118](file://learning/predictor.py#L21-L118)

### Feature Engineering Pipeline
FeatureEngine builds a 36-dimensional feature vector by iterating over four timeframes: 15m, 1h, 4h, and 1d. For each timeframe with sufficient data, it computes:

- RSI normalized to 0–1
- MACD histogram
- Bollinger Band position
- ATR relative to price
- Volume expansion flag
- Volume trend encoding
- Short-term return
- MACD crossover flag
- SMA 20 vs SMA 50 alignment

If a timeframe lacks enough candles, it pads the output with zeros. This design ensures consistent input shape for downstream models while degrading gracefully under sparse data.

```mermaid
flowchart TD
Start(["Build features"]) --> IterateTF["Iterate timeframes: 15m, 1h, 4h, 1d"]
IterateTF --> CheckData{"Enough candles?"}
CheckData --> |No| PadZeros["Append nine zero features"]
CheckData --> |Yes| ComputeIndicators["Compute RSI, MACD, Bollinger, ATR,<br/>volume trend/expansion, returns, SMA alignment"]
ComputeIndicators --> AppendFeatures["Append nine features per timeframe"]
PadZeros --> NextTF["Next timeframe"]
AppendFeatures --> NextTF
NextTF --> End(["Return numpy feature vector"])
```

**Diagram sources**
- [feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)

**Section sources**
- [feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)

### Dataset Builder and Labeling
DatasetBuilder constructs training data from resolved predictions stored in the database. It:

- Retrieves up to 10,000 predictions.
- Sorts them chronologically by creation time.
- Reconstructs features if saved feature values are missing or invalid.
- Maps outcomes to class indices: DOWN=0, FLAT=1, UP=2.
- Records timestamps, actual returns, regimes, horizons, transaction costs, and markets.
- Sorts all arrays by timestamp to guarantee chronological alignment.
- Requires metadata alongside timestamps when building datasets for promotion evaluation.

```mermaid
flowchart TD
Start(["build_dataset()"]) --> LoadPredictions["Load resolved predictions"]
LoadPredictions --> SortChronological["Sort by created_at"]
SortChronological --> CheckMinSamples{"Samples >= minimum?"}
CheckMinSamples --> |No| ReturnEmpty["Return empty dataset"]
CheckMinSamples --> |Yes| BuildFeatures["Reconstruct or load features"]
BuildFeatures --> MapLabels["Map outcome to class index"]
MapLabels --> RecordMetadata["Record timestamps, returns, regimes,<br/>horizon, costs, markets"]
RecordMetadata --> SortArrays["Sort X, y, timestamps, metadata chronologically"]
SortArrays --> ReturnDataset["Return X, y, timestamps, metadata"]
```

**Diagram sources**
- [dataset_builder.py:28-114](file://learning/dataset_builder.py#L28-L114)

**Section sources**
- [dataset_builder.py:28-188](file://learning/dataset_builder.py#L28-L188)

### Walk-Forward Validator
WalkForwardValidator performs time-series cross-validation with support for:

- Configurable splits and minimum training size.
- Label horizon gaps.
- Timestamp-based purge gaps to prevent leakage between train and test windows.
- Per-fold classification metrics.
- Probability extraction for calibration.
- Out-of-fold records containing row index, true label, predicted label, and probabilities.

It aggregates mean accuracy, F1, precision, and recall, and reports whether the primary metric meets the configured threshold.

```mermaid
flowchart TD
Start(["validate(X, y, model_factory, timestamps)"]) --> ValidateInput["Validate shapes and timestamps"]
ValidateInput --> CreateSplits["Create TimeSeriesSplit folds"]
CreateSplits --> LoopFolds["For each fold"]
LoopFolds --> SelectIndices["Select train/test indices with gap/purge"]
SelectIndices --> TrainModel["Train fresh model instance"]
TrainModel --> Predict["Predict and extract probabilities"]
Predict --> RecordOOF["Record out-of-fold row"]
RecordOOF --> Metrics["Compute per-fold metrics"]
Metrics --> Aggregate["Aggregate metrics across folds"]
Aggregate --> Result["Return valid result with folds, aggregated metrics, OOF rows"]
```

**Diagram sources**
- [walkforward_validator.py:43-259](file://learning/walkforward_validator.py#L43-L259)

**Section sources**
- [walkforward_validator.py:25-300](file://learning/walkforward_validator.py#L25-L300)

### Promotion Gate and Confidence Calibration
ModelPromotionGate is the central safety mechanism. For both Random Forest and XGBoost, it checks:

- Minimum sample count.
- Minimum number of folds.
- Mean F1 and accuracy thresholds.
- Fold overlap and degradation limits.
- Calibration score derived from out-of-fold probabilities.
- Cost-adjusted net expectancy.
- Maximum drawdown.
- Stability across folds.
- Positive-net fold count.
- Regime coverage.
- Optional improvement over the active champion.

It also computes economic evidence including realized returns, transaction costs, futures funding estimates, period-equity drawdown, and regime performance.

Confidence calibration selects a historical cutoff that maximizes net expectancy after fees, with tie-breaking toward lower drawdown and higher coverage.

```mermaid
flowchart TD
Start(["ModelPromotionGate.evaluate()"]) --> SampleCheck{"Sample count >= minimum?"}
SampleCheck --> |No| FailReasons["Add failure reason"]
SampleCheck --> |Yes| ModelLoop["Evaluate RF and XGB"]
ModelLoop --> ClassificationChecks["F1, accuracy, folds, calibration"]
ClassificationChecks --> EconomicEvidence["Net expectancy, drawdown, stability, regime coverage"]
EconomicEvidence --> ChampionComparison{"Active champion exists?"}
ChampionComparison --> |Yes| RelativeImprovement["F1 and net expectancy improvement"]
ChampionComparison --> |No| SkipComparison["Mark as not applicable"]
RelativeImprovement --> CombineResults["Combine failures and passes"]
SkipComparison --> CombineResults
CombineResults --> ReturnGate["Return passes, models, economic_evidence, champion_evidence"]
```

**Diagram sources**
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [confidence_gate.py:236-338](file://learning/confidence_gate.py#L236-L338)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)

**Section sources**
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [confidence_gate.py:67-215](file://learning/confidence_gate.py#L67-L215)
- [confidence_gate.py:236-338](file://learning/confidence_gate.py#L236-L338)

### Model Trainer
ModelTrainer coordinates the complete training workflow:

1. Builds or accepts X, y, timestamps, and metadata.
2. Validates inputs and requires timestamps and aligned economic metadata.
3. Runs ensemble walk-forward validation for Random Forest and XGBoost.
4. Evaluates active champions on identical chronological folds.
5. Applies the promotion gate.
6. Only trains final deployable models if the gate passes.
7. Saves Random Forest, XGBoost, and scaler artifacts.
8. Registers candidates with status CANDIDATE and persisted promotion evidence.
9. Optionally trains a River online model using HoeffdingTreeClassifier.

Random Forest and XGBoost are trained on the full dataset after passing the gate. River is trained incrementally and registered separately.

```mermaid
flowchart TD
Start(["train_and_validate()"]) --> BuildOrAccept["Build dataset or accept inputs"]
BuildOrAccept --> ValidateInputs["Validate shapes, timestamps, metadata"]
ValidateInputs --> WalkForward["validate_ensemble()"]
WalkForward --> Champions["Validate active champions"]
Champions --> Gate["ModelPromotionGate.evaluate()"]
Gate --> Pass{"Gate passes?"}
Pass --> |No| SaveValidation["Save validation record"]
Pass --> |Yes| TrainFinal["_train_final_models()"]
TrainFinal --> SaveArtifacts["Save RF, XGB, scaler"]
SaveArtifacts --> Register["Register candidates"]
Register --> RiverOptional["train_river_online()"]
RiverOptional --> ReturnResult["Return training result"]
```

**Diagram sources**
- [trainer.py:38-103](file://learning/trainer.py#L38-L103)
- [trainer.py:154-205](file://learning/trainer.py#L154-L205)
- [trainer.py:278-311](file://learning/trainer.py#L278-L311)

**Section sources**
- [trainer.py:27-395](file://learning/trainer.py#L27-L395)

### Model Manager and Versioning
ModelManager implements a champion/challenger lifecycle:

- Registers challengers with artifact digests.
- Evaluates challengers using the same promotion gate used during training.
- Compares challengers with the current champion.
- Promotes a challenger only when all evidence requirements are satisfied.
- Supports rollback to a previous checkpoint.
- Stores evaluation results, promotion evidence, and criteria in the registry.

PromotionCriteria defines thresholds such as minimum net expectancy, maximum drawdown, calibration score, stability, regime coverage, sample size, and improvement over the champion.

```mermaid
classDiagram
class PromotionCriteria {
+min_net_expectancy
+max_drawdown_pct
+min_calibration_score
+min_stability_score
+min_regime_coverage
+min_samples
+min_improvement_over_champion
+to_dict()
+from_dict(data)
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
class ModelManager {
-repo
-validator
-criteria
-_champion
+get_champion(model_type)
+get_challengers(model_type)
+register_challenger(version, model_type, file_path, metrics, parent_version)
+evaluate_challenger(challenger, X, y, regime_labels, cost_per_trade, economic_metadata, timestamps)
+compare_with_champion(challenger, X, y, regime_labels)
+promote_challenger(challenger_version, evaluation)
+rollback_champion(model_type, target_version)
+get_model_history(model_type)
}
ModelManager --> PromotionCriteria : "uses"
ModelManager --> EvaluationResult : "produces"
```

**Diagram sources**
- [model_manager.py:27-70](file://learning/model_manager.py#L27-L70)
- [model_manager.py:73-540](file://learning/model_manager.py#L73-L540)

**Section sources**
- [model_manager.py:27-540](file://learning/model_manager.py#L27-L540)

### Algorithm Configuration and Hyperparameters
The implemented algorithms use the following configuration patterns:

| Algorithm | Library | Role | Key Parameters | Notes |
|---|---|---|---|---|
| Random Forest | sklearn.ensemble.RandomForestClassifier | Offline classifier | n_estimators=150, max_depth=12, random_state=42, n_jobs=-1 | Trained on scaled features after promotion gate approval |
| XGBoost | xgboost.XGBClassifier | Offline classifier | n_estimators=150, max_depth=6, learning_rate=0.05, random_state=42, n_jobs=1, eval_metric=mlogloss | Trained on scaled features after promotion gate approval |
| River Online | river.compose.Pipeline + tree.HoeffdingTreeClassifier | Incremental learner | grace_period=100, delta=1e-5, tau=0.05 | Trained via learn_one; persisted as candidate; not auto-activated |

During walk-forward validation, temporary pipelines use smaller defaults:

- Random Forest: n_estimators=100, max_depth=10, random_state=42, n_jobs=-1
- XGBoost: n_estimators=100, max_depth=6, learning_rate=0.05, random_state=42, n_jobs=1, eval_metric=mlogloss

These validation parameters differ from final training parameters, which is important for hyperparameter tuning strategies.

**Section sources**
- [trainer.py:162-173](file://learning/trainer.py#L162-L173)
- [trainer.py:278-311](file://learning/trainer.py#L278-L311)
- [walkforward_validator.py:271-289](file://learning/walkforward_validator.py#L271-L289)

### Prediction Generation Workflow
The prediction workflow integrates strategy signals with ML predictions:

1. IntelligenceCore collects OHLC data across supported timeframes.
2. FeatureEngine builds a feature vector.
3. Predictor returns averaged probabilities and predicted class.
4. Signals are processed through the decision engine.
5. LiveService can persist prediction details and apply resolved outcomes to the online River model.

```mermaid
sequenceDiagram
participant IC as "IntelligenceCore"
participant FE as "FeatureEngine"
participant PM as "Predictor"
participant DE as "DecisionEngine"
participant LS as "LiveService"
IC->>FE : build_features(symbol, market, ohlc_data)
FE-->>IC : feature_vector
IC->>PM : predict(feature_vector)
PM-->>IC : {prob_up, prob_down, prob_flat, predicted_class, confidence, model_version}
IC->>DE : evaluate_signal(signal)
LS->>LS : _learn_resolved_predictions()
LS->>LS : _persist_river()
```

**Diagram sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [predictor.py:59-100](file://learning/predictor.py#L59-L100)
- [live_service.py:673-720](file://learning/live_service.py#L673-L720)

**Section sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [live_service.py:649-725](file://learning/live_service.py#L649-L725)

## Dependency Analysis
The prediction system has clear layering:

- IntelligenceCore depends on FeatureEngine, Predictor, StrategySelector, DecisionEngine, and CandleManager.
- DatasetBuilder depends on Repository, FeatureEngine, and database models.
- ModelTrainer depends on DatasetBuilder, WalkForwardValidator, ModelPromotionGate, and Repository.
- ModelManager depends on WalkForwardValidator, ModelPromotionGate, Repository, and model lifecycle utilities.
- Predictor depends on joblib, sklearn, xgboost, and config.
- LiveService depends on River, joblib, and Repository.

```mermaid
graph LR
IC["IntelligenceCore"] --> FE["FeatureEngine"]
IC --> PM["Predictor"]
IC --> DE["DecisionEngine"]
IC --> CS["StrategySelector"]
DB["DatasetBuilder"] --> FE
DB --> Repo["Repository"]
TR["ModelTrainer"] --> DB
TR --> WFV["WalkForwardValidator"]
TR --> CG["ModelPromotionGate"]
TR --> Repo
MM["ModelManager"] --> WFV
MM --> CG
MM --> Repo
PM --> SK["sklearn"]
PM --> XGB["xgboost"]
PM --> JL["joblib"]
LS["LiveService"] --> River["river"]
LS --> JL
LS --> Repo
```

**Diagram sources**
- [intelligence_core.py:8-24](file://intelligence/intelligence_core.py#L8-L24)
- [dataset_builder.py:11-15](file://learning/dataset_builder.py#L11-L15)
- [trainer.py:10-22](file://learning/trainer.py#L10-L22)
- [model_manager.py:13-22](file://learning/model_manager.py#L13-L22)
- [predictor.py:10-17](file://learning/predictor.py#L10-L17)
- [live_service.py:673-720](file://learning/live_service.py#L673-L720)

**Section sources**
- [intelligence_core.py:8-24](file://intelligence/intelligence_core.py#L8-L24)
- [dataset_builder.py:11-15](file://learning/dataset_builder.py#L11-L15)
- [trainer.py:10-22](file://learning/trainer.py#L10-L22)
- [model_manager.py:13-22](file://learning/model_manager.py#L13-L22)
- [predictor.py:10-17](file://learning/predictor.py#L10-L17)

## Performance Considerations
- Random Forest uses parallel training (`n_jobs=-1`) for faster offline fitting but may consume more memory.
- XGBoost is configured with single-threaded training (`n_jobs=1`) in final training code, which reduces resource contention but increases training time.
- Walk-forward validation creates fresh model instances per fold, increasing CPU usage but preventing data leakage.
- Feature engineering iterates over four timeframes and computes multiple indicators; insufficient candle history leads to padded zero features rather than errors.
- DatasetBuilder sorts predictions chronologically and reorders all metadata arrays consistently to preserve temporal integrity.
- Promotion gate evaluation is expensive because it computes economic evidence, drawdown, stability, and regime performance across out-of-fold predictions.
- River online learning applies incremental updates one sample at a time; this is lightweight per update but can accumulate significant state over long histories.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| Predictor returns neutral probabilities and zero confidence | No trained Random Forest, XGBoost, or scaler files found | Run training pipeline and promote a validated model |
| Training returns insufficient data | Fewer than required resolved predictions or single-class targets | Collect more labeled outcomes or adjust minimum sample thresholds |
| Training fails due to timestamps | Missing or misaligned timestamps | Ensure DatasetBuilder includes timestamps and metadata |
| Training fails due to metadata alignment | Missing or misaligned economic metadata | Provide timestamps, actual_return_pct, transaction_costs, regimes, markets, and horizon_minutes |
| Promotion blocked by gate | One or more classification, calibration, economic, or champion-comparison checks failed | Inspect failure_reasons and improve model performance or data quality |
| River model never activates | River candidates are shadow models until promoted through the repository gate | Use ModelManager or LearningOrchestrator to promote only after passing the gate |
| Walk-forward validation has no valid folds | Insufficient data or too aggressive purge/gap settings | Increase dataset size or reduce effective_gap/purge_gap_ms |
| Feature vector contains many zeros | Missing OHLC data for one or more timeframes | Ensure candle data is collected for required timeframes before feature generation |

**Section sources**
- [predictor.py:59-65](file://learning/predictor.py#L59-L65)
- [trainer.py:38-63](file://learning/trainer.py#L38-L63)
- [confidence_gate.py:91-215](file://learning/confidence_gate.py#L91-L215)
- [walkforward_validator.py:99-101](file://learning/walkforward_validator.py#L99-L101)
- [dataset_builder.py:42-47](file://learning/dataset_builder.py#L42-L47)
- [live_service.py:695-722](file://learning/live_service.py#L695-L722)

## Conclusion
The Black-Market AI prediction system implements a robust hybrid ML architecture centered on Random Forest, XGBoost, and River online learning. Its most important design principle is safety: models are not activated merely because they perform well on historical data. They must pass purged walk-forward validation, calibration checks, cost-adjusted economic evidence, stability and regime coverage requirements, and often a champion-comparison threshold.

For production use:

- Treat Random Forest and XGBoost as the primary offline classifiers.
- Use River as an incremental learning candidate that requires explicit promotion.
- Always validate with chronological timestamps and aligned economic metadata.
- Monitor promotion gate failure reasons to understand why models are rejected.
- Prefer ModelManager for versioning, artifact verification, promotion, and rollback.
- Keep feature engineering resilient by handling missing timeframes gracefully.