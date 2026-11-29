# Volume Analysis

<cite>
**Referenced Files in This Document**
- [market/volume_analyzer.py](file://market/volume_analyzer.py)
- [market/analytics.py](file://market/analytics.py)
- [strategies/breakout.py](file://strategies/breakout.py)
- [market/regime_radar.py](file://market/regime_radar.py)
- [tests/test_market_analysis.py](file://tests/test_market_analysis.py)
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
This document explains the volume analysis component and how it supports market participation assessment, liquidity evaluation, and volume-price relationship interpretation. It covers:
- Volume profile concepts implemented through rolling averages, expansion detection, and trend classification.
- Volume-weighted average price computation for price-level context.
- Volume surge detection used to confirm breakouts and assess momentum strength.
- Practical signal examples using breakout strategies and regime analysis.
- Data quality handling, normalization considerations, and integration with price-based indicators.

The goal is to make volume analytics accessible while preserving technical accuracy for implementation and extension.

## Project Structure
The volume analysis logic is primarily implemented in a dedicated analyzer module and integrated into strategy and regime components. The relevant files are:
- `market/volume_analyzer.py`: Core volume metrics and VWAP.
- `market/analytics.py`: Deterministic volume comparison utilities with explicit data sufficiency handling.
- `strategies/breakout.py`: Strategy that uses volume expansion to confirm breakouts.
- `market/regime_radar.py`: Regime classification that includes volume ratio evidence.
- `tests/test_market_analysis.py`: Tests validating core volume analyzer behavior.

```mermaid
graph TB
VA["VolumeAnalyzer<br/>market/volume_analyzer.py"] --> BS["BreakoutStrategy<br/>strategies/breakout.py"]
VA --> RR["Regime Radar<br/>market/regime_radar.py"]
AN["Volume Comparison<br/>market/analytics.py"] --> RR
TS["Tests<br/>tests/test_market_analysis.py"] --> VA
```

**Diagram sources**
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [strategies/breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [market/regime_radar.py:29-101](file://market/regime_radar.py#L29-L101)
- [market/analytics.py:28-46](file://market/analytics.py#L28-L46)
- [tests/test_market_analysis.py:21-31](file://tests/test_market_analysis.py#L21-L31)

**Section sources**
- [market/volume_analyzer.py:1-66](file://market/volume_analyzer.py#L1-L66)
- [market/analytics.py:1-90](file://market/analytics.py#L1-L90)
- [strategies/breakout.py:1-55](file://strategies/breakout.py#L1-L55)
- [market/regime_radar.py:1-102](file://market/regime_radar.py#L1-L102)
- [tests/test_market_analysis.py:1-71](file://tests/test_market_analysis.py#L1-L71)

## Core Components
This section summarizes the primary building blocks of the volume analysis system.

- VolumeAnalyzer
  - Average volume over a rolling window.
  - Volume expansion detection comparing latest volume to recent average.
  - Volume trend classification (rising, falling, flat).
  - Recent trade activity notional sum within a time window.
  - Volume-weighted average price (VWAP) over a period.

- Volume Comparison Utility
  - Compares latest candle volume to a full prior baseline.
  - Returns structured status including insufficient data, invalid data, zero baseline, or ready states.

- BreakoutStrategy Integration
  - Uses volume expansion to confirm breakout signals.
  - Combines volatility-based stop-loss and take-profit levels with volume confirmation.

- Regime Radar Integration
  - Computes average volume and latest volume ratio.
  - Includes volume evidence alongside price-based regime classification.

**Section sources**
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [market/analytics.py:28-46](file://market/analytics.py#L28-L46)
- [strategies/breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [market/regime_radar.py:57-101](file://market/regime_radar.py#L57-L101)

## Architecture Overview
The volume analysis architecture connects raw OHLCV data to actionable insights through deterministic computations and rule-based integrations.

```mermaid
sequenceDiagram
participant Data as "OHLCV Data"
participant VA as "VolumeAnalyzer"
participant AN as "Analytics.volume_comparison"
participant BS as "BreakoutStrategy"
participant RR as "RegimeRadar"
Data->>VA : volumes, closes
VA-->>BS : volume_expansion()
VA-->>RR : avg_volume(), vwap()
Data->>AN : volumes
AN-->>RR : volume_ratio, status
BS-->>Data : breakout signal if volume expanded
RR-->>Data : regime with volume evidence
```

**Diagram sources**
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [market/analytics.py:28-46](file://market/analytics.py#L28-L46)
- [strategies/breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [market/regime_radar.py:57-101](file://market/regime_radar.py#L57-L101)

## Detailed Component Analysis

### VolumeAnalyzer
The `VolumeAnalyzer` provides core volume metrics used across strategies and regime analysis.

Key responsibilities:
- Rolling average volume calculation.
- Expansion detection to identify surges relative to recent history.
- Trend classification based on half-window comparisons.
- Notional trade activity aggregation within a time window.
- VWAP computation for price-volume context.

Complexity characteristics:
- All methods operate on numpy arrays and use vectorized operations where possible.
- Time complexity is linear in the number of elements considered by each window.
- Space complexity is proportional to the slice size of the window.

Error handling:
- Short inputs return safe defaults (e.g., mean of available data or zero).
- Zero or negative baselines are handled explicitly to avoid division issues.
- Non-finite values are guarded in related analytics functions.

```mermaid
classDiagram
class VolumeAnalyzer {
+avg_volume(volumes, window) float
+volume_expansion(volumes, window, threshold) bool
+volume_trend(volumes, window) str
+recent_trade_activity(trades, window_seconds) float
+vwap(closes, volumes, period) float
}
```

**Diagram sources**
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

**Section sources**
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

### Volume Comparison Utility
The `volume_comparison` function compares the latest candle’s volume against a full prior baseline without partial-window fallbacks.

Behavior summary:
- Validates input finiteness and positivity.
- Requires at least baseline_window + 1 samples.
- Returns structured results with status codes:
  - INSUFFICIENT_DATA: too few samples.
  - INVALID_DATA: non-finite or negative values.
  - ZERO_BASELINE: baseline average is zero or less.
  - READY: valid ratio and percentage change computed.

Normalization approach:
- Ratio-based normalization (latest / average) enables cross-symbol comparability.
- Percentage change derived from ratio aids thresholding.

```mermaid
flowchart TD
Start(["Input volumes"]) --> Validate["Validate finiteness and positivity"]
Validate --> Enough{"Enough samples?"}
Enough --> |No| Insufficient["Return INSUFFICIENT_DATA"]
Enough --> |Yes| Baseline["Compute baseline average"]
Baseline --> ZeroBase{"Baseline > 0?"}
ZeroBase --> |No| ZeroStatus["Return ZERO_BASELINE"]
ZeroBase --> |Yes| Compute["Compute ratio and change_pct"]
Compute --> Ready["Return READY"]
```

**Diagram sources**
- [market/analytics.py:28-46](file://market/analytics.py#L28-L46)

**Section sources**
- [market/analytics.py:28-46](file://market/analytics.py#L28-L46)

### BreakoutStrategy Integration
The breakout strategy demonstrates practical volume confirmation:
- Detects consolidation via recent highs/lows.
- Checks for volume expansion before issuing breakout signals.
- Uses volatility measures to set risk parameters.

Signal generation flow:
- Identify resistance/support boundaries.
- Confirm breakout direction with volume expansion.
- Generate LONG/SHORT or SELL signals with stops and targets.

```mermaid
sequenceDiagram
participant Strat as "BreakoutStrategy"
participant VA as "VolumeAnalyzer"
participant Vol as "VolatilityAnalyzer"
Strat->>Strat : compute recent_highs, recent_lows
Strat->>VA : volume_expansion(volumes, 20, 1.3)
alt bullish breakout
Strat->>Vol : atr(highs, lows, closes)
Strat-->>Strat : generate LONG signal
else bearish breakout
Strat->>Vol : atr(highs, lows, closes)
Strat-->>Strat : generate SHORT/SELL signal
end
```

**Diagram sources**
- [strategies/breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [market/volume_analyzer.py:19-26](file://market/volume_analyzer.py#L19-L26)

**Section sources**
- [strategies/breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [market/volume_analyzer.py:19-26](file://market/volume_analyzer.py#L19-L26)

### Regime Radar Integration
The regime radar incorporates volume evidence alongside price-based classification:
- Computes average volume over a rolling window.
- Calculates latest volume ratio to average.
- Adds volume evidence to the classification output.

Interpretation guidance:
- High volume ratios can indicate stronger conviction behind trends or reversals.
- Low or declining volume may suggest weakening momentum or range-bound conditions.

```mermaid
flowchart TD
Candles["Valid candles"] --> SMA["SMA20, SMA50"]
Candles --> Slope["20-candle slope %"]
Candles --> Returns["Log returns"]
Returns --> RealizedVol["Realized volatility %"]
Candles --> AvgVol["Average volume (20)"]
AvgVol --> VolRatio["Latest volume ratio"]
SMA --> Classify["Regime classification"]
Slope --> Classify
RealizedVol --> Classify
VolRatio --> Evidence["Evidence list"]
Classify --> Output["Regime + supporting indicators"]
```

**Diagram sources**
- [market/regime_radar.py:57-101](file://market/regime_radar.py#L57-L101)

**Section sources**
- [market/regime_radar.py:29-101](file://market/regime_radar.py#L29-L101)

### Volume Profile Concepts
While there is no explicit “volume profile” histogram implementation in the analyzed files, the system implements foundational concepts:
- Rolling average volume approximates short-term participation levels.
- Volume expansion detects spikes indicative of institutional activity or news-driven moves.
- Volume trend classification helps distinguish sustained participation shifts from transient spikes.

These primitives can be extended to build true volume profiles by binning volume by price levels and aggregating over windows.

[No sources needed since this section synthesizes conceptual usage without analyzing specific code lines]

### Volume-Weighted Averages
VWAP is computed over a specified period using closing prices and volumes:
- Numerator: sum of close × volume over the period.
- Denominator: sum of volume over the period.
- If volume sum is zero or insufficient data, returns the latest close or zero safely.

Usage:
- Provides a reference price level reflecting traded volume distribution.
- Useful for evaluating whether current price is above or below typical participation-weighted value.

```mermaid
flowchart TD
Input["closes, volumes, period"] --> Slice["Slice last 'period' values"]
Slice --> SumVol["Sum volumes"]
SumVol --> CheckZero{"Sum > 0?"}
CheckZero --> |No| Fallback["Return latest close or zero"]
CheckZero --> |Yes| Weighted["Sum(close * volume) / Sum(volume)"]
Weighted --> VWAP["VWAP result"]
```

**Diagram sources**
- [market/volume_analyzer.py:57-66](file://market/volume_analyzer.py#L57-L66)

**Section sources**
- [market/volume_analyzer.py:57-66](file://market/volume_analyzer.py#L57-L66)

### Volume Surge Detection Algorithms
Surge detection is implemented via volume expansion:
- Compares the latest volume to the average of the preceding window.
- Triggers when latest exceeds threshold times average.
- Default threshold is configurable; breakout strategy uses 1.3.

Interpretation:
- Confirms breakout validity when paired with price movement beyond support/resistance.
- Can signal potential exhaustion if followed by rapid contraction.

```mermaid
flowchart TD
Start(["Volumes array"]) --> WindowCheck{"Length >= window + 1?"}
WindowCheck --> |No| False["Return False"]
WindowCheck --> |Yes| Avg["Average of previous window"]
Avg --> ZeroAvg{"Avg > 0?"}
ZeroAvg --> |No| False
ZeroAvg --> Compare["Compare latest vs Avg * Threshold"]
Compare --> Result{"Latest > Avg * Threshold?"}
Result --> |Yes| True["Return True"]
Result --> |No| False
```

**Diagram sources**
- [market/volume_analyzer.py:19-26](file://market/volume_analyzer.py#L19-L26)

**Section sources**
- [market/volume_analyzer.py:19-26](file://market/volume_analyzer.py#L19-L26)

### Interpretation of Volume Patterns
- Rising volume trend suggests increasing participation and potential continuation.
- Falling volume trend suggests waning interest and possible reversal or consolidation.
- Flat volume indicates stable but unremarkable participation; watch for breakout triggers.
- Volume expansion confirms directional moves; lack of expansion may imply weak moves prone to reversal.

Practical examples:
- Breakout strategy requires volume expansion to confirm long/short signals.
- Regime radar includes volume ratio evidence to contextualize trend strength.

**Section sources**
- [strategies/breakout.py:35-54](file://strategies/breakout.py#L35-L54)
- [market/regime_radar.py:62-96](file://market/regime_radar.py#L62-L96)

### Accumulation/Distribution Analysis
The repository does not implement a dedicated accumulation/distribution indicator. However, volume patterns can be interpreted qualitatively:
- Sustained rising volume with advancing prices suggests accumulation.
- Declining volume during rallies may indicate distribution.
- Divergence between price and volume trends can hint at underlying shifts.

For robust accumulation/distribution metrics, consider implementing OBV or A/D line calculations and integrating them with volume trend/expansion signals.

[No sources needed since this section provides general guidance without analyzing specific files]

### Volume Confirmation Techniques
- Combine volume expansion with price breakouts to reduce false signals.
- Use VWAP as a dynamic support/resistance level; price above VWAP with expanding volume strengthens bullish bias.
- Monitor volume ratio from regime radar; high ratios reinforce regime classification.

**Section sources**
- [strategies/breakout.py:35-54](file://strategies/breakout.py#L35-L54)
- [market/regime_radar.py:62-96](file://market/regime_radar.py#L62-L96)
- [market/volume_analyzer.py:57-66](file://market/volume_analyzer.py#L57-L66)

## Dependency Analysis
The volume analysis components have clear dependencies:
- BreakoutStrategy depends on VolumeAnalyzer for expansion checks and VolatilityAnalyzer for risk parameters.
- RegimeRadar computes its own volume metrics and integrates them into evidence.
- Analytics.volume_comparison provides a standardized volume comparison utility used elsewhere.

```mermaid
graph LR
VA["VolumeAnalyzer"] --> BS["BreakoutStrategy"]
VA --> RR["RegimeRadar"]
AN["Analytics.volume_comparison"] --> RR
```

**Diagram sources**
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [strategies/breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [market/regime_radar.py:57-101](file://market/regime_radar.py#L57-L101)
- [market/analytics.py:28-46](file://market/analytics.py#L28-L46)

**Section sources**
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [strategies/breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [market/regime_radar.py:57-101](file://market/regime_radar.py#L57-L101)
- [market/analytics.py:28-46](file://market/analytics.py#L28-L46)

## Performance Considerations
- Vectorized numpy operations minimize overhead for rolling calculations.
- Window sizes should balance responsiveness and stability; larger windows smooth noise but lag faster changes.
- Avoid recomputing overlapping windows unnecessarily by caching intermediate results if processing large datasets.
- Ensure input arrays are contiguous and properly typed for optimal performance.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Insufficient data:
  - VolumeAnalyzer methods return safe defaults when windows are too small.
  - Analytics.volume_comparison returns INSUFFICIENT_DATA when sample count is inadequate.
- Invalid data:
  - Non-finite or negative volumes cause INVALID_DATA status in volume comparison.
  - Regime radar filters out invalid candles before computing metrics.
- Zero baseline:
  - When baseline average is zero or less, volume comparison returns ZERO_BASELINE.
  - VWAP falls back to latest close or zero when volume sum is non-positive.

Validation references:
- Tests assert average volume, expansion detection, and trend classification behavior.

**Section sources**
- [market/analytics.py:28-46](file://market/analytics.py#L28-L46)
- [market/regime_radar.py:12-26](file://market/regime_radar.py#L12-L26)
- [market/volume_analyzer.py:13-16](file://market/volume_analyzer.py#L13-L16)
- [market/volume_analyzer.py:57-66](file://market/volume_analyzer.py#L57-L66)
- [tests/test_market_analysis.py:21-31](file://tests/test_market_analysis.py#L21-L31)

## Conclusion
The volume analysis component provides essential tools for assessing market participation, liquidity conditions, and volume-price relationships. Through rolling averages, expansion detection, trend classification, and VWAP, it supports robust signal generation when combined with price-based indicators. The breakout strategy and regime radar demonstrate practical integrations, while analytics utilities ensure data quality and normalization. Extending these primitives to include volume profiles and accumulation/distribution metrics can further enhance signal reliability and interpretability.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Practical Signal Examples
- Breakout confirmation:
  - Use volume expansion to validate breakouts above resistance or below support.
  - Combine with volatility-based stops and targets for risk management.
- Regime context:
  - High volume ratios strengthen trend regimes; low ratios suggest caution.
  - Use VWAP to gauge whether price is trading above or below participation-weighted value.

**Section sources**
- [strategies/breakout.py:35-54](file://strategies/breakout.py#L35-L54)
- [market/regime_radar.py:62-96](file://market/regime_radar.py#L62-L96)
- [market/volume_analyzer.py:57-66](file://market/volume_analyzer.py#L57-L66)