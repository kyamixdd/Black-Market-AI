# Momentum Strategy

<cite>
**Referenced Files in This Document**
- [momentum.py](file://strategies/momentum.py)
- [base_strategy.py](file://strategies/base_strategy.py)
- [momentum_analyzer.py](file://market/momentum_analyzer.py)
- [volatility_analyzer.py](file://market/volatility_analyzer.py)
- [strategy_evolution.py](file://learning/strategy_evolution.py)
- [test_intelligence.py](file://tests/test_intelligence.py)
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
This document explains the MomentumStrategy implementation that identifies accelerating price movements using RSI and MACD on the 15-minute timeframe. It details bullish and bearish momentum conditions, ATR-based stop-loss and dual take-profit placement, configuration parameters, integration with the evaluation framework, and risk management considerations for momentum trading.

## Project Structure
The momentum strategy is implemented as a strategy class that extends the base strategy abstraction and uses shared market analyzers for indicators and volatility:

```mermaid
graph TB
MS["MomentumStrategy<br/>strategies/momentum.py"] --> BS["BaseStrategy<br/>strategies/base_strategy.py"]
MS --> MA["MomentumAnalyzer<br/>market/momentum_analyzer.py"]
MS --> VA["VolatilityAnalyzer<br/>market/volatility_analyzer.py"]
EV["StrategyEvolutionEngine<br/>learning/strategy_evolution.py"] --> MS
TST["Test harness<br/>tests/test_intelligence.py"] --> MS
```

**Diagram sources**
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum_analyzer.py:11-58](file://market/momentum_analyzer.py#L11-L58)
- [volatility_analyzer.py:7-24](file://market/volatility_analyzer.py#L7-L24)
- [strategy_evolution.py:60-93](file://learning/strategy_evolution.py#L60-L93)
- [test_intelligence.py:30-46](file://tests/test_intelligence.py#L30-L46)

**Section sources**
- [momentum.py:1-54](file://strategies/momentum.py#L1-L54)
- [base_strategy.py:1-50](file://strategies/base_strategy.py#L1-L50)

## Core Components
- MomentumStrategy: Implements the core logic to detect momentum signals on the 15m timeframe using RSI and MACD, and calculates ATR-based risk levels.
- BaseStrategy: Provides parameter resolution via `_p`, signal construction via `_make_signal`, and common metadata such as `signal_id`, `confidence`, and `reasons`.
- MomentumAnalyzer: Computes RSI, MACD (line, signal, histogram), SMA, EMA, and ADX.
- VolatilityAnalyzer: Computes ATR and Bollinger Bands.
- StrategyEvolutionEngine: Defines tunable parameter bounds and defaults for evolution experiments, including RSI, MACD, and ATR periods.
- Test harness: Demonstrates instantiation and usage of MomentumStrategy within the evaluation framework.

Key responsibilities:
- Signal generation: Determine LONG or SHORT/SELL based on RSI thresholds and MACD histogram/sign line relationships.
- Risk management: Place stop-loss at 2x ATR from entry and set two take-profit levels at 2x and 4x ATR.
- Parameterization: Read configurable parameters through the base strategy’s parameter resolver.

**Section sources**
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum_analyzer.py:11-58](file://market/momentum_analyzer.py#L11-L58)
- [volatility_analyzer.py:7-24](file://market/volatility_analyzer.py#L7-L24)
- [strategy_evolution.py:60-93](file://learning/strategy_evolution.py#L60-L93)
- [test_intelligence.py:30-46](file://tests/test_intelligence.py#L30-L46)

## Architecture Overview
The strategy pipeline evaluates OHLC data on the 15-minute timeframe, computes RSI and MACD, checks momentum conditions, and if met, calculates ATR to derive stop-loss and take-profit levels. The resulting signal includes direction, entry, stop-loss, dual take-profits, confidence derived from raw score, and reasons.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Strat as "MomentumStrategy.analyze"
participant Analyzer as "MomentumAnalyzer"
participant Vol as "VolatilityAnalyzer"
participant Base as "BaseStrategy._make_signal"
Caller->>Strat : analyze(symbol, market, ohlc_data)
Strat->>Strat : select timeframe "15m"
Strat->>Analyzer : rsi(closes, rsi_period)
Strat->>Analyzer : macd(closes, fast, slow, signal)
alt Bullish conditions
Strat->>Vol : atr(high, low, closes, atr_period)
Vol-->>Strat : atr_value
Strat->>Base : _make_signal("LONG", entry, sl=entry-2*ATR, tp=[entry+2*ATR, entry+4*ATR], score=RSI)
Base-->>Strat : signal
Strat-->>Caller : signal
else Bearish conditions
Strat->>Vol : atr(high, low, closes, atr_period)
Vol-->>Strat : atr_value
Strat->>Base : _make_signal("SHORT"/"SELL", entry, sl=entry+2*ATR, tp=[entry-2*ATR, entry-4*ATR], score=100-RSI)
Base-->>Strat : signal
Strat-->>Caller : signal
else No condition
Strat-->>Caller : None
end
```

**Diagram sources**
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)
- [momentum_analyzer.py:12-58](file://market/momentum_analyzer.py#L12-L58)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)
- [base_strategy.py:32-50](file://strategies/base_strategy.py#L32-L50)

## Detailed Component Analysis

### MomentumStrategy Logic
- Timeframe focus: Uses the 15-minute timeframe; returns None if unavailable or if fewer than 30 closing prices are present.
- Indicators:
  - RSI computed via MomentumAnalyzer.rsi with period from parameter `rsi_period` (default 14).
  - MACD computed via MomentumAnalyzer.macd with fast/slow/signal from parameters `macd_fast` (default 12), `macd_slow` (default 26), `macd_signal` (default 9).
- Bullish momentum conditions:
  - RSI > 55
  - MACD histogram positive
  - MACD line above signal line
  - Entry = latest close
  - Stop-loss = entry - 2 × ATR
  - Take-profit = [entry + 2 × ATR, entry + 4 × ATR]
  - Raw score = RSI
- Bearish momentum conditions:
  - RSI < 45
  - MACD histogram negative
  - MACD line below signal line
  - Entry = latest close
  - Stop-loss = entry + 2 × ATR
  - Take-profit = [entry - 2 × ATR, entry - 4 × ATR]
  - Direction = "SHORT" for futures markets, otherwise "SELL"
  - Raw score = 100 - RSI
- Risk guard: If ATR ≤ 0, the function returns None to avoid invalid risk levels.

```mermaid
flowchart TD
Start(["analyze()"]) --> TFCheck["Check '15m' timeframe exists"]
TFCheck --> |Missing| ReturnNone1["Return None"]
TFCheck --> DataLen["Check len(closes) >= 30"]
DataLen --> |Too short| ReturnNone2["Return None"]
DataLen --> ComputeIndicators["Compute RSI and MACD"]
ComputeIndicators --> BullCheck{"Bullish conditions?<br/>RSI > 55 AND hist > 0 AND macd > signal"}
BullCheck --> |Yes| CalcLong["Entry = close[-1]<br/>ATR = VolatilityAnalyzer.atr(...)"]
CalcLong --> ATRValid{"ATR > 0?"}
ATRValid --> |No| ReturnNone3["Return None"]
ATRValid --> SetLongSLTP["SL = entry - 2*ATR<br/>TP = [entry + 2*ATR, entry + 4*ATR]"]
SetLongSLTP --> MakeSignalLong["_make_signal('LONG', score=RSI)"]
MakeSignalLong --> ReturnSignal1["Return signal"]
BullCheck --> |No| BearCheck{"Bearish conditions?<br/>RSI < 45 AND hist < 0 AND macd < signal"}
BearCheck --> |Yes| CalcShort["Entry = close[-1]<br/>ATR = VolatilityAnalyzer.atr(...)"]
CalcShort --> ATRValid2{"ATR > 0?"}
ATRValid2 --> |No| ReturnNone4["Return None"]
ATRValid2 --> SetShortSLTP["SL = entry + 2*ATR<br/>TP = [entry - 2*ATR, entry - 4*ATR]"]
SetShortSLTP --> MakeSignalShort["_make_signal('SHORT'/'SELL', score=100-RSI)"]
MakeSignalShort --> ReturnSignal2["Return signal"]
BearCheck --> |No| ReturnNone5["Return None"]
```

**Diagram sources**
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)

**Section sources**
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)

### Indicator Calculations

#### RSI
- Implementation uses smoothed averages of gains and losses over the specified period.
- Returns neutral value when insufficient data or zero gain/loss cases occur.

#### MACD
- Computes exponential moving averages for fast and slow periods, subtracts them to get the MACD line, then smooths the MACD line to obtain the signal line.
- Histogram equals MACD line minus signal line.

#### ATR
- Computes True Range across recent bars and smooths it over the ATR period.
- Returns zero if insufficient data.

```mermaid
classDiagram
class MomentumAnalyzer {
+rsi(closes, period) float
+macd(closes, fast, slow, signal) dict
+sma(closes, period) float
+ema(closes, period) float
+adx(highs, lows, closes, period) dict
}
class VolatilityAnalyzer {
+atr(highs, lows, closes, period) float
+bollinger_bands(closes, period, std_devs) dict
}
class MomentumStrategy {
+analyze(symbol, market, ohlc_data) dict|None
}
MomentumStrategy --> MomentumAnalyzer : "uses"
MomentumStrategy --> VolatilityAnalyzer : "uses"
```

**Diagram sources**
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)

**Section sources**
- [momentum_analyzer.py:11-58](file://market/momentum_analyzer.py#L11-L58)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)

### Position Sizing and Risk Management
- Stop-loss distance: 2 × ATR from entry.
- Dual take-profit levels:
  - TP1 at 2 × ATR from entry.
  - TP2 at 4 × ATR from entry.
- Confidence calculation:
  - For LONG: raw_score = RSI → confidence = clamp(raw_score / 100, 0, 1).
  - For SHORT/SELL: raw_score = 100 - RSI → confidence = clamp(raw_score / 100, 0, 1).
- Market-specific direction:
  - Futures markets use "SHORT".
  - Spot markets use "SELL".

```mermaid
flowchart TD
Entry["Entry price"] --> SLCalc["Stop-loss = Entry ± 2*ATR"]
Entry --> TP1Calc["Take-profit 1 = Entry ± 2*ATR"]
Entry --> TP2Calc["Take-profit 2 = Entry ± 4*ATR"]
SLCalc --> RiskProfile["Risk profile defined by ATR multiples"]
TP1Calc --> RewardProfile["Reward profile with tiered exits"]
TP2Calc --> RewardProfile
```

**Diagram sources**
- [momentum.py:34-53](file://strategies/momentum.py#L34-L53)
- [base_strategy.py:32-50](file://strategies/base_strategy.py#L32-L50)

**Section sources**
- [momentum.py:34-53](file://strategies/momentum.py#L34-L53)
- [base_strategy.py:32-50](file://strategies/base_strategy.py#L32-L50)

### Configuration Parameters
- rsi_period: Default 14. Controls RSI smoothing window.
- macd_fast: Default 12. Fast EMA period for MACD.
- macd_slow: Default 26. Slow EMA period for MACD.
- macd_signal: Default 9. Signal line smoothing period.
- atr_period: Default 14. ATR smoothing window.

These parameters are read via the base strategy’s parameter resolver and can be overridden by the evolution engine during experiments.

**Section sources**
- [momentum.py:26-32](file://strategies/momentum.py#L26-L32)
- [momentum.py:36-50](file://strategies/momentum.py#L36-L50)
- [strategy_evolution.py:60-93](file://learning/strategy_evolution.py#L60-L93)

### Integration with Evaluation Framework
- Instantiation: Create a MomentumStrategy instance and call analyze with symbol, market, and OHLC data keyed by timeframe.
- Test example: The test harness constructs candle data across timeframes, builds an OHLC dictionary for 15m and 1h, and validates returned signal structure when a signal is produced.

Example usage pattern:
- Instantiate strategy.
- Prepare OHLC data for required timeframes.
- Call analyze and check for non-None signal.
- Validate fields like strategy name, direction, entry, stop_loss, and take_profit.

**Section sources**
- [test_intelligence.py:30-46](file://tests/test_intelligence.py#L30-L46)

## Dependency Analysis
The momentum strategy depends on:
- BaseStrategy for parameter resolution and signal construction.
- MomentumAnalyzer for RSI and MACD computation.
- VolatilityAnalyzer for ATR computation.
- StrategyEvolutionEngine defines the evolutionary search space for key parameters.

```mermaid
graph LR
MS["MomentumStrategy"] --> BS["BaseStrategy"]
MS --> MA["MomentumAnalyzer"]
MS --> VA["VolatilityAnalyzer"]
EV["StrategyEvolutionEngine"] --> MS
```

**Diagram sources**
- [momentum.py:8-10](file://strategies/momentum.py#L8-L10)
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum_analyzer.py:11-58](file://market/momentum_analyzer.py#L11-L58)
- [volatility_analyzer.py:7-24](file://market/volatility_analyzer.py#L7-L24)
- [strategy_evolution.py:60-93](file://learning/strategy_evolution.py#L60-L93)

**Section sources**
- [momentum.py:8-10](file://strategies/momentum.py#L8-L10)
- [strategy_evolution.py:60-93](file://learning/strategy_evolution.py#L60-L93)

## Performance Considerations
- Indicator computation complexity:
  - RSI: O(n) where n is the number of closes used for smoothing.
  - MACD: O(n) for EMA calculations and subsequent smoothing.
  - ATR: O(n) for True Range accumulation and smoothing.
- Data requirements:
  - Minimum 30 closes for analysis.
  - RSI requires at least period + 1 closes.
  - MACD requires at least slow + signal closes.
- Vectorization:
  - Numpy operations are used for diff and mean computations, improving performance compared to pure Python loops.
- Practical tips:
  - Ensure sufficient historical data to stabilize indicators.
  - Avoid running on extremely noisy or illiquid instruments without additional filters.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- No signal returned:
  - Check that the 15m timeframe is present in OHLC data.
  - Verify there are at least 30 closing prices.
  - Confirm RSI and MACD conditions are met.
- Invalid risk levels:
  - ATR must be positive; if ATR ≤ 0, the strategy returns None.
- Parameter overrides not applied:
  - Ensure parameters are provided via the base strategy’s parameter resolver or evolution experiment configuration.
- Market direction mismatch:
  - In spot markets, bearish signals use "SELL"; in futures markets, they use "SHORT".

**Section sources**
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)
- [base_strategy.py:20-23](file://strategies/base_strategy.py#L20-L23)

## Conclusion
The MomentumStrategy implements a clear, parameterized approach to capturing accelerating price movements on the 15-minute timeframe. It combines RSI thresholds with MACD histogram and line relationships to generate directional signals, and applies ATR-based stop-loss and dual take-profit levels for disciplined risk management. The strategy integrates seamlessly with the evaluation framework and supports parameter tuning through the evolution engine.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Configuration Reference
- rsi_period: Default 14.
- macd_fast: Default 12.
- macd_slow: Default 26.
- macd_signal: Default 9.
- atr_period: Default 14.

**Section sources**
- [momentum.py:26-32](file://strategies/momentum.py#L26-L32)
- [momentum.py:36-50](file://strategies/momentum.py#L36-L50)
- [strategy_evolution.py:60-93](file://learning/strategy_evolution.py#L60-L93)

### Typical Holding Periods and Market Conditions
- Momentum strategies generally perform best in trending markets with sustained directional moves.
- On the 15-minute timeframe, typical holding periods range from intraday to several hours, depending on volatility and whether TP1 or TP2 is hit first.
- Risk management should account for gaps and slippage, especially around high-impact news events.

[No sources needed since this section provides general guidance]