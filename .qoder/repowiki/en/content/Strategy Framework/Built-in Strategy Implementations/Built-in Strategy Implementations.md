# Built-in Strategy Implementations

<cite>
**Referenced Files in This Document**
- [momentum.py](file://strategies/momentum.py)
- [breakout.py](file://strategies/breakout.py)
- [base_strategy.py](file://strategies/base_strategy.py)
- [all_strategies.py](file://strategies/all_strategies.py)
- [intelligence_core.py](file://intelligence/intelligence_core.py)
- [backtest_engine.py](file://learning/backtest_engine.py)
- [strategy_lab.py](file://learning/strategy_lab.py)
- [momentum_analyzer.py](file://market/momentum_analyzer.py)
- [volatility_analyzer.py](file://market/volatility_analyzer.py)
- [volume_analyzer.py](file://market/volume_analyzer.py)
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
This document explains the built-in trading strategy implementations with a focus on:
- Momentum strategy: technical indicators (RSI, MACD, moving averages), trend-following signal logic, ATR-based position sizing and exits, and momentum exhaustion/reversal conditions.
- Breakout strategy: support/resistance detection, volume confirmation, volatility-based entry triggers, and stop-loss placement relative to breakout levels.
- Configuration parameters, valid ranges, and their performance impact.
- Code examples for instantiation, parameter tuning, and integration with the evaluation framework.
- Signal characteristics, typical use cases, favorable market conditions, and risk considerations.

## Project Structure
The strategies are implemented under the strategies package and integrate with market analyzers and the intelligence pipeline. The backtesting and lab frameworks provide evaluation and parameter tuning workflows.

```mermaid
graph TB
subgraph "Strategies"
MS["MomentumStrategy"]
BS["BreakoutStrategy"]
TS["TrendFollowingStrategy"]
MR["MeanReversionStrategy"]
RS["ReversalStrategy"]
end
subgraph "Market Analyzers"
MA["MomentumAnalyzer<br/>RSI, MACD, SMA, EMA, ADX"]
VA["VolatilityAnalyzer<br/>ATR, Bollinger Bands"]
VOA["VolumeAnalyzer<br/>Expansion, Trend, VWAP"]
end
subgraph "Evaluation & Integration"
IC["IntelligenceCore"]
BE["HistoricalBacktester"]
SL["StrategyLab"]
end
MS --> MA
MS --> VA
BS --> VA
BS --> VOA
TS --> MA
TS --> VA
MR --> VA
MR --> MA
RS --> MA
IC --> MS
IC --> BS
IC --> TS
IC --> MR
IC --> RS
BE --> MS
BE --> BS
BE --> TS
BE --> MR
BE --> RS
SL --> MS
SL --> BS
SL --> TS
SL --> MR
SL --> RS
```

**Diagram sources**
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [backtest_engine.py:126-138](file://learning/backtest_engine.py#L126-L138)
- [strategy_lab.py:22-28](file://learning/strategy_lab.py#L22-L28)

**Section sources**
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [backtest_engine.py:126-138](file://learning/backtest_engine.py#L126-L138)
- [strategy_lab.py:22-28](file://learning/strategy_lab.py#L22-L28)

## Core Components
- BaseStrategy: abstract base class providing parameter access via _p and a standardized signal factory _make_signal that normalizes confidence and metadata.
- MomentumStrategy: uses RSI and MACD for directional momentum; ATR for dynamic stop-loss and take-profit levels.
- BreakoutStrategy: detects consolidation boundaries using recent highs/lows; requires volume expansion; uses ATR for stops and targets.
- Additional strategies (trend following, mean reversion, reversal) demonstrate moving average alignment, Bollinger Bands + RSI, and extreme RSI reversals.

Key responsibilities:
- Signal generation: compute indicators, apply thresholds, produce structured signals.
- Risk management: ATR-based stops/targets; optional percentage or fixed notional sizing in evaluation frameworks.
- Integration: strategies return dicts consumed by IntelligenceCore and backtesting engines.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)

## Architecture Overview
The live signal pipeline and the historical backtesting pipeline both consume the same strategy implementations.

```mermaid
sequenceDiagram
participant CM as "CandleManager"
participant IC as "IntelligenceCore"
participant STRAT as "Strategy.analyze()"
participant DEC as "DecisionEngine"
CM-->>IC : Multi-timeframe OHLC data
IC->>STRAT : analyze(symbol, market, ohlc_data)
STRAT-->>IC : Signal dict or None
IC->>IC : regime, weight, deduplication
IC->>DEC : evaluate_signal(signal)
DEC-->>IC : processed outcome
```

**Diagram sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [base_strategy.py:32-50](file://strategies/base_strategy.py#L32-L50)

## Detailed Component Analysis

### Momentum Strategy
Purpose:
- Identify accelerating price movement and enter in the direction of momentum.
- Use RSI and MACD for trend strength and direction.
- Use ATR for dynamic risk management.

Technical indicators:
- RSI: computed over a configurable period; used to filter bullish (>55) and bearish (<45) regimes.
- MACD: fast/slow EMAs and signal line; requires positive/negative histogram and MACD above/below signal for LONG/SHORT respectively.
- Moving averages: available via MomentumAnalyzer.sma/ema; used by other strategies but not directly in this strategy’s entry logic.

Signal generation logic:
- LONG: RSI > 55, MACD histogram > 0, MACD > signal.
- SHORT: RSI < 45, MACD histogram < 0, MACD < signal.
- Entry is the latest close.
- Stop-loss: entry ± 2 × ATR depending on direction.
- Take-profits: two tiers at ±2×ATR and ±4×ATR from entry.
- Confidence score: raw_score equals RSI for LONG and 100 - RSI for SHORT; normalized to [0,1] by the base signal factory.

Position sizing:
- Not performed inside the strategy; size is determined by evaluation frameworks (backtester or lab).
- Backtester uses risk-per-trade percentage against entry-stop distance.
- Lab supports risk_pct or fixed_notional sizing with max position cap.

Exit conditions:
- Hard-coded stop-loss and take-profit levels per signal.
- In backtesting, exits are evaluated intrabar conservatively (stop first if both touched).
- No additional momentum-exhaustion exit beyond TP/SL; however, the strategy avoids new entries when momentum criteria fail.

Configuration parameters:
- rsi_period: integer, default 14. Typical range 7–21. Lower increases sensitivity; higher smooths noise.
- macd_fast: integer, default 12. Range 6–20. Faster reacts quicker but more whipsaw.
- macd_slow: integer, default 26. Range 20–50. Slower reduces false signals but lags.
- macd_signal: integer, default 9. Range 5–15. Shorter accelerates crossover detection.
- atr_period: integer, default 14. Range 7–21. Larger values stabilize stops; smaller tightens them.

Impact on performance:
- Tight ATR multiples reduce drawdown but increase premature exits.
- Aggressive MACD settings can increase trade frequency but may lower win rate in choppy markets.
- RSI thresholds define regime filters; widening them increases participation but risks counter-trend exposure.

Typical use cases and market conditions:
- Strong trending markets with clear momentum.
- Works best on timeframes where trends persist (e.g., 15m to 1h).
- Avoid in ranging or low-volatility environments without volume confirmation.

Risk considerations:
- Whipsaws during consolidations.
- Overexposure if leverage is high and ATR-based stops are too wide.
- Ensure sufficient data length (>=30 bars) to compute indicators reliably.

```mermaid
flowchart TD
Start(["Analyze"]) --> CheckTF["Check 15m data present and >=30 bars"]
CheckTF --> |No| ReturnNone["Return None"]
CheckTF --> |Yes| ComputeIndicators["Compute RSI and MACD"]
ComputeIndicators --> BullCheck{"RSI > 55 and MACD hist > 0 and MACD > signal?"}
BullCheck --> |Yes| LongEntry["Entry = latest close"]
LongEntry --> CalcATR["ATR(14)"]
CalcATR --> ATRValid{"ATR > 0?"}
ATRValid --> |No| ReturnNone
ATRValid --> |Yes| SetLongSLTP["SL = entry - 2*ATR<br/>TP1 = entry + 2*ATR<br/>TP2 = entry + 4*ATR"]
SetLongSLTP --> ReturnLong["Return LONG signal"]
BullCheck --> |No| BearCheck{"RSI < 45 and MACD hist < 0 and MACD < signal?"}
BearCheck --> |Yes| ShortEntry["Entry = latest close"]
ShortEntry --> CalcATR2["ATR(14)"]
CalcATR2 --> ATRValid2{"ATR > 0?"}
ATRValid2 --> |No| ReturnNone
ATRValid2 --> |Yes| SetShortSLTP["SL = entry + 2*ATR<br/>TP1 = entry - 2*ATR<br/>TP2 = entry - 4*ATR"]
SetShortSLTP --> ReturnShort["Return SHORT/SELL signal"]
BearCheck --> |No| ReturnNone
```

**Diagram sources**
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)
- [momentum_analyzer.py:12-58](file://market/momentum_analyzer.py#L12-L58)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)

**Section sources**
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [momentum_analyzer.py:12-58](file://market/momentum_analyzer.py#L12-L58)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)

### Breakout Strategy
Purpose:
- Detect price escaping consolidation and enter on confirmed breakouts.

Support/resistance detection:
- Resistance = maximum high over lookback window (default 20 bars excluding current).
- Support = minimum low over same window.
- Latest close compared to these levels determines breakout direction.

Volume confirmation:
- Volume expansion check compares latest volume to average over lookback window with threshold multiplier (default 1.3).
- Only proceeds if volume expansion is true.

Volatility-based entry triggers and risk management:
- ATR(14) used to set stop-loss and take-profit levels.
- LONG: SL = resistance - ATR; TP1 = entry + 2.5×ATR; TP2 = entry + 5×ATR.
- SHORT: SL = support + ATR; TP1 = entry - 2.5×ATR; TP2 = entry - 5×ATR.
- Fixed raw_score of 85.0 yields confidence 0.85 after normalization.

Configuration parameters:
- atr_period: integer, default 14. Range 7–21. Controls stop/target spacing.
- lookback: hard-coded to 20 bars for support/resistance.
- volume_window: hard-coded to 20 bars for average volume.
- volume_threshold: hard-coded to 1.3 multiplier.

Impact on performance:
- Higher volume thresholds reduce false breakouts but may miss weaker moves.
- Wider ATR multiples improve capture of extended moves but increase risk of larger drawdowns.
- Consolidation window length affects stability of S/R estimates; shorter windows react faster but are noisier.

Typical use cases and market conditions:
- Markets transitioning from consolidation to trend.
- Best with rising volume confirming the breakout.
- Less effective in choppy, low-volume environments.

Risk considerations:
- False breakouts and fake-outs require strict volume confirmation.
- Wide ATR-based stops can be costly in volatile assets; consider position sizing controls.
- Ensure adequate data history to compute meaningful S/R and volume metrics.

```mermaid
flowchart TD
StartB(["Analyze"]) --> CheckTFB["Check 15m data present and >=30 bars"]
CheckTFB --> |No| ReturnNoneB["Return None"]
CheckTFB --> |Yes| ComputeSR["Resistance = max(high[-21:-1])<br/>Support = min(low[-21:-1])"]
ComputeSR --> VolExp["Volume expansion over 20 bars vs threshold 1.3"]
VolExp --> |No| ReturnNoneB
VolExp --> |Yes| CalcATRB["ATR(14)"]
CalcATRB --> ATRValidB{"ATR > 0?"}
ATRValidB --> |No| ReturnNoneB
ATRValidB --> |Yes| Direction{"Close > Resistance or Close < Support?"}
Direction --> |Close > Res| LongB["LONG: SL = Res - ATR<br/>TP1 = Entry + 2.5*ATR<br/>TP2 = Entry + 5*ATR"]
Direction --> |Close < Sup| ShortB["SHORT/SELL: SL = Sup + ATR<br/>TP1 = Entry - 2.5*ATR<br/>TP2 = Entry - 5*ATR"]
LongB --> ReturnLongB["Return signal"]
ShortB --> ReturnShortB["Return signal"]
```

**Diagram sources**
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [volume_analyzer.py:18-26](file://market/volume_analyzer.py#L18-L26)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)

**Section sources**
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [volume_analyzer.py:18-26](file://market/volume_analyzer.py#L18-L26)
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)

### Base Strategy and Signal Factory
Responsibilities:
- Provide a uniform interface for all strategies via analyze().
- Expose _p(key, default) for tunable parameters with safe fallbacks.
- Generate standardized signal dictionaries including id, symbol, market, direction, timeframe, entry, stop_loss, take_profit, raw_score, confidence, reasons, and timestamp.

Implications:
- Strategies do not need to handle signal formatting; they focus on logic.
- Confidence is normalized from raw_score to [0,1].
- Parameter overrides can be applied experiment-wide through backtesting/lab frameworks.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)

### Additional Strategies (Context)
- TrendFollowingStrategy: uses SMA(20) and SMA(50) alignment with ATR-based stops/targets.
- MeanReversionStrategy: uses Bollinger Bands and RSI extremes.
- ReversalStrategy: uses extreme RSI thresholds for potential reversals.

These illustrate how moving averages, volatility bands, and RSI combine with ATR for risk management across different market regimes.

**Section sources**
- [all_strategies.py:13-105](file://strategies/all_strategies.py#L13-L105)
- [momentum_analyzer.py:60-75](file://market/momentum_analyzer.py#L60-L75)
- [volatility_analyzer.py:26-42](file://market/volatility_analyzer.py#L26-L42)

## Dependency Analysis
Strategies depend on analyzers for indicator computation and on the base class for signal creation. Evaluation frameworks instantiate strategies and feed them OHLC arrays.

```mermaid
classDiagram
class BaseStrategy {
+string name
+dict params
+analyze(symbol, market, ohlc_data) dict|None
+_p(key, default) Any
+_make_signal(...) dict
}
class MomentumStrategy {
+analyze(symbol, market, ohlc_data) dict|None
}
class BreakoutStrategy {
+analyze(symbol, market, ohlc_data) dict|None
}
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
class VolumeAnalyzer {
+avg_volume(volumes, window) float
+volume_expansion(volumes, window, threshold) bool
+volume_trend(volumes, window) string
+recent_trade_activity(trades, window_seconds) float
+vwap(closes, volumes, period) float
}
BaseStrategy <|-- MomentumStrategy
BaseStrategy <|-- BreakoutStrategy
MomentumStrategy --> MomentumAnalyzer : "uses"
MomentumStrategy --> VolatilityAnalyzer : "uses"
BreakoutStrategy --> VolatilityAnalyzer : "uses"
BreakoutStrategy --> VolumeAnalyzer : "uses"
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

**Section sources**
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [momentum_analyzer.py:11-119](file://market/momentum_analyzer.py#L11-L119)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [volume_analyzer.py:11-66](file://market/volume_analyzer.py#L11-L66)

## Performance Considerations
- Indicator computation complexity:
  - RSI and MACD are linear in number of bars; efficient for typical timeframes.
  - ATR is also linear and memory-light.
- Data requirements:
  - Momentum and breakout strategies require at least 30 bars; MACD needs additional warm-up due to signal line smoothing.
- Timeframe selection:
  - Both strategies target 15m; ensure sufficient candle coverage for reliable signals.
- Backtesting realism:
  - Historical simulation applies fees, slippage, spread, and funding (for futures).
  - Conservative intrabar exit checks prevent optimistic fills.
- Position sizing:
  - Backtester sizes by risk_per_trade_pct and caps leverage; lab supports fixed notional or risk_pct with max position percentage.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- No signals produced:
  - Insufficient data: ensure at least 30 bars on the required timeframe.
  - Indicator warm-up: MACD may need extra bars; extend history.
  - Thresholds too strict: adjust RSI thresholds or MACD parameters.
- Excessive trades or whipsaws:
  - Increase ATR period or tighten volume threshold for breakouts.
  - Widen RSI thresholds or add regime filters.
- Poor risk-reward:
  - Verify stop-loss and take-profit distances; ensure RR >= 0.5 in backtester validation.
- Data integrity warnings:
  - Without an integrity guardian, data_freshness is UNKNOWN; attach a guardian for LIVE claims.

Operational checks:
- Validate OHLC arrays have correct shapes and non-negative volumes.
- Confirm strategy-specific minimum bar counts before calling analyze().
- Use tests to verify expected behavior for momentum and breakout patterns.

**Section sources**
- [intelligence_core.py:61-126](file://intelligence/intelligence_core.py#L61-L126)
- [backtest_engine.py:431-446](file://learning/backtest_engine.py#L431-L446)
- [test_intelligence.py:30-68](file://tests/test_intelligence.py#L30-L68)

## Conclusion
The momentum and breakout strategies implement robust, interpretable rules grounded in widely used technical indicators and volatility-aware risk management. They integrate cleanly into both live signal generation and historical evaluation pipelines. Proper parameter tuning, data hygiene, and conservative exit handling are essential to achieving stable performance across varying market regimes.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Configuration Parameters Summary

- MomentumStrategy
  - rsi_period: integer, default 14, typical range 7–21.
  - macd_fast: integer, default 12, range 6–20.
  - macd_slow: integer, default 26, range 20–50.
  - macd_signal: integer, default 9, range 5–15.
  - atr_period: integer, default 14, range 7–21.

- BreakoutStrategy
  - atr_period: integer, default 14, range 7–21.
  - lookback: integer, hard-coded 20.
  - volume_window: integer, hard-coded 20.
  - volume_threshold: float, hard-coded 1.3.

- Evaluation Frameworks
  - BacktestConfig
    - risk_per_trade_pct: float, typical 0.5–2.0.
    - max_leverage: float, typical 1.0–5.0.
    - min_confidence: float, typical 0.5–0.8.
    - timeframes: list[str], e.g., ["15m","1h","4h"].
  - LabConfig
    - sizing_mode: "risk_pct" or "fixed_notional".
    - risk_per_trade_pct: float, typical 0.5–2.0.
    - fixed_notional: float, >0.
    - max_position_pct: float, 0.01–100.
    - fee_rate/spread_bps/slippage_bps/funding_rate: numeric, market-dependent defaults.

**Section sources**
- [momentum.py:26-32](file://strategies/momentum.py#L26-L32)
- [breakout.py:35-51](file://strategies/breakout.py#L35-L51)
- [backtest_engine.py:42-59](file://learning/backtest_engine.py#L42-L59)
- [strategy_lab.py:31-47](file://learning/strategy_lab.py#L31-L47)

### Code Examples

- Instantiation and basic usage in live pipeline:
  - Create strategies and run analysis via IntelligenceCore.
  - See test coverage for patterned inputs and assertions.

- Parameter tuning in backtesting:
  - Apply flat evolution-space keys (e.g., "rsi_period", "atr_period") to all strategies via set_strategy_params.
  - Run backtest with BacktestConfig and inspect metrics and parameter sensitivity.

- Deterministic lab evaluation:
  - Use run_strategy_lab with LabConfig and strategy_parameters to control min_score and sizing mode.

For concrete code paths, refer to:
- Live pipeline tests: [test_intelligence.py:30-68](file://tests/test_intelligence.py#L30-L68)
- Backtester parameter application: [backtest_engine.py:151-161](file://learning/backtest_engine.py#L151-L161)
- Strategy lab execution: [strategy_lab.py:159-176](file://learning/strategy_lab.py#L159-L176)

**Section sources**
- [test_intelligence.py:30-68](file://tests/test_intelligence.py#L30-L68)
- [backtest_engine.py:151-161](file://learning/backtest_engine.py#L151-L161)
- [strategy_lab.py:159-176](file://learning/strategy_lab.py#L159-L176)