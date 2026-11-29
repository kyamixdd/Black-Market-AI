# Signal Validation & Confidence Scoring

<cite>
**Referenced Files in This Document**
- [signal_validator.py](file://intelligence/signal_validator.py)
- [confidence_engine.py](file://intelligence/confidence_engine.py)
- [decision_engine.py](file://intelligence/decision_engine.py)
- [event_models.py](file://core/event_models.py)
- [orchestrator.py](file://core/orchestrator.py)
- [confidence_gate.py](file://learning/confidence_gate.py)
- [signals.py](file://src_tauri/backend/api/routes/signals.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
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
This document explains the signal validation and confidence scoring systems that ensure signal reliability and quantify decision certainty. It covers:
- The signal filtering pipeline, including quality checks, false-positive reduction, and correlation with model predictions.
- The confidence scoring methodology, including uncertainty estimation, calibration, and adaptive thresholding.
- Validation rules, confidence decay mechanisms, and signal aging logic.
- Examples for custom validation rules, confidence score interpretation, and threshold tuning.
- Integration with risk management, alerting for low-confidence signals, and debugging tools for signal quality issues.

The system is event-driven: strategies propose signals, a decision engine validates and scores them, and an orchestrator applies additional live gates before paper trading or downstream execution.

## Project Structure
The relevant code is organized into intelligence modules for validation and confidence, core orchestration and events, learning-based calibration and promotion gating, backend API endpoints for inspection, and monitoring for drift and reliability.

```mermaid
graph TB
Strategy["Strategy Layer"] --> EventBus["Event Bus"]
EventBus --> DecisionEngine["Decision Engine"]
DecisionEngine --> SignalValidator["Signal Validator"]
DecisionEngine --> ConfidenceEngine["Confidence Engine"]
DecisionEngine --> Orchestrator["Orchestrator"]
Orchestrator --> ConfidenceGate["Confidence Gate"]
Orchestrator --> DriftMonitor["Drift Monitor"]
Orchestrator --> Simulator["Paper Trading Simulator"]
BackendAPI["Signals API"] --> Orchestrator
```

**Diagram sources**
- [decision_engine.py:15-46](file://intelligence/decision_engine.py#L15-L46)
- [signal_validator.py:10-42](file://intelligence/signal_validator.py#L10-L42)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [orchestrator.py:438-465](file://core/orchestrator.py#L438-L465)
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [signals.py:12-61](file://src_tauri/backend/api/routes/signals.py#L12-L61)
- [drift_monitor.py:136-190](file://monitoring/drift_monitor.py#L136-L190)

**Section sources**
- [decision_engine.py:1-47](file://intelligence/decision_engine.py#L1-L47)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [signals.py:1-62](file://src_tauri/backend/api/routes/signals.py#L1-L62)

## Core Components
- SignalValidator: enforces structural and price sanity rules, direction correctness, and minimum risk-reward thresholds to reduce false positives early.
- ConfidenceEngine: computes a normalized confidence score from raw model score, risk-reward ratio, and market regime bonus.
- DecisionEngine: orchestrates validation, confidence calculation, and publishes validated or rejected signals via the event bus.
- Orchestrator: subscribes to signal events, applies live paper-trading confidence gate using calibrated thresholds, data freshness, feature validity, and model agreement.
- ConfidenceGate: selects historical confidence thresholds and evaluates live confidence against model-version-specific cutoffs.
- DriftMonitor: monitors prediction accuracy, calibration, strategy performance, and system health to detect degradation and generate alerts.

**Section sources**
- [signal_validator.py:10-42](file://intelligence/signal_validator.py#L10-L42)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [decision_engine.py:15-46](file://intelligence/decision_engine.py#L15-L46)
- [orchestrator.py:438-601](file://core/orchestrator.py#L438-L601)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [confidence_gate.py:349-416](file://learning/confidence_gate.py#L349-L416)
- [drift_monitor.py:136-200](file://monitoring/drift_monitor.py#L136-L200)

## Architecture Overview
The end-to-end flow starts when a strategy proposes a signal. The orchestrator forwards it to the decision engine, which runs rule-based validation and confidence scoring. If the signal passes, the orchestrator applies a live confidence gate that requires a trained active model, fresh market data, valid features, directional agreement, and a historically calibrated confidence threshold. Signals are then recorded as autonomous decisions and may proceed to paper trading; low-confidence or invalid signals are rejected and logged.

```mermaid
sequenceDiagram
participant Strategy as "Strategy"
participant EventBus as "Event Bus"
participant Orchestrator as "Orchestrator"
participant DecisionEngine as "Decision Engine"
participant Validator as "Signal Validator"
participant ConfEngine as "Confidence Engine"
participant Gate as "Confidence Gate"
participant Simulator as "Paper Trading"
Strategy->>EventBus : "SIGNAL_PROPOSED(signal)"
EventBus->>Orchestrator : "SIGNAL_PROPOSED"
Orchestrator->>DecisionEngine : "evaluate_signal(signal)"
DecisionEngine->>Validator : "validate(signal)"
Validator-->>DecisionEngine : "is_valid, reason"
alt Invalid
DecisionEngine->>EventBus : "SIGNAL_REJECTED(reason)"
else Valid
DecisionEngine->>ConfEngine : "calculate(signal)"
ConfEngine-->>DecisionEngine : "confidence"
DecisionEngine->>EventBus : "SIGNAL_VALIDATED(confidence)"
Orchestrator->>Gate : "_live_paper_confidence_gate(signal)"
Gate-->>Orchestrator : "allowed, reason"
alt Allowed
Orchestrator->>Simulator : "paper trade workflow"
else Blocked
Orchestrator->>EventBus : "SIGNAL_REJECTED(reason)"
end
end
```

**Diagram sources**
- [decision_engine.py:21-46](file://intelligence/decision_engine.py#L21-L46)
- [orchestrator.py:464-465](file://core/orchestrator.py#L464-L465)
- [orchestrator.py:608-627](file://core/orchestrator.py#L608-L627)
- [event_models.py:15-18](file://core/event_models.py#L15-L18)

**Section sources**
- [decision_engine.py:21-46](file://intelligence/decision_engine.py#L21-L46)
- [orchestrator.py:464-627](file://core/orchestrator.py#L464-L627)

## Detailed Component Analysis

### Signal Validation Pipeline
The validator performs:
- Required field presence checks.
- Finite positive price checks for entry, stop-loss, and take-profit levels.
- Directional consistency: LONG/BUY must have stop-loss below entry and entry below the minimum take-profit; SHORT/SELL must have entry between maximum take-profit and stop-loss.
- Risk-reward check: reward divided by risk must be at least 0.5.

This pipeline reduces false positives by rejecting malformed or poorly structured signals before any model evaluation.

```mermaid
flowchart TD
Start(["Signal Received"]) --> Fields["Check required fields"]
Fields --> Prices["Validate finite positive prices"]
Prices --> Direction{"Direction valid?"}
Direction --> |No| RejectDir["Reject: unknown direction"]
Direction --> |Yes| PriceOrder{"Price order correct?"}
PriceOrder --> |No| RejectOrder["Reject: invalid price order"]
PriceOrder --> |Yes| RR["Compute risk and reward"]
RR --> RRCheck{"Reward/Risk >= 0.5?"}
RRCheck --> |No| RejectRR["Reject: poor risk-reward"]
RRCheck --> |Yes| Accept["Accept"]
```

**Diagram sources**
- [signal_validator.py:11-42](file://intelligence/signal_validator.py#L11-L42)

**Section sources**
- [signal_validator.py:10-42](file://intelligence/signal_validator.py#L10-L42)

### Confidence Scoring Methodology
The confidence engine normalizes inputs and combines three factors:
- Raw score: scaled from a 0–100 range to 0–1.
- Risk-reward score: capped at 3:1 ratio, normalized to 0–1.
- Market regime bonus: weighted contribution based on regime type.

Final confidence is clamped to 0–1.

```mermaid
flowchart TD
S0["Input signal"] --> Normalize["Normalize raw_score to [0,1]"]
Normalize --> RRCalc["Compute RR = |TP - Entry| / |Entry - SL|"]
RRCalc --> RRScore["Cap RR at 3:1 and normalize to [0,1]"]
RRScore --> Regime["Map regime to bonus and normalize"]
Regime --> Weighted["Weighted sum: score*0.6 + rr*0.2 + regime*0.2"]
Weighted --> Clamp["Clamp to [0,1]"]
Clamp --> Output["Confidence"]
```

**Diagram sources**
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

**Section sources**
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

### Decision Engine Flow
The decision engine:
- Validates the signal.
- Computes confidence.
- Publishes SIGNAL_VALIDATED if confidence meets the internal threshold (0.65), otherwise publishes SIGNAL_REJECTED with a low-confidence reason.

```mermaid
sequenceDiagram
participant DE as "DecisionEngine"
participant SV as "SignalValidator"
participant CE as "ConfidenceEngine"
participant EB as "EventBus"
DE->>SV : "validate(signal)"
SV-->>DE : "valid, reason"
alt Not valid
DE->>EB : "SIGNAL_REJECTED(reason)"
else Valid
DE->>CE : "calculate(signal)"
CE-->>DE : "confidence"
alt confidence >= 0.65
DE->>EB : "SIGNAL_VALIDATED(signal)"
else
DE->>EB : "SIGNAL_REJECTED('Low confidence')"
end
end
```

**Diagram sources**
- [decision_engine.py:21-46](file://intelligence/decision_engine.py#L21-L46)

**Section sources**
- [decision_engine.py:15-46](file://intelligence/decision_engine.py#L15-L46)

### Live Confidence Gate and Adaptive Thresholding
The orchestrator’s live paper confidence gate adds robustness:
- Requires an active trained model matching the registry.
- Retrieves historical predictions and calibrates a model-version-specific confidence threshold.
- Checks market snapshot freshness against a staleness limit.
- Builds features and ensures they are finite and correctly shaped.
- Compares model predicted class with strategy direction.
- Applies evaluate_live_confidence to enforce a calibrated cutoff.

Threshold selection uses historical probabilities and forward returns, accounting for fees, drawdown, coverage, and stability.

```mermaid
flowchart TD
OStart["Orchestrator receives validated signal"] --> ModelCheck["Active trained model available?"]
ModelCheck --> |No| BlockModel["Block: no active model"]
ModelCheck --> |Yes| Registry["Predictor matches active registry?"]
Registry --> |No| BlockRegistry["Block: predictor mismatch"]
Registry --> |Yes| Calibrate["Calibrate threshold from history"]
Calibrate --> Freshness["Market snapshot within staleness limit?"]
Freshness --> |No| BlockStale["Block: stale data"]
Freshness --> |Yes| Features["Build features and validate shape/finiteness"]
Features --> |Invalid| BlockFeatures["Block: features unavailable"]
Features --> |Valid| Prediction["Get model prediction"]
Prediction --> Agreement{"Predicted class agrees with strategy direction?"}
Agreement --> |No| BlockDisagree["Block: disagreement"]
Agreement --> |Yes| Cutoff["Evaluate confidence vs calibrated cutoff"]
Cutoff --> |Below| BlockCutoff["Block: below threshold"]
Cutoff --> |Above| Allow["Allow paper trading"]
```

**Diagram sources**
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [confidence_gate.py:349-416](file://learning/confidence_gate.py#L349-L416)

**Section sources**
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [confidence_gate.py:349-416](file://learning/confidence_gate.py#L349-L416)

### Signal Aging and Decay
Signal aging is enforced through:
- Data staleness checks: market snapshots must not be too old relative to current time.
- Closed-candle sufficiency: multiple timeframes require sufficient closed candles before feature construction.
- Event lifecycle: a dedicated SIGNAL_EXPIRED event exists for signaling expired signals, and the orchestrator has a handler for it.

These mechanisms prevent outdated or insufficiently supported signals from being acted upon.

```mermaid
flowchart TD
A["Signal enters live gate"] --> AgeCheck["Check market snapshot age <= SIGNAL_STALE_SECONDS"]
AgeCheck --> |Too old| Expire["Reject: stale data"]
AgeCheck --> |OK| CandleCheck["Check closed candles per timeframe"]
CandleCheck --> |Insufficient| RejectCandles["Reject: insufficient data"]
CandleCheck --> |OK| Proceed["Proceed to prediction and threshold"]
```

**Diagram sources**
- [orchestrator.py:516-547](file://core/orchestrator.py#L516-L547)
- [event_models.py:18](file://core/event_models.py#L18)

**Section sources**
- [orchestrator.py:516-547](file://core/orchestrator.py#L516-L547)
- [event_models.py:12-18](file://core/event_models.py#L12-L18)

### Correlation Analysis and False Positive Reduction
False positive reduction occurs at multiple stages:
- Rule-based validation rejects structurally invalid or poor-risk-reward signals.
- Live gate requires model agreement with strategy direction.
- Historical calibration ensures only signals above a statistically grounded threshold pass.
- Drift monitor detects prediction accuracy and calibration degradation, generating alerts when reliability drops.

```mermaid
graph TB
Rules["Rule-Based Validation"] --> Gate["Live Confidence Gate"]
Gate --> Calibration["Historical Calibration"]
Calibration --> Drift["Drift Monitoring"]
Drift --> Alerts["Alerts & Recovery Recommendations"]
```

**Diagram sources**
- [signal_validator.py:11-42](file://intelligence/signal_validator.py#L11-L42)
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [drift_monitor.py:136-200](file://monitoring/drift_monitor.py#L136-L200)

**Section sources**
- [signal_validator.py:11-42](file://intelligence/signal_validator.py#L11-L42)
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [drift_monitor.py:136-200](file://monitoring/drift_monitor.py#L136-L200)

### Integration with Risk Management and Alerting
- Risk integration: the orchestrator periodically evaluates adaptive risk against simulator state and can pause entries based on daily loss limits.
- Alerting: drift monitor generates structured alerts with severity and recovery recommendations; orchestrator integrates drift checks and can surface readiness reasons.
- Low-confidence signals: decision engine publishes SIGNAL_REJECTED with “Low confidence” when below its internal threshold; orchestrator also blocks signals that fail the live confidence gate.

**Section sources**
- [orchestrator.py:790-846](file://core/orchestrator.py#L790-L846)
- [drift_monitor.py:136-200](file://monitoring/drift_monitor.py#L136-L200)
- [decision_engine.py:35-46](file://intelligence/decision_engine.py#L35-L46)

### Debugging Tools and Observability
- Signals API provides endpoints to list recent signals, filter by market or strategy, and compute average confidence and distribution by direction and strategy.
- Orchestrator exposes health and status information, including model availability, calibration status, and readiness reasons.
- Logging includes rejection reasons and confidence values for diagnostics.

**Section sources**
- [signals.py:12-61](file://src_tauri/backend/api/routes/signals.py#L12-L61)
- [orchestrator.py:790-846](file://core/orchestrator.py#L790-L846)
- [decision_engine.py:26-46](file://intelligence/decision_engine.py#L26-L46)

## Dependency Analysis
The following diagram shows key dependencies among components involved in signal validation and confidence scoring.

```mermaid
graph LR
EV["Event Models"] --> DE["Decision Engine"]
SV["Signal Validator"] --> DE
CE["Confidence Engine"] --> DE
DE --> ORCH["Orchestrator"]
ORCH --> CG["Confidence Gate"]
ORCH --> DM["Drift Monitor"]
API["Signals API"] --> ORCH
```

**Diagram sources**
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [decision_engine.py:7-10](file://intelligence/decision_engine.py#L7-L10)
- [orchestrator.py:438-465](file://core/orchestrator.py#L438-L465)
- [signals.py:6-7](file://src_tauri/backend/api/routes/signals.py#L6-L7)

**Section sources**
- [decision_engine.py:7-10](file://intelligence/decision_engine.py#L7-L10)
- [orchestrator.py:438-465](file://core/orchestrator.py#L438-L465)

## Performance Considerations
- Validation is lightweight and deterministic, minimizing CPU overhead.
- Confidence calculation involves simple arithmetic and dictionary lookups.
- Live gate performs feature construction and model inference; caching of calibration results reduces repeated computation.
- Drift monitor throttles checks to avoid excessive resource usage and aggregates metrics efficiently.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Missing fields or non-finite prices: ensure all required fields exist and prices are finite and positive.
- Invalid direction or price order: verify direction matches strategy semantics and price ordering aligns with LONG/SHORT rules.
- Poor risk-reward: adjust stop-loss or take-profit to meet minimum reward/risk ratio.
- Low confidence: review raw_score, risk-reward, and regime inputs; consider recalibrating thresholds with more historical data.
- Stale market data: ensure market snapshots are refreshed within the staleness window.
- Insufficient closed candles: extend data windows or reduce timeframe requirements.
- Model disagreement: confirm strategy direction aligns with model predicted class.
- Threshold mismatch: ensure the active model version matches the calibrated threshold version.
- Drift alerts: investigate accuracy/calibration drops, strategy underperformance, or system resource constraints; follow recovery recommendations.

**Section sources**
- [signal_validator.py:11-42](file://intelligence/signal_validator.py#L11-L42)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [drift_monitor.py:136-200](file://monitoring/drift_monitor.py#L136-L200)

## Conclusion
The signal validation and confidence scoring system combines strict rule-based validation, multi-factor confidence scoring, and a robust live confidence gate with historical calibration. This layered approach reduces false positives, quantifies uncertainty, and adapts thresholds to real-world performance. Integrated drift monitoring and risk controls provide ongoing reliability assurance, while APIs and logging support observability and troubleshooting.

[No sources needed since this section summarizes without analyzing specific files]