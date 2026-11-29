# Technical Analysis Engine

<cite>
**Referenced Files in This Document**
- [momentum_analyzer.py](file://market/momentum_analyzer.py)
- [trend_analyzer.py](file://market/trend_analyzer.py)
- [volatility_analyzer.py](file://market/volatility_analyzer.py)
- [volume_analyzer.py](file://market/volume_analyzer.py)
- [orderbook_analyzer.py](file://market/orderbook_analyzer.py)
- [regime_detector.py](file://market/regime_detector.py)
- [analytics.py](file://market/analytics.py)
- [config.py](file://config.py)
- [__init__.py](file://market/__init__.py)
- [test_market_analysis.py](file://tests/test_market_analysis.py)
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
This document explains the technical analysis engine that provides market insights and indicators for price, volume, volatility, orderbook depth, and regime classification. The engine is composed of focused analyzers:

- Momentum Analyzer: RSI, MACD, SMA/EMA, ADX to detect acceleration, velocity, and reversal signals.
- Trend Analyzer: Multi-timeframe alignment, directional bias, trend strength, and confluence across timeframes.
- Volatility Analyzer: ATR and Bollinger Bands for variability, regime detection, and risk metrics.
- Volume Analyzer: Participation, liquidity assessment, expansion detection, VWAP, and recent activity.
- OrderBook Analyzer: Depth imbalance and spread for microstructure insights.
- Regime Detector: Classifies trending, consolidating, sideways, volatile environments and volatility regimes.

The goal is to provide robust, deterministic indicators with clear mathematical foundations, parameter tuning guidelines, and interpretation frameworks suitable for both manual analysis and automated strategies.

## Project Structure
The technical analysis engine resides under the market package. It exposes core analyzers through a clean public interface and integrates with configuration and candle data sources.

```mermaid
graph TB
subgraph "Market Package"
MA["MomentumAnalyzer"]
VA["VolatilityAnalyzer"]
VOLA["VolumeAnalyzer"]
OB["OrderBookAnalyzer"]
RD["RegimeDetector"]
TA["TrendAnalyzer"]
AN["Analytics"]
end
CFG["config.py<br/>SUPPORTED_TIMEFRAMES"] --> TA
TA --> MA
TA --> VA
TA --> VOLA
TA --> RD
RD --> MA
RD --> VA
AN -.-> MA
AN -.-> VA
AN -.-> VOLA
```

**Diagram sources**
- [momentum_analyzer.py:11-118](file://market/momentum_analyzer.py#L11-L118)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [orderbook_analyzer.py:9-32](file://market/orderbook_analyzer.py#L9-L32)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [analytics.py:17-89](file://market/analytics.py#L17-L89)
- [config.py:49-51](file://config.py#L49-L51)

**Section sources**
- [__init__.py:1-18](file://market/__init__.py#L1-L18)
- [config.py:49-51](file://config.py#L49-L51)

## Core Components
- MomentumAnalyzer: Implements RSI, MACD (with EMA smoothing), SMA/EMA, and ADX with DI+ and DI-.
- VolatilityAnalyzer: Implements ATR and Bollinger Bands with bandwidth.
- VolumeAnalyzer: Implements average volume, expansion detection, trend classification, recent trade activity, and VWAP.
- OrderBookAnalyzer: Computes orderbook imbalance and spread.
- RegimeDetector: Detects market regimes using moving averages, Bollinger bandwidth, and volatility ratios.
- TrendAnalyzer: Orchestrates multi-timeframe analysis, computes trend strength, and aligns higher/lower timeframe regimes.

These components are designed to be stateless and deterministic, operating on NumPy arrays or simple Python structures.

**Section sources**
- [momentum_analyzer.py:11-118](file://market/momentum_analyzer.py#L11-L118)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [orderbook_analyzer.py:9-32](file://market/orderbook_analyzer.py#L9-L32)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)

## Architecture Overview
The engine follows a layered architecture:

- Data Layer: CandleManager provides OHLCV series per timeframe.
- Indicator Layer: Momentum, Volatility, Volume analyzers compute raw features.
- Regime Layer: RegimeDetector classifies environment conditions.
- Synthesis Layer: TrendAnalyzer aggregates results across multiple timeframes and produces alignment and summary outputs.

```mermaid
sequenceDiagram
participant Caller as "Strategy / Scanner"
participant TA as "TrendAnalyzer"
participant CM as "CandleManager"
participant MA as "MomentumAnalyzer"
participant VA as "VolatilityAnalyzer"
participant VOLA as "VolumeAnalyzer"
participant RD as "RegimeDetector"
Caller->>TA : analyze(market, symbol)
loop For each timeframe
TA->>CM : get_ohlc(market, symbol, tf, limit=200)
TA->>MA : rsi(closes), macd(closes), sma/ema, adx(highs,lows,closes)
TA->>VA : atr(highs,lows,closes), bollinger_bands(closes)
TA->>VOLA : volume_trend(volumes), volume_expansion(volumes), vwap(closes,volumes)
TA->>RD : detect(closes, highs, lows), volatility_regime(closes)
end
TA->>TA : _calc_trend_strength(...)
TA->>TA : _check_alignment(results)
TA-->>Caller : results + alignment
```

**Diagram sources**
- [trend_analyzer.py:22-89](file://market/trend_analyzer.py#L22-L89)
- [momentum_analyzer.py:13-118](file://market/momentum_analyzer.py#L13-L118)
- [volatility_analyzer.py:9-42](file://market/volatility_analyzer.py#L9-L42)
- [volume_analyzer.py:19-66](file://market/volume_analyzer.py#L19-L66)
- [regime_detector.py:12-50](file://market/regime_detector.py#L12-L50)

## Detailed Component Analysis

### Momentum Analyzer
Purpose: Measure price momentum, trend strength, and potential reversals.

Key indicators:
- RSI: Smoothed ratio of average gains to losses over a period; values near extremes suggest overbought/oversold conditions.
- MACD: Difference between fast and slow EMAs, smoothed by a signal line; histogram indicates momentum divergence.
- SMA/EMA: Simple and exponential moving averages for trend baseline and dynamic support/resistance.
- ADX/DI+: Wilder-smoothed Average Directional Index with directional indicators to quantify trend strength and direction.

Mathematical foundations:
- RSI uses smoothed averages of positive and negative changes.
- MACD uses recursive EMA smoothing to emphasize recent observations.
- ADX uses True Range and Directional Movement indices with Wilder smoothing.

Parameter tuning guidelines:
- RSI period: 14 is standard; shorter periods increase sensitivity, longer periods smooth noise.
- MACD parameters: Fast=12, Slow=26, Signal=9 are conventional; adjust to match asset volatility and timeframe.
- SMA/EMA periods: Use 9/21 for short-term dynamics and 20/50/200 for medium/long-term baselines.
- ADX period: 14 is typical; threshold >25 indicates strong trends, <15 suggests ranging markets.

Interpretation framework:
- RSI above 70: potential overbought; below 30: oversold. Divergence with price can signal reversals.
- MACD crossing signal line: momentum shift; histogram expanding/shrinking confirms strength.
- Price relative to SMAs/EMAs: alignment indicates trend direction; crossovers indicate shifts.
- ADX rising above 25: strengthening trend; DI+/DI- cross indicates direction change.

Complexity:
- RSI: O(n).
- MACD: O(n) due to recursive EMA passes.
- SMA/EMA: O(n).
- ADX: O(n) with rolling sums.

Error handling:
- Returns safe defaults when insufficient data or non-finite inputs are detected.

**Section sources**
- [momentum_analyzer.py:11-118](file://market/momentum_analyzer.py#L11-L118)

#### Momentum Analyzer Flowchart
```mermaid
flowchart TD
Start(["Input closes/highs/lows"]) --> CheckData["Check length and finiteness"]
CheckData --> |Insufficient| ReturnDefault["Return safe default"]
CheckData --> ComputeRSI["Compute RSI"]
CheckData --> ComputeMACD["Compute MACD via EMA"]
CheckData --> ComputeSMAs["Compute SMA/EMA"]
CheckData --> ComputeADX["Compute ADX/DI+/DI-"]
ComputeRSI --> Output["Output indicators"]
ComputeMACD --> Output
ComputeSMAs --> Output
ComputeADX --> Output
```

**Diagram sources**
- [momentum_analyzer.py:13-118](file://market/momentum_analyzer.py#L13-L118)

### Trend Analyzer
Purpose: Identify directional bias, trend strength, and changes across multiple timeframes; produce alignment signals.

Key behaviors:
- Iterates supported timeframes from configuration.
- Requires at least 200 candles per timeframe for full analysis.
- Computes momentum, volatility, volume, and regime indicators per timeframe.
- Calculates trend strength based on price position relative to EMAs/SMAs and ADX thresholds.
- Aligns higher and lower timeframe regimes to produce composite alignment labels.

Multi-timeframe alignment logic:
- Higher timeframes: 1h, 4h, 1d.
- Lower timeframes: 5m, 15m, 30m.
- Counts bullish/bearish regimes per group and assigns alignment states such as BULLISH_ALIGNED, BEARISH_ALIGNED, or directional biases.

Trend strength categories:
- STRONG: Clear ordering of price and moving averages with ADX above threshold.
- MODERATE: Shorter-term EMA alignment with moderate ADX.
- WEAK/NONE: Weak or absent trend structure.

Interpretation framework:
- Use alignment to filter trades: prefer entries aligned with higher timeframe regime.
- Combine trend strength with regime classification to avoid trading in consolidating environments.
- Use primary timeframe selection for concise summaries.

Complexity:
- Per timeframe: dominated by indicator computations (O(n)).
- Alignment: O(k) where k is number of timeframes.

**Section sources**
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [config.py:49-51](file://config.py#L49-L51)

#### Trend Analyzer Sequence Diagram
```mermaid
sequenceDiagram
participant Caller as "Caller"
participant TA as "TrendAnalyzer"
participant CM as "CandleManager"
participant MA as "MomentumAnalyzer"
participant VA as "VolatilityAnalyzer"
participant VOLA as "VolumeAnalyzer"
participant RD as "RegimeDetector"
Caller->>TA : analyze(market, symbol)
loop For each timeframe
TA->>CM : get_series()
alt sufficient data
TA->>CM : get_ohlc()
TA->>MA : rsi/macd/sma/ema/adx
TA->>VA : atr/bollinger_bands
TA->>VOLA : volume_trend/volume_expansion/vwap
TA->>RD : detect/volatility_regime
TA->>TA : _calc_trend_strength()
else insufficient data
TA->>TA : mark status insufficient_data/no_data
end
end
TA->>TA : _check_alignment()
TA-->>Caller : results + alignment
```

**Diagram sources**
- [trend_analyzer.py:22-89](file://market/trend_analyzer.py#L22-L89)
- [trend_analyzer.py:91-140](file://market/trend_analyzer.py#L91-L140)

### Volatility Analyzer
Purpose: Measure price variability and construct volatility-based bands for risk assessment.

Key indicators:
- ATR: Average True Range over a period; quantifies realized volatility.
- Bollinger Bands: Moving average ± k standard deviations; bandwidth measures contraction/expansion.

Mathematical foundations:
- ATR uses True Range (max of high-low, |high-prev close|, |low-prev close|) with smoothed averaging.
- Bollinger Bands use simple moving average and standard deviation; bandwidth = (upper - lower) / middle.

Parameter tuning guidelines:
- ATR period: 14 is common; adjust to timeframe and asset volatility.
- Bollinger period: 20 with 2.0 std devs is standard; reduce period for responsiveness, increase for stability.

Risk assessment metrics:
- ATR informs stop-loss placement and position sizing.
- Bandwidth contraction often precedes breakout; expansion indicates increased volatility.

Complexity:
- ATR: O(n).
- Bollinger Bands: O(n) for mean/std computation.

**Section sources**
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)

#### Volatility Analyzer Flowchart
```mermaid
flowchart TD
Start(["Input highs/lows/closes"]) --> CheckLength["Check length vs period"]
CheckLength --> |Too short| ReturnDefault["Return default or partial"]
CheckLength --> ComputeATR["Compute ATR via TR smoothing"]
CheckLength --> ComputeBB["Compute Bollinger Bands"]
ComputeATR --> Output["Return ATR"]
ComputeBB --> Output["Return BB middle/upper/lower/bandwidth"]
```

**Diagram sources**
- [volatility_analyzer.py:9-42](file://market/volatility_analyzer.py#L9-L42)

### Volume Analyzer
Purpose: Understand market participation, assess liquidity, and evaluate volume-price relationships.

Key indicators:
- Average Volume: Rolling mean over a window.
- Volume Expansion: Boolean flag if latest volume exceeds average by a threshold.
- Volume Trend: Classification into RISING/FALLING/FLAT based on half-window averages.
- Recent Trade Activity: Sum of notional traded within a time window.
- VWAP: Volume Weighted Average Price over a period.

Mathematical foundations:
- Volume trend ratio compares second-half average to first-half average.
- VWAP = sum(price * volume) / sum(volume).

Parameter tuning guidelines:
- Window sizes: 10–20 for short-term dynamics; adjust to timeframe.
- Expansion threshold: 1.5 is conservative; lower for more sensitive detection.

Interpretation framework:
- Rising volume supports trend continuation; falling volume warns of weakening trends.
- VWAP acts as dynamic fair value; price above/below VWAP reflects buyer/seller control.

Complexity:
- All operations are O(n) or O(window).

**Section sources**
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

#### Volume Analyzer Flowchart
```mermaid
flowchart TD
Start(["Input volumes/trades"]) --> CheckData["Validate length and positivity"]
CheckData --> AvgVol["Compute avg_volume"]
CheckData --> Exp["Compute volume_expansion"]
CheckData --> Trend["Compute volume_trend"]
CheckData --> Activity["Compute recent_trade_activity"]
CheckData --> VWAP["Compute vwap"]
AvgVol --> Output["Return metrics"]
Exp --> Output
Trend --> Output
Activity --> Output
VWAP --> Output
```

**Diagram sources**
- [volume_analyzer.py:19-66](file://market/volume_analyzer.py#L19-L66)

### OrderBook Analyzer
Purpose: Analyze market depth for imbalance and spread to infer microstructure pressure.

Key indicators:
- Imbalance: Normalized difference between bid and ask volumes over top levels.
- Spread: Relative spread between best ask and best bid.

Mathematical foundations:
- Imbalance = (bid_vol - ask_vol) / (bid_vol + ask_vol).
- Spread = (ask - bid) / ask.

Parameter tuning guidelines:
- Levels: 10 is typical; adjust to capture meaningful depth without noise.

Interpretation framework:
- Positive imbalance suggests buying pressure; negative suggests selling pressure.
- Narrow spread indicates liquidity; widening spread may signal stress or thin book.

Complexity:
- O(levels) per call.

**Section sources**
- [orderbook_analyzer.py:9-32](file://market/orderbook_analyzer.py#L9-L32)

#### OrderBook Analyzer Flowchart
```mermaid
flowchart TD
Start(["Input depth dict"]) --> Extract["Extract top N bids/asks"]
Extract --> CalcImb["Compute imbalance"]
Extract --> CalcSpread["Compute spread"]
CalcImb --> Output["Return imbalance"]
CalcSpread --> Output["Return spread"]
```

**Diagram sources**
- [orderbook_analyzer.py:11-32](file://market/orderbook_analyzer.py#L11-L32)

### Regime Detector
Purpose: Classify market conditions into trending, consolidating, sideways, or volatile regimes; also detect volatility expansion/contraction.

Key indicators:
- Regime Detection: Uses SMA50/SMA200 or prior SMA50 slope, plus Bollinger bandwidth thresholds.
- Volatility Regime: Compares recent volatility to prior volatility using coefficient of variation.

Mathematical foundations:
- Bandwidth thresholds: <0.01 consolidating; >0.05 volatile.
- Volatility ratio: recent CV vs prior CV with thresholds for expansion/contraction.

Parameter tuning guidelines:
- SMA windows: 50 and 200 for long-term context; adjust for shorter horizons.
- Bandwidth thresholds: Calibrate to asset volatility profile.
- Volatility window: 50 is default; tune to timeframe.

Interpretation framework:
- BULL_TREND/BEAR_TREND: Use for directional bias.
- CONSOLIDATING: Avoid trend-following; prepare for breakouts.
- VOLATILE: Increase risk controls; consider range-bound strategies.
- EXPANDING/CONTRACTING: Adjust position sizing and stop distances.

Complexity:
- O(n) for SMA and std calculations.

**Section sources**
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

#### Regime Detector Flowchart
```mermaid
flowchart TD
Start(["Input closes/highs/lows"]) --> CheckLen["Check length >= 100"]
CheckLen --> |No| Unknown["Return UNKNOWN"]
CheckLen --> ComputeSMA50["Compute SMA50"]
ComputeSMA50 --> BB["Compute Bollinger bandwidth"]
BB --> Consolidating{"Bandwidth < 0.01?"}
Consolidating --> |Yes| Consol["Return CONSOLIDATING"]
Consolidating --> |No| LongSeries{"Length >= 200?"}
LongSeries --> |Yes| Compare200["Compare price/SMA50/SMA200"]
LongSeries --> |No| ComparePrior["Compare price/SMA50/prior SMA50"]
Compare200 --> BullBear{"Bull/Bear?"}
ComparePrior --> BullBear
BullBear --> |Bull| Bull["Return BULL_TREND"]
BullBear --> |Bear| Bear["Return BEAR_TREND"]
BullBear --> |Neither| VolatileCheck{"Bandwidth > 0.05?"}
VolatileCheck --> |Yes| Vol["Return VOLATILE"]
VolatileCheck --> |No| Side["Return SIDEWAYS"]
```

**Diagram sources**
- [regime_detector.py:12-36](file://market/regime_detector.py#L12-L36)

## Dependency Analysis
The analyzers have clear dependency relationships:

- TrendAnalyzer depends on CandleManager, MomentumAnalyzer, VolatilityAnalyzer, VolumeAnalyzer, and RegimeDetector.
- RegimeDetector depends on MomentumAnalyzer and VolatilityAnalyzer.
- Config defines supported timeframes used by TrendAnalyzer.

```mermaid
graph LR
CFG["config.py"] --> TA["trend_analyzer.py"]
TA --> MA["momentum_analyzer.py"]
TA --> VA["volatility_analyzer.py"]
TA --> VOLA["volume_analyzer.py"]
TA --> RD["regime_detector.py"]
RD --> MA
RD --> VA
```

**Diagram sources**
- [trend_analyzer.py:6-11](file://market/trend_analyzer.py#L6-L11)
- [regime_detector.py:6-7](file://market/regime_detector.py#L6-L7)
- [config.py:49-51](file://config.py#L49-L51)

**Section sources**
- [trend_analyzer.py:6-11](file://market/trend_analyzer.py#L6-L11)
- [regime_detector.py:6-7](file://market/regime_detector.py#L6-L7)
- [config.py:49-51](file://config.py#L49-L51)

## Performance Considerations
- Vectorization: Most analyzers operate on NumPy arrays; ensure inputs are contiguous float arrays for optimal performance.
- Window sizes: Larger windows increase memory and CPU usage; balance responsiveness with stability.
- Multi-timeframe calls: Batch requests to CandleManager to minimize overhead; reuse computed indicators where possible.
- Fallbacks: Analyzers return safe defaults when data is insufficient; guard against NaN/Inf propagation.
- Logging: Minimal logging in analyzers; rely on upstream orchestrators for observability.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Insufficient data:
  - Symptom: Indicators return defaults or statuses like insufficient_data/no_data.
  - Resolution: Ensure at least required candles per timeframe (e.g., 200 for TrendAnalyzer); warm up historical data.

- Non-finite values:
  - Symptom: ADX or other indicators return zeros or None.
  - Resolution: Validate OHLCV inputs for NaN/Inf; sanitize exchange feeds.

- Zero or negative volumes:
  - Symptom: VWAP returns last close or volume metrics return UNKNOWN/False.
  - Resolution: Filter invalid ticks; ensure positive volumes before computing VWAP.

- Misaligned timeframes:
  - Symptom: Alignment remains NEUTRAL despite visible trends.
  - Resolution: Verify timeframe sets and regime classifications; adjust thresholds for specific assets.

- Overfitting parameters:
  - Symptom: Strategies perform well in-sample but fail live.
  - Resolution: Use walk-forward validation; calibrate periods/thresholds across regimes.

**Section sources**
- [trend_analyzer.py:22-42](file://market/trend_analyzer.py#L22-L42)
- [momentum_analyzer.py:14-31](file://market/momentum_analyzer.py#L14-L31)
- [momentum_analyzer.py:81-95](file://market/momentum_analyzer.py#L81-L95)
- [volume_analyzer.py:19-26](file://market/volume_analyzer.py#L19-L26)
- [volume_analyzer.py:57-66](file://market/volume_analyzer.py#L57-L66)

## Conclusion
The technical analysis engine provides a comprehensive suite of deterministic indicators for momentum, trend, volatility, volume, orderbook depth, and regime classification. By combining these components—especially through multi-timeframe alignment and regime-aware filtering—you can generate robust signals resilient to varying market conditions. Parameter tuning should reflect asset characteristics and timeframe, while safety checks ensure stable operation under noisy or incomplete data.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Practical Examples of Combining Indicators
- Trend-Following Entry:
  - Conditions: BULL_TREND regime on higher timeframe, STRONG trend strength, price above SMA200, ADX > 25, volume trend RISING, VWAP increasing.
  - Action: Enter long on pullback to EMA9/EMA21 with ATR-based stop.

- Reversal Detection:
  - Conditions: RSI divergence (price makes new low, RSI higher), MACD histogram shrinking, volume expansion on down move, orderbook imbalance negative.
  - Action: Consider short entry with tight stops; confirm with regime shift to SIDEWAYS or VOLATILE.

- Breakout Strategy:
  - Conditions: Bollinger bandwidth contraction (<0.01), then expansion (>0.05), volume expansion confirmed, price breaks upper band with rising VWAP.
  - Action: Enter in direction of breakout; manage risk using ATR multiples.

- Risk Management:
  - Position sizing proportional to ATR; cap exposure based on regime volatility (EXPANDING reduces size).
  - Use alignment to avoid counter-trend trades unless explicit reversal setup.

[No sources needed since this section provides conceptual examples]