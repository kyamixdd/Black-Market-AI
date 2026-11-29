# Performance Analysis & Monitoring

<cite>
**Referenced Files in This Document**
- [performance_analyzer.py](file://learning/performance_analyzer.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
- [confidence_gate.py](file://learning/confidence_gate.py)
- [learning.py](file://src_tauri/backend/api/routes/learning.py)
- [model_lifecycle.py](file://learning/model_lifecycle.py)
- [test_model_performance_dashboard.py](file://tests/test_model_performance_dashboard.py)
- [test_drift_monitor_phase20.py](file://tests/test_drift_monitor_phase20.py)
- [test_confidence_gate_costs.py](file://tests/test_confidence_gate_costs.py)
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
This document explains the performance analysis and monitoring system that tracks model effectiveness over time, detects drift and degradation, and gates live predictions through calibrated confidence thresholds. It covers:

- The performance analyzer for evaluating accuracy, precision, recall, and business metrics such as profit factor and win rate.
- The drift monitor for detecting concept drift, data distribution shifts, regime instability, and resource exhaustion with alerting and recovery recommendations.
- The confidence gate for filtering predictions based on historical calibration and economic evidence.
- Examples of dashboards, alerts, and automated retraining triggers.
- Integration between monitoring and operational decisions, including when to trigger retraining or replacement.

## Project Structure
The relevant implementation is split across learning, monitoring, backend API routes, and tests:

```mermaid
graph TB
subgraph "Learning"
PA["PerformanceAnalyzer<br/>learning/performance_analyzer.py"]
CG["Confidence Gate<br/>learning/confidence_gate.py"]
ML["Model Lifecycle Metrics<br/>learning/model_lifecycle.py"]
end
subgraph "Monitoring"
DM["DriftMonitor<br/>monitoring/drift_monitor.py"]
end
subgraph "Backend API"
LRN["Learning Routes<br/>src_tauri/backend/api/routes/learning.py"]
end
subgraph "Tests"
T1["Dashboard Tests<br/>tests/test_model_performance_dashboard.py"]
T2["Drift Tests<br/>tests/test_drift_monitor_phase20.py"]
T3["Confidence Gate Tests<br/>tests/test_confidence_gate_costs.py"]
end
LRN --> PA
LRN --> DM
LRN --> CG
PA --> ML
T1 --> LRN
T2 --> DM
T3 --> CG
```

**Diagram sources**
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)
- [drift_monitor.py:136-278](file://monitoring/drift_monitor.py#L136-L278)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)
- [model_lifecycle.py:60-82](file://learning/model_lifecycle.py#L60-L82)
- [test_model_performance_dashboard.py:26-53](file://tests/test_model_performance_dashboard.py#L26-L53)
- [test_drift_monitor_phase20.py:20-67](file://tests/test_drift_monitor_phase20.py#L20-L67)
- [test_confidence_gate_costs.py:18-46](file://tests/test_confidence_gate_costs.py#L18-L46)

**Section sources**
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)
- [drift_monitor.py:136-278](file://monitoring/drift_monitor.py#L136-L278)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)

## Core Components
- Performance Analyzer: Computes overall and grouped prediction accuracy, identifies failure patterns, and proposes improvements. It also persists reports into the database.
- Drift Monitor: Tracks rolling metrics for accuracy, calibration, strategy Sharpe, feature PSI, regime stability, data quality, and system resources. It emits structured alerts with recovery recommendations.
- Confidence Gate: Selects a cost-aware confidence threshold from historical calibration and evaluates live predictions against a version-matched cutoff. It also includes a promotion gate that validates challenger models using classification, calibration, and economic evidence.
- Learning API Dashboard: Exposes classification metrics (accuracy, precision, recall) and trading metrics (profit factor, win rate, drawdown, Sharpe) derived from resolved predictions and closed paper trades.

**Section sources**
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)
- [drift_monitor.py:136-278](file://monitoring/drift_monitor.py#L136-L278)
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)

## Architecture Overview
The system integrates three layers:

1. Data ingestion layer: Resolved predictions and closed trades are retrieved via the bridge/repository.
2. Analytics layer:
   - PerformanceAnalyzer aggregates accuracy and grouped metrics.
   - DriftMonitor computes rolling statistics and compares them to baselines.
   - ConfidenceGate selects and applies calibrated thresholds.
3. Operational layer:
   - Learning API exposes dashboard endpoints.
   - Alerts drive operational actions such as retraining, rollback, or risk reduction.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "Learning API<br/>src_tauri/backend/api/routes/learning.py"
participant Bridge as "Bridge/Repository"
participant Perf as "PerformanceAnalyzer"
participant Drift as "DriftMonitor"
participant Conf as "ConfidenceGate"
Client->>API : GET /learning/performance
API->>Bridge : get_recent_predictions()
API->>Bridge : get_recent_trades()
API-->>Client : {accuracy, precision, recall,<br/>profit_factor, win_rate, sharpe}
Client->>API : GET /learning/status
API->>Bridge : get_learning_status()
API-->>Client : Status
Note over Drift : check_all() runs periodically
Drift->>Drift : RollingMetrics.update()
Drift-->>Client : Alerts if thresholds breached
Note over Conf : evaluate_live_confidence()
Conf-->>Client : Allow/Deny based on threshold
```

**Diagram sources**
- [learning.py:78-100](file://src_tauri/backend/api/routes/learning.py#L78-L100)
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [confidence_gate.py:401-416](file://learning/confidence_gate.py#L401-L416)

## Detailed Component Analysis

### Performance Analyzer
Responsibilities:
- Generate comprehensive performance reports over a configurable lookback window.
- Compute overall accuracy and group by strategy, market, symbol, timeframe, regime, model version, and confidence range.
- Identify systematic failures such as low accuracy by strategy/regime/symbol and high-confidence wrong predictions.
- Generate improvement proposals like weight adjustments, regime handling changes, recalibration, symbol exclusion, and model rollback.
- Persist reports to the database.

Key behaviors:
- Grouped metrics include count, accuracy, average confidence, and average simulated return per group.
- Failure pattern detection uses thresholds on accuracy and sample counts to avoid noise.
- Proposals map patterns to actionable changes with expected impact.

```mermaid
flowchart TD
Start(["Generate Report"]) --> Fetch["Fetch Predictions History"]
Fetch --> Filter["Filter Evaluated Predictions Within Window"]
Filter --> Metrics["Compute Overall Accuracy"]
Metrics --> Groups["Group by Strategy/Market/Symbol/Timeframe/Regime/Model/Confidence"]
Groups --> Patterns["Identify Failure Patterns"]
Patterns --> Proposals["Generate Improvement Proposals"]
Proposals --> Save["Save Report to Database"]
Save --> End(["Return Report"])
```

**Diagram sources**
- [performance_analyzer.py:21-78](file://learning/performance_analyzer.py#L21-L78)
- [performance_analyzer.py:80-121](file://learning/performance_analyzer.py#L80-L121)
- [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181)
- [performance_analyzer.py:183-240](file://learning/performance_analyzer.py#L183-L240)
- [performance_analyzer.py:242-258](file://learning/performance_analyzer.py#L242-L258)

Operational integration:
- Use report fields such as `by_strategy`, `by_regime`, `by_model_version`, and `improvement_proposals` to decide whether to adjust selector weights, review regime detection, recalibrate confidence, exclude symbols, or roll back models.

**Section sources**
- [performance_analyzer.py:21-78](file://learning/performance_analyzer.py#L21-L78)
- [performance_analyzer.py:80-121](file://learning/performance_analyzer.py#L80-L121)
- [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181)
- [performance_analyzer.py:183-240](file://learning/performance_analyzer.py#L183-L240)
- [performance_analyzer.py:242-258](file://learning/performance_analyzer.py#L242-L258)

### Drift Monitor
Responsibilities:
- Track rolling windows for prediction accuracy, model calibration (Brier score), strategy Sharpe, feature PSI, regime stability, data quality, and system resources.
- Establish baselines after sufficient samples and compare current values to detect warning and critical drift.
- Emit structured alerts with severity, metric names, current/baseline/threshold values, and recovery recommendations.
- Provide status reporting, alert filtering, acknowledgment, and baseline reset capabilities.

Key checks:
- Prediction accuracy drift: absolute drop and degrading trend detection.
- Model calibration drift: Brier score increase thresholds.
- Strategy performance drift: Sharpe drop and trend detection.
- Feature distribution drift: PSI thresholds per feature.
- Market regime shift: instability and adverse regime persistence.
- Data quality degradation: score thresholds.
- System resource exhaustion: CPU/memory/disk usage thresholds.

```mermaid
classDiagram
class DriftThresholds {
+float accuracy_warning_drop
+float accuracy_critical_drop
+float calibration_warning_increase
+float calibration_critical_increase
+float strategy_sharpe_warning_drop
+float strategy_sharpe_critical_drop
+float feature_psi_warning
+float feature_psi_critical
+int regime_shift_warning_days
+int regime_shift_critical_days
+float data_quality_warning_score
+float data_quality_critical_score
+float cpu_warning_pct
+float cpu_critical_pct
+float memory_warning_pct
+float memory_critical_pct
+float disk_warning_pct
+float disk_critical_pct
}
class RollingMetrics {
+int window_size
+add(value)
+mean() float
+std() float
+min() float
+max() float
+trend(periods) float
+is_degrading(min_periods, threshold) bool
}
class DriftAlert {
+DriftType drift_type
+AlertSeverity severity
+string message
+string metric_name
+float current_value
+float baseline_value
+float threshold
+datetime timestamp
+string[] recovery_recommendations
+bool acknowledged
}
class DriftMonitor {
+check_all(...) DriftAlert[]
+get_recent_alerts(severity, drift_type, hours) DriftAlert[]
+acknowledge_alert(alert) void
+get_status() dict
+reset_baselines() void
}
DriftMonitor --> DriftThresholds : "uses"
DriftMonitor --> RollingMetrics : "tracks"
DriftMonitor --> DriftAlert : "emits"
```

**Diagram sources**
- [drift_monitor.py:39-90](file://monitoring/drift_monitor.py#L39-L90)
- [drift_monitor.py:92-134](file://monitoring/drift_monitor.py#L92-L134)
- [drift_monitor.py:136-191](file://monitoring/drift_monitor.py#L136-L191)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [drift_monitor.py:738-792](file://monitoring/drift_monitor.py#L738-L792)

Alert lifecycle and operational use:
- `check_all()` returns new alerts; these can be persisted or forwarded to notification systems.
- `get_recent_alerts()` supports filtering by severity and drift type for dashboards.
- `acknowledge_alert()` allows operators to mark alerts handled.
- `reset_baselines()` should be called after model retraining to avoid stale comparisons.

Example alert scenarios validated by tests:
- Accuracy warning/critical drops.
- Calibration deterioration.
- Strategy Sharpe degradation.
- Feature PSI warnings/criticals.
- Regime instability and extended adverse regimes.
- Data quality warnings/criticals.
- CPU/memory/disk warnings/criticals.

**Section sources**
- [drift_monitor.py:39-90](file://monitoring/drift_monitor.py#L39-L90)
- [drift_monitor.py:92-134](file://monitoring/drift_monitor.py#L92-L134)
- [drift_monitor.py:136-278](file://monitoring/drift_monitor.py#L136-L278)
- [drift_monitor.py:280-355](file://monitoring/drift_monitor.py#L280-L355)
- [drift_monitor.py:357-403](file://monitoring/drift_monitor.py#L357-L403)
- [drift_monitor.py:405-482](file://monitoring/drift_monitor.py#L405-L482)
- [drift_monitor.py:484-526](file://monitoring/drift_monitor.py#L484-L526)
- [drift_monitor.py:528-587](file://monitoring/drift_monitor.py#L528-L587)
- [drift_monitor.py:589-626](file://monitoring/drift_monitor.py#L589-L626)
- [drift_monitor.py:628-736](file://monitoring/drift_monitor.py#L628-L736)
- [drift_monitor.py:738-792](file://monitoring/drift_monitor.py#L738-L792)
- [test_drift_monitor_phase20.py:114-138](file://tests/test_drift_monitor_phase20.py#L114-L138)
- [test_drift_monitor_phase20.py:140-150](file://tests/test_drift_monitor_phase20.py#L140-L150)
- [test_drift_monitor_phase20.py:151-179](file://tests/test_drift_monitor_phase20.py#L151-L179)
- [test_drift_monitor_phase20.py:181-195](file://tests/test_drift_monitor_phase20.py#L181-L195)
- [test_drift_monitor_phase20.py:197-224](file://tests/test_drift_monitor_phase20.py#L197-L224)
- [test_drift_monitor_phase20.py:226-263](file://tests/test_drift_monitor_phase20.py#L226-L263)
- [test_drift_monitor_phase20.py:265-294](file://tests/test_drift_monitor_phase20.py#L265-L294)
- [test_drift_monitor_phase20.py:296-355](file://tests/test_drift_monitor_phase20.py#L296-L355)

### Confidence Gate
Responsibilities:
- Select a confidence threshold from historical calibration outcomes, accounting for transaction costs and terminal exit fees.
- Evaluate live predictions against a version-matched calibrated threshold.
- Validate model promotions using classification, calibration, and economic evidence, including comparison to an active champion.

Key functions:
- `select_confidence_threshold`: Scans candidate thresholds, computes net expectancy after fees, drawdown, win rate, profit factor, and coverage. Optionally evaluates held-out test arrays without influencing selection.
- `evaluate_live_confidence`: Fail-closed gate requiring valid model version, matching calibrated version, finite threshold within [0.5, 1.0], and confidence above threshold.
- `ModelPromotionGate.evaluate`: Validates walk-forward results, calibration score, net expectancy, drawdown, stability, regime coverage, and champion improvement.

```mermaid
flowchart TD
Start(["Select Threshold"]) --> Validate["Validate Inputs"]
Validate --> Candidates["Iterate Candidate Thresholds"]
Candidates --> Active["Compute Active Signals and Fees"]
Active --> Net["Compute Net Returns and Drawdown"]
Net --> Metrics["Compute Win Rate, Profit Factor, Expectancy"]
Metrics --> Best["Select Best Threshold by Objectives"]
Best --> Heldout{"Held-out Test Provided?"}
Heldout --> |Yes| EvalTest["Evaluate Test Metrics Only"]
Heldout --> |No| ReturnSel["Return Selected Threshold"]
EvalTest --> ReturnSel
```

**Diagram sources**
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)

Promotion gate validation flow:
- Checks minimum samples, folds, mean F1/accuracy, fold degradation, calibration score.
- Computes economic evidence: net expectancy, drawdown, stability, regime coverage, fees/funding costs.
- Compares challenger vs champion for relative F1 and net expectancy improvement.

```mermaid
flowchart TD
PStart(["Promotion Evaluation"]) --> Samples["Check Sample Count"]
Samples --> Folds["Check Fold Count and Indices"]
Folds --> Class["Check Mean F1/Accuracy and Fold Degradation"]
Class --> Calib["Compute Calibration Score"]
Calib --> Econ["Compute Economic Evidence"]
Econ --> Champion{"Champion Available?"}
Champion --> |Yes| Compare["Compare Relative F1 and Net Expectancy"]
Champion --> |No| Absolute["Apply Absolute Gates Only"]
Compare --> Decision["Decision: Pass/Fail"]
Absolute --> Decision
```

**Diagram sources**
- [confidence_gate.py:86-215](file://learning/confidence_gate.py#L86-L215)
- [confidence_gate.py:217-338](file://learning/confidence_gate.py#L217-L338)

Live gating behavior:
- If model version is unavailable or mismatched, or threshold is invalid, the gate denies the prediction.
- If confidence is below the calibrated threshold, the gate denies.

**Section sources**
- [confidence_gate.py:9-65](file://learning/confidence_gate.py#L9-L65)
- [confidence_gate.py:86-215](file://learning/confidence_gate.py#L86-L215)
- [confidence_gate.py:217-338](file://learning/confidence_gate.py#L217-L338)
- [confidence_gate.py:349-416](file://learning/confidence_gate.py#L349-L416)
- [test_confidence_gate_costs.py:18-46](file://tests/test_confidence_gate_costs.py#L18-L46)
- [test_confidence_gate_costs.py:50-59](file://tests/test_confidence_gate_costs.py#L50-L59)
- [test_confidence_gate_costs.py:63-87](file://tests/test_confidence_gate_costs.py#L63-L87)
- [test_confidence_gate_costs.py:115-172](file://tests/test_confidence_gate_costs.py#L115-L172)

### Learning API Dashboard
Responsibilities:
- Expose `/learning/performance` returning classification metrics (accuracy, precision, recall) and trading metrics (trade count, profit factor, win rate, max drawdown, Sharpe).
- Derive classification metrics from resolved predictions and trading metrics from closed paper trades.
- Compute daily equity returns and annualized Sharpe ratio where possible.

Dashboard output fields:
- `prediction_count`, `accuracy_pct`, `precision_macro_pct`, `recall_macro_pct`.
- `trade_count`, `profit_factor`, `win_rate_pct`, `max_drawdown_pct`, `sharpe_ratio`.
- Source annotations indicating which data feeds were used.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "GET /learning/performance"
participant Bridge as "Bridge"
participant Sim as "Simulator"
Client->>API : Request
API->>Bridge : get_recent_predictions(limit=10000)
API->>Bridge : get_recent_trades(limit=10000)
API->>Sim : Read initial balances
API-->>Client : Classification + Trading Metrics
```

**Diagram sources**
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)

Validation examples:
- Correctly filters unresolved predictions and open trades.
- Handles infinite profit factor when there are no losses.
- Reports None metrics when insufficient evidence exists.

**Section sources**
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)
- [test_model_performance_dashboard.py:26-53](file://tests/test_model_performance_dashboard.py#L26-L53)
- [test_model_performance_dashboard.py:56-69](file://tests/test_model_performance_dashboard.py#L56-L69)
- [test_model_performance_dashboard.py:72-83](file://tests/test_model_performance_dashboard.py#L72-L83)

## Dependency Analysis
Component relationships:
- Learning API depends on bridge/repository for predictions and trades, and optionally on simulator for equity calculations.
- PerformanceAnalyzer depends on repository for prediction history and database models for report persistence.
- DriftMonitor depends on rolling metrics and optional risk engine integration points; it emits alerts consumed by operational workflows.
- ConfidenceGate is independent but integrates with model lifecycle metrics and economic metadata for promotion evaluation.

```mermaid
graph TB
LRN["Learning API<br/>src_tauri/backend/api/routes/learning.py"] --> BRG["Bridge/Repository"]
LRN --> SIM["Simulator"]
PA["PerformanceAnalyzer"] --> DBR["Database Repository"]
DM["DriftMonitor"] --> RM["RollingMetrics"]
CG["ConfidenceGate"] --> ML["Model Lifecycle Metrics"]
```

**Diagram sources**
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)
- [performance_analyzer.py:242-258](file://learning/performance_analyzer.py#L242-L258)
- [drift_monitor.py:92-134](file://monitoring/drift_monitor.py#L92-L134)
- [model_lifecycle.py:60-82](file://learning/model_lifecycle.py#L60-L82)

**Section sources**
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)
- [performance_analyzer.py:242-258](file://learning/performance_analyzer.py#L242-L258)
- [drift_monitor.py:92-134](file://monitoring/drift_monitor.py#L92-L134)
- [model_lifecycle.py:60-82](file://learning/model_lifecycle.py#L60-L82)

## Performance Considerations
- Rolling windows: DriftMonitor uses fixed-size deques to bound memory and compute O(1) append operations; trend calculation uses linear regression over recent periods.
- Baseline establishment: Requires sufficient samples before comparing current values to avoid false positives during cold start.
- Cost-aware threshold selection: ConfidenceGate accounts for entry, reversal, and terminal exit fees, ensuring selected thresholds reflect realistic trading economics.
- API efficiency: Learning API limits prediction/trade retrieval and computes metrics incrementally to avoid heavy recomputation.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Insufficient data for performance dashboard:
  - Symptom: All metrics are None.
  - Resolution: Ensure resolved predictions and closed trades exist; verify bridge data availability.

- Infinite profit factor:
  - Symptom: Profit factor equals "infinite".
  - Resolution: Indicates zero gross losses; acceptable but may skew interpretation; consider additional risk metrics.

- Accuracy drift warning/critical:
  - Symptom: Alert indicates accuracy dropped below thresholds.
  - Resolution: Investigate recent failures, check feature drift, schedule retraining, or rollback model.

- Calibration drift:
  - Symptom: Brier score increased beyond thresholds.
  - Resolution: Recalibrate probabilities, retrain with proper calibration, verify labeling alignment.

- Strategy performance degradation:
  - Symptom: Sharpe drop or negative trend detected.
  - Resolution: Reduce strategy weight, investigate regime mismatch, parameter decay, or retirement.

- Feature distribution shift:
  - Symptom: PSI exceeds warning/critical thresholds.
  - Resolution: Retrain with updated distributions, investigate upstream data pipeline changes.

- Regime instability or adverse regime persistence:
  - Symptom: Frequent regime changes or extended adverse regime days.
  - Resolution: Reduce position sizes, diversify strategies, verify regime detection logic.

- Data quality degradation:
  - Symptom: Data quality score falls below thresholds.
  - Resolution: Check exchange connectivity, candle completeness, deduplication, fallback sources.

- System resource exhaustion:
  - Symptom: CPU/memory/disk usage exceeds thresholds.
  - Resolution: Reduce scanning frequency, limit WebSocket connections, clear caches/logs, restart if necessary.

- Confidence gate denial:
  - Symptom: Live prediction denied due to low confidence or version mismatch.
  - Resolution: Ensure calibrated threshold exists for active model version; re-calibrate if needed.

**Section sources**
- [test_model_performance_dashboard.py:56-83](file://tests/test_model_performance_dashboard.py#L56-L83)
- [drift_monitor.py:280-355](file://monitoring/drift_monitor.py#L280-L355)
- [drift_monitor.py:357-403](file://monitoring/drift_monitor.py#L357-L403)
- [drift_monitor.py:405-482](file://monitoring/drift_monitor.py#L405-L482)
- [drift_monitor.py:484-526](file://monitoring/drift_monitor.py#L484-L526)
- [drift_monitor.py:528-587](file://monitoring/drift_monitor.py#L528-L587)
- [drift_monitor.py:589-626](file://monitoring/drift_monitor.py#L589-L626)
- [drift_monitor.py:628-736](file://monitoring/drift_monitor.py#L628-L736)
- [confidence_gate.py:401-416](file://learning/confidence_gate.py#L401-L416)

## Conclusion
The performance analysis and monitoring system provides a robust foundation for tracking model effectiveness, detecting drift, and enforcing safe prediction gating. The performance analyzer surfaces actionable insights and improvement proposals; the drift monitor continuously watches key signals and emits structured alerts with recovery steps; the confidence gate ensures only economically sound, historically calibrated predictions pass live. Together, they enable operational decisions such as retraining, model rollback, risk reduction, and strategic adjustments based on real-time evidence.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Example Dashboards and Alerts

- Performance dashboard example:
  - Fields: prediction_count, accuracy_pct, precision_macro_pct, recall_macro_pct, trade_count, profit_factor, win_rate_pct, max_drawdown_pct, sharpe_ratio.
  - Sources: resolved predictions and closed paper trades.

- Drift detection alerts example:
  - Types: prediction accuracy, model calibration, strategy performance, feature distribution, market regime shift, data quality, system resources.
  - Severities: INFO, WARNING, CRITICAL.
  - Actions: retraining, recalibration, strategy weight adjustment, feature engineering review, risk controls activation.

- Automated retraining triggers:
  - Trigger conditions: sustained accuracy drop, calibration deterioration, strategy Sharpe decline, PSI shifts, prolonged adverse regime, data quality issues, resource exhaustion.
  - Actions: schedule retraining, reset baselines, promote validated models, pause signal generation until resolved.

**Section sources**
- [learning.py:103-162](file://src_tauri/backend/api/routes/learning.py#L103-L162)
- [drift_monitor.py:21-30](file://monitoring/drift_monitor.py#L21-L30)
- [drift_monitor.py:32-37](file://monitoring/drift_monitor.py#L32-L37)
- [drift_monitor.py:280-736](file://monitoring/drift_monitor.py#L280-L736)