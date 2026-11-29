# Intelligence Engine

<cite>
**Referenced Files in This Document**
- [intelligence_core.py](file://intelligence/intelligence_core.py)
- [decision_engine.py](file://intelligence/decision_engine.py)
- [feature_engine.py](file://intelligence/feature_engine.py)
- [signal_validator.py](file://intelligence/signal_validator.py)
- [confidence_engine.py](file://intelligence/confidence_engine.py)
- [strategy_selector.py](file://intelligence/strategy_selector.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
- [adaptive_risk.py](file://risk/adaptive_risk.py)
- [orchestrator.py](file://core/orchestrator.py)
- [momentum.py](file://strategies/momentum.py)
- [breakout.py](file://strategies/breakout.py)
- [all_strategies.py](file://strategies/all_strategies.py)
- [trend_analyzer.py](file://market/trend_analyzer.py)
- [event_bus.py](file://core/event_bus.py)
- [event_models.py](file://core/event_models.py)
</cite>

## Update Summary
**Changes Made**
- Added comprehensive drift monitoring system for performance degradation detection
- Integrated adaptive risk management based on actual model performance metrics
- Enhanced intelligence core with real-time performance tracking and automated recovery recommendations
- Added multi-dimensional risk assessment covering volatility, drawdown, correlation, and system health
- Implemented rolling baseline establishment and trend detection for early warning systems

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Enhanced Drift Monitoring System](#enhanced-drift-monitoring-system)
6. [Adaptive Risk Management](#adaptive-risk-management)
7. [Detailed Component Analysis](#detailed-component-analysis)
8. [Dependency Analysis](#dependency-analysis)
9. [Performance Considerations](#performance-considerations)
10. [Troubleshooting Guide](#troubleshooting-guide)
11. [Conclusion](#conclusion)

## Introduction
This document explains the intelligence engine that makes autonomous trading decisions. It synthesizes signals from multiple strategies, applies logical validation and confidence scoring, selects optimal strategies based on market regime, and integrates with an event-driven architecture for observability and downstream risk management. The system now includes enhanced drift monitoring capabilities and adaptive risk management based on actual model performance metrics.

The documentation covers:
- Decision synthesis across strategies and timeframes
- Feature engineering transforming raw OHLC data into predictive features
- Strategy selection using regime-aware weights
- Signal validation to reduce false positives
- Confidence scoring with adaptive thresholds
- **Enhanced drift monitoring for performance degradation detection**
- **Adaptive risk management based on real-time performance metrics**
- Explainability through structured events, logging, and metadata
- Integration points with risk management and execution systems

## Project Structure
The intelligence engine is implemented as a modular Python package under `intelligence/`, coordinated by `IntelligenceCore`. Strategies live under `strategies/`, market analytics under `market/`, drift monitoring under `monitoring/`, and adaptive risk management under `risk/`. System integration occurs via `core/event_bus.py` and `core/event_models.py`.

```mermaid
graph TB
IC["IntelligenceCore<br/>orchestrates pipeline"] --> SE["Strategy Evaluation<br/>Momentum, Breakout, Trend, Mean Reversion, Reversal"]
IC --> TA["TrendAnalyzer<br/>regime and alignment"]
IC --> SS["StrategySelector<br/>regime-weighted strategy weighting"]
IC --> DE["DecisionEngine<br/>validation + confidence"]
DE --> SV["SignalValidator<br/>rule-based filtering"]
DE --> CE["ConfidenceEngine<br/>weighted confidence score"]
IC --> DM["DriftMonitor<br/>performance degradation detection"]
IC --> AR["AdaptiveRiskEngine<br/>dynamic risk adjustment"]
IC --> EB["EventBus<br/>async queue + persistence"]
EM["EventModels<br/>EventType, Event"] --> EB
DM --> RM["RollingMetrics<br/>baseline tracking"]
AR --> RA["RiskAssessment<br/>multi-factor evaluation"]
```

**Diagram sources**
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [drift_monitor.py:136-191](file://monitoring/drift_monitor.py#L136-L191)
- [adaptive_risk.py:114-168](file://risk/adaptive_risk.py#L114-L168)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [signal_validator.py:10-43](file://intelligence/signal_validator.py#L10-L43)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

**Section sources**
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

## Core Components
- IntelligenceCore: Central coordinator that runs strategies, computes regime context, applies strategy weights, deduplicates signals, and submits them to the decision engine.
- DecisionEngine: Validates signals, calculates confidence, and publishes validated or rejected events.
- SignalValidator: Rule-based filter ensuring required fields, price sanity, direction validity, and minimum risk-reward.
- ConfidenceEngine: Computes a 0–1 confidence score combining raw signal strength, risk-reward ratio, and market regime bonus.
- StrategySelector: Applies base weights per strategy and multiplies by regime-specific preferences; supports performance-based weight updates.
- FeatureEngine: Builds normalized feature vectors from multi-timeframe OHLC data using momentum, volatility, volume, and moving average indicators.
- TrendAnalyzer: Multi-timeframe trend analysis producing regime labels and alignment metrics used by strategy selection and confidence scoring.
- **DriftMonitor**: Comprehensive performance degradation detection system monitoring prediction accuracy, model calibration, strategy performance, feature distributions, market regimes, data quality, and system resources.
- **AdaptiveRiskEngine**: Independent risk monitoring and dynamic risk reduction system evaluating 10 risk factors and automatically adjusting position sizes, leverage, and entry permissions.
- EventBus and EventModels: Asynchronous event bus with typed events for auditability and downstream consumers.

**Section sources**
- [intelligence_core.py:29-126](file://intelligence/intelligence_core.py#L29-L126)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [signal_validator.py:10-43](file://intelligence/signal_validator.py#L10-L43)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [drift_monitor.py:136-191](file://monitoring/drift_monitor.py#L136-L191)
- [adaptive_risk.py:114-168](file://risk/adaptive_risk.py#L114-L168)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

## Architecture Overview
The end-to-end workflow starts with multi-timeframe OHLC data, runs each strategy, enriches signals with regime context and strategy weights, validates and scores confidence, and emits structured events for downstream processing. The enhanced system continuously monitors performance drift and adapts risk parameters based on real-time metrics.

```mermaid
sequenceDiagram
participant Orchestrator as "IntelligenceCore"
participant Strategies as "Strategies"
participant Selector as "StrategySelector"
participant Analyzer as "TrendAnalyzer"
participant Decider as "DecisionEngine"
participant Validator as "SignalValidator"
participant Confid as "ConfidenceEngine"
participant Monitor as "DriftMonitor"
participant RiskEng as "AdaptiveRiskEngine"
participant Bus as "EventBus"
Orchestrator->>Orchestrator : "analyze_symbol(symbol, market)"
Orchestrator->>Strategies : "Run all strategies on OHLC"
Strategies-->>Orchestrator : "Signals (raw_score, entry, sl, tp, direction)"
Orchestrator->>Analyzer : "get_trend_summary(market, symbol)"
Analyzer-->>Orchestrator : "Regime + alignment"
Orchestrator->>Selector : "get_weight(strategy, regime)"
Selector-->>Orchestrator : "Weight"
Orchestrator->>Decider : "evaluate_signal(signal)"
Decider->>Validator : "validate(signal)"
Validator-->>Decider : "is_valid, reason"
Decider->>Confid : "calculate(signal)"
Confid-->>Decider : "confidence"
alt confidence >= 0.65
Decider->>Bus : "publish(SIGNAL_VALIDATED)"
else
Decider->>Bus : "publish(SIGNAL_REJECTED)"
end
Note over Monitor,RiskEng : Continuous Performance Monitoring
Orchestrator->>Monitor : "check_all(accuracy, calibration, strategy_metrics)"
Monitor-->>Orchestrator : "DriftAlerts"
Orchestrator->>RiskEng : "assess_risk(portfolio_value, daily_pnl, positions)"
RiskEng-->>Orchestrator : "RiskAssessment"
```

**Diagram sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [orchestrator.py:966-995](file://core/orchestrator.py#L966-L995)
- [trend_analyzer.py:142-166](file://market/trend_analyzer.py#L142-L166)
- [strategy_selector.py:26-30](file://intelligence/strategy_selector.py#L26-L30)
- [decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)
- [signal_validator.py:11-43](file://intelligence/signal_validator.py#L11-L43)
- [confidence_engine.py:17-44](file://intelligence/confidence_engine.py#L17-L44)
- [event_bus.py:44-57](file://core/event_bus.py#L44-L57)

## Enhanced Drift Monitoring System

### DriftMonitor: Performance Degradation Detection
The DriftMonitor provides comprehensive monitoring of system performance and reliability across multiple dimensions:

**Monitored Metrics:**
- Prediction accuracy degradation (5% warning, 10% critical drops)
- Model calibration deterioration (Brier score increases)
- Strategy performance decline (Sharpe ratio drops)
- Feature distribution shifts (Population Stability Index)
- Market regime instability and adverse regime persistence
- Data quality failures and system resource exhaustion

**Key Features:**
- Rolling baseline establishment with configurable sample requirements
- Trend detection for early warning before absolute threshold breaches
- Structured alerts with recovery recommendations
- Thread-safe operations with comprehensive state management

```mermaid
flowchart TD
Start(["check_all()"]) --> Accuracy["Check prediction accuracy drift"]
Accuracy --> Calibration["Check model calibration drift"]
Calibration --> Strategy["Check strategy performance drift"]
Strategy --> Features["Check feature distribution drift"]
Features --> Regime["Check market regime shift"]
Regime --> Quality["Check data quality degradation"]
Quality --> Resources["Check system resource exhaustion"]
Resources --> Alerts["Generate structured alerts"]
Alerts --> Log["Log and store alerts"]
```

**Diagram sources**
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)

**Section sources**
- [drift_monitor.py:136-191](file://monitoring/drift_monitor.py#L136-L191)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)

### RollingMetrics: Statistical Foundation
The RollingMetrics class provides the statistical foundation for drift detection:

**Capabilities:**
- Configurable window size for rolling calculations
- Mean, standard deviation, min/max computations
- Linear trend calculation using polynomial fitting
- Degradation detection with configurable thresholds

**Usage Patterns:**
- Prediction accuracy tracking with 200-sample windows
- Strategy performance monitoring per individual strategy
- Feature distribution stability analysis
- System resource utilization tracking

**Section sources**
- [drift_monitor.py:92-134](file://monitoring/drift_monitor.py#L92-L134)

## Adaptive Risk Management

### AdaptiveRiskEngine: Dynamic Risk Control
The AdaptiveRiskEngine provides independent risk monitoring and automatic risk reduction based on 10 comprehensive risk factors:

**Risk Factors Monitored:**
1. Volatility (ATR-based daily movement)
2. Portfolio drawdown from high-water mark
3. Consecutive losses streak
4. Correlation exposure between assets
5. Asset concentration risk
6. Funding payment risk (futures only)
7. Liquidation distance (futures only)
8. Daily loss relative to admin limits
9. Data quality score
10. System health score

**Automatic Actions:**
- Reduce position sizes proportionally to risk level
- Reduce maximum position counts
- Reduce leverage limits
- Pause new entries during critical conditions
- Activate cooldown periods
- Reduce daily loss limits
- Close riskiest positions when necessary

```mermaid
flowchart TD
Input["Portfolio State Input"] --> Assessment["Multi-Factor Risk Assessment"]
Assessment --> Level["Determine Overall Risk Level"]
Level --> Actions["Determine Automatic Actions"]
Actions --> Apply["Apply Risk Reductions"]
Apply --> History["Store Assessment History"]
History --> Output["Return RiskAssessment"]
```

**Diagram sources**
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)

**Section sources**
- [adaptive_risk.py:114-168](file://risk/adaptive_risk.py#L114-L168)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)

### Risk Assessment Framework
The risk assessment framework evaluates multiple dimensions simultaneously:

**Risk Levels:**
- NORMAL: All factors within acceptable ranges
- ELEVATED: Some factors approaching warning thresholds
- HIGH: Multiple factors exceeding warning levels
- CRITICAL: Critical thresholds breached requiring immediate action
- UNAVAILABLE: Insufficient data for complete assessment
- NOT_APPLICABLE: Factor not relevant to current portfolio state

**Integration Points:**
- Orchestrator periodically calls assess_risk with live portfolio data
- Position closed events trigger trade result recording
- Risk alerts can be forwarded to notification systems
- Dashboard displays current risk status and recent assessments

**Section sources**
- [adaptive_risk.py:476-800](file://risk/adaptive_risk.py#L476-L800)
- [orchestrator.py:978-995](file://core/orchestrator.py#L978-L995)

## Detailed Component Analysis

### IntelligenceCore: Enhanced Orchestrator
Responsibilities:
- Data integrity checks before analysis
- Multi-timeframe OHLC collection
- Strategy evaluation loop
- Regime enrichment and strategy weighting
- Signal deduplication and submission to DecisionEngine
- **Integration with DriftMonitor for continuous performance tracking**
- **Coordination with AdaptiveRiskEngine for dynamic risk management**
- Comprehensive observability logging

Key behaviors:
- Skips analysis if data integrity fails or insufficient candles exist
- Adds regime label and data freshness metadata to signals
- Uses StrategySelector to compute per-signal weights
- Deduplicates signals within a TTL window
- Publishes scan lifecycle events
- **Coordinates drift monitoring with strategy performance metrics**
- **Manages adaptive risk assessment scheduling**

```mermaid
flowchart TD
Start(["Start analyze_symbol"]) --> IntegrityCheck["Check data integrity"]
IntegrityCheck --> |Invalid| Skip["Skip and log"]
IntegrityCheck --> |Valid| BuildOHLC["Build multi-timeframe OHLC"]
BuildOHLC --> EnoughData{"Enough data?"}
EnoughData --> |No| Wait["Log waiting state"]
EnoughData --> |Yes| LoopStrategies["Loop strategies"]
LoopStrategies --> Analyze["strategy.analyze()"]
Analyze --> HasSignal{"Signal produced?"}
HasSignal --> |No| NextStrategy["Next strategy"]
HasSignal --> |Yes| Enrich["Add regime + data_freshness"]
Enrich --> Weight["Compute strategy weight"]
Weight --> Collect["Collect signal"]
Collect --> NextStrategy
NextStrategy --> Done["Return signals"]
Done --> DriftCheck["Update drift monitor with metrics"]
DriftCheck --> RiskAssess["Trigger adaptive risk assessment"]
```

**Diagram sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [orchestrator.py:966-995](file://core/orchestrator.py#L966-L995)

**Section sources**
- [intelligence_core.py:29-126](file://intelligence/intelligence_core.py#L29-L126)

### DecisionEngine: Validation and Confidence Gate
Responsibilities:
- Apply SignalValidator rules
- Compute ConfidenceEngine score
- Emit SIGNAL_VALIDATED or SIGNAL_REJECTED events based on threshold

Thresholds:
- High-confidence threshold: 0.65

```mermaid
flowchart TD
Entry(["evaluate_signal(signal)"]) --> Validate["SignalValidator.validate()"]
Validate --> Valid{"Valid?"}
Valid --> |No| Reject["Publish SIGNAL_REJECTED"]
Valid --> |Yes| Score["ConfidenceEngine.calculate()"]
Score --> Threshold{"confidence >= 0.65?"}
Threshold --> |Yes| ValidateEvt["Publish SIGNAL_VALIDATED"]
Threshold --> |No| LowConf["Publish SIGNAL_REJECTED"]
```

**Diagram sources**
- [decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)
- [signal_validator.py:11-43](file://intelligence/signal_validator.py#L11-L43)
- [confidence_engine.py:17-44](file://intelligence/confidence_engine.py#L17-L44)

**Section sources**
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)

### SignalValidator: Rule-Based Filtering
Rules enforced:
- Required fields presence
- Finite positive prices for entry, stop-loss, and take-profit levels
- Direction must be one of LONG, BUY, SHORT, SELL
- Price ordering constraints for LONG/BUY vs SHORT/SELL
- Minimum risk-reward ratio (reward/risk >= 0.5)

Outcome:
- Returns boolean validity and reason string

**Section sources**
- [signal_validator.py:10-43](file://intelligence/signal_validator.py#L10-L43)

### ConfidenceEngine: Adaptive Scoring
Inputs:
- raw_score (normalized to 0–1)
- Risk-reward ratio capped at 3:1
- Market regime bonus mapped to normalized score

Weights:
- raw_score: 0.6
- risk_reward: 0.2
- market_regime: 0.2

Output:
- Confidence score clamped to [0, 1]

```mermaid
flowchart TD
Start(["calculate(signal)"]) --> Base["score = raw_score / 100"]
Base --> RR["Compute RR = reward / risk"]
RR --> RRNorm["rr_score = min(1, RR / 3)"]
RRNorm --> Regime["regime_score = bonus(regime) / 0.15"]
Regime --> Combine["conf = 0.6*score + 0.2*rr_score + 0.2*regime_score"]
Combine --> Clamp["min(1.0, conf)"]
Clamp --> End(["return confidence"])
```

**Diagram sources**
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

**Section sources**
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

### StrategySelector: Regime-Aware Weights
Behavior:
- Starts with uniform base weights per strategy
- Multiplies by regime-specific preference factors
- Supports incremental weight updates based on win/loss outcomes

Regime preferences:
- BULL_TREND and BEAR_TREND favor trend_following, momentum, breakout
- SIDEWAYS favors mean_reversion and reversal
- CONSOLIDATING favors breakout and mean_reversion
- VOLATILE favors reversal and mean_reversion

**Section sources**
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)

### FeatureEngine: Predictive Features
Outputs:
- Normalized feature vector across multiple timeframes

Features per timeframe:
- RSI normalized
- MACD histogram
- Bollinger position
- ATR relative to price
- Volume expansion flag
- Volume trend categorical encoding
- Short-term returns
- MACD cross flag
- SMA20 vs SMA50 relationship

Normalization:
- RSI divided by 100
- ATR scaled by price
- Categorical variables encoded numerically

**Section sources**
- [feature_engine.py:11-50](file://intelligence/feature_engine.py#L11-L50)

### TrendAnalyzer: Regime and Alignment
Outputs:
- Per-timeframe metrics including regime, trend strength, ADX, volume trends
- Multi-timeframe alignment summary

Usage:
- Provides regime label used by StrategySelector and ConfidenceEngine
- Supplies alignment context for explainability

**Section sources**
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)

### Strategies: Signal Producers
Implemented strategies:
- MomentumStrategy: Uses RSI and MACD conditions to generate directional signals with ATR-based stops and targets
- BreakoutStrategy: Detects consolidation breakouts with volume expansion confirmation
- TrendFollowingStrategy: Uses MA alignment and ATR to define entries, stops, and targets
- MeanReversionStrategy: Uses Bollinger Bands and RSI extremes
- ReversalStrategy: Uses extreme RSI levels for potential reversals

Each strategy produces signals containing:
- Direction (LONG/SHORT or BUY/SELL depending on market)
- Entry price
- Stop-loss
- Take-profit levels
- Raw score
- Reason strings

**Section sources**
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)

## Dependency Analysis
The intelligence engine depends on market analyzers, drift monitoring, and adaptive risk management:

```mermaid
graph LR
IC["IntelligenceCore"] --> STRATS["Strategies"]
IC --> TA["TrendAnalyzer"]
IC --> SS["StrategySelector"]
IC --> DE["DecisionEngine"]
DE --> SV["SignalValidator"]
DE --> CE["ConfidenceEngine"]
DE --> EB["EventBus"]
IC --> DM["DriftMonitor"]
IC --> AR["AdaptiveRiskEngine"]
DM --> RM["RollingMetrics"]
AR --> RA["RiskAssessment"]
EM["EventModels"] --> EB
TA --> REG["RegimeDetector"]
TA --> MOM["MomentumAnalyzer"]
TA --> VOLA["VolatilityAnalyzer"]
TA --> VOLA2["VolumeAnalyzer"]
```

**Diagram sources**
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [drift_monitor.py:136-191](file://monitoring/drift_monitor.py#L136-L191)
- [adaptive_risk.py:114-168](file://risk/adaptive_risk.py#L114-L168)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

**Section sources**
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)

## Performance Considerations
- Multi-timeframe data collection: Only collects timeframes with sufficient candles to avoid unnecessary computation.
- Strategy evaluation loop: Exceptions are caught and logged to prevent single-strategy failures from halting the entire pipeline.
- Signal deduplication: TTL-based deduplication reduces redundant processing.
- Event bus backpressure: Queue overflow is detected and logged; subscribers should remain efficient to avoid dropped events.
- Feature normalization: Avoids division by zero and uses safe defaults when inputs are insufficient.
- **Drift monitoring efficiency**: Rolling metrics use deque with maxlen for memory-efficient storage.
- **Adaptive risk assessment**: Thread-safe operations with lock protection for concurrent access.
- **Baseline establishment**: Delays alert generation until sufficient historical data is available.

## Troubleshooting Guide
Common issues and resolutions:
- Insufficient candle data: Ensure at least 50 closed candles on at least one configured timeframe before analysis proceeds.
- Data integrity failure: Repair or refresh invalid/stale candle data before generating signals.
- Strategy exceptions: Inspect strategy tracebacks and verify OHLC/features input requirements.
- Poor risk-reward: Adjust stop-loss and take-profit levels to meet minimum reward/risk ratio.
- Low confidence: Review raw_score, risk-reward ratio, and market regime; consider adjusting thresholds or strategy parameters.
- Event bus overflow: Investigate slow subscribers and database persistence latency; monitor dropped event counts.
- **Drift monitoring alerts**: Review specific drift type alerts and follow recovery recommendations provided in alert messages.
- **Adaptive risk restrictions**: Check which risk factors triggered restrictions and address underlying issues (volatility, drawdown, correlation).
- **Baseline establishment delays**: Allow sufficient warm-up period for drift monitor to establish reliable baselines before interpreting alerts.

**Section sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [signal_validator.py:11-43](file://intelligence/signal_validator.py#L11-L43)
- [event_bus.py:44-57](file://core/event_bus.py#L44-L57)
- [drift_monitor.py:738-792](file://monitoring/drift_monitor.py#L738-L792)
- [adaptive_risk.py:476-800](file://risk/adaptive_risk.py#L476-L800)

## Conclusion
The intelligence engine provides a robust, modular framework for autonomous trading decisions with enhanced performance monitoring and adaptive risk management. It combines multi-strategy signal generation, regime-aware strategy selection, rule-based validation, and adaptive confidence scoring. The new drift monitoring system detects performance degradation across multiple dimensions with early warning capabilities, while the adaptive risk engine automatically adjusts risk parameters based on real-time portfolio conditions. Structured events and comprehensive logging enable explainability and debugging, while the event bus ensures reliable integration with downstream risk management and execution systems.