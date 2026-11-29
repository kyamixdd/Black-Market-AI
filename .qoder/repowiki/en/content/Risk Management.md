# Risk Management

<cite>
**Referenced Files in This Document**
- [adaptive_risk.py](file://risk/adaptive_risk.py)
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [risk.py](file://src_tauri/backend/api/routes/risk.py)
- [orchestrator.py](file://core/orchestrator.py)
- [event_models.py](file://core/event_models.py)
- [backtest_engine.py](file://learning/backtest_engine.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
- [risk-priority-map.dot](file://docs/diagrams/risk-priority-map.dot)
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
This document explains the risk management system that protects capital and controls exposure across trading activities. It covers:

- The adaptive risk engine that adjusts position sizing, leverage limits, maximum positions, daily loss limits, and entry pauses based on volatility, drawdown, correlation, concentration, funding, liquidation distance, data quality, system health, and recent trade performance.
- Paper trading risk controls including position sizing, maximum drawdown protection, asset exposure limits, leverage validation, and per-symbol exposure checks.
- Risk metrics exposed through the backend API, including exposure, capacity utilization, daily loss capacity, and configuration boundaries.
- Performance-adjusted measures such as Sharpe and Sortino ratios used by learning and monitoring components.
- Alerting and automated risk reduction actions, including cooldowns, pause states, and closing the riskiest positions.
- Guidance for stress testing, scenario analysis, and model validation techniques aligned with the repository’s existing evaluation and drift-monitoring infrastructure.

## Project Structure
The risk system spans several layers:

| Layer | Responsibility | Key Files |
|---|---|---|
| Adaptive risk intelligence | Multi-factor risk assessment and automatic limit reduction | `risk/adaptive_risk.py` |
| Paper trading risk controls | Hard limits and position sizing for simulated trading | `paper_trading/risk_manager.py` |
| Backend integration | Orchestrator wiring, event handling, and bridge metrics | `core/orchestrator.py`, `src_tauri/backend/bridge/orchestrator_bridge.py` |
| API surface | Risk status and alert endpoints | `src_tauri/backend/api/routes/risk.py` |
| Event model | Risk alert event type | `core/event_models.py` |
| Performance analytics | Sharpe, Sortino, and related metrics | `learning/backtest_engine.py`, `monitoring/drift_monitor.py` |
| Audit priorities | Release gates and safety-critical risk findings | `docs/diagrams/risk-priority-map.dot` |

```mermaid
graph TB
subgraph "Risk Engine"
A["AdaptiveRiskEngine<br/>volatility, drawdown, correlation,<br/>concentration, funding, liquidation,<br/>daily loss, data quality, system health"]
B["Paper Trading RiskManager<br/>position size, leverage, exposure,<br/>daily loss, position count"]
end
subgraph "Runtime Integration"
C["Orchestrator<br/>periodic assessment,<br/>trade result tracking,<br/>cooldown reset"]
D["OrchestratorBridge<br/>get_risk_metrics,<br/>recent events"]
end
subgraph "API Surface"
E["Risk Routes<br/>/risk/status<br/>/risk/alerts"]
end
subgraph "Analytics"
F["BacktestEngine<br/>Sharpe, Sortino"]
G["DriftMonitor<br/>strategy Sharpe alerts"]
end
A --> C
B --> D
C --> D
D --> E
F --> G
```

**Diagram sources**
- [adaptive_risk.py:114-990](file://risk/adaptive_risk.py#L114-L990)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [orchestrator.py:48-99](file://core/orchestrator.py#L48-L99)
- [orchestrator_bridge.py:757-813](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L813)
- [risk.py:9-25](file://src_tauri/backend/api/routes/risk.py#L9-L25)
- [backtest_engine.py:804-826](file://learning/backtest_engine.py#L804-L826)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

**Section sources**
- [adaptive_risk.py:1-21](file://risk/adaptive_risk.py#L1-L21)
- [risk_manager.py:1-21](file://paper_trading/risk_manager.py#L1-L21)
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [risk.py:1-25](file://src_tauri/backend/api/routes/risk.py#L1-L25)

## Core Components
The risk system has two complementary layers:

1. **Adaptive risk engine**: evaluates multiple risk factors and reduces effective limits below admin-configured maximums. It never increases risk beyond configured caps.
2. **Paper trading risk manager**: enforces hard constraints during paper trading, including daily loss, total open risk, position counts, leverage, position size, and asset exposure.

### Adaptive Risk Engine
The adaptive engine monitors:

- Current volatility from ATR or realized volatility inputs.
- Portfolio drawdown relative to a persisted all-time high-water mark.
- Consecutive losses tracked from trade results.
- Correlation-based exposure using validated aligned return series.
- Single-asset concentration.
- Futures funding exposure.
- Distance to liquidation for futures positions.
- Daily loss relative to the configured daily-loss limit.
- Data quality score.
- System health score.

It can take these mitigation actions:

- Reduce position size.
- Reduce maximum positions.
- Reduce leverage.
- Pause new entries.
- Activate cooldown.
- Reduce daily loss limit.
- Close riskiest positions via a registered callback.

Effective limits are reduced but never exceed admin maximums. When conditions normalize, limits can be restored.

**Section sources**
- [adaptive_risk.py:24-44](file://risk/adaptive_risk.py#L24-L44)
- [adaptive_risk.py:46-112](file://risk/adaptive_risk.py#L46-L112)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [adaptive_risk.py:772-819](file://risk/adaptive_risk.py#L772-L819)
- [adaptive_risk.py:837-906](file://risk/adaptive_risk.py#L837-L906)
- [adaptive_risk.py:907-990](file://risk/adaptive_risk.py#L907-L990)

### Paper Trading Risk Manager
The paper trading risk manager provides deterministic guards before orders enter simulation:

- Reject trades when daily loss reaches the configured percentage.
- Enforce maximum open positions.
- Enforce per-symbol position limits.
- Enforce total open risk against equity.
- Calculate position size from balance, stop distance, and risk budget.
- Validate and cap leverage for futures.
- Check per-trade risk percentage.
- Check notional position size percentage.
- Check aggregated asset exposure across base assets.

These checks are designed to fail closed rather than silently accept unsafe risk.

**Section sources**
- [risk_manager.py:7-21](file://paper_trading/risk_manager.py#L7-L21)
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [risk_manager.py:35-55](file://paper_trading/risk_manager.py#L35-L55)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [risk_manager.py:79-93](file://paper_trading/risk_manager.py#L79-L93)
- [risk_manager.py:95-124](file://paper_trading/risk_manager.py#L95-L124)

## Architecture Overview
The runtime integrates the adaptive engine with the orchestrator and exposes risk state through the backend API.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "Risk Routes"
participant Bridge as "OrchestratorBridge"
participant Simulator as "Paper Trading Simulator"
participant RiskMgr as "Paper Trading RiskManager"
participant Orchestrator as "Orchestrator"
participant Adaptive as "AdaptiveRiskEngine"
Client->>API : GET /risk/status
API->>Bridge : get_risk_metrics()
Bridge->>Simulator : get_account_equity_breakdown()
Bridge->>Simulator : get_daily_pnl()
Bridge->>Simulator : get_daily_equity_baseline()
Bridge->>RiskMgr : read max_open_risk_pct, max_daily_loss_pct
Bridge-->>API : risk metrics response
API-->>Client : current_exposure_pct, capacity, status
Note over Orchestrator,Adaptive : Periodic assessment updates effective limits
Orchestrator->>Adaptive : assess_risk(...)
Adaptive-->>Orchestrator : RiskAssessment
Orchestrator->>Adaptive : record_trade_result(pnl)
```

**Diagram sources**
- [risk.py:12-25](file://src_tauri/backend/api/routes/risk.py#L12-L25)
- [orchestrator_bridge.py:757-813](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L813)
- [orchestrator.py:974-1006](file://core/orchestrator.py#L974-L1006)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)

**Section sources**
- [risk.py:1-25](file://src_tauri/backend/api/routes/risk.py#L1-L25)
- [orchestrator_bridge.py:757-813](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L813)
- [orchestrator.py:974-1006](file://core/orchestrator.py#L974-L1006)

## Detailed Component Analysis

### Adaptive Risk Engine Class Model
The adaptive engine is centered around configurable thresholds, factor assessments, overall risk level determination, and automatic action application.

```mermaid
classDiagram
class RiskThresholds {
+float volatility_warning_pct
+float volatility_critical_pct
+float drawdown_warning_pct
+float drawdown_critical_pct
+int consecutive_losses_warning
+int consecutive_losses_critical
+float correlation_warning_pct
+float correlation_critical_pct
+float concentration_warning_pct
+float concentration_critical_pct
+float funding_warning_pct
+float funding_critical_pct
+float liquidation_distance_warning_pct
+float liquidation_distance_critical_pct
+float daily_loss_warning_pct
+float daily_loss_critical_pct
+float data_quality_warning_score
+float data_quality_critical_score
+float system_health_warning_score
+float system_health_critical_score
}
class RiskFactor {
+string name
+float current_value
+float warning_threshold
+float critical_threshold
+RiskLevel level
+string message
+string basis
}
class RiskAssessment {
+datetime timestamp
+RiskLevel overall_level
+RiskFactor[] factors
+RiskAction[] actions
+datetime cooldown_until
+float risk_budget_used_pct
+string[] unavailable_factors
}
class AdaptiveRiskEngine {
-RiskThresholds thresholds
-float _admin_max_risk_per_trade
-float _admin_max_daily_loss
-float _admin_max_total_open
-float _admin_max_leverage
-int _admin_max_spot_positions
-int _admin_max_futures_positions
-float _effective_risk_per_trade
-float _effective_daily_loss
-float _effective_total_open
-float _effective_leverage
-int _effective_max_spot_positions
-int _effective_max_futures_positions
+assess_risk(...)
+record_trade_result(pnl)
+reset_cooldown()
+can_open_position(market, current_positions)
+get_effective_risk_per_trade()
+get_effective_leverage(market, requested)
+get_status()
}
RiskThresholds <.. AdaptiveRiskEngine : "configures"
RiskFactor <.. RiskAssessment : "contains"
AdaptiveRiskEngine --> RiskAssessment : "produces"
```

**Diagram sources**
- [adaptive_risk.py:46-112](file://risk/adaptive_risk.py#L46-L112)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [adaptive_risk.py:933-990](file://risk/adaptive_risk.py#L933-L990)

**Section sources**
- [adaptive_risk.py:46-112](file://risk/adaptive_risk.py#L46-L112)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [adaptive_risk.py:933-990](file://risk/adaptive_risk.py#L933-L990)

### Risk Assessment Flow
The assessment flow validates inputs, computes each factor, determines an overall risk level, selects mitigation actions, applies them, and records history.

```mermaid
flowchart TD
Start(["assess_risk"]) --> Volatility["Compute average volatility"]
Volatility --> Drawdown["Compute drawdown from high-water mark"]
Drawdown --> Consecutive["Track consecutive losses"]
Consecutive --> Correlation["Compute correlation exposure from aligned returns"]
Correlation --> Concentration["Compute single-asset concentration"]
Concentration --> Funding["Compute futures funding risk"]
Funding --> Liquidation["Compute minimum liquidation distance"]
Liquidation --> DailyLoss["Compute daily loss ratio vs admin limit"]
DailyLoss --> DataQuality["Validate data quality score"]
DataQuality --> SystemHealth["Validate system health score"]
SystemHealth --> Overall["Determine overall risk level"]
Overall --> Actions["Select mitigation actions"]
Actions --> Apply["Apply effective limit reductions"]
Apply --> History["Store assessment history"]
History --> End(["Return RiskAssessment"])
```

**Diagram sources**
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [adaptive_risk.py:477-524](file://risk/adaptive_risk.py#L477-L524)
- [adaptive_risk.py:562-578](file://risk/adaptive_risk.py#L562-L578)
- [adaptive_risk.py:580-672](file://risk/adaptive_risk.py#L580-L672)
- [adaptive_risk.py:690-770](file://risk/adaptive_risk.py#L690-L770)
- [adaptive_risk.py:772-819](file://risk/adaptive_risk.py#L772-L819)
- [adaptive_risk.py:837-906](file://risk/adaptive_risk.py#L837-L906)

**Section sources**
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [adaptive_risk.py:772-819](file://risk/adaptive_risk.py#L772-L819)
- [adaptive_risk.py:837-906](file://risk/adaptive_risk.py#L837-L906)

### Paper Trading Position Sizing and Exposure Controls
Position sizing uses balance, stop distance, and a configured risk percentage. Exposure controls include daily loss, total open risk, position count, leverage, position size, and asset exposure.

```mermaid
flowchart TD
Entry(["New trade request"]) --> DailyLossCheck["check_daily_loss(daily_pnl, equity_baseline)"]
DailyLossCheck --> |Reject| StopDaily["Reject due to daily loss limit"]
DailyLossCheck --> |Pass| PositionLimit["check_position_limit(positions, max_positions)"]
PositionLimit --> |Reject| StopPositions["Reject due to max positions"]
PositionLimit --> SymbolCheck["check_symbol_exposure(positions, symbol)"]
SymbolCheck --> |Reject| StopSymbol["Reject duplicate symbol exposure"]
SymbolCheck --> TotalRisk["check_total_risk(current_risk, new_risk, total_balance)"]
TotalRisk --> |Reject| StopTotalRisk["Reject due to total open risk"]
TotalRisk --> SizeCalc["calculate_position_size(balance, risk_amount, max_risk_pct)"]
SizeCalc --> Leverage["validate_leverage(market, leverage)"]
Leverage --> TradeRisk["check_trade_risk(risk_amount, equity)"]
TradeRisk --> Notional["check_position_notional(notional, equity)"]
Notional --> AssetExposure["check_asset_exposure(positions, symbol, new_notional, equity)"]
AssetExposure --> |Reject| StopAsset["Reject due to asset exposure"]
AssetExposure --> Accept["Accept into simulator"]
```

**Diagram sources**
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [risk_manager.py:35-55](file://paper_trading/risk_manager.py#L35-L55)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [risk_manager.py:79-93](file://paper_trading/risk_manager.py#L79-L93)
- [risk_manager.py:103-124](file://paper_trading/risk_manager.py#L103-L124)

**Section sources**
- [risk_manager.py:22-124](file://paper_trading/risk_manager.py#L22-L124)

### Risk Metrics and Reporting
The backend exposes current risk metrics through the bridge and routes. The metrics include exposure percentage, used and available risk capacity, daily loss capacity, configuration boundaries, and a status derived from unmeasured positions, daily loss, and exposure.

```mermaid
sequenceDiagram
participant Client as "Client"
participant RiskRoute as "/risk/status"
participant Bridge as "OrchestratorBridge.get_risk_metrics"
participant Simulator as "Simulator"
participant RiskMgr as "RiskManager"
Client->>RiskRoute : GET /risk/status
RiskRoute->>Bridge : get_risk_metrics()
Bridge->>Simulator : get_account_equity_breakdown()
Bridge->>Simulator : get_daily_pnl()
Bridge->>Simulator : get_daily_equity_baseline()
Bridge->>Simulator : iterate spot/futures positions
Bridge->>RiskMgr : read max_open_risk_pct, max_daily_loss_pct
Bridge-->>RiskRoute : {current_exposure_pct, used_risk_capacity_pct, daily_loss_capacity_pct, risk_manager_status, ...}
RiskRoute-->>Client : JSON response
```

**Diagram sources**
- [risk.py:12-16](file://src_tauri/backend/api/routes/risk.py#L12-L16)
- [orchestrator_bridge.py:757-813](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L813)

**Section sources**
- [risk.py:1-25](file://src_tauri/backend/api/routes/risk.py#L1-L25)
- [orchestrator_bridge.py:757-813](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L813)

### Alerting and Automated Risk Reduction
Alerting is integrated through the event model and bridge event retrieval. The adaptive engine can trigger automated actions, including pausing entries, activating cooldowns, reducing limits, and closing riskiest positions.

```mermaid
sequenceDiagram
participant Orchestrator as "Orchestrator"
participant Adaptive as "AdaptiveRiskEngine"
participant EventBus as "EventBus"
participant Bridge as "OrchestratorBridge"
participant RiskRoute as "/risk/alerts"
Orchestrator->>Adaptive : assess_risk(...)
Adaptive-->>Orchestrator : RiskAssessment(actions, overall_level)
Orchestrator->>EventBus : publish RISK_ALERT
Orchestrator->>Adaptive : record_trade_result(pnl)
Orchestrator->>Adaptive : close_riskiest_callback() if required
Client->>RiskRoute : GET /risk/alerts
RiskRoute->>Bridge : get_recent_events(limit=100)
Bridge-->>RiskRoute : filtered RISK_ALERT events
RiskRoute-->>Client : alerts list
```

**Diagram sources**
- [event_models.py:34](file://core/event_models.py#L34)
- [orchestrator.py:452-452](file://core/orchestrator.py#L452-L452)
- [orchestrator.py:974-1006](file://core/orchestrator.py#L974-L1006)
- [adaptive_risk.py:837-906](file://risk/adaptive_risk.py#L837-L906)
- [risk.py:19-25](file://src_tauri/backend/api/routes/risk.py#L19-L25)
- [orchestrator_bridge.py:817-832](file://src_tauri/backend/bridge/orchestrator_bridge.py#L817-L832)

**Section sources**
- [event_models.py:34](file://core/event_models.py#L34)
- [orchestrator.py:452-452](file://core/orchestrator.py#L452-L452)
- [orchestrator.py:974-1006](file://core/orchestrator.py#L974-L1006)
- [adaptive_risk.py:837-906](file://risk/adaptive_risk.py#L837-L906)
- [risk.py:19-25](file://src_tauri/backend/api/routes/risk.py#L19-L25)
- [orchestrator_bridge.py:817-832](file://src_tauri/backend/bridge/orchestrator_bridge.py#L817-L832)

### Performance-Adjusted Risk Metrics
While the core risk layer focuses on exposure and limits, performance-adjusted measures are implemented in the learning and monitoring layers:

- Sharpe ratio: annualized mean return divided by standard deviation, using 252 trading days.
- Sortino ratio: annualized mean return divided by downside deviation, returning `None` when downside deviation is undefined.
- Drift monitor: compares current strategy Sharpe to baseline and generates alerts when performance degrades beyond warning or critical thresholds.

These metrics support model validation, strategy selection, and risk-aware weight adjustments.

**Section sources**
- [backtest_engine.py:804-826](file://learning/backtest_engine.py#L804-L826)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

## Dependency Analysis
The risk system has clear separation between adaptive intelligence, paper trading enforcement, runtime orchestration, and API exposure.

```mermaid
graph LR
Config["Config Limits<br/>RISK_PER_TRADE_PCT, RISK_MAX_DAILY_LOSS_PCT,<br/>RISK_MAX_LEVERAGE, RISK_MAX_TOTAL_OPEN_PCT,<br/>MAX_SPOT_POSITIONS, MAX_FUTURES_POSITIONS"] --> Adaptive["AdaptiveRiskEngine"]
Simulator["Paper Trading Simulator"] --> PaperRisk["RiskManager"]
Orchestrator["Orchestrator"] --> Adaptive
Orchestrator --> PaperRisk
Bridge["OrchestratorBridge"] --> PaperRisk
Bridge --> Orchestrator
API["Risk Routes"] --> Bridge
Events["EventBus / RISK_ALERT"] --> Orchestrator
```

**Diagram sources**
- [adaptive_risk.py:12-19](file://risk/adaptive_risk.py#L12-L19)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [risk_manager.py:7-21](file://paper_trading/risk_manager.py#L7-L21)
- [orchestrator.py:48-99](file://core/orchestrator.py#L48-L99)
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [risk.py:9-25](file://src_tauri/backend/api/routes/risk.py#L9-L25)
- [event_models.py:34](file://core/event_models.py#L34)

**Section sources**
- [adaptive_risk.py:12-19](file://risk/adaptive_risk.py#L12-L19)
- [risk_manager.py:7-21](file://paper_trading/risk_manager.py#L7-L21)
- [orchestrator.py:48-99](file://core/orchestrator.py#L48-L99)
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [risk.py:9-25](file://src_tauri/backend/api/routes/risk.py#L9-L25)
- [event_models.py:34](file://core/event_models.py#L34)

## Performance Considerations
- The adaptive engine uses a thread-safe lock around state changes and assessments, which helps prevent race conditions during concurrent risk evaluations.
- Correlation exposure requires at least 30 aligned observations per symbol; insufficient or misaligned return series will mark correlation as unavailable rather than compute misleading values.
- The bridge caches market analytics and candle refreshes to reduce repeated network calls, but risk metrics are computed from live simulator state.
- Risk budget calculation sums per-position risk based on stop-loss distance and amount; positions without stop-loss data contribute to unmeasured position counts in the bridge metrics.
- Sharpe and Sortino calculations require sufficient return samples and non-zero dispersion; they return safe defaults or `None` where statistics are undefined.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common risk-related issues and their likely causes:

| Symptom | Likely Cause | Recommended Action |
|---|---|---|
| Risk status shows CRITICAL | Daily loss reached limit or exposure exceeded configured maximum | Review daily P&L, reduce exposure, check adaptive cooldown, and inspect `/risk/alerts` |
| Risk status shows WARNING | Approaching daily loss limit or used capacity above threshold | Reduce new position sizes, avoid correlated clusters, verify stop-loss coverage |
| New entries paused | Cooldown active or adaptive engine set pause flag | Check `cooldown_remaining_seconds`, reset cooldown only after manual review |
| Correlation exposure unavailable | Missing or insufficient aligned return series | Provide validated per-symbol ordered return series with UTC timestamps |
| Liquidation distance unavailable | No futures positions or missing price/liquidation fields | Ensure futures positions include current and liquidation prices |
| Daily loss capacity zero | Daily loss equals or exceeds configured limit | Stop trading, investigate drawdown source, restore baseline safely |
| Unmeasured positions reported | Positions without stop-loss data | Require stop-loss for every position before execution |
| Strategy Sharpe alert triggered | Strategy performance dropped below baseline threshold | Reduce strategy weight, investigate regime mismatch, consider retirement |

**Section sources**
- [orchestrator_bridge.py:757-813](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L813)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [adaptive_risk.py:933-990](file://risk/adaptive_risk.py#L933-L990)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

## Conclusion
The risk management system combines hard paper trading limits with an adaptive engine that reduces exposure under adverse conditions. It emphasizes validated inputs, conservative defaults, and automatic mitigation while exposing actionable metrics and alerts through the backend API. For robust operation, ensure positions have stop-loss data, provide aligned return series for correlation analysis, monitor daily loss and exposure capacity, and use Sharpe/Sortino-based validation to maintain long-term risk-adjusted performance.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Example Configuration Scenarios
- Conservative mode: lower `max_risk_pct`, tighter `max_daily_loss_pct`, lower `max_leverage`, smaller `max_position_size_pct`, and stricter `max_asset_exposure_pct`.
- Volatile markets: rely on adaptive engine to reduce effective leverage, position size, and maximum positions when volatility, drawdown, or liquidation distance triggers elevated or critical levels.
- Correlated portfolios: supply validated aligned return series so the adaptive engine can detect positive-correlation clusters and warn or reduce exposure accordingly.

[No sources needed since this section provides conceptual guidance]

### Stress Testing and Scenario Analysis
Recommended scenarios:

| Scenario | Inputs to Test | Expected Risk Response |
|---|---|---|
| Rapid drawdown | Large negative daily P&L approaching `max_daily_loss_pct` | Daily loss capacity drops; adaptive engine may reduce limits or pause entries |
| High volatility spike | Elevated ATR/volatility input | Volatility factor becomes elevated/critical; position size and leverage reduced |
| Correlation shock | Multiple highly correlated symbols gaining exposure | Correlation exposure rises; engine warns or reduces cluster exposure |
| Liquidation pressure | Futures positions near liquidation price | Liquidation distance falls; engine may trigger closest-risky-position closure |
| Data degradation | Missing stop-loss, invalid prices, or no aligned returns | Factors marked unavailable; bridge reports unmeasured positions |
| Model decay | Sharpe drop below drift-monitor baseline | Strategy alert generated; weight adjustment recommended |

Validation techniques aligned with the codebase:

- Use walk-forward validation and promotion criteria in the learning pipeline.
- Compare current Sharpe and Sortino to baselines and generate alerts when thresholds are breached.
- Treat unavailable or insufficient data as a risk signal rather than forcing a metric.
- Record risk assessment history and correlate it with trade outcomes to validate adaptive effectiveness.

**Section sources**
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [backtest_engine.py:804-826](file://learning/backtest_engine.py#L804-L826)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

### Safety and Audit Priorities
The audit diagram identifies release gates and safety-critical risk findings, including adaptive risk cap behavior, position PATCH risk widening, stale data risks, and event durability concerns. These should guide deployment readiness and regression testing.

**Section sources**
- [risk-priority-map.dot:16-34](file://docs/diagrams/risk-priority-map.dot#L16-L34)
- [risk-priority-map.dot:36-47](file://docs/diagrams/risk-priority-map.dot#L36-L47)
- [risk-priority-map.dot:71-123](file://docs/diagrams/risk-priority-map.dot#L71-L123)