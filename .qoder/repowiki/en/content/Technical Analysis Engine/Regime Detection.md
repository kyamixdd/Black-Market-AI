# Regime Detection

<cite>
**Referenced Files in This Document**
- [regime_detector.py](file://market/regime_detector.py)
- [momentum_analyzer.py](file://market/momentum_analyzer.py)
- [volatility_analyzer.py](file://market/volatility_analyzer.py)
- [regime_radar.py](file://market/regime_radar.py)
- [intelligence.py](file://src_tauri/backend/api/routes/intelligence.py)
- [confidence_engine.py](file://intelligence/confidence_engine.py)
- [regime_performance.py](file://learning/regime_performance.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
- [test_stage17_regime_radar.py](file://tests/test_stage17_regime_radar.py)
- [test_stage17_regime_performance.py](file://tests/test_stage17_regime_performance.py)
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
This document explains the market regime detection system used by Black Market AI. It covers how the analyzer identifies trending, ranging, volatile, and calm environments; how regime classification is computed; how transitions are monitored; how confidence is handled; and how the regime radar supports strategic decision-making. It also provides practical guidance for regime-aware strategies, parameter calibration, backtesting, and handling transition risks and false signals.

The system uses deterministic, evidence-based rules rather than a calibrated probabilistic model. Confidence scores are not published as probabilities for the regime itself; instead, regime information can influence broader signal confidence through a separate engine.

## Project Structure
The regime detection capability spans several modules:

- Market-level analyzers compute technical indicators such as moving averages, volatility, Bollinger Bands, and ADX.
- A baseline regime detector classifies price series into regimes using simple slope and volatility logic.
- The regime radar provides a more detailed, rule-based classification with explicit evidence, data sufficiency checks, and supporting indicators.
- The backend API exposes regime classification and an evidence summary endpoint.
- A confidence engine incorporates regime labels into a broader signal confidence score.
- Performance analysis aggregates completed trades by historical regime labels.
- Drift monitoring tracks regime stability and alerts on frequent or adverse regime persistence.

```mermaid
graph TB
subgraph "Market Analytics"
MA["MomentumAnalyzer"]
VA["VolatilityAnalyzer"]
RD["RegimeDetector"]
RR["RegimeRadar"]
end
subgraph "Backend Integration"
API["Intelligence API"]
end
subgraph "Decision Layer"
CE["ConfidenceEngine"]
end
subgraph "Learning & Monitoring"
RP["RegimePerformance"]
DM["DriftMonitor"]
end
MA --> RD
VA --> RD
RD --> CE
RR --> API
API --> CE
RP --> DM
```

**Diagram sources**
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)
- [intelligence.py:45-142](file://src_tauri/backend/api/routes/intelligence.py#L45-L142)
- [confidence_engine.py:1-44](file://intelligence/confidence_engine.py#L1-L44)
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)
- [drift_monitor.py:533-589](file://monitoring/drift_monitor.py#L533-L589)

**Section sources**
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)
- [intelligence.py:45-142](file://src_tauri/backend/api/routes/intelligence.py#L45-L142)
- [confidence_engine.py:1-44](file://intelligence/confidence_engine.py#L1-L44)
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)
- [drift_monitor.py:533-589](file://monitoring/drift_monitor.py#L533-L589)

## Core Components
- Baseline regime detector: Uses short-term slope and Bollinger Band bandwidth to classify markets into consolidating, bull trend, bear trend, volatile, or sideways states. It also includes a volatility regime function that compares recent realized volatility to prior volatility.
- Regime radar: A deterministic classifier that validates candle data, computes SMA20/SMA50, slope over 20 candles, realized volatility over 20 candles, and volume ratio. It returns a descriptive regime label with explicit evidence, sample count, completeness, and limitations.
- Backend intelligence API: Retrieves candles, runs the regime radar, adds data freshness, and produces an evidence summary including supporting and conflicting signals.
- Confidence engine: Incorporates regime labels into a broader signal confidence calculation with weights for raw score, risk-reward, and market regime.
- Regime performance analyzer: Groups closed trades by historical regime observations and reports trade counts, net return, drawdown, win rate, profit factor, and holding hours.
- Drift monitor: Tracks regime changes, detects instability, and warns about extended adverse regimes.

**Section sources**
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)
- [intelligence.py:45-142](file://src_tauri/backend/api/routes/intelligence.py#L45-L142)
- [confidence_engine.py:1-44](file://intelligence/confidence_engine.py#L1-L44)
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)
- [drift_monitor.py:533-589](file://monitoring/drift_monitor.py#L533-L589)

## Architecture Overview
The regime detection pipeline integrates market analytics, rule-based classification, API exposure, decision-layer confidence, and post-trade evaluation.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "Intelligence API"
participant Bridge as "Bridge"
participant Radar as "RegimeRadar"
participant Analyzer as "Momentum/Volatility Analyzers"
participant Conf as "ConfidenceEngine"
Client->>API : GET /intelligence/regime/{symbol}
API->>Bridge : get_candles(symbol, market, timeframe, limit)
Bridge-->>API : candles
API->>Radar : classify_market_regime(candles, symbol, market, timeframe, expected_candles)
Radar->>Analyzer : SMA, realized vol, volume ratio
Analyzer-->>Radar : indicators
Radar-->>API : regime + evidence + status
API-->>Client : regime result with data freshness
Note over Client,Conf : Strategies may use regime labels to adjust confidence via ConfidenceEngine.
```

**Diagram sources**
- [intelligence.py:45-75](file://src_tauri/backend/api/routes/intelligence.py#L45-L75)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)
- [momentum_analyzer.py:61-75](file://market/momentum_analyzer.py#L61-L75)
- [volatility_analyzer.py:27-42](file://market/volatility_analyzer.py#L27-L42)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

## Detailed Component Analysis

### Baseline Regime Detector
The baseline detector evaluates whether the market is consolidating, trending (bull/bear), volatile, or sideways. It relies on:
- SMA50 and current price position relative to SMA50 and SMA200 (or prior SMA50 when history is shorter).
- Bollinger Band bandwidth to detect consolidation versus expansion.
- Volatility regime comparison between recent and prior windows to identify expanding or contracting volatility.

```mermaid
flowchart TD
Start(["Input closes/highs/lows"]) --> CheckHistory{"Length >= 100?"}
CheckHistory --> |No| Unknown["Return UNKNOWN"]
CheckHistory --> |Yes| ComputeSMA["Compute SMA50 and SMA200 if available"]
ComputeSMA --> BB["Compute Bollinger Bandwidth"]
BB --> Consolidation{"Bandwidth < 0.01?"}
Consolidation --> |Yes| Consolidating["Return CONSOLIDATING"]
Consolidation --> |No| TrendCheck{"Price vs SMAs"}
TrendCheck --> |Bull| BullTrend["Return BULL_TREND"]
TrendCheck --> |Bear| BearTrend["Return BEAR_TREND"]
TrendCheck --> |Neither| VolCheck{"Bandwidth > 0.05?"}
VolCheck --> |Yes| Volatile["Return VOLATILE"]
VolCheck --> |No| Sideways["Return SIDEWAYS"]
```

**Diagram sources**
- [regime_detector.py:12-36](file://market/regime_detector.py#L12-L36)
- [momentum_analyzer.py:61-75](file://market/momentum_analyzer.py#L61-L75)
- [volatility_analyzer.py:27-42](file://market/volatility_analyzer.py#L27-L42)

Key behaviors:
- Short histories return UNKNOWN.
- Very low bandwidth indicates consolidation.
- Trend direction is determined by price ordering relative to SMAs.
- High bandwidth indicates volatility.
- Otherwise, the market is classified as sideways.

**Section sources**
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [momentum_analyzer.py:61-75](file://market/momentum_analyzer.py#L61-L75)
- [volatility_analyzer.py:27-42](file://market/volatility_analyzer.py#L27-L42)

### Regime Radar
The regime radar performs deterministic, evidence-based classification with explicit data sufficiency checks. It:
- Validates OHLCV rows and filters invalid entries.
- Computes SMA20, SMA50, 20-candle slope percentage, realized volatility percentage, and latest-to-average volume ratio.
- Classifies regimes as HIGH_VOLATILITY, LOW_VOLATILITY, UPTREND, DOWNTREND, RANGE_BOUND, or MIXED based on thresholds.
- Returns supporting indicators, evidence strings, data completeness, and limitations.

```mermaid
flowchart TD
Start(["Candles"]) --> Validate["Validate OHLCV rows"]
Validate --> Enough{"Valid count >= 50?"}
Enough --> |No| Insufficient["Return INSUFFICIENT_DATA"]
Enough --> |Yes| Indicators["Compute SMA20, SMA50, slope_20_pct, realized_vol_20_pct, volume_ratio"]
Indicators --> VolHigh{"realized_vol_20_pct >= 2.5%?"}
VolHigh --> |Yes| HighVol["Regime = HIGH_VOLATILITY"]
VolHigh --> |No| VolLow{"realized_vol_20_pct <= 0.45%?"}
VolLow --> |Yes| LowVol["Regime = LOW_VOLATILITY"]
VolLow --> |No| TrendCheck{"close > sma20 > sma50 and slope >= 0.5%?"}
TrendCheck --> |Yes| UpTrend["Regime = UPTREND"]
TrendCheck --> |No| DownTrend{"close < sma20 < sma50 and slope <= -0.5%?"}
DownTrend --> |Yes| DownTrendLabel["Regime = DOWNTREND"]
DownTrend --> |No| RangeCheck{"abs(slope) < 0.5%?"}
RangeCheck --> |Yes| RangeBound["Regime = RANGE_BOUND"]
RangeCheck --> |No| Mixed["Regime = MIXED"]
```

**Diagram sources**
- [regime_radar.py:12-26](file://market/regime_radar.py#L12-L26)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)

Important characteristics:
- Data completeness reflects valid sample size against expected candles.
- No statistically calibrated confidence probability is returned; confidence_type is explicitly not calibrated.
- Evidence strings explain which rules triggered the classification.
- Volume ratio is included as supporting context.

**Section sources**
- [regime_radar.py:12-26](file://market/regime_radar.py#L12-L26)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)
- [test_stage17_regime_radar.py:22-77](file://tests/test_stage17_regime_radar.py#L22-L77)

### Backend Intelligence API
The API endpoint retrieves candles from the bridge, runs the regime radar, and enriches the result with data age and freshness. It also provides an evidence market analysis endpoint that aggregates observed snapshot metrics and calculated analytics alongside regime evidence, conflicts, and risks.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "Intelligence API"
participant Bridge as "Bridge"
participant Radar as "RegimeRadar"
Client->>API : GET /intelligence/market-analysis/{symbol}
API->>Bridge : get_market_snapshot(symbol, market)
API->>Bridge : get_symbol_analytics(symbol, market, timeframe)
API->>Radar : classify_market_regime(candles, symbol, market, timeframe, expected_candles=100)
Radar-->>API : regime + evidence
API-->>Client : observed + calculated + regime + supporting_evidence + conflicting_evidence + risk_factors
```

**Diagram sources**
- [intelligence.py:78-142](file://src_tauri/backend/api/routes/intelligence.py#L78-L142)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)

Key outputs:
- Observed snapshot fields include price, volume, funding rate, open interest, and freshness.
- Calculated analytics include price change percent, historical volatility, ATR, volume ratios, and completeness.
- Supporting evidence lists regime rules and additional context.
- Conflicting evidence flags mismatches between short-window regime and longer-term daily change.
- Risk factors highlight stale data, insufficient regime data, and futures-specific funding rate caveats.

**Section sources**
- [intelligence.py:78-142](file://src_tauri/backend/api/routes/intelligence.py#L78-L142)

### Confidence Engine
The confidence engine calculates a signal confidence score from 0 to 1 using weighted components:
- Raw score weight: 0.6
- Risk-reward weight: 0.2
- Market regime weight: 0.2

Regime bonuses are applied per regime label, normalizing them to a 0–1 scale before weighting. This allows regime information to influence overall confidence without claiming a calibrated probability for the regime itself.

```mermaid
classDiagram
class ConfidenceEngine {
+calculate(signal) float
}
class Signal {
+raw_score float
+entry float
+stop_loss float
+take_profit list[float]
+regime string
}
ConfidenceEngine --> Signal : "uses"
```

**Diagram sources**
- [confidence_engine.py:1-44](file://intelligence/confidence_engine.py#L1-L44)

Behavioral notes:
- Risk-reward score is capped at 3:1.
- Regime bonus map assigns higher contributions to trending regimes and lower contributions to sideways/consolidating/volatile/unknown regimes.
- Final confidence is clamped to 1.0.

**Section sources**
- [confidence_engine.py:1-44](file://intelligence/confidence_engine.py#L1-L44)

### Regime Performance Analyzer
The performance analyzer groups completed trades by historical regime observations and computes:
- Trade count and sample status.
- Net return percent and net PnL.
- Max drawdown and max drawdown percent.
- Win rate percent and profit factor.
- Average holding hours.

It requires regime observations to be calculated without future information and marks samples below a minimum threshold as insufficient.

```mermaid
flowchart TD
Start(["Trades + Regime Observations"]) --> Filter["Filter CLOSED trades and valid fields"]
Filter --> Match["Match each trade entry_time to last known regime"]
Match --> Group["Group by regime"]
Group --> Metrics["Compute net_pnl, notional, holding_hours"]
Metrics --> Stats["Compute return, drawdown, win_rate, profit_factor, avg_holding_hours"]
Stats --> Result["Return per-regime metrics + unclassified_trades + status"]
```

**Diagram sources**
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)

Validation highlights:
- Trades without prior regime observations are counted as unclassified.
- Profit factor is undefined when there are no losses.
- Drawdown is computed on the configured initial capital and the filtered sequence of trades within each regime.

**Section sources**
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)
- [test_stage17_regime_performance.py:7-43](file://tests/test_stage17_regime_performance.py#L7-L43)

### Drift Monitor and Transition Detection
The drift monitor tracks regime stability and generates alerts when:
- Regime changes too frequently (instability).
- An adverse regime persists beyond a configured threshold.

It maintains a regime history, resets stability counters on regime changes, and computes elapsed days since the start of a regime.

```mermaid
stateDiagram-v2
[*] --> Stable
Stable --> Changing : "regime changes"
Changing --> Stable : "no further changes"
Stable --> AlertInstability : "too many changes in recent periods"
Stable --> AlertAdverse : "extended adverse regime duration"
AlertInstability --> Stable : "stabilizes"
AlertAdverse --> Stable : "regime improves"
```

**Diagram sources**
- [drift_monitor.py:533-589](file://monitoring/drift_monitor.py#L533-L589)

Operational implications:
- Instability alerts recommend reducing position sizes, diversifying strategies, verifying detection logic, and considering regime-agnostic approaches.
- Adverse regime alerts recommend defensive risk controls, reduced leverage, and focusing on regime-appropriate strategies.

**Section sources**
- [drift_monitor.py:533-589](file://monitoring/drift_monitor.py#L533-L589)

## Dependency Analysis
The regime detection system has clear dependencies:
- RegimeDetector depends on MomentumAnalyzer and VolatilityAnalyzer.
- RegimeRadar depends only on pure Python math operations and does not import external analyzers.
- The Intelligence API depends on the bridge for market data and calls RegimeRadar.
- ConfidenceEngine consumes regime labels from signals.
- RegimePerformance depends on trade records and regime observation timestamps.
- DriftMonitor observes regime sequences and emits alerts.

```mermaid
graph LR
RD["RegimeDetector"] --> MA["MomentumAnalyzer"]
RD --> VA["VolatilityAnalyzer"]
RR["RegimeRadar"] --> API["Intelligence API"]
API --> CE["ConfidenceEngine"]
RP["RegimePerformance"] --> DM["DriftMonitor"]
```

**Diagram sources**
- [regime_detector.py:6-7](file://market/regime_detector.py#L6-L7)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)
- [intelligence.py:45-142](file://src_tauri/backend/api/routes/intelligence.py#L45-L142)
- [confidence_engine.py:1-44](file://intelligence/confidence_engine.py#L1-L44)
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)
- [drift_monitor.py:533-589](file://monitoring/drift_monitor.py#L533-L589)

**Section sources**
- [regime_detector.py:6-7](file://market/regime_detector.py#L6-L7)
- [regime_radar.py:29-102](file://market/regime_radar.py#L29-L102)
- [intelligence.py:45-142](file://src_tauri/backend/api/routes/intelligence.py#L45-L142)
- [confidence_engine.py:1-44](file://intelligence/confidence_engine.py#L1-L44)
- [regime_performance.py:13-104](file://learning/regime_performance.py#L13-L104)
- [drift_monitor.py:533-589](file://monitoring/drift_monitor.py#L533-L589)

## Performance Considerations
- Time complexity:
  - SMA computation is linear in the window length.
  - Realized volatility over 20 candles is constant-time relative to the fixed window.
  - Volume ratio is O(1) after computing the average.
  - RegimeDetector’s detect method is O(n) due to SMA calculations and bandwidth computation.
- Memory usage:
  - Minimal extra memory beyond input arrays and small indicator buffers.
- Numerical safety:
  - Inputs are validated for finiteness and positivity where applicable.
  - Edge cases like zero means or zero denominators are guarded.
- Scalability:
  - The regime radar is lightweight and suitable for real-time evaluation per candle close.
  - Drift monitoring maintains a bounded history for instability detection.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Insufficient data:
  - Symptom: Regime radar returns INSUFFICIENT_DATA with low data_completeness.
  - Resolution: Increase expected_candles or ensure sufficient valid OHLCV rows are provided.
  - Reference: [regime_radar.py:53-55](file://market/regime_radar.py#L53-L55), [test_stage17_regime_radar.py:22-31](file://tests/test_stage17_regime_radar.py#L22-L31)

- Invalid OHLCV rows:
  - Symptom: Sample count drops below expected; data_completeness reflects valid rows.
  - Resolution: Clean NaN values, negative volumes, and inconsistent high/low relationships.
  - Reference: [regime_radar.py:12-26](file://market/regime_radar.py#L12-L26), [test_stage17_regime_radar.py:47-57](file://tests/test_stage17_regime_radar.py#L47-L57)

- Misclassification due to flat prices:
  - Symptom: Constant price yields LOW_VOLATILITY instead of trend.
  - Resolution: Recognize that low volatility takes precedence; consider filtering out non-tradable instruments during compression.
  - Reference: [regime_radar.py:73-78](file://market/regime_radar.py#L73-L78), [test_stage17_regime_radar.py:60-67](file://tests/test_stage17_regime_radar.py#L60-L67)

- Stale or unavailable market data:
  - Symptom: Data freshness is STALE or UNKNOWN; risk factors indicate stale snapshots.
  - Resolution: Re-evaluate on new candle close; verify exchange connectivity and data pipelines.
  - Reference: [intelligence.py:123-128](file://src_tauri/backend/api/routes/intelligence.py#L123-L128)

- Frequent regime changes:
  - Symptom: Drift monitor triggers instability alert.
  - Resolution: Reduce position sizes, diversify strategies, verify detection logic, or adopt regime-agnostic tactics.
  - Reference: [drift_monitor.py:546-567](file://monitoring/drift_monitor.py#L546-L567)

- Extended adverse regime:
  - Symptom: Drift monitor warns about prolonged adverse regime.
  - Resolution: Activate defensive risk controls, reduce leverage, focus on regime-appropriate strategies.
  - Reference: [drift_monitor.py:569-585](file://monitoring/drift_monitor.py#L569-L585)

**Section sources**
- [regime_radar.py:12-26](file://market/regime_radar.py#L12-L26)
- [regime_radar.py:53-78](file://market/regime_radar.py#L53-L78)
- [intelligence.py:123-128](file://src_tauri/backend/api/routes/intelligence.py#L123-L128)
- [drift_monitor.py:546-585](file://monitoring/drift_monitor.py#L546-L585)
- [test_stage17_regime_radar.py:22-67](file://tests/test_stage17_regime_radar.py#L22-L67)

## Conclusion
The regime detection system combines simple, interpretable rules with explicit evidence and data sufficiency checks. The baseline detector offers fast classification using momentum and volatility indicators, while the regime radar provides richer diagnostics for decision support. The backend API integrates these capabilities into a cohesive evidence summary, and the confidence engine allows regime context to influence broader signal scoring without implying calibrated probabilities. Post-trade analysis and drift monitoring help evaluate regime-conditioned performance and manage transition risks.

For robust deployment:
- Use the regime radar for transparent, auditable classifications.
- Treat regime labels as descriptive context, not forecasts.
- Apply adaptive risk controls during instability or adverse regimes.
- Calibrate strategy parameters per regime using historical performance analysis.
- Continuously validate data quality and freshness to avoid false signals.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Practical Examples of Regime-Aware Strategies
- Trend-following in UPTREND/DOWNTREND:
  - Enter positions aligned with the detected trend.
  - Reduce position size when drift monitor flags instability.
  - Exit when regime switches to RANGE_BOUND or LOW_VOLATILITY.
- Mean-reversion in RANGE_BOUND:
  - Fade extremes near Bollinger Bands or SMA deviations.
  - Avoid trading during HIGH_VOLATILITY unless volatility breakout rules apply.
- Volatility breakout in HIGH_VOLATILITY:
  - Use wider stops and smaller position sizes.
  - Monitor for contraction back to RANGE_BOUND before re-entering mean-reversion setups.

[No sources needed since this section provides general guidance]

### Parameter Calibration Methods
- Threshold tuning:
  - Adjust realized volatility thresholds (e.g., 2.5% and 0.45%) based on asset-specific distributions.
  - Tune slope thresholds (e.g., ±0.5%) to reflect timeframe volatility profiles.
- Window selection:
  - Use shorter windows for intraday timeframes and longer windows for swing/timeframe alignment.
- Minimum sample requirements:
  - Set minimum_sample to ensure statistically meaningful regime performance aggregation.

[No sources needed since this section provides general guidance]

### Backtesting Approaches for Regime-Based Systems
- Historical regime association:
  - Ensure regime labels are computed using only data available at or before trade entry.
  - Use regime_performance to aggregate metrics per regime and assess sample adequacy.
- Walk-forward validation:
  - Evaluate regime stability across rolling windows and track drift alerts.
- Conflict handling:
  - Incorporate conflicting evidence (e.g., mismatch between short-window regime and longer-term change) as a filter or penalty.

**Section sources**
- [regime_performance.py:1-10](file://learning/regime_performance.py#L1-L10)
- [regime_performance.py:91-95](file://learning/regime_performance.py#L91-L95)
- [intelligence.py:117-121](file://src_tauri/backend/api/routes/intelligence.py#L117-L121)