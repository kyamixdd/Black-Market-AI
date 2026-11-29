# Breakout Strategy

<cite>
**Referenced Files in This Document**
- [breakout.py](file://strategies/breakout.py)
- [base_strategy.py](file://strategies/base_strategy.py)
- [volatility_analyzer.py](file://market/volatility_analyzer.py)
- [volume_analyzer.py](file://market/volume_analyzer.py)
- [backtest_engine.py](file://learning/backtest_engine.py)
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
This document explains the BreakoutStrategy implementation used by the system to detect price breakouts from consolidation zones using historical price action and volume confirmation. It covers how support and resistance levels are derived, how breakout signals are generated, how volatility is used for stop-loss placement and profit targets, and how the strategy integrates with the broader backtesting and intelligence pipeline.

The strategy focuses on:
- Detecting a recent consolidation range using high/low extremes over a lookback window.
- Requiring volume expansion at the moment of breakout.
- Using Average True Range (ATR) for dynamic risk management.
- Producing structured signals with entry, stop-loss, multiple take-profit levels, confidence, and reasons.

## Project Structure
The breakout logic lives under the strategies package and relies on shared market analyzers for volatility and volume. Backtesting integration is provided by the learning module.

```mermaid
graph TB
subgraph "Strategies"
BS["BreakoutStrategy<br/>strategies/breakout.py"]
BSTRAT["BaseStrategy<br/>strategies/base_strategy.py"]
end
subgraph "Market Analyzers"
VA["VolatilityAnalyzer<br/>market/volatility_analyzer.py"]
VOLA["VolumeAnalyzer<br/>market/volume_analyzer.py"]
end
subgraph "Backtesting"
BTE["BacktestConfig<br/>learning/backtest_engine.py"]
end
subgraph "Tests"
TINT["test_intelligence.py<br/>tests/test_intelligence.py"]
end
BS --> BSTRAT
BS --> VA
BS --> VOLA
TINT --> BS
BTE --> BS
```

**Diagram sources**
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [backtest_engine.py:42-59](file://learning/backtest_engine.py#L42-L59)
- [test_intelligence.py:48-67](file://tests/test_intelligence.py#L48-L67)

**Section sources**
- [breakout.py:1-55](file://strategies/breakout.py#L1-L55)
- [base_strategy.py:1-50](file://strategies/base_strategy.py#L1-L50)
- [volatility_analyzer.py:1-42](file://market/volatility_analyzer.py#L1-L42)
- [volume_analyzer.py:1-66](file://market/volume_analyzer.py#L1-L66)
- [backtest_engine.py:42-59](file://learning/backtest_engine.py#L42-L59)
- [test_intelligence.py:48-67](file://tests/test_intelligence.py#L48-L67)

## Core Components
- BreakoutStrategy: Implements the breakout detection logic and signal generation.
- BaseStrategy: Provides common utilities such as parameter access and standardized signal creation.
- VolatilityAnalyzer: Computes ATR and Bollinger Bands; the strategy uses ATR for risk management.
- VolumeAnalyzer: Computes average volume and detects volume expansion; the strategy requires volume expansion for breakout confirmation.
- BacktestConfig: Defines backtesting configuration including default inclusion of the breakout strategy.
- Test harness: Demonstrates expected behavior when constructing consolidation and breakout patterns.

Key responsibilities:
- Consolidation detection via recent highs/lows.
- Breakout direction determination (bullish or bearish).
- Volume expansion validation.
- ATR-based stop-loss and multi-level take-profit calculation.
- Signal structuring with confidence and human-readable reasons.

**Section sources**
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [backtest_engine.py:42-59](file://learning/backtest_engine.py#L42-L59)
- [test_intelligence.py:48-67](file://tests/test_intelligence.py#L48-L67)

## Architecture Overview
The strategy consumes OHLCV data for a fixed timeframe, identifies a consolidation zone, checks for breakout and volume confirmation, computes ATR, and returns a structured signal.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Strat as "BreakoutStrategy.analyze"
participant VolAna as "VolumeAnalyzer"
participant VolatAna as "VolatilityAnalyzer"
participant Base as "BaseStrategy._make_signal"
Caller->>Strat : analyze(symbol, market, ohlc_data)
Strat->>Strat : extract 15m OHLCV
Strat->>Strat : compute res/sup from lookback window
Strat->>VolAna : volume_expansion(volumes, 20, 1.3)
VolAna-->>Strat : bool
alt Bullish breakout
Strat->>VolatAna : atr(highs, lows, closes, atr_period)
VolatAna-->>Strat : atr
Strat->>Base : _make_signal(..., LONG, sl, tp, score, reasons)
Base-->>Strat : signal dict
Strat-->>Caller : signal
else Bearish breakout
Strat->>VolatAna : atr(highs, lows, closes, atr_period)
VolatAna-->>Strat : atr
Strat->>Base : _make_signal(..., SHORT/SELL, sl, tp, score, reasons)
Base-->>Strat : signal dict
Strat-->>Caller : signal
else No breakout
Strat-->>Caller : None
end
```

**Diagram sources**
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [volume_analyzer.py:18-26](file://market/volume_analyzer.py#L18-L26)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)
- [base_strategy.py:32-50](file://strategies/base_strategy.py#L32-L50)

## Detailed Component Analysis

### BreakoutStrategy Logic
The strategy performs the following steps:
- Timeframe selection: Uses the 15-minute timeframe. If unavailable, it returns no signal.
- Data validation: Requires at least 30 bars to proceed.
- Consolidation detection:
  - Lookback window: 20 bars.
  - Resistance level: maximum high within the lookback window.
  - Support level: minimum low within the lookback window.
- Breakout conditions:
  - Bullish: latest close above resistance.
  - Bearish: latest close below support.
- Volume confirmation:
  - Requires volume expansion over the last bar compared to the average of the prior 20 bars, with a threshold multiplier of 1.3.
- Risk management:
  - Computes ATR using a configurable period (default 14).
  - Stop-loss:
    - Long: resistance minus one ATR.
    - Short: support plus one ATR.
  - Take-profits:
    - Two levels: approximately 2.5x ATR and 5x ATR from entry, in the direction of the trade.
- Signal construction:
  - Direction: LONG for bullish, SHORT for futures markets, SELL otherwise.
  - Confidence: fixed raw score mapped to a normalized confidence value.
  - Reasons: includes textual indicators such as “Resistance breakout” or “Support breakout” and “Volume expansion confirmed”.

```mermaid
flowchart TD
Start(["analyze()"]) --> TFCheck["Check '15m' timeframe exists"]
TFCheck --> |No| ReturnNone["Return None"]
TFCheck --> |Yes| LoadData["Load OHLCV arrays"]
LoadData --> LenCheck{"len(closes) >= 30?"}
LenCheck --> |No| ReturnNone
LenCheck --> |Yes| CalcLevels["Compute res = max(highs[-21:-1])<br/>sup = min(lows[-21:-1])"]
CalcLevels --> VolExp["VolumeExpansion(volumes, 20, 1.3)"]
VolExp --> CheckBull{"latest > res ?"}
CheckBull --> |Yes| ATRL["ATR(highs,lows,closes,atr_period)"]
ATRL --> SLTP["SL = res - ATR<br/>TP = [entry + 2.5*ATR, entry + 5*ATR]"]
SLTP --> SignalLong["Create LONG signal"]
CheckBull --> |No| CheckBear{"latest < sup ?"}
CheckBear --> |Yes| ATRS["ATR(highs,lows,closes,atr_period)"]
ATRS --> SLTPShort["SL = sup + ATR<br/>TP = [entry - 2.5*ATR, entry - 5*ATR]"]
SLTPShort --> SignalShort["Create SHORT/SELL signal"]
CheckBear --> |No| EndNone["Return None"]
SignalLong --> EndSignal["Return signal"]
SignalShort --> EndSignal
```

**Diagram sources**
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [volume_analyzer.py:18-26](file://market/volume_analyzer.py#L18-L26)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)

**Section sources**
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)

### BaseStrategy Utilities
- Parameter access: The strategy reads tunable parameters through a helper that falls back to defaults if not overridden.
- Signal factory: Produces standardized signal dictionaries containing identifiers, metadata, entry/exit levels, confidence, and reasons.

Implications:
- Parameters can be injected by the evolution or experiment engine without changing core logic.
- All signals share a consistent schema, simplifying downstream processing and reporting.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)

### VolatilityAnalyzer Usage
- ATR computation:
  - Calculates True Range series from highs, lows, and previous closes.
  - Returns an exponential moving average of TR over the specified period.
- Bollinger Bands:
  - Available but not directly used by the breakout strategy; useful for other strategies or analysis.

Risk management impact:
- ATR determines stop-loss distance and scales take-profit levels proportionally, adapting to current market volatility.

**Section sources**
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)
- [volatility_analyzer.py:26-42](file://market/volatility_analyzer.py#L26-L42)

### VolumeAnalyzer Usage
- Volume expansion:
  - Compares the most recent volume to the average of the preceding window.
  - Returns true only if the latest volume exceeds the average multiplied by a threshold.
- Other utilities:
  - Average volume, volume trend, recent trade activity, VWAP.

Breakout confirmation:
- Ensures breakouts are accompanied by meaningful participation, reducing false signals during thin trading.

**Section sources**
- [volume_analyzer.py:18-26](file://market/volume_analyzer.py#L18-L26)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

### Backtesting Integration
- Default strategy list:
  - Includes “breakout” among the strategies evaluated by default.
- Configuration fields:
  - Timeframes, symbols, markets, confidence thresholds, regime filters, and parameter grids enable sensitivity analysis and walk-forward validation.

Practical usage:
- Tests demonstrate running backtests with breakout enabled and verifying metric outputs and attribution structures.

**Section sources**
- [backtest_engine.py:42-59](file://learning/backtest_engine.py#L42-L59)
- [test_backtest_phase16.py:140-178](file://tests/test_backtest_phase16.py#L140-L178)

### Example Signal Generation
The test suite constructs a sideways pattern followed by breakout candles with elevated volume. When analyzed, the strategy produces a breakout signal with:
- Strategy name: “breakout”
- Direction: appropriate side based on breakout direction and market type
- Entry, stop-loss, and take-profit levels computed per the rules described above

This validates the expected behavior and ensures the signal structure is correct.

**Section sources**
- [test_intelligence.py:48-67](file://tests/test_intelligence.py#L48-L67)

## Dependency Analysis
The breakout strategy depends on:
- BaseStrategy for parameter handling and signal creation.
- VolumeAnalyzer for volume expansion detection.
- VolatilityAnalyzer for ATR computation.

```mermaid
classDiagram
class BaseStrategy {
+string name
+dict params
+_p(key, default) Any
+analyze(symbol, market, ohlc_data) dict|None
+_make_signal(...) dict
}
class BreakoutStrategy {
+__init__()
+analyze(symbol, market, ohlc_data) dict|None
}
class VolatilityAnalyzer {
+atr(highs, lows, closes, period) float
+bollinger_bands(closes, period, std_devs) dict
}
class VolumeAnalyzer {
+avg_volume(volumes, window) float
+volume_expansion(volumes, window, threshold) bool
+volume_trend(volumes, window) string
+recent_trade_activity(trades, window_seconds) float
+vwap(closes, volumes, period) float
}
BreakoutStrategy --|> BaseStrategy : "extends"
BreakoutStrategy --> VolatilityAnalyzer : "uses ATR"
BreakoutStrategy --> VolumeAnalyzer : "uses volume expansion"
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

**Section sources**
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

## Performance Considerations
- Timeframe dependency:
  - The strategy is hardcoded to use the 15-minute timeframe. This affects responsiveness and noise characteristics.
- Lookback window:
  - A 20-bar consolidation window balances stability and recency; shorter windows may increase false breakouts, longer windows may delay entries.
- Volume threshold:
  - The 1.3x multiplier helps filter weak breakouts; higher values reduce false positives but may miss valid moves in lower liquidity environments.
- ATR period:
  - Default 14 provides a standard volatility estimate; adjusting this changes stop-loss tightness and take-profit scaling.
- Computational complexity:
  - Each call processes a fixed-size window and computes simple statistics; overhead is minimal and suitable for real-time evaluation.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- No signal returned:
  - Missing 15-minute timeframe in input data.
  - Insufficient history (fewer than 30 bars).
  - No volume expansion detected.
  - ATR calculation fails due to insufficient data or invalid inputs.
- Excessive false breakouts:
  - Lower the volume expansion threshold or require additional confirmation (e.g., closing beyond the level rather than just touching).
- Whipsaw scenarios:
  - Increase the consolidation lookback window to ensure stronger ranges.
  - Tighten stop-loss relative to ATR or add a retest requirement before entry.
- Inconsistent results across timeframes:
  - Adjust timeframe-specific parameters; consider testing multiple timeframes separately.

Operational checks:
- Validate OHLCV arrays have equal lengths and non-null values.
- Ensure ATR period does not exceed available data length.
- Confirm volume expansion threshold aligns with asset liquidity profiles.

**Section sources**
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [volume_analyzer.py:18-26](file://market/volume_analyzer.py#L18-L26)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)

## Conclusion
The BreakoutStrategy implements a clear and efficient breakout detection mechanism grounded in historical consolidation, volume confirmation, and volatility-adjusted risk management. Its design emphasizes simplicity and robustness, making it suitable for both live trading and backtesting workflows. By tuning the ATR period, volume threshold, and consolidation window, traders can adapt the strategy to different assets and market regimes while maintaining disciplined risk controls.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Configuration Parameters
- Timeframe: Fixed at “15m”.
- Consolidation lookback: 20 bars.
- Volume expansion:
  - Window: 20 bars.
  - Threshold multiplier: 1.3.
- ATR period: Configurable via parameter key “atr_period”, default 14.
- Stop-loss:
  - Long: resistance minus one ATR.
  - Short: support plus one ATR.
- Take-profit:
  - Two levels: approximately 2.5x ATR and 5x ATR from entry.
- Confidence:
  - Raw score maps to a normalized confidence value.

These parameters can be adjusted through the strategy’s parameter interface, enabling optimization and sensitivity analysis within the backtesting framework.

**Section sources**
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [base_strategy.py:20-23](file://strategies/base_strategy.py#L20-L23)

### Practical Examples
- Signal generation example:
  - Construct a sideways price series followed by breakout candles with increased volume.
  - Run the strategy analyzer and verify the returned signal contains expected fields and directions.
- Backtesting setup:
  - Include “breakout” in the strategies list.
  - Configure timeframes, symbols, markets, and confidence thresholds.
  - Evaluate metrics such as total return, win rate, profit factor, drawdown, Sharpe, Sortino, and Calmar.

**Section sources**
- [test_intelligence.py:48-67](file://tests/test_intelligence.py#L48-L67)
- [backtest_engine.py:42-59](file://learning/backtest_engine.py#L42-L59)