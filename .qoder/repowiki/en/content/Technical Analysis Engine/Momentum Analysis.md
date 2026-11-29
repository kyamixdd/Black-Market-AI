# Momentum Analysis

<cite>
**Referenced Files in This Document**
- [momentum_analyzer.py](file://market/momentum_analyzer.py)
- [trend_analyzer.py](file://market/trend_analyzer.py)
- [momentum_strategy.py](file://strategies/momentum.py)
- [all_strategies.py](file://strategies/all_strategies.py)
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
This document explains the momentum analysis component used by the system to detect overbought and oversold conditions, measure trend strength, and generate actionable signals. It focuses on three core indicators:

- RSI (Relative Strength Index): measures momentum using smoothed gains and losses.
- MACD (Moving Average Convergence Divergence): uses exponential moving averages to derive a signal line and histogram for crossover interpretation.
- ADX (Average Directional Index): quantifies trend strength with directional indicators (+DI and -DI).

The documentation includes mathematical formulations, parameter tuning guidance, practical interpretation examples, edge-case handling, data validation rules, and performance considerations for real-time processing.

## Project Structure
The momentum logic is implemented in a dedicated analyzer module and consumed by higher-level trend analysis and strategy modules.

```mermaid
graph TB
MA["MomentumAnalyzer<br/>RSI / MACD / ADX"] --> TA["TrendAnalyzer<br/>Multi-timeframe aggregation"]
MA --> MS["MomentumStrategy<br/>Signal generation"]
AS["AllStrategies<br/>Reversal / Mean-reversion usage"] --> MA
TA --> |uses| MA
MS --> |consumes| MA
```

**Diagram sources**
- [momentum_analyzer.py:11-118](file://market/momentum_analyzer.py#L11-L118)
- [trend_analyzer.py:44-53](file://market/trend_analyzer.py#L44-L53)
- [momentum_strategy.py:26-32](file://strategies/momentum.py#L26-L32)
- [all_strategies.py:91-104](file://strategies/all_strategies.py#L91-L104)

**Section sources**
- [momentum_analyzer.py:1-118](file://market/momentum_analyzer.py#L1-L118)
- [trend_analyzer.py:1-166](file://market/trend_analyzer.py#L1-L166)
- [momentum_strategy.py:1-54](file://strategies/momentum.py#L1-L54)
- [all_strategies.py:65-105](file://strategies/all_strategies.py#L65-L105)

## Core Components
- MomentumAnalyzer: Pure numeric functions for RSI, MACD, SMA, EMA, and ADX.
- TrendAnalyzer: Aggregates indicators across multiple timeframes and computes alignment and trend strength.
- MomentumStrategy: Uses RSI and MACD to produce trading signals with volatility-based stops and targets.
- AllStrategies: Demonstrates additional RSI thresholds for mean-reversion and reversal strategies.

Key responsibilities:
- Compute robust indicator values from OHLC arrays.
- Validate inputs and handle insufficient or invalid data gracefully.
- Provide normalized outputs suitable for downstream decision logic.

**Section sources**
- [momentum_analyzer.py:11-118](file://market/momentum_analyzer.py#L11-L118)
- [trend_analyzer.py:14-89](file://market/trend_analyzer.py#L14-L89)
- [momentum_strategy.py:13-54](file://strategies/momentum.py#L13-L54)
- [all_strategies.py:65-105](file://strategies/all_strategies.py#L65-L105)

## Architecture Overview
The momentum pipeline integrates into multi-timeframe analysis and strategy execution.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant TA as "TrendAnalyzer"
participant MA as "MomentumAnalyzer"
participant MS as "MomentumStrategy"
Caller->>TA : analyze(market, symbol)
TA->>MA : rsi(closes)
TA->>MA : macd(closes)
TA->>MA : adx(highs, lows, closes)
TA-->>Caller : aggregated results
Caller->>MS : analyze(symbol, market, ohlc_data)
MS->>MA : rsi(closes, period)
MS->>MA : macd(closes, fast, slow, signal)
MS-->>Caller : signal or None
```

**Diagram sources**
- [trend_analyzer.py:44-53](file://market/trend_analyzer.py#L44-L53)
- [momentum_strategy.py:26-32](file://strategies/momentum.py#L26-L32)
- [momentum_analyzer.py:13-58](file://market/momentum_analyzer.py#L13-L58)
- [momentum_analyzer.py:78-118](file://market/momentum_analyzer.py#L78-L118)

## Detailed Component Analysis

### RSI (Relative Strength Index)
Purpose:
- Measure momentum by comparing smoothed average gains to smoothed average losses.
- Identify overbought and oversold conditions through thresholding.

Algorithm summary:
- Compute price differences.
- Separate positive changes (gains) and negative changes (losses).
- Initialize average gain and average loss using the first `period` observations.
- Smoothly update averages using Wilder’s smoothing rule.
- Compute RS = avg_gain / avg_loss; map to 0–100 scale.

Mathematical formulation:
- Let Δt = close[t] − close[t−1].
- Gains_t = max(Δt, 0), Losses_t = max(−Δt, 0).
- Initial averages: AvgGain_0 = mean(Gains[0..period−1]), AvgLoss_0 = mean(Losses[0..period−1]).
- Recursive smoothing: AvgGain_t = (AvgGain_{t−1} × (period − 1) + Gains_t) / period; similarly for AvgLoss_t.
- RS_t = AvgGain_t / AvgLoss_t.
- RSI_t = 100 − (100 / (1 + RS_t)).

Overbought/oversold interpretation:
- High RSI indicates strong upward momentum; low RSI indicates downward momentum.
- Strategies use thresholds such as RSI > 55 for bullish bias and RSI < 45 for bearish bias.
- Reversal strategies trigger on extreme levels (e.g., RSI < 25 or RSI > 75).

Parameter tuning guidelines:
- Default period is 14; shorter periods increase sensitivity, longer periods smooth noise but lag more.
- For ranging markets, consider longer periods to reduce false signals.
- For trending markets, shorter periods may capture early momentum shifts.

Edge cases and validation:
- If fewer than `period + 1` closes are available, returns a neutral value (50.0).
- If both average gain and average loss are zero, returns 50.0.
- If only one side is zero, RSI saturates at 100 (only gains) or 0 (only losses).

Complexity:
- Time O(n) per call; space O(n) for diff/gains/losses arrays.

Practical example:
- A rising RSI above 55 combined with positive MACD histogram supports long entries.
- A falling RSI below 45 with negative MACD histogram supports short entries.

**Section sources**
- [momentum_analyzer.py:13-31](file://market/momentum_analyzer.py#L13-L31)
- [momentum_strategy.py:26-42](file://strategies/momentum.py#L26-L42)
- [all_strategies.py:91-104](file://strategies/all_strategies.py#L91-L104)

#### RSI Flowchart
```mermaid
flowchart TD
Start(["Start"]) --> CheckLen["Check length >= period + 1"]
CheckLen --> |No| ReturnNeutral["Return 50.0"]
CheckLen --> |Yes| Diff["Compute diffs"]
Diff --> Split["Split into gains and losses"]
Split --> InitAvg["Initialize avg_gain and avg_loss over first 'period'"]
InitAvg --> Loop["Iterate remaining gains/losses<br/>Wilder smoothing"]
Loop --> ZeroCheck{"avg_gain == 0 and avg_loss == 0?"}
ZeroCheck --> |Yes| ReturnNeutral
ZeroCheck --> |No| SideZero{"Only one side zero?"}
SideZero --> |avg_loss == 0| ReturnHigh["Return 100.0"]
SideZero --> |avg_gain == 0| ReturnLow["Return 0.0"]
SideZero --> |No| RS["RS = avg_gain / avg_loss"]
RS --> RSI["RSI = 100 - 100/(1+RS)"]
RSI --> End(["End"])
```

**Diagram sources**
- [momentum_analyzer.py:13-31](file://market/momentum_analyzer.py#L13-L31)

### MACD (Moving Average Convergence Divergence)
Purpose:
- Derive trend direction and momentum via two EMAs and their difference.
- Generate a signal line and histogram to identify crossovers and divergence.

Algorithm summary:
- Compute EMA_fast and EMA_slow over closes.
- MACD line = EMA_fast − EMA_slow.
- Signal line = EMA(MACD_line, signal_period).
- Histogram = MACD_line − Signal_line.

EMA implementation details:
- Exponential smoothing factor α = 2 / (window + 1).
- First value initialized to the first observation; subsequent values updated recursively.
- The internal EMA function avoids truncated convolution effects on short histories.

Mathematical formulation:
- EMA_fast[t] = α_fast × close[t] + (1 − α_fast) × EMA_fast[t−1], α_fast = 2/(fast+1).
- EMA_slow[t] = α_slow × close[t] + (1 − α_slow) × EMA_slow[t−1], α_slow = 2/(slow+1).
- MACD[t] = EMA_fast[t] − EMA_slow[t].
- Signal[t] = α_sig × MACD[t] + (1 − α_sig) × Signal[t−1], α_sig = 2/(signal+1).
- Histogram[t] = MACD[t] − Signal[t].

Interpretation:
- Positive histogram and MACD above signal indicate bullish momentum.
- Negative histogram and MACD below signal indicate bearish momentum.
- Crossovers (MACD crossing signal) suggest potential trend changes.

Parameter tuning guidelines:
- Standard parameters: fast=12, slow=26, signal=9.
- Faster settings increase responsiveness but raise whipsaw risk.
- Slower settings reduce noise but delay signals.

Edge cases and validation:
- If fewer than slow + signal closes are available, returns zeros for all components.

Complexity:
- Time O(n) per EMA; overall O(n) for MACD.
- Space O(n) for intermediate arrays.

Practical example:
- Bullish setup: RSI > 55, MACD histogram > 0, MACD > signal.
- Bearish setup: RSI < 45, MACD histogram < 0, MACD < signal.

**Section sources**
- [momentum_analyzer.py:34-58](file://market/momentum_analyzer.py#L34-L58)
- [momentum_strategy.py:27-44](file://strategies/momentum.py#L27-L44)

#### MACD Sequence Diagram
```mermaid
sequenceDiagram
participant Caller as "Caller"
participant MA as "MomentumAnalyzer"
Caller->>MA : macd(closes, fast, slow, signal)
MA->>MA : ema(closes, fast)
MA->>MA : ema(closes, slow)
MA->>MA : macd_line = ema_fast - ema_slow
MA->>MA : sig_line = ema(macd_line, signal)
MA->>MA : hist = macd_line - sig_line
MA-->>Caller : {macd, signal, hist}
```

**Diagram sources**
- [momentum_analyzer.py:34-58](file://market/momentum_analyzer.py#L34-L58)

### ADX (Average Directional Index)
Purpose:
- Quantify trend strength independent of direction.
- Provide directional indicators (+DI, -DI) to assess dominant trend direction.

Algorithm summary:
- Compute True Range (TR), plus Directional Movement (+DM), minus Directional Movement (−DM).
- Smooth TR, +DM, −DM using Wilder’s smoothing.
- Compute +DI and −DI as percentages of smoothed TR.
- Compute DX from +DI and −DI; then smooth DX to obtain ADX.

Mathematical formulation:
- TR_t = max(High_t − Low_t, |High_t − Close_{t−1}|, |Low_t − Close_{t−1}|).
- UpMove_t = High_t − High_{t−1}, DownMove_t = Low_{t−1} − Low_t.
- +DM_t = UpMove_t if UpMove_t > DownMove_t and UpMove_t > 0 else 0.
- −DM_t = DownMove_t if DownMove_t > UpMove_t and DownMove_t > 0 else 0.
- Smoothed TR, +DM, −DM using Wilder’s smoothing over `period`.
- +DI_t = 100 × Smoothed(+DM)_t / Smoothed(TR)_t.
- −DI_t = 100 × Smoothed(−DM)_t / Smoothed(TR)_t.
- DX_t = 100 × |+DI_t − −DI_t| / (+DI_t + −DI_t).
- ADX_t = smoothed DX over `period`.

Interpretation:
- ADX > 25 suggests a strong trend; lower values imply weak or ranging conditions.
- +DI > −DI favors uptrend; −DI > +DI favors downtrend.
- Combined with RSI/MACD, ADX helps filter out low-quality signals in choppy markets.

Parameter tuning guidelines:
- Default period is 14; adjust based on asset volatility and timeframe.
- Higher periods stabilize ADX but introduce lag.

Edge cases and validation:
- Requires consistent lengths for highs, lows, closes.
- Returns zeros if inputs are insufficient or contain non-finite/negative TR values.
- Early return when not enough DX values have been computed.

Complexity:
- Time O(n); space O(n) for TR, +DM, −DM arrays.

Practical example:
- Strong uptrend: ADX > 25, +DI > −DI.
- Strong downtrend: ADX > 25, −DI > +DI.
- Weak trend: ADX < 15; avoid trend-following signals.

**Section sources**
- [momentum_analyzer.py:78-118](file://market/momentum_analyzer.py#L78-L118)
- [trend_analyzer.py:53-76](file://market/trend_analyzer.py#L53-L76)

#### ADX Flowchart
```mermaid
flowchart TD
Start(["Start"]) --> Validate["Validate inputs and lengths"]
Validate --> |Invalid| ReturnZeros["Return {adx:0, plus_di:0, minus_di:0}"]
Validate --> |Valid| ComputeDM["Compute TR, +DM, -DM"]
ComputeDM --> CheckFinite{"All finite and TR >= 0?"}
CheckFinite --> |No| ReturnZeros
CheckFinite --> |Yes| Smooth["Smooth TR, +DM, -DM over period"]
Smooth --> DI["Compute +DI and -DI"]
DI --> DX["Compute DX"]
DX --> ADX["Smooth DX to ADX"]
ADX --> End(["Return {adx, plus_di, minus_di}"])
```

**Diagram sources**
- [momentum_analyzer.py:78-118](file://market/momentum_analyzer.py#L78-L118)

### SMA and EMA Utilities
- SMA: Simple moving average over the last `period` observations.
- EMA: Exponential moving average with recursive smoothing; used internally by MACD and exposed for other analyses.

Usage:
- SMA provides baseline trend levels (e.g., 20, 50, 200).
- EMA provides responsive trend lines (e.g., 9, 21).

**Section sources**
- [momentum_analyzer.py:61-75](file://market/momentum_analyzer.py#L61-L75)
- [trend_analyzer.py:46-50](file://market/trend_analyzer.py#L46-L50)

## Dependency Analysis
The momentum analyzer is a foundational dependency for both multi-timeframe analysis and strategy modules.

```mermaid
graph LR
MA["MomentumAnalyzer"] --> TA["TrendAnalyzer"]
MA --> MS["MomentumStrategy"]
MA --> AS["AllStrategies"]
```

**Diagram sources**
- [momentum_analyzer.py:11-118](file://market/momentum_analyzer.py#L11-L118)
- [trend_analyzer.py:44-53](file://market/trend_analyzer.py#L44-L53)
- [momentum_strategy.py:26-32](file://strategies/momentum.py#L26-L32)
- [all_strategies.py:91-104](file://strategies/all_strategies.py#L91-L104)

**Section sources**
- [momentum_analyzer.py:11-118](file://market/momentum_analyzer.py#L11-L118)
- [trend_analyzer.py:44-53](file://market/trend_analyzer.py#L44-L53)
- [momentum_strategy.py:26-32](file://strategies/momentum.py#L26-L32)
- [all_strategies.py:91-104](file://strategies/all_strategies.py#L91-L104)

## Performance Considerations
- Vectorization: RSI uses NumPy vectorized operations for diff/gains/losses; loops are limited to smoothing updates.
- Memory: Intermediate arrays (diff, gains, losses, TR, DM) allocate O(n) memory; ensure adequate buffer sizes for real-time streams.
- Latency: Each indicator runs in O(n) time; batch processing across multiple timeframes can be parallelized where appropriate.
- Numerical stability: Inputs are validated for finiteness and non-negative TR; safeguards prevent NaN/Inf propagation.
- Warm-up: Indicators require sufficient history; callers should check lengths before invoking to avoid premature signals.

Recommendations:
- Pre-warm buffers with enough historical data to satisfy minimum requirements (e.g., period + 1 for RSI, slow + signal for MACD).
- Use incremental updates for live feeds to minimize recomputation.
- Monitor indicator saturation (RSI near 0 or 100) and treat as cautionary states rather than direct signals.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Insufficient data:
  - RSI returns 50.0 if too few closes are provided.
  - MACD returns zeros if history is shorter than slow + signal.
  - ADX returns zeros if inputs are inconsistent or invalid.
- Invalid data:
  - Non-finite values or negative TR cause ADX to return zeros.
- Misinterpretation:
  - RSI extremes do not guarantee reversals; combine with MACD and ADX context.
  - MACD crossovers in low ADX environments often produce false signals.

Validation checks:
- Ensure array lengths match for ADX inputs.
- Confirm that closing prices are strictly increasing/decreasing only when interpreting saturated RSI.
- Verify that EMA/SMA windows are within expected ranges.

Operational tips:
- Log indicator values and input lengths for debugging.
- Add guardrails in strategy layers to ignore signals when underlying indicators are in warm-up or saturated states.

**Section sources**
- [momentum_analyzer.py:13-31](file://market/momentum_analyzer.py#L13-L31)
- [momentum_analyzer.py:34-58](file://market/momentum_analyzer.py#L34-L58)
- [momentum_analyzer.py:78-118](file://market/momentum_analyzer.py#L78-L118)

## Conclusion
The momentum analysis component provides robust implementations of RSI, MACD, and ADX, enabling detection of overbought/oversold conditions, trend direction, and trend strength. By combining these indicators with volatility-aware strategy logic and multi-timeframe alignment, the system can filter noise and focus on high-probability setups. Proper parameter tuning, input validation, and awareness of edge cases are essential for reliable real-time operation.

[No sources needed since this section summarizes without analyzing specific files]