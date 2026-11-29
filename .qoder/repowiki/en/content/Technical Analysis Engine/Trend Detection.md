# Trend Detection

<cite>
**Referenced Files in This Document**
- [trend_analyzer.py](file://market/trend_analyzer.py)
- [momentum_analyzer.py](file://market/momentum_analyzer.py)
- [volatility_analyzer.py](file://market/volatility_analyzer.py)
- [volume_analyzer.py](file://market/volume_analyzer.py)
- [regime_detector.py](file://market/regime_detector.py)
- [config.py](file://config.py)
- [test_trend_analyzer.py](file://tests/test_trend_analyzer.py)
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
This document explains the trend detection system used by the project to identify directional bias, trend strength, and trend changes across multiple timeframes. It focuses on how the analyzer combines moving averages, exponential moving averages, ADX, regime classification, volume metrics, and volatility measures into a unified multi-timeframe view. The goal is to make the system understandable for both technical and non-technical readers while providing enough detail for integration, optimization, and troubleshooting.

The system does not implement explicit moving average crossovers as separate events; instead, it uses price-relative-to-moving-average ordering and ADX thresholds to infer direction and strength. Slope analysis is present in related components but not directly inside the main trend analyzer. Multi-timeframe confirmation is achieved by aligning regimes across higher and lower timeframes.

## Project Structure
The trend detection logic lives under the market module and depends on several analyzers:

```mermaid
graph TB
TA["TrendAnalyzer<br/>market/trend_analyzer.py"] --> CM["CandleManager<br/>(external dependency)"]
TA --> MA["MomentumAnalyzer<br/>market/momentum_analyzer.py"]
TA --> VA["VolatilityAnalyzer<br/>market/volatility_analyzer.py"]
TA --> VOLA["VolumeAnalyzer<br/>market/volume_analyzer.py"]
TA --> RD["RegimeDetector<br/>market/regime_detector.py"]
CFG["SUPPORTED_TIMEFRAMES<br/>config.py"] --> TA
```

**Diagram sources**
- [trend_analyzer.py:1-166](file://market/trend_analyzer.py#L1-L166)
- [momentum_analyzer.py:1-119](file://market/momentum_analyzer.py#L1-L119)
- [volatility_analyzer.py:1-42](file://market/volatility_analyzer.py#L1-L42)
- [volume_analyzer.py:1-66](file://market/volume_analyzer.py#L1-L66)
- [regime_detector.py:1-50](file://market/regime_detector.py#L1-L50)
- [config.py:49-51](file://config.py#L49-L51)

**Section sources**
- [trend_analyzer.py:1-166](file://market/trend_analyzer.py#L1-L166)
- [config.py:49-51](file://config.py#L49-L51)

## Core Components
- TrendAnalyzer: Orchestrates multi-timeframe analysis, computes per-timeframe indicators, classifies trend strength, and aligns regimes across timeframes.
- MomentumAnalyzer: Provides RSI, MACD, SMA, EMA, and ADX calculations.
- VolatilityAnalyzer: Provides ATR and Bollinger Bands with bandwidth.
- VolumeAnalyzer: Provides VWAP, volume trend, and volume expansion checks.
- RegimeDetector: Classifies market regime (bull trend, bear trend, consolidating, volatile, sideways).
- Configuration: Supplies supported timeframes and other runtime settings.

Key responsibilities:
- Directional bias: Derived from price relative to EMAs and SMAs, plus ADX thresholds.
- Trend strength: Classified as STRONG, MODERATE, WEAK, or NONE using EMA/SMA ordering and ADX.
- Trend changes: Inferred through regime classification and alignment shifts across timeframes.
- Multi-timeframe confirmation: Higher and lower timeframe regimes are compared to produce an alignment label.

**Section sources**
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [config.py:49-51](file://config.py#L49-L51)

## Architecture Overview
The analyzer follows a layered pipeline:

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant TA as "TrendAnalyzer.analyze"
participant CM as "CandleManager"
participant MA as "MomentumAnalyzer"
participant VA as "VolatilityAnalyzer"
participant VOLA as "VolumeAnalyzer"
participant RD as "RegimeDetector"
Caller->>TA : analyze(market, symbol)
loop For each timeframe
TA->>CM : get_series(market, symbol, tf, limit=200)
alt insufficient data
TA-->>Caller : results[tf] = insufficient_data
else sufficient data
TA->>CM : get_ohlc(market, symbol, tf, limit=200)
TA->>MA : rsi(closes), macd(closes), sma/closes, ema(closes)
TA->>VA : atr(highs, lows, closes), bollinger_bands(closes)
TA->>VOLA : volume_trend(volumes), volume_expansion(volumes), vwap(closes, volumes)
TA->>RD : detect(closes, highs, lows), volatility_regime(closes)
TA->>TA : _calc_trend_strength(...)
TA-->>Caller : results[tf] populated
end
end
TA->>TA : _check_alignment(results)
TA-->>Caller : results + alignment
```

**Diagram sources**
- [trend_analyzer.py:22-89](file://market/trend_analyzer.py#L22-L89)
- [momentum_analyzer.py:12-119](file://market/momentum_analyzer.py#L12-L119)
- [volatility_analyzer.py:8-42](file://market/volatility_analyzer.py#L8-L42)
- [volume_analyzer.py:12-66](file://market/volume_analyzer.py#L12-L66)
- [regime_detector.py:11-50](file://market/regime_detector.py#L11-L50)

## Detailed Component Analysis

### TrendAnalyzer
Responsibilities:
- Iterates over supported timeframes.
- Validates data availability (requires at least 200 candles per timeframe).
- Computes momentum, volatility, volume, and regime indicators.
- Classifies trend strength per timeframe.
- Aligns regimes across higher and lower timeframes.
- Exposes a quick summary method selecting the best available timeframe.

Directional bias and trend strength:
- Bullish order: price > EMA9 > EMA21 > SMA20 > SMA50 > SMA200 with ADX above threshold indicates strong bullish structure.
- Bearish order: inverse condition indicates strong bearish structure.
- Moderate conditions use shorter EMA ordering and SMA ordering with lower ADX thresholds.
- Weak or none states occur when ADX is low or ordering is inconsistent.

Multi-timeframe alignment:
- Higher timeframes: 1h, 4h, 1d.
- Lower timeframes: 5m, 15m, 30m.
- Counts bull/bear regimes in each group and assigns alignment labels such as BULLISH_ALIGNED, BEARISH_ALIGNED, BULLISH_HIGHER, BEARISH_HIGHER, BULLISH_LOWER, BEARISH_LOWER, or NEUTRAL.

Data completeness handling:
- If fewer than 200 candles are available, returns insufficient_data with available count and completeness percentage.

Summary selection:
- Picks primary timeframe from 15m, 1h, 4h, 1d based on available trend strength.

```mermaid
flowchart TD
Start(["analyze(market, symbol)"]) --> LoopTF["For each timeframe"]
LoopTF --> CheckData{">= 200 candles?"}
CheckData --> |No| Insufficient["Mark insufficient_data"]
CheckData --> |Yes| ComputeIndicators["Compute RSI, MACD, SMA/EMA, ATR, BB, ADX,<br/>Volume trend/expansion/VWAP, Regime"]
ComputeIndicators --> Strength["_calc_trend_strength(...)"]
Strength --> NextTF["Next timeframe"]
NextTF --> LoopTF
LoopTF --> |Done| Alignment["_check_alignment(...)"]
Alignment --> Return(["Return results + alignment"])
```

**Diagram sources**
- [trend_analyzer.py:22-89](file://market/trend_analyzer.py#L22-L89)
- [trend_analyzer.py:91-140](file://market/trend_analyzer.py#L91-L140)

**Section sources**
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)

### MomentumAnalyzer
Capabilities:
- RSI: Smoothed relative strength index with period defaults.
- MACD: Fast/slow EMAs, signal line, histogram.
- SMA: Rolling mean of last N closes.
- EMA: Recursive exponential moving average.
- ADX: Wilder-smoothed ADX with plus and minus directional indicators.

Complexity considerations:
- EMA/MACD computations are linear in number of observations.
- ADX requires iterative smoothing and directional movement accumulation.

Integration:
- Used by TrendAnalyzer for RSI, MACD, SMA/EMA values, and ADX.

**Section sources**
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)

### VolatilityAnalyzer
Capabilities:
- ATR: Average True Range with smoothed averaging.
- Bollinger Bands: Middle band (SMA), upper/lower bands, and bandwidth metric.

Integration:
- Bandwidth feeds into regime detection.
- ATR is used by strategies and can inform risk parameters outside this file.

**Section sources**
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)

### VolumeAnalyzer
Capabilities:
- VWAP: Volume-weighted average price over a window.
- Volume trend: Compares first-half vs second-half means within a window.
- Volume expansion: Detects spikes relative to recent average.

Integration:
- Provides context for trend validity and breakout confirmation.

**Section sources**
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

### RegimeDetector
Capabilities:
- Market regime classification:
  - Consolidating if Bollinger bandwidth is very low.
  - Bull trend if price > SMA50 > SMA200 (or prior SMA50 comparison when history is short).
  - Bear trend if inverse condition holds.
  - Volatile if bandwidth exceeds threshold.
  - Sideways otherwise.
- Volatility regime: Compares recent realized volatility to prior period to classify EXPANDING, CONTRACTING, or NORMAL.

Integration:
- Used by TrendAnalyzer to derive per-timeframe regime labels for alignment.

**Section sources**
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

### Configuration
- SUPPORTED_TIMEFRAMES defines default timeframes used by TrendAnalyzer.TIMEFRAMES.
- Additional environment-driven settings control scanning, learning, risk, and paths.

**Section sources**
- [config.py:49-51](file://config.py#L49-L51)

## Dependency Analysis
The trend detection system has clear layering:

```mermaid
classDiagram
class TrendAnalyzer {
+analyze(market, symbol) dict
+get_trend_summary(market, symbol) dict
-_calc_trend_strength(price, ema9, ema21, sma20, sma50, sma200, adx) str
-_check_alignment(results) dict
}
class MomentumAnalyzer {
<<static>>
+rsi(closes, period) float
+macd(closes, fast, slow, signal) dict
+sma(closes, period) float
+ema(closes, period) float
+adx(highs, lows, closes, period) dict
}
class VolatilityAnalyzer {
<<static>>
+atr(highs, lows, closes, period) float
+bollinger_bands(closes, period, std_devs) dict
}
class VolumeAnalyzer {
<<static>>
+vwap(closes, volumes, period) float
+volume_trend(volumes, window) str
+volume_expansion(volumes, window, threshold) bool
}
class RegimeDetector {
<<static>>
+detect(closes, highs, lows) str
+volatility_regime(closes, window) str
}
TrendAnalyzer --> MomentumAnalyzer : "uses"
TrendAnalyzer --> VolatilityAnalyzer : "uses"
TrendAnalyzer --> VolumeAnalyzer : "uses"
TrendAnalyzer --> RegimeDetector : "uses"
```

**Diagram sources**
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

Coupling and cohesion:
- TrendAnalyzer is the orchestrator with high-level responsibility for multi-timeframe confluence.
- Each supporting analyzer encapsulates a specific domain (momentum, volatility, volume, regime).
- Dependencies are one-directional from TrendAnalyzer to analyzers, reducing circular coupling.

External dependencies:
- CandleManager is required for OHLC series retrieval but is not defined in these files.
- Config supplies supported timeframes.

Potential issues:
- Hardcoded timeframe groups for alignment may need tuning depending on instrument behavior.
- Data requirements (200 candles) can be strict for newer symbols or longer timeframes.

**Section sources**
- [trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [config.py:49-51](file://config.py#L49-L51)

## Performance Considerations
- Data requirement: Each timeframe requires at least 200 candles. This ensures stable indicator computation but increases memory and processing load.
- Indicator complexity:
  - EMA/MACD are O(n).
  - ADX involves rolling sums and directional movements; still O(n) but with more operations.
  - Bollinger Bands require mean and standard deviation over windows.
  - Volume metrics are O(n) with small windows.
- Multi-timeframe scaling: Total cost scales linearly with the number of timeframes and symbols analyzed.
- Optimization opportunities:
  - Cache computed indicators where possible if reused across strategies.
  - Use vectorized operations where applicable (already largely done via NumPy).
  - Reduce timeframe set dynamically based on symbol liquidity or strategy needs.
  - Batch candle retrieval and avoid repeated calls to CandleManager.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Insufficient data:
  - Symptom: Per-timeframe status shows insufficient_data with available_candles < 200.
  - Resolution: Accumulate historical data or reduce timeframe set until sufficient history exists.

- No data:
  - Symptom: results[tf] contains no_data.
  - Resolution: Verify CandleManager population and symbol/timeframe availability.

- Low ADX leading to NONE or WEAK strength:
  - Symptom: Trend strength classified as NONE or WEAK despite apparent directional moves.
  - Resolution: Review ADX thresholds and consider broader windows or alternative trend filters.

- Misaligned regimes:
  - Symptom: Alignment remains NEUTRAL or conflicting between higher/lower timeframes.
  - Resolution: Adjust timeframe grouping or interpret signals cautiously during transitions.

- Indicator edge effects:
  - Symptom: Early periods show unstable RSI/MACD/ADX values.
  - Resolution: Ensure minimum history and warm-up periods before acting on signals.

Validation references:
- Tests verify ADX output fields and basic VWAP behavior.
- Basic trend analyzer flow asserts presence of timeframe results and alignment.

**Section sources**
- [trend_analyzer.py:22-89](file://market/trend_analyzer.py#L22-L89)
- [momentum_analyzer.py:78-119](file://market/momentum_analyzer.py#L78-L119)
- [volume_analyzer.py:57-66](file://market/volume_analyzer.py#L57-L66)
- [test_trend_analyzer.py:10-26](file://tests/test_trend_analyzer.py#L10-L26)
- [test_trend_analyzer.py:43-56](file://tests/test_trend_analyzer.py#L43-L56)

## Conclusion
The trend detection system provides a robust, multi-timeframe framework that combines momentum, volatility, volume, and regime classification to assess directional bias, trend strength, and alignment. While it does not implement explicit moving average crossover events, it infers direction through price-relative-to-moving-average ordering and ADX thresholds. Multi-timeframe confirmation enhances reliability by aligning regimes across higher and lower timeframes. For production use, practitioners should tune timeframe sets, validate data sufficiency, and integrate additional confirmations (e.g., volume expansion, volatility regime) to reduce false signals.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Practical Examples of Combining Trend Signals with Other Indicators
- Combine TrendAnalyzer alignment with VolumeAnalyzer volume expansion to filter breakouts.
- Use RegimeDetector volatility regime to adjust position sizing or stop distances.
- Integrate MACD histogram direction with TrendAnalyzer trend strength to prioritize entries.

[No sources needed since this section provides general guidance]

### Parameter Optimization Strategies
- Timeframe selection: Optimize which timeframes to include based on symbol volatility and trading horizon.
- ADX thresholds: Calibrate strength thresholds per asset class or market regime.
- Moving average lengths: Adjust SMA/EMA periods to match typical trend durations.
- Volume thresholds: Tune expansion thresholds to reduce whipsaws in ranging markets.

[No sources needed since this section provides general guidance]

### Common Pitfalls in Trend Following Systems
- Overfitting to historical moving average orders.
- Ignoring regime context (consolidation vs trending).
- Acting on weak ADX environments.
- Failing to account for multi-timeframe conflicts.
- Not validating data completeness before analysis.

[No sources needed since this section provides general guidance]