# Custom Strategy Development Guide

<cite>
**Referenced Files in This Document**
- [base_strategy.py](file://strategies/base_strategy.py)
- [all_strategies.py](file://strategies/all_strategies.py)
- [momentum.py](file://strategies/momentum.py)
- [breakout.py](file://strategies/breakout.py)
- [intelligence_core.py](file://intelligence/intelligence_core.py)
- [strategy_selector.py](file://intelligence/strategy_selector.py)
- [backtest_engine.py](file://learning/backtest_engine.py)
- [simulator.py](file://paper_trading/simulator.py)
- [momentum_analyzer.py](file://market/momentum_analyzer.py)
- [volatility_analyzer.py](file://market/volatility_analyzer.py)
- [volume_analyzer.py](file://market/volume_analyzer.py)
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
This guide explains how to develop custom trading strategies that integrate with the framework’s signal pipeline, backtesting engine, and paper-trading simulator. It focuses on extending `BaseStrategy`, implementing `analyze` with proper OHLC data handling, generating standardized signals, registering strategies for automatic discovery, and preparing implementations for parameter optimization, backtesting, live readiness checks, debugging, testing, and integration with the evaluation pipeline.

The framework expects strategies to:
- Accept a symbol, market, and multi-timeframe OHLC dictionary.
- Return either `None` or a standardized signal dictionary.
- Use shared analyzers for indicators such as RSI, MACD, ATR, Bollinger Bands, and volume expansion.
- Be compatible with the intelligence core, strategy selector, backtester, and paper-trading risk gates.

## Project Structure
Custom strategies live under the `strategies` package. The base class defines the contract; concrete strategies demonstrate common patterns. The intelligence core orchestrates analysis, while the backtester and simulator provide evaluation and execution environments.

```mermaid
graph TB
subgraph "Strategies"
Base["BaseStrategy"]
Momentum["MomentumStrategy"]
Breakout["BreakoutStrategy"]
Trend["TrendFollowingStrategy"]
MeanRev["MeanReversionStrategy"]
Reversal["ReversalStrategy"]
end
subgraph "Market Analyzers"
MomAna["MomentumAnalyzer"]
VolAna["VolatilityAnalyzer"]
VolAna2["VolumeAnalyzer"]
end
subgraph "Pipeline"
Intel["IntelligenceCore"]
Selector["StrategySelector"]
Backtest["HistoricalBacktester"]
Sim["Paper Simulator"]
end
Base --> Momentum
Base --> Breakout
Base --> Trend
Base --> MeanRev
Base --> Reversal
Momentum --> MomAna
Momentum --> VolAna
Breakout --> VolAna2
Trend --> MomAna
Trend --> VolAna
MeanRev --> MomAna
MeanRev --> VolAna
Reversal --> MomAna
Intel --> Momentum
Intel --> Breakout
Intel --> Trend
Intel --> MeanRev
Intel --> Reversal
Intel --> Selector
Backtest --> Momentum
Backtest --> Breakout
Backtest --> Trend
Backtest --> MeanRev
Backtest --> Reversal
Sim --> Intel
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [intelligence_core.py:38-52](file://intelligence/intelligence_core.py#L38-L52)
- [strategy_selector.py:9-30](file://intelligence/strategy_selector.py#L9-L30)
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [intelligence_core.py:38-52](file://intelligence/intelligence_core.py#L38-L52)
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)

## Core Components
- `BaseStrategy`: Abstract base defining the strategy contract, parameter access, and standardized signal creation.
- Concrete strategies: `MomentumStrategy`, `BreakoutStrategy`, `TrendFollowingStrategy`, `MeanReversionStrategy`, `ReversalStrategy`.
- Market analyzers: `MomentumAnalyzer`, `VolatilityAnalyzer`, `VolumeAnalyzer`.
- Pipeline components: `IntelligenceCore`, `StrategySelector`, `HistoricalBacktester`, `Simulator`.

Key responsibilities:
- `BaseStrategy.analyze`: Implement your logic and return a standardized signal or `None`.
- `_make_signal`: Generate a consistent signal structure including confidence, reasons, entry, stop-loss, take-profit, timeframe, and metadata.
- Shared analyzers: Provide robust indicator calculations used by strategies.
- Intelligence core: Builds multi-timeframe OHLC data, runs all strategies, enriches signals with regime and weight, and handles errors.
- Backtester: Runs historical simulation with realistic costs, walk-forward validation, and performance metrics.
- Simulator: Validates and executes paper trades with comprehensive risk controls.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [backtest_engine.py:113-233](file://learning/backtest_engine.py#L113-L233)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

## Architecture Overview
The strategy development lifecycle spans signal generation, selection, backtesting, and paper execution.

```mermaid
sequenceDiagram
participant Data as "CandleManager"
participant Intel as "IntelligenceCore"
participant Strat as "Custom Strategy"
participant Sel as "StrategySelector"
participant BT as "HistoricalBacktester"
participant Sim as "Paper Simulator"
Data-->>Intel : Multi-timeframe OHLC
Intel->>Strat : analyze(symbol, market, ohlc_data)
Strat-->>Intel : Signal or None
Intel->>Sel : get_weight(strategy, regime)
Sel-->>Intel : Weight
Intel-->>BT : Signals for backtesting
BT-->>Sim : Validated signals
Sim-->>Sim : Risk validation and execution
```

**Diagram sources**
- [intelligence_core.py:75-107](file://intelligence/intelligence_core.py#L75-L107)
- [strategy_selector.py:26-30](file://intelligence/strategy_selector.py#L26-L30)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)

## Detailed Component Analysis

### Step-by-Step: Creating a New Strategy
1. Extend `BaseStrategy` and implement `analyze`.
2. Validate OHLC availability for the required timeframe(s).
3. Compute indicators using shared analyzers.
4. Apply business logic to determine direction, entry, stop-loss, and take-profit levels.
5. Build a standardized signal using `_make_signal`.
6. Register the strategy where it will be discovered and executed.

```mermaid
flowchart TD
Start(["Start analyze"]) --> CheckTF["Check required timeframe exists"]
CheckTF --> |Missing| ReturnNone["Return None"]
CheckTF --> |Present| LoadData["Load OHLC arrays"]
LoadData --> MinBars{"Enough bars?"}
MinBars --> |No| ReturnNone
MinBars --> |Yes| Indicators["Compute indicators"]
Indicators --> Logic["Apply strategy logic"]
Logic --> |No signal| ReturnNone
Logic --> |Signal| MakeSig["_make_signal(...)"]
MakeSig --> End(["Return signal"])
```

**Diagram sources**
- [base_strategy.py:25-50](file://strategies/base_strategy.py#L25-L50)
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [all_strategies.py:18-43](file://strategies/all_strategies.py#L18-L43)

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)

### Standardized Signal Contract
A valid signal must include:
- `signal_id`: Unique identifier.
- `symbol` and `market`: Target asset and market type.
- `strategy`: Strategy name.
- `direction`: One of `LONG`, `SHORT`, or `SELL` depending on market rules.
- `timeframe`: Timeframe used for the signal.
- `entry`: Entry price.
- `stop_loss`: Stop-loss price.
- `take_profit`: List of target prices.
- `raw_score`: Raw score from the strategy.
- `confidence`: Normalized confidence between 0.0 and 1.0.
- `reasons`: Human-readable explanation list.
- `created_at`: Timestamp.

```mermaid
classDiagram
class BaseStrategy {
+string name
+dict params
+_p(key, default) Any
+analyze(symbol, market, ohlc_data) dict|None
+_make_signal(symbol, market, direction, timeframe, entry, stop_loss, take_profit, score, reasons) dict
}
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)

**Section sources**
- [base_strategy.py:32-50](file://strategies/base_strategy.py#L32-L50)

### Indicator Calculations and Common Patterns
- Momentum pattern: Combine RSI thresholds with MACD cross conditions and positive/negative momentum confirmation.
- Breakout pattern: Detect consolidation boundaries and confirm breakout with volume expansion.
- Trend-following pattern: Use moving average alignment and ATR-based stops/targets.
- Mean-reversion pattern: Use Bollinger Bands and RSI extremes.
- Reversal pattern: Use extreme RSI levels for potential reversals.

```mermaid
flowchart TD
A["Input OHLC"] --> B["RSI / MACD / SMA / EMA"]
B --> C["ATR / BB / Volume Expansion"]
C --> D{"Condition Met?"}
D --> |Yes| E["Entry / SL / TP"]
D --> |No| F["No Signal"]
E --> G["Standardized Signal"]
```

**Diagram sources**
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [all_strategies.py:18-105](file://strategies/all_strategies.py#L18-L105)

**Section sources**
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)

### Multi-Timeframe Analysis
Strategies should request only the timeframes they need. The intelligence core builds multi-timeframe OHLC data by checking candle availability across supported timeframes. Strategies can read multiple timeframes from the provided dictionary.

```mermaid
sequenceDiagram
participant Intel as "IntelligenceCore"
participant CM as "CandleManager"
participant Strat as "Strategy"
Intel->>CM : has_enough_data(market, symbol, tf, min_count=50)
CM-->>Intel : True/False
Intel->>CM : get_ohlc(market, symbol, tf, limit=200)
CM-->>Intel : OHLC dict
Intel->>Strat : analyze(symbol, market, ohlc_data)
```

**Diagram sources**
- [intelligence_core.py:75-80](file://intelligence/intelligence_core.py#L75-L80)

**Section sources**
- [intelligence_core.py:75-80](file://intelligence/intelligence_core.py#L75-L80)

### Risk Management Integration
Risk management is enforced at multiple layers:
- Backtester: Checks minimum risk-reward ratio and applies position sizing based on balance and leverage.
- Simulator: Validates entries, stops, targets, daily loss limits, position counts, notional exposure, total open risk, and margin/cash constraints.

```mermaid
flowchart TD
Sig["Signal"] --> BTCheck["Backtester Risk-Reward Check"]
BTCheck --> |Pass| Size["Position Sizing"]
BTCheck --> |Fail| RejectBT["Reject in Backtest"]
Size --> SimValidate["Simulator Risk Validation"]
SimValidate --> |Pass| Exec["Execute Paper Trade"]
SimValidate --> |Fail| RejectSim["Reject in Simulator"]
```

**Diagram sources**
- [backtest_engine.py:431-446](file://learning/backtest_engine.py#L431-L446)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)

**Section sources**
- [backtest_engine.py:431-446](file://learning/backtest_engine.py#L431-L446)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)

### Performance Metrics Collection
The backtester computes comprehensive metrics including returns, drawdowns, Sharpe, Sortino, Calmar ratios, and attribution by strategy, market, symbol, regime, and timeframe.

```mermaid
flowchart TD
Trades["Closed Trades"] --> Metrics["Calculate Metrics"]
Equity["Equity Curve"] --> Metrics
Metrics --> Attribution["Attribute by Dimension"]
Attribution --> Results["BacktestResult"]
```

**Diagram sources**
- [backtest_engine.py:672-755](file://learning/backtest_engine.py#L672-L755)

**Section sources**
- [backtest_engine.py:672-755](file://learning/backtest_engine.py#L672-L755)

### Strategy Registration Process
There are two relevant registration points:
- Runtime orchestration: `IntelligenceCore` instantiates strategies explicitly.
- Backtesting: `HistoricalBacktester` maintains a mapping of strategy keys to instances.

To add a new strategy:
1. Create a new file under `strategies/` (e.g., `my_strategy.py`) and define a class extending `BaseStrategy`.
2. Add the strategy instance to `IntelligenceCore.strategies` if you want it evaluated by the live/paper pipeline.
3. Add the strategy key and instance to `HistoricalBacktester.strategies` if you want it available for backtests.
4. Optionally update `StrategySelector.weights` and `regime_prefs` to influence adaptive weighting.

```mermaid
graph LR
NewStrat["MyStrategy(BaseStrategy)"] --> IC["IntelligenceCore.strategies"]
NewStrat --> BTMap["HistoricalBacktester.strategies"]
NewStrat --> Sel["StrategySelector weights/regime_prefs"]
```

**Diagram sources**
- [intelligence_core.py:38-45](file://intelligence/intelligence_core.py#L38-L45)
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)
- [strategy_selector.py:9-30](file://intelligence/strategy_selector.py#L9-L30)

**Section sources**
- [intelligence_core.py:38-45](file://intelligence/intelligence_core.py#L38-L45)
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)
- [strategy_selector.py:9-30](file://intelligence/strategy_selector.py#L9-L30)

### Parameter Optimization and Sensitivity
Use the backtester’s parameter sensitivity feature:
- Define a parameter grid in `BacktestConfig.parameter_grid`.
- Call `set_strategy_params` to apply experiment-level overrides before running backtests.
- Inspect results for stability and robustness across parameter values.

```mermaid
flowchart TD
Grid["Parameter Grid"] --> SetParams["set_strategy_params(overrides)"]
SetParams --> RunBT["run_backtest(config)"]
RunBT --> Sensitivity["parameter_sensitivity"]
```

**Diagram sources**
- [backtest_engine.py:151-162](file://learning/backtest_engine.py#L151-L162)
- [backtest_engine.py:626-670](file://learning/backtest_engine.py#L626-L670)

**Section sources**
- [backtest_engine.py:151-162](file://learning/backtest_engine.py#L151-L162)
- [backtest_engine.py:626-670](file://learning/backtest_engine.py#L626-L670)

### Backtesting Preparation Checklist
- Ensure historical candles cover the requested window; otherwise the backtester raises an error.
- Configure timeframes, symbols, markets, and strategies.
- Set confidence threshold and optional regime filter.
- Validate risk-reward and position sizing constraints.
- Use walk-forward validation and out-of-sample holdout periods.

**Section sources**
- [backtest_engine.py:163-233](file://learning/backtest_engine.py#L163-L233)
- [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)

### Live Trading Readiness Checks
Before enabling live trading:
- Confirm data integrity validation is active so signals are not generated on invalid/stale data.
- Verify strategy exceptions are logged and do not crash the pipeline.
- Ensure signals pass simulator risk validation (entry/stop/target validity, daily loss limits, position limits, exposure caps).
- Monitor strategy selector weights and regime adaptation.

**Section sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)

### Debugging Techniques
- Log reasons in every signal to understand why a trade was triggered.
- Inspect `raw_score` and `confidence` to calibrate thresholds.
- Use the intelligence core’s error logging when a strategy fails during evaluation.
- In backtests, check per-dimension attribution and parameter sensitivity outputs.
- In paper trading, review rejection reasons from the simulator’s risk validation.

**Section sources**
- [intelligence_core.py:108-117](file://intelligence/intelligence_core.py#L108-L117)
- [backtest_engine.py:426-428](file://learning/backtest_engine.py#L426-L428)
- [simulator.py:419-422](file://paper_trading/simulator.py#L419-L422)

### Best Practices
- Signal confidence calibration: Normalize scores to `[0.0, 1.0]`; use conservative thresholds for live trading.
- Reason logging: Include concise, actionable reasons explaining indicator states and risk parameters.
- Error handling: Guard against missing timeframes, insufficient bars, zero volatility, and invalid prices.
- Performance optimization: Prefer vectorized operations via NumPy; avoid unnecessary recomputation; reuse analyzer results within a single `analyze` call.

**Section sources**
- [base_strategy.py:32-50](file://strategies/base_strategy.py#L32-L50)
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [all_strategies.py:18-105](file://strategies/all_strategies.py#L18-L105)

### Testing Strategies and Integration
- Unit test each strategy’s `analyze` method with synthetic OHLC arrays covering edge cases (missing timeframe, short history, zero ATR, invalid prices).
- Integrate with `IntelligenceCore.analyze_symbol` to verify multi-timeframe behavior and error handling.
- Validate backtest integration by running `HistoricalBacktester.run_backtest` with minimal configurations and checking metrics.
- Validate paper-trading integration by submitting signals through `Simulator.execute_signal` and asserting risk validations.

```mermaid
sequenceDiagram
participant Test as "Test Suite"
participant Strat as "Custom Strategy"
participant Intel as "IntelligenceCore"
participant BT as "HistoricalBacktester"
participant Sim as "Paper Simulator"
Test->>Strat : analyze(synthetic OHLC)
Strat-->>Test : Signal or None
Test->>Intel : analyze_symbol(symbol, market)
Intel-->>Test : Signals list
Test->>BT : run_backtest(config)
BT-->>Test : BacktestResult
Test->>Sim : execute_signal(signal)
Sim-->>Test : position_id or None
```

**Diagram sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [backtest_engine.py:163-233](file://learning/backtest_engine.py#L163-L233)
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)

**Section sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [backtest_engine.py:163-233](file://learning/backtest_engine.py#L163-L233)
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)

## Dependency Analysis
Strategies depend on shared analyzers and integrate with the pipeline through standardized signals. The intelligence core coordinates strategy execution and enrichment; the backtester and simulator provide evaluation and execution contexts.

```mermaid
graph TB
Base["BaseStrategy"] --> Mom["MomentumStrategy"]
Base --> Brk["BreakoutStrategy"]
Base --> Trd["TrendFollowingStrategy"]
Base --> MRV["MeanReversionStrategy"]
Base --> Rev["ReversalStrategy"]
Mom --> MA["MomentumAnalyzer"]
Mom --> VA["VolatilityAnalyzer"]
Brk --> VLA["VolumeAnalyzer"]
Trd --> MA
Trd --> VA
MRV --> MA
MRV --> VA
Rev --> MA
IC["IntelligenceCore"] --> Mom
IC --> Brk
IC --> Trd
IC --> MRV
IC --> Rev
BT["HistoricalBacktester"] --> Mom
BT --> Brk
BT --> Trd
BT --> MRV
BT --> Rev
SIM["Paper Simulator"] --> IC
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [intelligence_core.py:38-52](file://intelligence/intelligence_core.py#L38-L52)
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [intelligence_core.py:38-52](file://intelligence/intelligence_core.py#L38-L52)
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)

## Performance Considerations
- Avoid recomputing indicators unnecessarily; cache intermediate results within `analyze`.
- Use NumPy vectorization for array operations.
- Limit lookback windows to what is necessary for the strategy.
- Ensure early exits for insufficient data or invalid inputs to reduce overhead.
- Monitor strategy selector weights to prevent over-concentration on a single strategy.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Missing timeframe: Ensure the strategy requests a timeframe present in `ohlc_data`.
- Insufficient bars: Increase history collection or adjust minimum bar requirements.
- Zero volatility: Skip signals when ATR is non-positive.
- Invalid prices: Validate entry, stop-loss, and take-profit values before creating signals.
- Strategy failures: Check logs for exception types and recommendations; inspect OHLC input shapes and lengths.
- Backtest data coverage: Collect historical candles covering the requested window; otherwise the backtester aborts.
- Paper trading rejections: Review risk validation messages (daily loss, position limits, exposure caps, margin/cash constraints).

**Section sources**
- [intelligence_core.py:108-117](file://intelligence/intelligence_core.py#L108-L117)
- [backtest_engine.py:235-270](file://learning/backtest_engine.py#L235-L270)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)

## Conclusion
Developing custom strategies requires adhering to the `BaseStrategy` contract, using shared analyzers for robust indicator calculations, and producing standardized signals. Register strategies in both the runtime pipeline and backtester, calibrate confidence and reasons, handle errors gracefully, and validate through backtesting and paper trading. Following these practices ensures reliable integration with the evaluation pipeline and prepares strategies for live deployment.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Quick Reference: Strategy Implementation Checklist
- Extend `BaseStrategy` and implement `analyze`.
- Validate timeframe presence and minimum bar count.
- Compute indicators via `MomentumAnalyzer`, `VolatilityAnalyzer`, `VolumeAnalyzer`.
- Determine direction, entry, stop-loss, and take-profit.
- Return a standardized signal via `_make_signal`.
- Register in `IntelligenceCore.strategies` and `HistoricalBacktester.strategies`.
- Update `StrategySelector` weights/regime preferences if needed.
- Test with synthetic OHLC, backtest with realistic costs, and validate through paper trading.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [intelligence_core.py:38-45](file://intelligence/intelligence_core.py#L38-L45)
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)
- [strategy_selector.py:9-30](file://intelligence/strategy_selector.py#L9-L30)