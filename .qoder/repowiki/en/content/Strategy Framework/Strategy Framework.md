# Strategy Framework

<cite>
**Referenced Files in This Document**
- [base_strategy.py](file://strategies/base_strategy.py)
- [momentum.py](file://strategies/momentum.py)
- [breakout.py](file://strategies/breakout.py)
- [all_strategies.py](file://strategies/all_strategies.py)
- [backtest_engine.py](file://learning/backtest_engine.py)
- [strategy_comparison.py](file://learning/strategy_comparison.py)
- [learning.py](file://src_tauri/backend/api/routes/learning.py)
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
This document explains the strategy framework used to develop, evaluate, and compare trading strategies. It covers:
- The base strategy abstraction that defines the common interface, lifecycle expectations, and configuration pattern.
- Built-in strategy implementations, including momentum and breakout.
- Additional built-in strategies for trend following, mean reversion, and reversal.
- How strategies are integrated with backtesting, parameter optimization, performance measurement, and live trading readiness checks.
- Guidelines for implementing custom strategies and integrating them with the evaluation framework.

The framework is designed so that each strategy receives OHLC data across timeframes, returns structured signals, and participates in a consistent simulation pipeline that enforces realistic costs, risk limits, and leakage-free evaluation.

## Project Structure
The strategy-related code lives primarily under `strategies`, while evaluation and comparison logic live under `learning`. The backend API exposes endpoints that drive strategy lab runs and comparisons.

```mermaid
graph TB
Base["BaseStrategy<br/>Common interface"] --> Momentum["MomentumStrategy"]
Base --> Breakout["BreakoutStrategy"]
Base --> Trend["TrendFollowingStrategy"]
Base --> MeanRev["MeanReversionStrategy"]
Base --> Reversal["ReversalStrategy"]
Backtester["HistoricalBacktester"] --> Momentum
Backtester --> Breakout
Backtester --> Trend
Backtester --> MeanRev
Backtester --> Reversal
Comparison["compare_strategies"] --> Models["Rule-based and ML baselines"]
API["Learning API routes"] --> Lab["Strategy Lab runner"]
API --> Comparison
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [backtest_engine.py:113-138](file://learning/backtest_engine.py#L113-L138)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [learning.py:172-216](file://src_tauri/backend/api/routes/learning.py#L172-L216)

**Section sources**
- [base_strategy.py:1-50](file://strategies/base_strategy.py#L1-L50)
- [momentum.py:1-54](file://strategies/momentum.py#L1-L54)
- [breakout.py:1-55](file://strategies/breakout.py#L1-L55)
- [all_strategies.py:1-105](file://strategies/all_strategies.py#L1-L105)
- [backtest_engine.py:113-138](file://learning/backtest_engine.py#L113-L138)
- [strategy_comparison.py:1-181](file://learning/strategy_comparison.py#L1-L181)
- [learning.py:172-216](file://src_tauri/backend/api/routes/learning.py#L172-L216)

## Core Components
The core components are:
- Base strategy abstraction: defines the contract all strategies must implement.
- Built-in strategies: momentum, breakout, trend following, mean reversion, and reversal.
- Backtesting engine: chronological simulation with cost modeling, risk gates, and metrics.
- Strategy comparison module: leakage-aware walk-forward comparison of rule-based and ML baselines.
- Learning API: user-facing entry points for running strategy labs and comparisons.

Key responsibilities:
- Strategies compute signals from OHLC data and return standardized signal dictionaries.
- The backtester iterates chronologically, generates signals, applies risk and sizing rules, manages exits, and computes performance metrics.
- The comparison module evaluates multiple strategies on identical historical windows using expanding folds and fee-adjusted net returns.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [backtest_engine.py:113-233](file://learning/backtest_engine.py#L113-L233)
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)
- [learning.py:264-354](file://src_tauri/backend/api/routes/learning.py#L264-L354)

## Architecture Overview
The strategy architecture separates strategy logic from evaluation and execution concerns:

- Base class: All strategies inherit from a common abstract base that provides parameter resolution helpers and a standardized signal factory.
- Strategy implementations: Each strategy encapsulates its own signal generation, position sizing inputs, and exit conditions.
- Evaluation layer: The backtester orchestrates data loading, regime detection, signal generation, trade execution, exit management, and metric computation.
- Comparison layer: A separate module compares strategies using walk-forward validation and fee-adjusted net returns.
- API layer: Routes expose strategy lab runs and comparisons to clients.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "Learning API"
participant Lab as "Strategy Lab Runner"
participant Backtester as "HistoricalBacktester"
participant Strategy as "Strategy.analyze()"
participant Metrics as "Metrics & Reports"
Client->>API : POST /learning/strategy-lab
API->>Lab : Validate payload and fetch candles
Lab->>Backtester : Run simulation with config
loop For each bar
Backtester->>Strategy : analyze(symbol, market, ohlc_data)
Strategy-->>Backtester : Signal or None
Backtester->>Backtester : Risk check, sizing, exit management
end
Backtester->>Metrics : Compute equity curve, drawdown, Sharpe, attribution
Metrics-->>API : Report with trades and metrics
API-->>Client : Result + report_id
```

**Diagram sources**
- [learning.py:264-354](file://src_tauri/backend/api/routes/learning.py#L264-L354)
- [backtest_engine.py:271-356](file://learning/backtest_engine.py#L271-L356)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)
- [backtest_engine.py:509-592](file://learning/backtest_engine.py#L509-L592)

## Detailed Component Analysis

### Base Strategy Abstraction
The base strategy defines:
- A constructor accepting a strategy name.
- An experiment-level parameter dictionary used by controlled evolution to override defaults without changing shipped behavior.
- A helper method to read tunable parameters with safe fallbacks.
- An abstract `analyze` method that every strategy must implement.
- A signal factory that produces standardized signal dictionaries containing identifiers, symbol, market, direction, timeframe, entry, stop loss, take profit levels, raw score, confidence, reasons, and timestamp.

Design notes:
- Parameters are resolved via `_p(key, default)` so strategies can be tuned through flat keys like `"rsi_period"` or `"atr_period"`.
- Signals include normalized confidence between 0 and 1 derived from raw scores.
- The base class does not manage state beyond parameters; it keeps strategies lightweight and testable.

```mermaid
classDiagram
class BaseStrategy {
+string name
+dict params
+_p(key, default) Any
+analyze(symbol, market, ohlc_data) dict|None
+_make_signal(...) dict
}
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)

### Momentum Strategy
The momentum strategy identifies accelerating price movement using RSI and MACD on a primary timeframe. It:
- Requires at least 30 closing bars.
- Computes RSI and MACD using analyzer utilities.
- Generates LONG signals when RSI is above a bullish threshold, MACD histogram is positive, and MACD line is above signal line.
- Generates SHORT or SELL signals when RSI is below a bearish threshold, MACD histogram is negative, and MACD line is below signal line.
- Uses ATR to set stop loss and tiered take-profit levels.
- Returns standardized signals with reasons describing the detected momentum condition.

Signal generation flow:
```mermaid
flowchart TD
Start(["Analyze Entry"]) --> CheckTF["Check 15m OHLC availability"]
CheckTF --> EnoughBars{"At least 30 closes?"}
EnoughBars --> |No| ReturnNone["Return None"]
EnoughBars --> |Yes| ComputeIndicators["Compute RSI and MACD"]
ComputeIndicators --> Bullish{"Bullish momentum?"}
Bullish --> |Yes| LongSetup["Entry = latest close<br/>SL = entry - 2*ATR<br/>TP = entry + 2*ATR, entry + 4*ATR"]
LongSetup --> ReturnLong["Return LONG signal"]
Bullish --> |No| Bearish{"Bearish momentum?"}
Bearish --> |Yes| ShortSetup["Entry = latest close<br/>SL = entry + 2*ATR<br/>TP = entry - 2*ATR, entry - 4*ATR"]
ShortSetup --> ReturnShort["Return SHORT/SELL signal"]
Bearish --> |No| ReturnNone
```

**Diagram sources**
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)

Position sizing and exit conditions:
- Position sizing is handled by the backtester based on risk per trade and stop distance.
- Exit conditions are enforced by checking intrabar high/low against stop loss and take profit levels.

**Section sources**
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [backtest_engine.py:448-507](file://learning/backtest_engine.py#L448-L507)
- [backtest_engine.py:509-548](file://learning/backtest_engine.py#L509-L548)

### Breakout Strategy
The breakout strategy detects price escaping consolidation by comparing the latest close to recent highs and lows within a lookback window. It:
- Requires at least 30 closing bars.
- Identifies resistance as the maximum recent high and support as the minimum recent low.
- Checks volume expansion to confirm breakout validity.
- Generates LONG signals when price breaks above resistance with volume confirmation.
- Generates SHORT or SELL signals when price breaks below support with volume confirmation.
- Uses ATR to set stop loss and tiered take-profit levels.

Breakout detection flow:
```mermaid
flowchart TD
Start(["Analyze Entry"]) --> CheckTF["Check 15m OHLC availability"]
CheckTF --> EnoughBars{"At least 30 closes?"}
EnoughBars --> |No| ReturnNone["Return None"]
EnoughBars --> |Yes| ComputeLevels["Compute recent high (resistance) and low (support)"]
ComputeLevels --> VolumeCheck["Check volume expansion"]
VolumeCheck --> BullBreak{"Price > resistance AND volume expanded?"}
BullBreak --> |Yes| LongSetup["Entry = latest close<br/>SL = resistance - ATR<br/>TP = latest + 2.5*ATR, latest + 5*ATR"]
LongSetup --> ReturnLong["Return LONG signal"]
BullBreak --> |No| BearBreak{"Price < support AND volume expanded?"}
BearBreak --> |Yes| ShortSetup["Entry = latest close<br/>SL = support + ATR<br/>TP = latest - 2.5*ATR, latest - 5*ATR"]
ShortSetup --> ReturnShort["Return SHORT/SELL signal"]
BearBreak --> |No| ReturnNone
```

**Diagram sources**
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)

**Section sources**
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)

### Additional Built-in Strategies
The repository also includes:
- Trend following: uses moving average alignment to detect uptrends and downtrends.
- Mean reversion: uses Bollinger Bands and RSI extremes to identify potential reversals.
- Reversal: uses extreme RSI thresholds to generate reversal signals.

These strategies follow the same contract: they receive OHLC data, compute indicators, and return standardized signals with entry, stop loss, and take profit levels.

**Section sources**
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)

### Strategy Registry and Automatic Discovery
There is no explicit runtime registry object such as a global `STRATEGY_REGISTRY` in the analyzed files. Instead, strategies are explicitly instantiated and mapped inside the backtester and referenced by string keys in configuration and API layers:
- The backtester constructs a dictionary mapping strategy names to instances.
- The learning API restricts allowed strategy names to a fixed list.
- The desktop UI validates saved strategy definitions against an allowed list.

Implications:
- Adding a new strategy requires updating the backtester’s strategy map and any API/UI allowlists if you want it exposed through those interfaces.
- There is no automatic discovery mechanism scanning modules for subclasses; registration is manual.

```mermaid
graph LR
Keys["Strategy Keys<br/>'momentum','breakout',..."] --> Map["Backtester.strategies Dict"]
Map --> Instances["Strategy Instances"]
API["Allowed Strategy Names"] --> Keys
UI["Allowed Strategy Keys"] --> Keys
```

**Diagram sources**
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)
- [learning.py:27-29](file://src_tauri/backend/api/routes/learning.py#L27-L29)

**Section sources**
- [backtest_engine.py:131-138](file://learning/backtest_engine.py#L131-L138)
- [learning.py:27-29](file://src_tauri/backend/api/routes/learning.py#L27-L29)

### Backtesting Integration
The backtesting engine provides:
- Chronological iteration over candle data with no look-ahead.
- Signal generation per configured strategy.
- Risk gating that blocks new entries under daily loss or position limits while still managing existing positions.
- Realistic fill prices, fees, slippage, and funding costs.
- Stop-loss and take-profit checks against intrabar extremes.
- Liquidation checks for futures.
- Equity curve tracking with mark-to-market unrealized PnL.
- Comprehensive metrics including total return, win rate, profit factor, drawdown, Sharpe, Sortino, and Calmar ratios.
- Performance attribution by strategy, market, symbol, regime, and timeframe.
- Out-of-sample testing and parameter sensitivity analysis.

```mermaid
flowchart TD
Init["Initialize HistoricalBacktester"] --> LoadData["Load historical data and validate coverage"]
LoadData --> Simulate["Chronological simulation loop"]
Simulate --> Signals["Generate signals from configured strategies"]
Signals --> RiskCheck{"Risk checks pass?"}
RiskCheck --> |Yes| Execute["Execute trade with sizing, fees, slippage"]
RiskCheck --> |No| Skip["Skip new entry"]
Execute --> Manage["Manage open positions"]
Manage --> Exits{"Stop loss or take profit hit?"}
Exits --> |Yes| Close["Close trade, record PnL"]
Exits --> |No| Continue["Continue holding"]
Close --> Metrics["Compute metrics and attribution"]
Continue --> Metrics
```

**Diagram sources**
- [backtest_engine.py:163-233](file://learning/backtest_engine.py#L163-L233)
- [backtest_engine.py:271-356](file://learning/backtest_engine.py#L271-L356)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)
- [backtest_engine.py:448-592](file://learning/backtest_engine.py#L448-L592)

**Section sources**
- [backtest_engine.py:113-233](file://learning/backtest_engine.py#L113-L233)
- [backtest_engine.py:271-356](file://learning/backtest_engine.py#L271-L356)
- [backtest_engine.py:377-429](file://learning/backtest_engine.py#L377-L429)
- [backtest_engine.py:448-592](file://learning/backtest_engine.py#L448-L592)

### Parameter Optimization and Configuration
Parameter optimization is supported through:
- Experiment-level parameter overrides applied to all strategies via `set_strategy_params`.
- A parameter grid passed into the backtester to run sensitivity analysis across specified parameter values.
- Flat key normalization so dotted paths become underscore-separated keys compatible with strategy `_p` resolution.

Configuration examples:
- BacktestConfig supports initial balance, max positions, risk per trade, leverage, timeframes, symbols, markets, selected strategies, minimum confidence, regime filter, holdout period, and parameter grid.
- StrategyLabRequest allows specifying strategy parameters, sizing mode, risk per trade, fixed notional, and cost assumptions.

Optimization workflow:
```mermaid
flowchart TD
DefineGrid["Define parameter_grid"] --> ApplyOverrides["Apply overrides to strategies"]
ApplyOverrides --> RunSensitivity["Run parameter sensitivity"]
RunSensitivity --> AnalyzeResults["Analyze results by Sharpe, return, drawdown, trade count"]
```

**Diagram sources**
- [backtest_engine.py:151-161](file://learning/backtest_engine.py#L151-L161)
- [backtest_engine.py:626-670](file://learning/backtest_engine.py#L626-L670)
- [learning.py:32-51](file://src_tauri/backend/api/routes/learning.py#L32-L51)

**Section sources**
- [backtest_engine.py:151-161](file://learning/backtest_engine.py#L151-L161)
- [backtest_engine.py:626-670](file://learning/backtest_engine.py#L626-L670)
- [learning.py:32-51](file://src_tauri/backend/api/routes/learning.py#L32-L51)

### Live Trading Readiness Checks
Readiness considerations derived from the code:
- Data coverage: the backtester validates that historical candles cover the requested window; this guards against simulating on unrelated live cache data.
- Signal validation: signals must meet minimum risk-reward thresholds before being taken.
- Risk gates: daily loss limits and maximum position counts block new entries while preserving exit management.
- Cost realism: fills include slippage and spread; futures include funding and liquidation checks.
- API validation: strategy lab requests enforce allowed symbols, markets, timeframes, and strategy names.

These checks help ensure that strategies behave predictably during backtesting and provide a baseline for live trading readiness.

**Section sources**
- [backtest_engine.py:235-269](file://learning/backtest_engine.py#L235-L269)
- [backtest_engine.py:431-446](file://learning/backtest_engine.py#L431-L446)
- [backtest_engine.py:509-548](file://learning/backtest_engine.py#L509-L548)
- [learning.py:32-51](file://src_tauri/backend/api/routes/learning.py#L32-L51)

### Strategy Comparison Methodologies
The comparison module evaluates:
- Buy-and-hold baseline.
- Rule-based crossover strategy.
- Random Forest classifier.
- XGBoost classifier.
- Hybrid ML strategy combining model probabilities with a rule filter.

It uses:
- Expanding chronological folds to prevent leakage.
- Calibration slices to select confidence thresholds independently of test blocks.
- Fee-adjusted net returns for fair comparison.
- Metrics including total return, drawdown, Sharpe ratio, win rate, profit factor, and trade count.

```mermaid
sequenceDiagram
participant Input as "Candle Series"
participant Compare as "compare_strategies"
participant Models as "RF/XGBoost/Hybrid"
participant Metrics as "Evaluation Metrics"
Input->>Compare : Normalize and split into train/test blocks
Compare->>Models : Fit models on expanding windows
Models-->>Compare : Predictions and probabilities
Compare->>Metrics : Compute fee-adjusted net returns and metrics
Metrics-->>Compare : Results per strategy
Compare-->>Input : Comparison report
```

**Diagram sources**
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)

**Section sources**
- [strategy_comparison.py:22-181](file://learning/strategy_comparison.py#L22-L181)

## Dependency Analysis
Strategies depend on market analyzers for technical indicators:
- MomentumAnalyzer provides RSI and MACD.
- VolatilityAnalyzer provides ATR and Bollinger Bands.
- VolumeAnalyzer provides volume expansion checks.

The backtester depends on:
- CandleManager for OHLC data.
- RegimeDetector for market regime classification.
- FeeCalculator, FundingCalculator, and LiquidationEngine for realistic costs and risk events.
- WalkForwardValidator for validation splits.

```mermaid
graph TB
Momentum["MomentumStrategy"] --> MA["MomentumAnalyzer"]
Momentum --> VA["VolatilityAnalyzer"]
Breakout["BreakoutStrategy"] --> VA
Breakout --> VOA["VolumeAnalyzer"]
Trend["TrendFollowingStrategy"] --> MA
Trend --> VA
MeanRev["MeanReversionStrategy"] --> VA
MeanRev --> MA
Reversal["ReversalStrategy"] --> MA
Backtester["HistoricalBacktester"] --> Candles["CandleManager"]
Backtester --> Regime["RegimeDetector"]
Backtester --> Fees["FeeCalculator"]
Backtester --> Funding["FundingCalculator"]
Backtester --> Liquid["LiquidationEngine"]
```

**Diagram sources**
- [momentum.py:8-10](file://strategies/momentum.py#L8-L10)
- [breakout.py:8-10](file://strategies/breakout.py#L8-L10)
- [all_strategies.py:8-10](file://strategies/all_strategies.py#L8-L10)
- [backtest_engine.py:21-37](file://learning/backtest_engine.py#L21-L37)

**Section sources**
- [momentum.py:8-10](file://strategies/momentum.py#L8-L10)
- [breakout.py:8-10](file://strategies/breakout.py#L8-L10)
- [all_strategies.py:8-10](file://strategies/all_strategies.py#L8-L10)
- [backtest_engine.py:21-37](file://learning/backtest_engine.py#L21-L37)

## Performance Considerations
- Use appropriate lookback windows to avoid insufficient data errors.
- Prefer volatility-based stops and targets for robustness across assets.
- Filter signals by minimum confidence and risk-reward thresholds.
- Limit the number of concurrent positions and daily losses to control drawdown.
- Use out-of-sample testing and parameter sensitivity analysis to reduce overfitting.
- Account for fees, slippage, and funding in performance expectations.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- No signals generated: verify sufficient historical data and correct timeframe availability.
- Insufficient data errors: ensure candle series cover the requested window and meet minimum length requirements.
- Unsupported strategy: confirm the strategy name is included in the backtester’s strategy map and API allowlist.
- Invalid configuration: validate symbol format, market type, timeframe pattern, and numeric bounds.
- Poor risk-adjusted returns: review signal thresholds, stop-loss placement, and parameter sensitivity results.

**Section sources**
- [backtest_engine.py:235-269](file://learning/backtest_engine.py#L235-L269)
- [learning.py:275-297](file://src_tauri/backend/api/routes/learning.py#L275-L297)

## Conclusion
The strategy framework provides a clean abstraction for trading strategies, consistent signal contracts, and a rigorous evaluation pipeline. Built-in strategies demonstrate practical signal generation, position sizing inputs, and exit conditions. The backtester enforces realistic costs and risk controls, while the comparison module offers leakage-aware evaluation across rule-based and ML baselines. To extend the framework, implement the base strategy contract, integrate with the backtester’s strategy map, and use parameter sensitivity and out-of-sample testing to validate robustness.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Guidelines for Developing Custom Strategies
- Inherit from the base strategy class and implement the `analyze` method.
- Accept `symbol`, `market`, and `ohlc_data` arguments; return a standardized signal or `None`.
- Use `_p(key, default)` to access tunable parameters safely.
- Generate entry, stop loss, and take profit levels using volatility or price structure.
- Provide meaningful reasons for the signal to aid diagnostics.
- Test with the backtester using representative symbols, markets, and timeframes.
- Validate with parameter sensitivity and out-of-sample testing.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [backtest_engine.py:151-161](file://learning/backtest_engine.py#L151-L161)