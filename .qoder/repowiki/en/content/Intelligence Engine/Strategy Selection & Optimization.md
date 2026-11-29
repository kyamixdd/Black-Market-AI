# Strategy Selection & Optimization

<cite>
**Referenced Files in This Document**
- [strategy_selector.py](file://intelligence/strategy_selector.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [dashboard.py](file://terminal/dashboard.py)
- [base_strategy.py](file://strategies/base_strategy.py)
- [all_strategies.py](file://strategies/all_strategies.py)
- [momentum.py](file://strategies/momentum.py)
- [breakout.py](file://strategies/breakout.py)
- [regime_detector.py](file://market/regime_detector.py)
- [confidence_engine.py](file://intelligence/confidence_engine.py)
- [backtest_engine.py](file://learning/backtest_engine.py)
- [strategy_comparison.py](file://learning/strategy_comparison.py)
- [regime_performance.py](file://learning/regime_performance.py)
- [performance_analyzer.py](file://learning/performance_analyzer.py)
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
This document explains the strategy selection and optimization system that chooses optimal trading strategies based on market conditions, historical performance, confidence scores, and regime classification. It covers:

- The adaptive strategy selector that weights strategies by base performance and current market regime.
- The strategy evaluation framework, including walk-forward comparison, confidence gating, and performance attribution.
- Regime detection and how it influences strategy preference and confidence scoring.
- Dynamic strategy allocation through weight updates after trade outcomes.
- Backtesting integration with realistic costs, drawdown analysis, parameter sensitivity, and out-of-sample testing.
- Examples for custom strategy registration, performance comparison methodology, and tuning parameters.
- Rotation policies, diversification rules, and risk-adjusted selection criteria.

The goal is to make the system understandable for both quantitative researchers and engineers while preserving implementation accuracy.

## Project Structure
The strategy selection and optimization logic spans several modules:

- Intelligence layer: strategy selector, confidence engine, and decision orchestration.
- Strategy implementations: base class and concrete strategies (momentum, breakout, trend following, mean reversion, reversal).
- Market analysis: regime detection and technical indicators used by strategies.
- Learning and evaluation: backtesting engine, walk-forward strategy comparison, regime-based performance aggregation, and performance reporting.
- Monitoring: drift alerts that recommend selector adjustments when strategy performance degrades.
- UI and bridge: backend bridge exposes selector weights; terminal dashboard displays current weights and regime-adjusted values.

```mermaid
graph TB
subgraph "Intelligence"
Selector["StrategySelector"]
Confidence["ConfidenceEngine"]
end
subgraph "Strategies"
Base["BaseStrategy"]
Momentum["MomentumStrategy"]
Breakout["BreakoutStrategy"]
AllStrats["TrendFollowing / MeanReversion / Reversal"]
end
subgraph "Market"
Regime["RegimeDetector"]
end
subgraph "Learning"
Backtester["HistoricalBacktester"]
Comparison["compare_strategies"]
RegimePerf["performance_by_regime"]
PerfAnalyzer["PerformanceAnalyzer"]
end
subgraph "Backend & UI"
Bridge["OrchestratorBridge"]
Dashboard["TerminalDashboard"]
end
subgraph "Monitoring"
Drift["DriftMonitor"]
end
Selector --> Confidence
Selector --> Regime
Backtester --> Regime
Backtester --> AllStrats
Backtester --> Momentum
Backtester --> Breakout
Comparison --> Confidence
Bridge --> Selector
Dashboard --> Selector
PerfAnalyzer --> Selector
Drift --> Selector
```

**Diagram sources**
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)
- [orchestrator_bridge.py:655-662](file://src_tauri/backend/bridge/orchestrator_bridge.py#L655-L662)
- [dashboard.py:1192-1209](file://terminal/dashboard.py#L1192-L1209)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

**Section sources**
- [strategy_selector.py:1-38](file://intelligence/strategy_selector.py#L1-L38)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [orchestrator_bridge.py:655-662](file://src_tauri/backend/bridge/orchestrator_bridge.py#L655-L662)
- [dashboard.py:1192-1209](file://terminal/dashboard.py#L1192-L1209)

## Core Components
This section summarizes the core components involved in strategy selection and optimization.

- StrategySelector: Maintains base weights per strategy and regime-specific multipliers. It computes a weighted score for a given strategy and regime, and updates weights incrementally based on win/loss outcomes.
- ConfidenceEngine: Converts raw signal scores into a calibrated confidence value using risk-reward ratio and regime bonus.
- BaseStrategy and Concrete Strategies: Provide a uniform interface for generating signals with entry, stop-loss, take-profit, confidence, and reasons.
- RegimeDetector: Classifies market regimes such as trending, sideways, consolidating, or volatile, which influence both strategy preference and confidence.
- HistoricalBacktester: Runs chronological simulations with realistic costs, slippage, funding, liquidation, drawdowns, Sharpe/Sortino/Calmar ratios, and performance attribution across dimensions.
- compare_strategies: Walk-forward compares rule-based and ML strategies with confidence thresholds selected from prior calibration slices.
- performance_by_regime: Aggregates completed trades by historical regime labels and computes sample-aware metrics.
- PerformanceAnalyzer: Generates reports, identifies failure patterns, and proposes selector adjustments.
- OrchestratorBridge and TerminalDashboard: Expose selector weights and display them in the UI.
- DriftMonitor: Detects strategy performance degradation and recommends reducing selector weights.

**Section sources**
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)
- [orchestrator_bridge.py:655-662](file://src_tauri/backend/bridge/orchestrator_bridge.py#L655-L662)
- [dashboard.py:1192-1209](file://terminal/dashboard.py#L1192-L1209)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

## Architecture Overview
The architecture integrates regime detection, strategy signal generation, confidence scoring, dynamic weighting, and robust backtesting.

```mermaid
sequenceDiagram
participant Market as "Market Data"
participant Detector as "RegimeDetector"
participant Strategies as "Concrete Strategies"
participant Selector as "StrategySelector"
participant Confidence as "ConfidenceEngine"
participant Backtester as "HistoricalBacktester"
participant Comparison as "compare_strategies"
participant Monitor as "DriftMonitor"
Market->>Detector : closes/highs/lows
Detector-->>Selector : regime label
Market->>Strategies : OHLC arrays
Strategies-->>Selector : signals with raw_score, entry, SL, TP
Selector->>Confidence : compute confidence
Confidence-->>Selector : confidence 0..1
Selector-->>Backtester : selected strategy + signal
Backtester->>Comparison : walk-forward evaluation
Comparison-->>Backtester : metrics and thresholds
Backtester-->>Monitor : performance attribution
Monitor-->>Selector : recommendation to adjust weights
```

**Diagram sources**
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [strategy_selector.py:26-38](file://intelligence/strategy_selector.py#L26-L38)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

## Detailed Component Analysis

### StrategySelector: Adaptive Weighting and Regime Matching
The StrategySelector maintains:

- Base weights for each strategy.
- Regime preferences that multiply base weights under specific regimes.
- A method to compute the effective weight for a strategy given a regime.
- An incremental update mechanism that increases weights after wins and decreases them after losses, bounded within safe limits.

```mermaid
classDiagram
class StrategySelector {
+dict weights
+dict regime_prefs
+get_weight(strategy, regime) float
+update_performance(strategy, win, pnl_pct) void
}
```

**Diagram sources**
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)

Key behaviors:
- get_weight returns base weight multiplied by regime preference if present.
- update_performance applies multiplicative growth or decay with upper and lower bounds.
- Unknown strategies are handled safely without raising errors.

Selection algorithm summary:
- Input: strategy name, optional regime.
- Compute base weight.
- Apply regime multiplier if available.
- Return final weight.

Dynamic switching logic:
- After each trade outcome, update the strategy’s weight.
- Over time, winning strategies gain higher priority; losing strategies lose weight but remain active.

Diversification rule:
- Multiple strategies remain registered; weighting ensures exposure across momentum, breakout, trend-following, mean reversion, and reversal families.

Risk-adjusted selection:
- While the selector itself does not directly compute risk-adjusted metrics, its weights are influenced by performance feedback and can be combined with confidence and regime filters downstream.

**Section sources**
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)

### Confidence Engine: Calibrated Confidence Scoring
The ConfidenceEngine converts raw signal scores into a normalized confidence between 0 and 1 using:

- Raw score normalization.
- Risk-reward ratio contribution capped at a reasonable maximum.
- Market regime bonus normalized to a consistent scale.

```mermaid
flowchart TD
Start(["Signal Input"]) --> Normalize["Normalize raw_score to 0..1"]
Normalize --> RR["Compute risk-reward ratio<br/>and cap at 3:1"]
RR --> Regime["Map regime to bonus"]
Regime --> Combine["Weighted combination:<br/>score, RR, regime"]
Combine --> Clamp["Clamp result to 0..1"]
Clamp --> End(["Confidence Output"])
```

**Diagram sources**
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

Integration points:
- Strategies produce raw_score and risk/reward parameters.
- ConfidenceEngine uses these to produce a unified confidence metric.
- Downstream selectors and validators use confidence to gate signals.

**Section sources**
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

### Strategy Registry and Signal Generation
The strategy registry includes:

- BaseStrategy abstract class defining analyze and signal creation helpers.
- Concrete strategies:
  - MomentumStrategy: RSI and MACD-based momentum signals.
  - BreakoutStrategy: Consolidation breakout with volume expansion.
  - TrendFollowingStrategy: Moving average alignment and ATR-based stops/targets.
  - MeanReversionStrategy: Bollinger Bands and RSI extremes.
  - ReversalStrategy: Extreme RSI reversal heuristics.

```mermaid
classDiagram
class BaseStrategy {
+string name
+dict params
+analyze(symbol, market, ohlc_data) dict|None
-_make_signal(...) dict
-_p(key, default) Any
}
class MomentumStrategy {
+analyze(...) dict|None
}
class BreakoutStrategy {
+analyze(...) dict|None
}
class TrendFollowingStrategy {
+analyze(...) dict|None
}
class MeanReversionStrategy {
+analyze(...) dict|None
}
class ReversalStrategy {
+analyze(...) dict|None
}
BaseStrategy <|-- MomentumStrategy
BaseStrategy <|-- BreakoutStrategy
BaseStrategy <|-- TrendFollowingStrategy
BaseStrategy <|-- MeanReversionStrategy
BaseStrategy <|-- ReversalStrategy
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)

Custom strategy registration example:
- Create a new class inheriting from BaseStrategy.
- Implement analyze to return a signal via _make_signal or None.
- Register the strategy name in the backtester’s strategy map and optionally in the selector’s weights and regime preferences.

Parameterization:
- Use self._p(key, default) to read tunable parameters.
- Backtester.set_strategy_params applies experiment-level overrides uniformly.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)

### Regime Detection and Regime-Based Matching
RegimeDetector classifies market conditions using moving averages, Bollinger Band width, and volatility measures.

- Returns regimes like BULL_TREND, BEAR_TREND, SIDEWAYS, CONSOLIDATING, VOLATILE.
- Also provides a volatility regime helper indicating EXPANDING, CONTRACTING, or NORMAL.

Regime-based strategy matching:
- StrategySelector.regime_prefs assigns higher multipliers to strategies suited for each regime.
- Backtester._generate_signal computes regime from closed candles and applies regime_filter before selecting signals.

```mermaid
flowchart TD
Closes["Closes/Highs/Lows"] --> SMA["SMA calculations"]
Closes --> BB["Bollinger Band width"]
SMA --> Decision{"Trend structure?"}
BB --> Decision
Decision --> |Yes| Trend["BULL_TREND / BEAR_TREND"]
Decision --> |No| Volatility{"Bandwidth extreme?"}
Volatility --> |Yes| V["VOLATILE"]
Volatility --> |No| Side["SIDEWAYS / CONSOLIDATING"]
```

**Diagram sources**
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

**Section sources**
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [strategy_selector.py:18-30](file://intelligence/strategy_selector.py#L18-L30)
- [backtest_engine.py:396-405](file://learning/backtest_engine.py#L396-L405)

### Backtesting Integration and Metrics
HistoricalBacktester orchestrates:

- Universe resolution and data validation.
- Chronological simulation with look-ahead-free candle access.
- Realistic cost modeling: fees, slippage, spread, funding, liquidation.
- Exit management: stop-loss/take-profit checks against intrabar extremes.
- Metrics calculation: total return, profit factor, Sharpe, Sortino, Calmar, drawdowns.
- Performance attribution by strategy, market, symbol, regime, timeframe.
- Out-of-sample holdout testing.
- Parameter sensitivity analysis.

```mermaid
sequenceDiagram
participant Config as "BacktestConfig"
participant Backtester as "HistoricalBacktester"
participant CandleMgr as "CandleManager"
participant Detector as "RegimeDetector"
participant Strat as "Concrete Strategies"
participant Simulator as "Simulator/Fees/Liquidation"
Config->>Backtester : run_backtest(config)
Backtester->>CandleMgr : validate coverage
loop Each bar
Backtester->>Detector : detect regime
Backtester->>Strat : analyze(symbol, market, ohlc)
Strat-->>Backtester : best signal
Backtester->>Simulator : execute trade
Simulator-->>Backtester : filled price, fees, slippage
Backtester->>Simulator : check exits
Simulator-->>Backtester : exit reason
end
Backtester-->>Config : BacktestResult(metrics, attribution)
```

**Diagram sources**
- [backtest_engine.py:163-233](file://learning/backtest_engine.py#L163-L233)
- [backtest_engine.py:271-356](file://learning/backtest_engine.py#L271-L356)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)
- [backtest_engine.py:448-507](file://learning/backtest_engine.py#L448-L507)
- [backtest_engine.py:509-592](file://learning/backtest_engine.py#L509-L592)

Walk-forward strategy comparison:
- compare_strategies builds features, trains Random Forest and XGBoost models, selects confidence thresholds from calibration slices, and evaluates rule-based, RF, XGBoost, and Hybrid ML strategies.
- Metrics include total return, max drawdown, Sharpe, win rate, profit factor, and evaluated trades.

Regime performance aggregation:
- performance_by_regime maps closed trades to historical regime observations and computes net return, drawdown, win rate, profit factor, and holding hours per regime.

**Section sources**
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [backtest_engine.py:163-233](file://learning/backtest_engine.py#L163-L233)
- [backtest_engine.py:271-356](file://learning/backtest_engine.py#L271-L356)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)
- [backtest_engine.py:448-507](file://learning/backtest_engine.py#L448-L507)
- [backtest_engine.py:509-592](file://learning/backtest_engine.py#L509-L592)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)

### Dynamic Strategy Allocation and Rotation Policies
Dynamic allocation is driven by:

- Incremental weight updates after trade outcomes.
- Regime-based multipliers applied during selection.
- Confidence gating ensuring only sufficiently confident signals proceed.
- Drift monitoring recommending weight reductions when strategy Sharpe drops significantly.

Rotation policy summary:
- Winning strategies gradually increase weight up to an upper bound.
- Losing strategies decrease weight down to a lower bound.
- Regime preferences ensure appropriate strategy family usage under different market conditions.
- Confidence gates prevent low-quality signals from entering execution.

Diversification rules:
- Multiple strategies remain active; weighting balances exposure.
- Backtester supports multiple symbols, markets, and timeframes to avoid concentration.

Risk-adjusted selection criteria:
- ConfidenceEngine incorporates risk-reward and regime context.
- Backtester computes Sharpe, Sortino, Calmar, and drawdowns for evaluation.
- DriftMonitor triggers alerts when strategy Sharpe deteriorates relative to baselines.

**Section sources**
- [strategy_selector.py:32-38](file://intelligence/strategy_selector.py#L32-L38)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [backtest_engine.py:672-731](file://learning/backtest_engine.py#L672-L731)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

### Backend Exposure and UI Display
The backend bridge computes and exposes selector weights:

- For the current regime, it calculates base_weight and regime_adjusted for each strategy.
- The terminal dashboard reads selector weights and regime preferences to display current and adjusted weights.

```mermaid
sequenceDiagram
participant Bridge as "OrchestratorBridge"
participant Selector as "StrategySelector"
participant Dashboard as "TerminalDashboard"
Bridge->>Selector : get_weight(strategy, regime)
Selector-->>Bridge : effective weight
Bridge-->>Dashboard : weights with base and regime-adjusted
Dashboard->>Selector : iterate weights and regime_prefs
Dashboard-->>User : strategy performance table
```

**Diagram sources**
- [orchestrator_bridge.py:655-662](file://src_tauri/backend/bridge/orchestrator_bridge.py#L655-L662)
- [dashboard.py:1192-1209](file://terminal/dashboard.py#L1192-L1209)
- [strategy_selector.py:26-30](file://intelligence/strategy_selector.py#L26-L30)

**Section sources**
- [orchestrator_bridge.py:655-662](file://src_tauri/backend/bridge/orchestrator_bridge.py#L655-L662)
- [dashboard.py:1192-1209](file://terminal/dashboard.py#L1192-L1209)

### Performance Reporting and Improvement Proposals
PerformanceAnalyzer generates comprehensive reports:

- Groups predictions by strategy, market, symbol, timeframe, regime, model version, and confidence range.
- Identifies failure patterns such as low accuracy by strategy/regime/symbol and confidence miscalibration.
- Produces improvement proposals including reducing selector weights for underperforming strategies, reviewing regime handling, recalibrating confidence, and excluding problematic symbols.

```mermaid
flowchart TD
Preds["Predictions History"] --> Group["Group by dimensions"]
Group --> Patterns["Identify failure patterns"]
Patterns --> Proposals["Generate improvement proposals"]
Proposals --> SelectorUpdate["Suggest selector weight changes"]
```

**Diagram sources**
- [performance_analyzer.py:21-78](file://learning/performance_analyzer.py#L21-L78)
- [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181)
- [performance_analyzer.py:183-240](file://learning/performance_analyzer.py#L183-L240)

**Section sources**
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)
- [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181)
- [performance_analyzer.py:183-240](file://learning/performance_analyzer.py#L183-L240)

## Dependency Analysis
The following diagram shows key dependencies among strategy selection, evaluation, and monitoring components.

```mermaid
graph LR
Selector["StrategySelector"] --> RegimePrefs["Regime Preferences"]
Selector --> Weights["Base Weights"]
Confidence["ConfidenceEngine"] --> Signals["Signals"]
Backtester["HistoricalBacktester"] --> Strategies["Concrete Strategies"]
Backtester --> Regime["RegimeDetector"]
Comparison["compare_strategies"] --> Models["RF/XGBoost/Hybrid"]
PerfAnalyzer["PerformanceAnalyzer"] --> Selector
Drift["DriftMonitor"] --> Selector
```

**Diagram sources**
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

Coupling and cohesion:
- StrategySelector is loosely coupled to strategies; it operates on names and weights.
- ConfidenceEngine depends on signal fields and regime labels.
- Backtester encapsulates simulation, cost modeling, and metrics computation.
- PerformanceAnalyzer and DriftMonitor provide feedback loops to adjust selector behavior.

External dependencies:
- Machine learning libraries (scikit-learn, XGBoost) in strategy comparison.
- Pandas and NumPy for feature engineering and metrics.
- Database repositories for prediction history and report persistence.

Potential circular dependencies:
- No direct circular imports observed among analyzed files.
- Feedback occurs at the application level (reports and drift alerts influencing selector configuration), not through code cycles.

**Section sources**
- [strategy_selector.py:9-38](file://intelligence/strategy_selector.py#L9-L38)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [backtest_engine.py:113-149](file://learning/backtest_engine.py#L113-L149)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

## Performance Considerations
- Look-ahead prevention: Backtester uses only fully closed candles for signals and exits, avoiding future leakage.
- Cost realism: Fees, slippage, spread, funding, and liquidation are modeled to reflect realistic trading conditions.
- Evaluation windows: Walk-forward folds ensure training strictly precedes testing; calibration thresholds are selected from prior slices.
- Metrics stability: Drawdowns, Sharpe, Sortino, and Calmar are computed over daily returns and equity curves.
- Data sufficiency: Backtester validates coverage and raises errors when insufficient historical data exists.
- Confidence gating: Only signals meeting minimum confidence thresholds are considered, reducing noise.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Insufficient historical data:
  - Symptom: Backtest aborts due to missing coverage.
  - Resolution: Collect sufficient candles for the requested window and symbol/timeframe combinations.

- Low-confidence signals:
  - Symptom: Few or no trades executed.
  - Resolution: Review raw_score, risk-reward ratio, and regime bonus; adjust min_confidence threshold.

- Strategy underperformance:
  - Symptom: Negative Sharpe or high drawdown for a strategy.
  - Resolution: Reduce selector weight via PerformanceAnalyzer proposals or DriftMonitor recommendations; review regime mismatch.

- Regime misclassification:
  - Symptom: Strategies performing poorly in unexpected regimes.
  - Resolution: Review RegimeDetector inputs and thresholds; consider excluding problematic regimes temporarily.

- Confidence miscalibration:
  - Symptom: High confidence but incorrect predictions.
  - Resolution: Recalibrate confidence engine using recent data; adjust calibration curves.

**Section sources**
- [backtest_engine.py:235-269](file://learning/backtest_engine.py#L235-L269)
- [performance_analyzer.py:123-181](file://learning/performance_analyzer.py#L123-L181)
- [drift_monitor.py:426-454](file://monitoring/drift_monitor.py#L426-L454)

## Conclusion
The strategy selection and optimization system combines regime-aware weighting, confidence-calibrated signals, robust backtesting, and continuous performance feedback. It enables adaptive allocation across diverse strategy families while maintaining safety through look-ahead prevention, realistic cost modeling, and risk-adjusted evaluation. Researchers can register custom strategies, tune parameters, and evaluate performance using walk-forward comparisons and regime-based attribution. Operators can monitor drift and receive actionable recommendations to maintain healthy strategy performance over time.

[No sources needed since this section summarizes without analyzing specific files]