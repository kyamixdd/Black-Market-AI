# Decision Engine & Logic

<cite>
**Referenced Files in This Document**
- [intelligence/decision_engine.py](file://intelligence/decision_engine.py)
- [intelligence/intelligence_core.py](file://intelligence/intelligence_core.py)
- [intelligence/confidence_engine.py](file://intelligence/confidence_engine.py)
- [intelligence/signal_validator.py](file://intelligence/signal_validator.py)
- [intelligence/strategy_selector.py](file://intelligence/strategy_selector.py)
- [intelligence/feature_engine.py](file://intelligence/feature_engine.py)
- [learning/predictor.py](file://learning/predictor.py)
- [market/trend_analyzer.py](file://market/trend_analyzer.py)
- [market/regime_detector.py](file://market/regime_detector.py)
- [strategies/all_strategies.py](file://strategies/all_strategies.py)
- [strategies/momentum.py](file://strategies/momentum.py)
- [strategies/breakout.py](file://strategies/breakout.py)
- [risk/adaptive_risk.py](file://risk/adaptive_risk.py)
- [paper_trading/risk_manager.py](file://paper_trading/risk_manager.py)
- [core/event_bus.py](file://core/event_bus.py)
- [core/event_models.py](file://core/event_models.py)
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
This document explains the decision engine that synthesizes signals from multiple sources and generates actionable trading recommendations. It covers the end-to-end pipeline: signal generation by strategies, multi-timeframe trend and regime analysis, ML prediction integration, validation and confidence scoring, risk-aware gating, event-driven logging, and execution-oriented outputs. The goal is to make the autonomous decision-making process transparent, auditable, and explainable.

## Project Structure
The decision system spans several modules:
- Intelligence core orchestrates strategy evaluation, feature engineering, ML prediction, and decision flow.
- Decision engine validates signals, computes confidence, and publishes structured events.
- Market analysis provides trend and regime context used by both strategies and confidence scoring.
- Risk systems provide hard constraints and adaptive controls.
- Event bus provides durable, observable audit trails for all decisions.

```mermaid
graph TB
IC["IntelligenceCore<br/>orchestrates pipeline"] --> SE["DecisionEngine<br/>validate + confidence"]
IC --> STRAT["Strategies<br/>momentum, breakout,<br/>trend_following, mean_reversion, reversal"]
IC --> FE["FeatureEngine<br/>multi-timeframe features"]
IC --> PR["Predictor<br/>ML ensemble"]
IC --> TA["TrendAnalyzer<br/>multi-timeframe trends"]
TA --> RD["RegimeDetector<br/>regime classification"]
SE --> EB["EventBus<br/>audit + dispatch"]
SE --> EV["EventModels<br/>types + schema"]
IC --> SS["StrategySelector<br/>regime-weighted weights"]
```

**Diagram sources**
- [intelligence/intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [intelligence/decision_engine.py:15-19](file://intelligence/decision_engine.py#L15-L19)
- [intelligence/feature_engine.py:11-13](file://intelligence/feature_engine.py#L11-L13)
- [learning/predictor.py:21-32](file://learning/predictor.py#L21-L32)
- [market/trend_analyzer.py:14-20](file://market/trend_analyzer.py#L14-L20)
- [market/regime_detector.py:10-12](file://market/regime_detector.py#L10-L12)
- [intelligence/strategy_selector.py:9-17](file://intelligence/strategy_selector.py#L9-L17)
- [core/event_bus.py:18-24](file://core/event_bus.py#L18-L24)
- [core/event_models.py:12-47](file://core/event_models.py#L12-L47)

**Section sources**
- [intelligence/intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [intelligence/decision_engine.py:15-19](file://intelligence/decision_engine.py#L15-L19)
- [core/event_bus.py:18-24](file://core/event_bus.py#L18-L24)
- [core/event_models.py:12-47](file://core/event_models.py#L12-L47)

## Core Components
- IntelligenceCore: central coordinator that runs strategies, enriches signals with regime and data freshness, applies strategy weights, deduplicates, and submits validated signals to the decision engine.
- DecisionEngine: validates signals, calculates confidence, and emits SIGNAL_VALIDATED or SIGNAL_REJECTED events.
- SignalValidator: enforces required fields, price sanity, direction correctness, and minimum risk-reward.
- ConfidenceEngine: computes a 0–1 confidence score using raw score, risk-reward ratio, and market regime bonus.
- StrategySelector: adjusts strategy weights based on regime preferences and performance feedback.
- FeatureEngine: builds multi-timeframe feature vectors for ML models.
- Predictor: loads and runs an ensemble of ML models (Random Forest, XGBoost, optional River model) to produce class probabilities and confidence.
- TrendAnalyzer and RegimeDetector: compute multi-timeframe trend alignment and regime labels used by strategies and confidence scoring.
- AdaptiveRiskEngine and PaperTrading RiskManager: enforce portfolio-level and per-trade risk constraints; can pause entries and reduce limits under stress.
- EventBus and EventModels: provide structured, persisted, and observable audit trails for all decisions.

**Section sources**
- [intelligence/intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [intelligence/decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [intelligence/signal_validator.py:10-43](file://intelligence/signal_validator.py#L10-L43)
- [intelligence/confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [intelligence/strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [learning/predictor.py:21-118](file://learning/predictor.py#L21-L118)
- [market/trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [market/regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [risk/adaptive_risk.py:114-475](file://risk/adaptive_risk.py#L114-L475)
- [paper_trading/risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [core/event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [core/event_models.py:12-56](file://core/event_models.py#L12-L56)

## Architecture Overview
The decision pipeline integrates technical strategies, ML predictions, and regime detection into a unified recommendation process.

```mermaid
sequenceDiagram
participant Orchestrator as "IntelligenceCore"
participant Strategies as "Strategy Suite"
participant Trend as "TrendAnalyzer"
participant Selector as "StrategySelector"
participant Decider as "DecisionEngine"
participant Validator as "SignalValidator"
participant Conf as "ConfidenceEngine"
participant Bus as "EventBus"
participant Models as "Predictor"
participant Risk as "AdaptiveRiskEngine / RiskManager"
Orchestrator->>Strategies : analyze(symbol, market, ohlc_data)
Strategies-->>Orchestrator : candidate signals
Orchestrator->>Trend : get_trend_summary(market, symbol)
Trend-->>Orchestrator : regime + alignment
Orchestrator->>Selector : get_weight(strategy, regime)
Selector-->>Orchestrator : weight
Orchestrator->>Decider : evaluate_signal(signal)
Decider->>Validator : validate(signal)
Validator-->>Decider : valid? reason
alt invalid or poor RR
Decider->>Bus : publish(SIGNAL_REJECTED)
else valid
Decider->>Conf : calculate(signal)
Conf-->>Decider : confidence
alt confidence >= threshold
Decider->>Bus : publish(SIGNAL_VALIDATED)
else low confidence
Decider->>Bus : publish(SIGNAL_REJECTED)
end
end
Note over Orchestrator,Models : ML predictions are available via Predictor for downstream use
Note over Orchestrator,Risk : Risk constraints gate execution and may pause new entries
```

**Diagram sources**
- [intelligence/intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [intelligence/intelligence_core.py:128-150](file://intelligence/intelligence_core.py#L128-L150)
- [intelligence/decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)
- [intelligence/signal_validator.py:11-43](file://intelligence/signal_validator.py#L11-L43)
- [intelligence/confidence_engine.py:17-44](file://intelligence/confidence_engine.py#L17-L44)
- [market/trend_analyzer.py:142-166](file://market/trend_analyzer.py#L142-L166)
- [intelligence/strategy_selector.py:26-30](file://intelligence/strategy_selector.py#L26-L30)
- [learning/predictor.py:59-100](file://learning/predictor.py#L59-L100)
- [risk/adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [paper_trading/risk_manager.py:22-85](file://paper_trading/risk_manager.py#L22-L85)
- [core/event_bus.py:44-57](file://core/event_bus.py#L44-L57)
- [core/event_models.py:12-37](file://core/event_models.py#L12-L37)

## Detailed Component Analysis

### Decision Engine Pipeline
The pipeline transforms raw strategy outputs into vetted, confidence-scored recommendations.

```mermaid
flowchart TD
Start(["Start analyze_symbol"]) --> Integrity["Check data integrity guardian"]
Integrity --> |Invalid| Skip["Return empty signals"]
Integrity --> |Valid| BuildOHLC["Build multi-timeframe OHLC"]
BuildOHLC --> Enough{"Enough candles?"}
Enough --> |No| Wait["Log waiting state and return []"]
Enough --> |Yes| RunStrats["Run each strategy.analyze()"]
RunStrats --> Enrich["Attach regime + data_freshness + weight"]
Enrich --> Dedup["Deduplicate recent signals"]
Dedup --> Submit["Submit to DecisionEngine.evaluate_signal()"]
Submit --> Validate["SignalValidator.validate()"]
Validate --> |Reject| RejectEvt["Publish SIGNAL_REJECTED"]
Validate --> |Pass| CalcConf["ConfidenceEngine.calculate()"]
CalcConf --> Threshold{"confidence >= 0.65?"}
Threshold --> |Yes| ValidEvt["Publish SIGNAL_VALIDATED"]
Threshold --> |No| LowConf["Publish SIGNAL_REJECTED (low confidence)"]
```

**Diagram sources**
- [intelligence/intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [intelligence/intelligence_core.py:128-167](file://intelligence/intelligence_core.py#L128-L167)
- [intelligence/decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)
- [intelligence/signal_validator.py:11-43](file://intelligence/signal_validator.py#L11-L43)
- [intelligence/confidence_engine.py:17-44](file://intelligence/confidence_engine.py#L17-L44)

**Section sources**
- [intelligence/intelligence_core.py:61-167](file://intelligence/intelligence_core.py#L61-L167)
- [intelligence/decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)

### Signal Validation Rules
SignalValidator enforces structural and economic sanity before any confidence calculation.

- Required fields: signal_id, symbol, market, strategy, direction, timeframe, entry, stop_loss, take_profit.
- Price checks: finite positive values; take-profit list must be finite and positive.
- Direction logic: LONG/BUY requires sl < entry < min(take_profits); SHORT/SELL requires max(take_profits) < entry < sl.
- Minimum risk-reward: reward/risk must be at least 0.5.

```mermaid
flowchart TD
S(["Validate(signal)"]) --> Fields["Check required fields"]
Fields --> Prices["Check finite positive prices"]
Prices --> TPs["Check take-profit list validity"]
TPs --> Dir["Validate direction set and price order"]
Dir --> RR["Compute risk/reward >= 0.5?"]
RR --> |No| Fail["Return False, reason"]
RR --> |Yes| Pass["Return True, OK"]
```

**Diagram sources**
- [intelligence/signal_validator.py:11-43](file://intelligence/signal_validator.py#L11-L43)

**Section sources**
- [intelligence/signal_validator.py:11-43](file://intelligence/signal_validator.py#L11-L43)

### Confidence Scoring System
ConfidenceEngine combines three factors:
- Raw score normalization: raw_score / 100.0.
- Risk-reward score: capped at 3:1 RR mapped to [0,1].
- Market regime bonus: normalized by maximum regime bonus (BULL_TREND/BEAR_TREND = 0.15).

Weights:
- score: 0.6
- risk_reward: 0.2
- market_regime: 0.2

Final confidence is clamped to [0,1].

```mermaid
flowchart TD
In(["signal"]) --> Score["score = raw_score / 100"]
In --> RR["RR = |TP - Entry| / |Entry - SL|"]
RR --> RRNorm["rr_score = min(1, RR/3)"]
In --> Regime["regime_bonus = _REGIME_BONUS[regime]/0.15"]
Score --> W["conf = 0.6*score + 0.2*rr_score + 0.2*regime_bonus"]
RRNorm --> W
Regime --> W
W --> Clamp["confidence = min(1.0, conf)"]
```

**Diagram sources**
- [intelligence/confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

**Section sources**
- [intelligence/confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

### Strategy Selection and Weighting
StrategySelector applies regime-based preference multipliers to base strategy weights and supports performance-based adaptation.

- Base weights: momentum, breakout, trend_following, mean_reversion, reversal.
- Regime preferences: e.g., BULL_TREND favors trend_following and momentum; SIDEWAYS favors mean_reversion and reversal.
- Performance update: win increases weight slightly; loss decreases weight slightly, bounded within [0.2, 2.0].

```mermaid
classDiagram
class StrategySelector {
+weights : dict
+regime_prefs : dict
+get_weight(strategy, regime) float
+update_performance(strategy, win, pnl_pct) void
}
```

**Diagram sources**
- [intelligence/strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)

**Section sources**
- [intelligence/strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)

### Technical Analysis Inputs
Multiple strategies consume multi-timeframe OHLC data and technical indicators:
- MomentumStrategy uses RSI and MACD crossovers with ATR-based stops/targets.
- BreakoutStrategy detects consolidation breakouts with volume expansion confirmation.
- TrendFollowingStrategy uses MA alignments and ATR-based levels.
- MeanReversionStrategy uses Bollinger Bands and RSI extremes.
- ReversalStrategy reacts to extreme RSI conditions.

```mermaid
graph LR
OHLC["Multi-timeframe OHLC"] --> MOM["MomentumStrategy"]
OHLC --> BRO["BreakoutStrategy"]
OHLC --> TRE["TrendFollowingStrategy"]
OHLC --> MRV["MeanReversionStrategy"]
OHLC --> REV["ReversalStrategy"]
```

**Diagram sources**
- [strategies/momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [strategies/breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [strategies/all_strategies.py:13-43](file://strategies/all_strategies.py#L13-L43)
- [strategies/all_strategies.py:46-75](file://strategies/all_strategies.py#L46-L75)
- [strategies/all_strategies.py:78-105](file://strategies/all_strategies.py#L78-L105)

**Section sources**
- [strategies/momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [strategies/breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [strategies/all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)

### Machine Learning Integration
FeatureEngine builds a fixed-length feature vector across timeframes (RSI, MACD, Bollinger position, ATR, volume trend/expansion, short returns, MACD cross, SMA alignment). Predictor aggregates probabilities from Random Forest and XGBoost (and optionally River), normalizes them, and returns predicted class and confidence.

```mermaid
flowchart TD
Feat["FeatureEngine.build_features()"] --> Pred["Predictor.predict(features)"]
Pred --> Ensemble["Average RF + XGB (+River) probs"]
Ensemble --> Output["prob_up/prob_down/prob_flat<br/>predicted_class + confidence"]
```

**Diagram sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [learning/predictor.py:59-100](file://learning/predictor.py#L59-L100)

**Section sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [learning/predictor.py:21-118](file://learning/predictor.py#L21-L118)

### Market Regime Detection
RegimeDetector classifies regimes using moving averages and Bollinger bandwidth, with special handling for insufficient data and volatility regimes.

- Consolidating: very narrow Bollinger bandwidth.
- Bull/Bear trend: price and SMAs ordering across 50/200 periods or shorter windows.
- Volatile: high bandwidth.
- Otherwise: sideways.

```mermaid
flowchart TD
Closes["closes"] --> SMA50["SMA50"]
Closes --> BB["Bollinger bandwidth"]
BB --> Cond{"bandwidth < 0.01?"}
Cond --> |Yes| Consol["CONSOLIDATING"]
Cond --> |No| LongWindow{"len(closes) >= 200?"}
LongWindow --> |Yes| TrendCheck["Compare price vs SMA50/SMA200"]
LongWindow --> |No| ShortWindow["Compare price vs SMA50 vs prior SMA50"]
TrendCheck --> Classify["BULL_TREND / BEAR_TREND"]
ShortWindow --> Classify
BB --> VolCheck{"bandwidth > 0.05?"}
VolCheck --> |Yes| Vol["VOLATILE"]
VolCheck --> |No| Side["SIDEWAYS"]
```

**Diagram sources**
- [market/regime_detector.py:10-36](file://market/regime_detector.py#L10-L36)

**Section sources**
- [market/regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

### Risk Management Constraints
Two layers constrain execution:
- AdaptiveRiskEngine performs comprehensive risk assessment across volatility, drawdown, consecutive losses, correlation exposure, concentration, funding risk, liquidation distance, daily loss, data quality, and system health. It can pause new entries, activate cooldowns, reduce position sizes, leverage, and close riskiest positions.
- PaperTrading RiskManager enforces per-trade and portfolio-level constraints such as daily loss limit, position count, symbol exposure, total open risk, leverage caps, and asset exposure.

```mermaid
classDiagram
class AdaptiveRiskEngine {
+assess_risk(...)
+is_paused
+cooldown_remaining_seconds
+effective_* properties
}
class RiskManager {
+check_daily_loss(daily_pnl, equity_baseline) bool
+check_position_limit(positions, max_positions) bool
+check_symbol_exposure(positions, symbol) bool
+check_total_risk(current_risk, new_risk, total_balance) bool
+calculate_position_size(balance, risk_amount, max_risk_pct) float
+validate_leverage(market, leverage) float
+check_trade_risk(risk_amount, equity) bool
+check_position_notional(notional, equity) bool
+check_asset_exposure(positions, symbol, new_notional, equity, other_positions) bool
}
```

**Diagram sources**
- [risk/adaptive_risk.py:114-475](file://risk/adaptive_risk.py#L114-L475)
- [paper_trading/risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)

**Section sources**
- [risk/adaptive_risk.py:114-475](file://risk/adaptive_risk.py#L114-L475)
- [paper_trading/risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)

### Decision Logging and Explainability
All decisions are published as structured events through EventBus, which persists events and dispatches them to subscribers. Events include types like SIGNAL_PROPOSED, SIGNAL_VALIDATED, SIGNAL_REJECTED, PREDICTION, TRADE_PROPOSED, etc.

```mermaid
sequenceDiagram
participant DE as "DecisionEngine"
participant EM as "EventModels"
participant EB as "EventBus"
participant Sub as "Subscribers"
DE->>EM : make_event(type, source, payload)
DE->>EB : publish(event)
EB->>EB : persist(event)
EB->>Sub : dispatch(event)
```

**Diagram sources**
- [intelligence/decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)
- [core/event_models.py:39-56](file://core/event_models.py#L39-L56)
- [core/event_bus.py:44-107](file://core/event_bus.py#L44-L107)

**Section sources**
- [intelligence/decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)
- [core/event_models.py:12-56](file://core/event_models.py#L12-L56)
- [core/event_bus.py:18-133](file://core/event_bus.py#L18-L133)

## Dependency Analysis
Key dependencies and relationships:
- IntelligenceCore depends on StrategySuite, TrendAnalyzer, StrategySelector, FeatureEngine, Predictor, and DecisionEngine.
- DecisionEngine depends on SignalValidator and ConfidenceEngine and publishes events via EventBus.
- Strategies depend on technical analyzers (MomentumAnalyzer, VolatilityAnalyzer, VolumeAnalyzer).
- TrendAnalyzer depends on RegimeDetector and CandleManager.
- Risk systems operate independently but gate execution outcomes.

```mermaid
graph TB
IC["IntelligenceCore"] --> DE["DecisionEngine"]
IC --> STR["Strategies"]
IC --> TA["TrendAnalyzer"]
IC --> SS["StrategySelector"]
IC --> FE["FeatureEngine"]
IC --> PR["Predictor"]
DE --> SV["SignalValidator"]
DE --> CE["ConfidenceEngine"]
DE --> EB["EventBus"]
TA --> RD["RegimeDetector"]
STR --> MA["Market Analyzers"]
```

**Diagram sources**
- [intelligence/intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [intelligence/decision_engine.py:15-19](file://intelligence/decision_engine.py#L15-L19)
- [market/trend_analyzer.py:14-20](file://market/trend_analyzer.py#L14-L20)
- [market/regime_detector.py:10-12](file://market/regime_detector.py#L10-L12)

**Section sources**
- [intelligence/intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [intelligence/decision_engine.py:15-19](file://intelligence/decision_engine.py#L15-L19)
- [market/trend_analyzer.py:14-20](file://market/trend_analyzer.py#L14-L20)

## Performance Considerations
- Multi-timeframe data collection: ensure sufficient closed candles per timeframe to avoid skipping analysis.
- Strategy evaluation: isolate exceptions per strategy to prevent cascading failures.
- Confidence computation: keep calculations lightweight; cap RR normalization to avoid extreme scores.
- Event bus capacity: monitor queue overflow and persistence latency; drop events only when necessary and log reasons.
- ML inference: load latest models once; fallback to neutral probabilities if models are not trained.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Missing fields or invalid prices: SignalValidator rejects signals; verify signal construction includes all required fields and finite positive prices.
- Poor risk-reward: Ensure stop-loss and take-profit distances satisfy minimum RR threshold.
- Low confidence: Check raw_score, RR, and regime bonus; improve setup quality or adjust thresholds.
- Data integrity failure: If integrity guardian reports invalid/stale data, skip analysis until data is refreshed.
- Event bus overflow: Investigate slow subscribers and database persistence; consider increasing queue size after identifying bottlenecks.
- Risk pauses: AdaptiveRiskEngine may pause new entries during critical risk states; review risk assessment factors and cooldown status.

**Section sources**
- [intelligence/signal_validator.py:11-43](file://intelligence/signal_validator.py#L11-L43)
- [intelligence/confidence_engine.py:17-44](file://intelligence/confidence_engine.py#L17-L44)
- [intelligence/intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [core/event_bus.py:44-57](file://core/event_bus.py#L44-L57)
- [risk/adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)

## Conclusion
The decision engine integrates technical strategies, ML predictions, and regime detection into a robust, auditable pipeline. Signals are validated, scored, and gated by risk constraints before being published as structured events. The design emphasizes explainability, resilience, and clear separation of concerns, enabling safe autonomous trading decisions with comprehensive audit trails.