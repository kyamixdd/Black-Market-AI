# Feature Engineering & Processing

<cite>
**Referenced Files in This Document**
- [intelligence/feature_engine.py](file://intelligence/feature_engine.py)
- [learning/feature_engine.py](file://learning/feature_engine.py)
- [market/momentum_analyzer.py](file://market/momentum_analyzer.py)
- [market/volatility_analyzer.py](file://market/volatility_analyzer.py)
- [market/volume_analyzer.py](file://market/volume_analyzer.py)
- [market/trend_analyzer.py](file://market/trend_analyzer.py)
- [market/regime_detector.py](file://market/regime_detector.py)
- [market/analytics.py](file://market/analytics.py)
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
This document explains the feature engineering system that transforms raw market data into predictive features for machine learning models. It covers the end-to-end pipeline: technical indicators, statistical features, temporal features, normalization and scaling, composite indicator construction, selection and ranking strategies, dimensionality reduction, validation techniques, performance optimization, storage and caching, and real-time computation for live trading scenarios. The documentation is grounded in the repository’s implementation while providing conceptual guidance where applicable.

## Project Structure
The feature engineering system spans two primary layers:
- Intelligence layer: core feature extraction logic used by ML components.
- Learning layer: a thin wrapper around the intelligence layer to integrate with training and evaluation workflows.
- Market analyzers: reusable modules for momentum, volatility, volume, trend, regime detection, and general analytics.

```mermaid
graph TB
subgraph "Intelligence Layer"
IF["intelligence/feature_engine.py"]
end
subgraph "Learning Layer"
LF["learning/feature_engine.py"]
end
subgraph "Market Analyzers"
MA["market/momentum_analyzer.py"]
VA["market/volatility_analyzer.py"]
VOA["market/volume_analyzer.py"]
TA["market/trend_analyzer.py"]
RD["market/regime_detector.py"]
ANA["market/analytics.py"]
end
LF --> IF
IF --> MA
IF --> VA
IF --> VOA
TA --> MA
TA --> VA
TA --> VOA
TA --> RD
RD --> MA
RD --> VA
```

**Diagram sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [learning/feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [market/momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [market/volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [market/trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [market/regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [market/analytics.py:10-90](file://market/analytics.py#L10-L90)

**Section sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [learning/feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [market/momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [market/volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [market/trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [market/regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [market/analytics.py:10-90](file://market/analytics.py#L10-L90)

## Core Components
- Intelligence FeatureEngine: Builds a multi-timeframe feature vector from OHLC data using momentum, volatility, and volume analyzers. It normalizes certain indicators (e.g., RSI scaled to [0,1]) and constructs composite signals (e.g., MACD crossover, SMA ratio).
- Learning FeatureEngine: A lightweight wrapper delegating to the intelligence FeatureEngine to keep training pipelines decoupled from core logic.
- Market Analyzers:
  - MomentumAnalyzer: RSI, MACD, SMA, EMA, ADX.
  - VolatilityAnalyzer: ATR, Bollinger Bands.
  - VolumeAnalyzer: Average volume, expansion detection, trend classification, VWAP, recent trade activity.
  - TrendAnalyzer: Multi-timeframe analysis, trend strength, alignment across timeframes.
  - RegimeDetector: Trending vs. consolidating vs. volatile regimes; volatility regime classification.
  - Analytics: Deterministic helpers for historical volatility, volume comparison, price change, return correlation, breadth summary.

Key responsibilities:
- Technical indicators calculation: Implemented in analyzers.
- Statistical feature computation: Returns, correlations, realized volatility, breadth metrics.
- Temporal feature creation: Multi-timeframe aggregation and alignment.
- Normalization and scaling: In-feature normalization (e.g., RSI/100), bounded ratios, safe division guards.
- Composite indicators: MACD histogram, SMA cross signals, BB position, volume trend flags.

**Section sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [learning/feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [market/momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [market/volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [market/trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [market/regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [market/analytics.py:10-90](file://market/analytics.py#L10-L90)

## Architecture Overview
The feature extraction pipeline ingests per-timeframe OHLC arrays and returns a flattened feature vector suitable for ML models. Each timeframe contributes a fixed-size block of engineered features.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant LFE as "learning.feature_engine.FeatureEngine"
participant IFE as "intelligence.feature_engine.FeatureEngine"
participant MOM as "momentum_analyzer.MomentumAnalyzer"
participant VOL as "volatility_analyzer.VolatilityAnalyzer"
participant VANA as "volume_analyzer.VolumeAnalyzer"
Caller->>LFE : build_features(symbol, market, ohlc_data)
LFE->>IFE : build_features(symbol, market, ohlc_data)
loop For each timeframe ["15m","1h","4h","1d"]
IFE->>MOM : rsi(closes)
IFE->>MOM : macd(closes)
IFE->>VOL : bollinger_bands(closes)
IFE->>VOL : atr(highs,lows,closes)
IFE->>VANA : volume_trend(volumes)
IFE->>VANA : volume_expansion(volumes)
IFE->>IFE : compute bb_pos, returns_5, sma(20)>sma(50)
end
IFE-->>LFE : np.ndarray features
LFE-->>Caller : np.ndarray features
```

**Diagram sources**
- [learning/feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [market/momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [market/volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

## Detailed Component Analysis

### Intelligence FeatureEngine
Responsibilities:
- Iterates over prioritized timeframes.
- Validates minimum data requirements per timeframe.
- Computes normalized and composite features per timeframe.
- Concatenates results into a single NumPy array.

Normalization and scaling:
- RSI normalized to [0,1] via division by 100.
- ATR normalized by price to bound magnitude.
- BB position computed as a relative fraction within bands.
- Binary flags for MACD crossover and SMA ratio.

Composite indicators:
- MACD histogram and crossover flag.
- SMA(20) > SMA(50) boolean cast to float.
- Volume trend categorical mapped to numeric values.
- Short-horizon returns (e.g., 5-period).

Edge cases:
- Insufficient candles per timeframe yield zero-filled blocks.
- Safe division checks for BB bandwidth and price positivity.

```mermaid
flowchart TD
Start(["build_features entry"]) --> CheckTF["Iterate timeframes<br/>['15m','1h','4h','1d']"]
CheckTF --> DataCheck{"Data available<br/>and >= 50 candles?"}
DataCheck --> |No| ZeroFill["Append 9 zeros"]
DataCheck --> |Yes| ComputeIndicators["Compute RSI, MACD, BB, ATR,<br/>Volume trend/expansion, returns_5,<br/>SMA(20)>SMA(50)"]
ComputeIndicators --> Normalize["Normalize RSI/100,<br/>ATR/price, BB position"]
Normalize --> Compose["Compose flags:<br/>MACD crossover, SMA ratio"]
Compose --> Append["Append 9 features"]
ZeroFill --> NextTF["Next timeframe"]
Append --> NextTF
NextTF --> End(["Return np.ndarray(features)"])
```

**Diagram sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)

**Section sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)

### Learning FeatureEngine Wrapper
Responsibilities:
- Encapsulates the intelligence FeatureEngine.
- Exposes an identical interface for ML training and evaluation code.

Design rationale:
- Keeps learning pipelines independent of core feature logic.
- Simplifies testing and mocking at the learning boundary.

**Section sources**
- [learning/feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)

### Market Analyzers

#### MomentumAnalyzer
Capabilities:
- RSI with Wilder-style smoothing.
- MACD with EMA-based fast/slow lines and signal line.
- SMA and EMA for trend filters.
- ADX with directional indicators.

Complexity notes:
- RSI and MACD are O(n) over closes.
- ADX computes True Range and Directional Movement iteratively, O(n).

Robustness:
- Graceful fallbacks when inputs are too short or non-finite.

**Section sources**
- [market/momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)

#### VolatilityAnalyzer
Capabilities:
- ATR using smoothed True Range.
- Bollinger Bands with configurable period and standard deviations; includes bandwidth.

Robustness:
- Handles insufficient windows and zero/negative means safely.

**Section sources**
- [market/volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)

#### VolumeAnalyzer
Capabilities:
- Average volume over a window.
- Expansion detection comparing latest volume to baseline average.
- Trend classification (RISING/FALLING/FLAT/UNKNOWN).
- VWAP over a rolling window.
- Recent trade activity summing notional volumes.

Robustness:
- Guards against zero baselines and missing data.

**Section sources**
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

#### TrendAnalyzer
Capabilities:
- Multi-timeframe analysis aggregating momentum, volatility, volume, and regime outputs.
- Trend strength classification based on moving averages and ADX thresholds.
- Cross-timeframe alignment scoring between higher and lower timeframes.

Usage:
- Provides richer context than single-timeframe features; useful for regime-aware modeling.

**Section sources**
- [market/trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)

#### RegimeDetector
Capabilities:
- Classifies market regime (BULL_TREND/BEAR_TREND/CONSOLIDATING/VOLATILE/SIDEWAYS/UNKNOWN).
- Volatility regime (EXPANDING/CONTRACTING/NORMAL).

Dependencies:
- Uses SMA and Bollinger Bandwidth to infer structure and volatility state.

**Section sources**
- [market/regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

#### Analytics Helpers
Capabilities:
- Historical volatility from log returns.
- Volume comparison with status codes (READY/INSUFFICIENT_DATA/INVALID_DATA/ZERO_BASELINE).
- Price change percentage over N periods.
- Return correlation with minimum sample requirements.
- Breadth summary statistics.

Use cases:
- Statistical feature generation and validation gates.

**Section sources**
- [market/analytics.py:10-90](file://market/analytics.py#L10-L90)

## Dependency Analysis
The following diagram maps module-level dependencies relevant to feature engineering.

```mermaid
graph LR
IFE["intelligence/feature_engine.py"] --> MOM["market/momentum_analyzer.py"]
IFE --> VOL["market/volatility_analyzer.py"]
IFE --> VANA["market/volume_analyzer.py"]
LFE["learning/feature_engine.py"] --> IFE
TA["market/trend_analyzer.py"] --> MOM
TA --> VOL
TA --> VANA
TA --> RD["market/regime_detector.py"]
RD --> MOM
RD --> VOL
```

**Diagram sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [learning/feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [market/momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [market/volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [market/trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [market/regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

**Section sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [learning/feature_engine.py:9-18](file://learning/feature_engine.py#L9-L18)
- [market/momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [market/volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [market/volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [market/trend_analyzer.py:14-166](file://market/trend_analyzer.py#L14-L166)
- [market/regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

## Performance Considerations
- Vectorization opportunities:
  - Replace Python loops in RSI/MACD/ATR with NumPy rolling operations where feasible to reduce overhead.
  - Precompute common windows (e.g., SMA(20), SMA(50)) once per timeframe and reuse across features.
- Memory efficiency:
  - Avoid unnecessary copies of OHLC arrays; pass views or slices.
  - Use float32 consistently (already used in output array).
- Timeframe batching:
  - Parallelize timeframe computations if CPU-bound; ensure thread safety for shared caches.
- Caching:
  - Cache analyzer outputs keyed by symbol, market, timeframe, and window parameters to avoid recomputation.
- Early exits:
  - Keep minimum-length checks at the top of analyzers to fail fast on insufficient data.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Insufficient data warnings:
  - Symptom: Zero-filled feature blocks for specific timeframes.
  - Cause: Less than required candles (e.g., <50 for SMA(50)).
  - Resolution: Extend history or adjust minimum thresholds.
- NaN/Inf propagation:
  - Symptom: Non-finite feature values.
  - Cause: Invalid OHLC inputs (negative prices, zeros).
  - Resolution: Validate inputs upstream; use finite checks before calculations.
- Division by zero:
  - Symptom: Zero or NaN in normalized features (e.g., ATR/price, BB position).
  - Cause: Zero price or zero band width.
  - Resolution: Guard divisions with explicit checks; fall back to neutral values.
- Volume anomalies:
  - Symptom: Flat or UNKNOWN volume trends.
  - Cause: Missing or zero volumes.
  - Resolution: Clean volume series; handle zero baselines explicitly.

Operational checks:
- Verify analyzer outputs for sanity ranges (RSI in [0,100], ATR positive, BB upper > lower).
- Log status fields from analytics helpers (e.g., INSUFFICIENT_DATA, INVALID_DATA).

**Section sources**
- [intelligence/feature_engine.py:11-49](file://intelligence/feature_engine.py#L11-L49)
- [market/analytics.py:10-90](file://market/analytics.py#L10-L90)

## Conclusion
The feature engineering system provides a robust, modular pipeline for transforming raw OHLC data into predictive features. It emphasizes deterministic calculations, safe handling of edge cases, and clear separation between core logic and learning integration. By leveraging analyzers for momentum, volatility, volume, trend, and regime detection, it supports both static batch processing and potential real-time streaming with appropriate caching and incremental updates.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Feature Extraction Pipeline Summary
- Inputs: Per-timeframe OHLC arrays.
- Processors:
  - Momentum: RSI, MACD, SMA/EMA, ADX.
  - Volatility: ATR, Bollinger Bands.
  - Volume: Trend, expansion, VWAP.
  - Regime/Trend: Classification and alignment.
- Outputs: Flattened feature vector with normalized and composite features.

[No sources needed since this section provides conceptual overview]

### Custom Feature Development Guidelines
- Implement new indicators in dedicated analyzers to maintain modularity.
- Ensure numerical stability (finite checks, safe divisions).
- Provide minimum-sample guards and meaningful defaults.
- Add unit tests covering edge cases (short histories, zeros, negatives).

[No sources needed since this section provides general guidance]

### Feature Validation Techniques
- Sanity checks: Bounds, monotonicity where applicable, sign consistency.
- Statistical checks: Correlation matrices, variance thresholds, missingness rates.
- Backtesting alignment: Ensure no look-ahead bias; align timestamps carefully.

[No sources needed since this section provides general guidance]

### Dimensionality Reduction Strategies
- Variance thresholding: Drop near-zero-variance features.
- Correlation pruning: Remove highly correlated features above a threshold.
- Model-based importance: Tree-based feature importance or SHAP values for ranking.
- Regularization: L1/L2 penalties during model training to implicitly select features.

[No sources needed since this section provides general guidance]

### Storage and Caching Strategies
- In-memory cache: Keyed by (symbol, market, timeframe, window params).
- Disk-backed cache: Persist computed features for reproducibility and faster reloads.
- Incremental updates: For live trading, update only the latest candle and recompute affected features.

[No sources needed since this section provides general guidance]

### Real-Time Feature Computation
- Stream updates: Push new OHLC ticks and trigger incremental analyzer updates.
- Stateful analyzers: Maintain rolling buffers and running aggregates to avoid full recomputation.
- Latency controls: Batch updates at cadence aligned with timeframe resolution.

[No sources needed since this section provides general guidance]