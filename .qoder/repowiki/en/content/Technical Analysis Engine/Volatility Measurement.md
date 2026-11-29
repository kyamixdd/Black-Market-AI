# Volatility Measurement

<cite>
**Referenced Files in This Document**
- [volatility_analyzer.py](file://market/volatility_analyzer.py)
- [regime_detector.py](file://market/regime_detector.py)
- [regime_radar.py](file://market/regime_radar.py)
- [analytics.py](file://market/analytics.py)
- [adaptive_risk.py](file://risk/adaptive_risk.py)
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [simulator.py](file://paper_trading/simulator.py)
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
This document explains the volatility measurement system used by the project to quantify price variability, detect market regimes, and support risk-aware trading decisions. The implementation focuses on deterministic, interpretable calculations rather than black-box models. It covers:

- Realized volatility estimation from close-to-close returns.
- Average True Range (ATR) for intraday or candle-based volatility.
- Bollinger Band width as a relative volatility measure.
- Rule-based regime detection for high/low volatility, trending, consolidating, and sideways environments.
- Integration with adaptive risk controls and position sizing.

The goal is to provide clear mathematical foundations, parameter sensitivity guidance, and practical applications for traders and portfolio systems.

## Project Structure
The volatility-related logic is primarily located under the `market` package, with risk integration under `risk` and paper-trading execution under `paper_trading`. Tests validate core behavior.

```mermaid
graph TB
VA["VolatilityAnalyzer<br/>ATR, Bollinger Bands"] --> RD["RegimeDetector<br/>Trend + volatility regime"]
RR["RegimeRadar<br/>Rule-based classification"] --> |uses realized vol| RR
AN["Market Analytics<br/>Historical volatility"] --> |returns % vol| AR["AdaptiveRiskEngine"]
RD --> |regime labels| ORCH["Orchestrator / Strategy Selector"]
AR --> |risk actions| SIM["Paper Trading Simulator"]
RM["RiskManager<br/>Position sizing & leverage"] --> SIM
```

**Diagram sources**
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [regime_radar.py:29-101](file://market/regime_radar.py#L29-L101)
- [analytics.py:17-25](file://market/analytics.py#L17-L25)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [simulator.py:211-231](file://paper_trading/simulator.py#L211-L231)

**Section sources**
- [volatility_analyzer.py:1-42](file://market/volatility_analyzer.py#L1-L42)
- [regime_detector.py:1-50](file://market/regime_detector.py#L1-L50)
- [regime_radar.py:1-102](file://market/regime_radar.py#L1-L102)
- [analytics.py:1-90](file://market/analytics.py#L1-L90)
- [adaptive_risk.py:1-800](file://risk/adaptive_risk.py#L1-L800)
- [risk_manager.py:1-124](file://paper_trading/risk_manager.py#L1-L124)
- [simulator.py:211-231](file://paper_trading/simulator.py#L211-L231)

## Core Components
- VolatilityAnalyzer: Computes ATR and Bollinger Bands, including bandwidth as a normalized volatility metric.
- RegimeDetector: Classifies market state using moving averages, Bollinger Band width, and volatility regime comparison.
- RegimeRadar: Provides rule-based regime classification with explicit evidence and data sufficiency checks.
- Market Analytics: Calculates historical volatility as a percent from log returns over a window.
- AdaptiveRiskEngine: Consumes volatility inputs and other risk factors to determine risk levels and mitigation actions.
- RiskManager: Implements position sizing based on stop distance and risk budget, and validates leverage.
- Paper Trading Simulator: Uses adaptive risk and RiskManager to compute order quantities and leverage.

Key responsibilities:
- Quantify volatility via ATR, realized volatility, and Bollinger Band width.
- Detect regimes such as HIGH_VOLATILITY, LOW_VOLATILITY, UPTREND, DOWNTREND, RANGE_BOUND, CONSOLIDATING, VOLATILE, SIDEWAYS, EXPANDING, CONTRACTING.
- Feed volatility into risk assessment and position sizing.

**Section sources**
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [regime_radar.py:29-101](file://market/regime_radar.py#L29-L101)
- [analytics.py:17-25](file://market/analytics.py#L17-L25)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [simulator.py:211-231](file://paper_trading/simulator.py#L211-L231)

## Architecture Overview
The volatility pipeline transforms raw OHLCV data into actionable signals and risk parameters:

1. Raw candles are validated and filtered.
2. Realized volatility and ATR are computed.
3. Bollinger Band width provides a normalized volatility signal.
4. Regime detectors classify market conditions.
5. Adaptive risk engine evaluates volatility alongside drawdown, correlation, concentration, funding, liquidation distance, daily loss, data quality, and system health.
6. Position sizing uses stop distance and risk budget; leverage is validated and optionally reduced by adaptive risk.

```mermaid
sequenceDiagram
participant Data as "Candle Data"
participant Radar as "RegimeRadar"
participant VA as "VolatilityAnalyzer"
participant RD as "RegimeDetector"
participant AR as "AdaptiveRiskEngine"
participant SIM as "Paper Trading Simulator"
participant RM as "RiskManager"
Data->>Radar : Validated candles
Radar->>Radar : Compute SMA, slope, realized vol
Radar-->>Data : Regime + evidence
Data->>VA : Highs, Lows, Closes
VA-->>RD : ATR, Bollinger Bands
RD-->>SIM : Regime label
SIM->>AR : Portfolio value, positions, current_volatility
AR-->>SIM : Risk level, actions
SIM->>RM : Calculate position size
RM-->>SIM : Quantity, validated leverage
```

**Diagram sources**
- [regime_radar.py:29-101](file://market/regime_radar.py#L29-L101)
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [simulator.py:211-231](file://paper_trading/simulator.py#L211-L231)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)

## Detailed Component Analysis

### Volatility Calculation Methods

#### Average True Range (ATR)
- Purpose: Captures typical price movement per period, including gaps via prior close comparisons.
- Inputs: Highs, lows, closes, period.
- Logic:
  - Compute True Range per candle as the maximum of intra-candle range and gap ranges.
  - Use an initial mean over the first period, then exponentially smooth with the specified period.
- Output: Single float representing smoothed ATR.

Complexity: O(n) where n is number of candles. Memory: O(1) beyond input arrays.

Practical use:
- Stop-loss distance estimation.
- Volatility-adjusted position sizing when combined with RiskManager.

**Section sources**
- [volatility_analyzer.py:8-24](file://market/volatility_analyzer.py#L8-L24)

#### Bollinger Bands and Bandwidth
- Purpose: Provide a moving average envelope and a normalized volatility measure via bandwidth.
- Inputs: Closes, period, standard deviation multiplier.
- Logic:
  - Middle = simple moving average over recent closes.
  - Upper/Lower = middle ± multiplier × standard deviation.
  - Bandwidth = (upper − lower) / middle, normalized by price level.
- Output: Dictionary with middle, upper, lower, bandwidth.

Interpretation:
- Low bandwidth indicates consolidation; high bandwidth indicates expanded volatility.
- Used by RegimeDetector to identify consolidating vs volatile markets.

**Section sources**
- [volatility_analyzer.py:26-42](file://market/volatility_analyzer.py#L26-L42)

#### Historical Volatility (Realized Volatility)
- Purpose: Estimate volatility as a percentage from log returns over a fixed window.
- Inputs: Close prices, window length.
- Logic:
  - Validate positive finite values.
  - Compute log returns over the last window+1 values.
  - Sum squared returns and take square root; scale to percent.
- Output: Float percent or None if insufficient/invalid data.

Mathematical foundation:
- Realized volatility ≈ sqrt(sum(log-return^2)) scaled to percent.
- Equivalent to annualization-free realized volatility over the chosen window.

**Section sources**
- [analytics.py:10-25](file://market/analytics.py#L10-L25)

#### Implied Volatility Estimates
- Current status: No options pricing or implied volatility estimation is implemented in this repository.
- Recommendation: Integrate an options chain and Black-Scholes or similar model to estimate implied volatility when options data becomes available.

[No sources needed since this section describes absence of functionality]

### Regime Detection Capabilities

#### RegimeDetector
- Trend classification:
  - Uses SMA50 and optionally SMA200 or prior SMA50 to detect bull/bear trends.
  - Consolidation detected via low Bollinger Band width.
  - Volatile vs sideways determined by bandwidth thresholds.
- Volatility regime:
  - Compares recent volatility (standard deviation divided by mean) to prior volatility over equal windows.
  - Labels: EXPANDING, CONTRACTING, NORMAL.

Implications:
- EXPANDING volatility suggests increasing uncertainty; strategies may reduce exposure or widen stops.
- CONTRACTING volatility often precedes breakouts; breakout strategies may be favored.
- Consolidation/VOLATILE/SIDEWAYS guide strategy selection and risk limits.

**Section sources**
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)

#### RegimeRadar
- Deterministic, evidence-based classification.
- Inputs: Validated OHLCV candles.
- Outputs:
  - Regime: HIGH_VOLATILITY, LOW_VOLATILITY, UPTREND, DOWNTREND, RANGE_BOUND, MIXED, INSUFFICIENT_DATA.
  - Evidence strings explaining why a regime was selected.
  - Supporting indicators: SMA20, SMA50, slope, realized volatility, volume metrics.
- Data sufficiency: Requires at least 50 valid candles; otherwise returns INSUFFICIENT_DATA.

Thresholds:
- Realized volatility thresholds: ≥2.5% → HIGH_VOLATILITY; ≤0.45% → LOW_VOLATILITY.
- Trend alignment: Close above SMA20 > SMA50 with positive slope → UPTREND; opposite for DOWNTREND.
- Range-bound: Small absolute slope.

**Section sources**
- [regime_radar.py:12-101](file://market/regime_radar.py#L12-L101)

### Risk Assessment Metrics

#### AdaptiveRiskEngine
- Accepts current volatility as symbol-to-ATR-percent mapping.
- Evaluates multiple risk factors:
  - Volatility (higher is worse).
  - Drawdown from all-time high-water mark.
  - Consecutive losses.
  - Correlation exposure across positively correlated clusters.
  - Asset concentration.
  - Funding risk for futures.
  - Liquidation distance for futures.
  - Daily loss ratio relative to admin limit.
  - Data quality and system health scores.
- Outputs:
  - Overall risk level: NORMAL, ELEVATED, HIGH, CRITICAL, UNAVAILABLE, NOT_APPLICABLE.
  - Actions: Reduce position size, reduce max positions, reduce leverage, pause new entries, activate cooldown, reduce daily loss limit, close riskiest positions.
- Applies automatic actions and maintains history.

Integration points:
- Paper Trading Simulator queries effective risk per trade and effective leverage.
- Risk thresholds are configurable; defaults include volatility warning/critical percentages.

**Section sources**
- [adaptive_risk.py:24-112](file://risk/adaptive_risk.py#L24-L112)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)

#### RiskManager
- Position sizing:
  - quantity = balance × (max_risk_pct / 100) / risk_amount
  - risk_amount typically derived from stop distance (e.g., ATR-based).
- Leverage validation:
  - Caps leverage to configured maximum for futures; spot leverage constrained elsewhere.
- Additional checks:
  - Daily loss limit.
  - Position count and symbol exposure.
  - Total open risk and asset exposure limits.

**Section sources**
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)

#### Paper Trading Simulator
- Uses AdaptiveRiskEngine to get effective risk per trade and effective leverage.
- Computes quantity via RiskManager.calculate_position_size using risk distance.
- Validates leverage and integrates with order execution flow.

**Section sources**
- [simulator.py:211-231](file://paper_trading/simulator.py#L211-L231)

## Dependency Analysis
The volatility system has clear dependencies and integration points:

- VolatilityAnalyzer is used by RegimeDetector for Bollinger Band width.
- RegimeDetector depends on MomentumAnalyzer (for SMAs) and VolatilityAnalyzer.
- RegimeRadar computes its own realized volatility and volume metrics without external dependencies.
- AdaptiveRiskEngine consumes volatility inputs and coordinates with simulator and risk manager.
- Tests validate core behaviors of VolatilityAnalyzer, VolumeAnalyzer, and RegimeDetector.

```mermaid
classDiagram
class VolatilityAnalyzer {
+atr(highs, lows, closes, period) float
+bollinger_bands(closes, period, std_devs) dict
}
class RegimeDetector {
+detect(closes, highs, lows) string
+volatility_regime(closes, window) string
}
class RegimeRadar {
+classify_market_regime(candles, symbol, market, timeframe, expected_candles) dict
}
class MarketAnalytics {
+historical_volatility(closes, window) float|None
}
class AdaptiveRiskEngine {
+assess_risk(...) RiskAssessment
+effective_risk_per_trade float
+effective_leverage float
}
class RiskManager {
+calculate_position_size(balance, risk_amount, max_risk_pct) float
+validate_leverage(market, leverage) float
}
class PaperTradingSimulator {
+_calculate_order_quantity(signal, balance) tuple
}
RegimeDetector --> VolatilityAnalyzer : "uses"
RegimeDetector --> MomentumAnalyzer : "uses"
AdaptiveRiskEngine --> VolatilityAnalyzer : "consumes ATR%"
PaperTradingSimulator --> AdaptiveRiskEngine : "reads effective limits"
PaperTradingSimulator --> RiskManager : "calculates size"
```

**Diagram sources**
- [volatility_analyzer.py:7-42](file://market/volatility_analyzer.py#L7-L42)
- [regime_detector.py:10-50](file://market/regime_detector.py#L10-L50)
- [regime_radar.py:29-101](file://market/regime_radar.py#L29-L101)
- [analytics.py:17-25](file://market/analytics.py#L17-L25)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [simulator.py:211-231](file://paper_trading/simulator.py#L211-L231)

**Section sources**
- [volatility_analyzer.py:1-42](file://market/volatility_analyzer.py#L1-L42)
- [regime_detector.py:1-50](file://market/regime_detector.py#L1-L50)
- [regime_radar.py:1-102](file://market/regime_radar.py#L1-L102)
- [analytics.py:1-90](file://market/analytics.py#L1-L90)
- [adaptive_risk.py:1-800](file://risk/adaptive_risk.py#L1-L800)
- [risk_manager.py:1-124](file://paper_trading/risk_manager.py#L1-L124)
- [simulator.py:211-231](file://paper_trading/simulator.py#L211-L231)

## Performance Considerations
- Time complexity:
  - ATR: O(n) due to single pass over candles.
  - Bollinger Bands: O(period) per call; can be optimized with incremental statistics if called frequently.
  - Historical volatility: O(window) per call.
  - RegimeRadar: O(n) for validation and O(window) for realized volatility computation.
- Memory usage:
  - All components operate on slices or rolling windows; no large intermediate structures.
- Numerical stability:
  - Inputs are validated for finiteness and positivity where required.
  - Log returns and square roots are guarded against invalid data.
- Scalability:
  - For real-time systems, consider streaming updates for SMA, variance, and ATR to avoid recomputation.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Insufficient data:
  - RegimeRadar requires at least 50 valid candles; otherwise returns INSUFFICIENT_DATA.
  - Historical volatility returns None if window is too small or data is invalid.
  - Resolution: Ensure adequate historical data and clean OHLCV records.

- Invalid or non-positive prices:
  - Market analytics filters out non-finite or non-positive values; ensure data integrity before analysis.
  - Resolution: Clean data and remove zero/negative prices.

- Zero baseline volumes:
  - Volume comparison returns ZERO_BASELINE when average baseline is zero.
  - Resolution: Verify volume data and adjust baseline window.

- Extreme volatility thresholds:
  - AdaptiveRiskEngine treats high volatility as worse; verify threshold configuration matches market characteristics.
  - Resolution: Tune volatility_warning_pct and volatility_critical_pct based on asset profile.

- Position sizing anomalies:
  - If stop distance is very small, position size may become large; cap via RiskManager limits.
  - Resolution: Enforce minimum stop distances and maximum notional exposure.

**Section sources**
- [regime_radar.py:53-55](file://market/regime_radar.py#L53-L55)
- [analytics.py:17-25](file://market/analytics.py#L17-L25)
- [analytics.py:28-46](file://market/analytics.py#L28-L46)
- [adaptive_risk.py:47-51](file://risk/adaptive_risk.py#L47-L51)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)

## Conclusion
The volatility measurement system provides robust, interpretable tools for quantifying price variability and detecting market regimes. It combines ATR, realized volatility, and Bollinger Band width to inform strategy selection and risk management. The AdaptiveRiskEngine integrates volatility with broader portfolio risks to produce actionable mitigations, while RiskManager ensures disciplined position sizing and leverage control. Although implied volatility is not yet supported, the framework is structured to accommodate additional volatility estimators and options-based analytics.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Mathematical Foundations Summary
- ATR: Smoothed average of True Range, capturing typical price movement including gaps.
- Bollinger Bandwidth: Normalized volatility measure derived from standard deviation around SMA.
- Realized Volatility: Square root of sum of squared log returns over a window, expressed as percent.
- Regime Classification: Rule-based thresholds on realized volatility, trend alignment, and bandwidth.

[No sources needed since this section summarizes concepts]

### Parameter Sensitivity Analysis
- ATR period:
  - Shorter periods react faster but are more noisy; longer periods smooth volatility but lag.
- Bollinger period and multiplier:
  - Smaller period/multiplier increases sensitivity; larger values stabilize signals but reduce responsiveness.
- Realized volatility window:
  - Short windows capture recent volatility spikes; longer windows reflect broader trends.
- Regime thresholds:
  - HIGH_VOLATILITY and LOW_VOLATILITY thresholds should be calibrated per asset and timeframe.
  - Bandwidth thresholds for consolidation/volatile detection require backtesting.

[No sources needed since this section provides general guidance]

### Practical Applications
- Position sizing:
  - Use ATR-derived stop distances with RiskManager.calculate_position_size to align risk per trade with account equity.
- Risk management:
  - Feed ATR-based volatility percentages into AdaptiveRiskEngine to trigger protective actions during elevated or critical volatility.
- Strategy selection:
  - In EXPANDING volatility, favor defensive strategies; in CONTRACTING volatility, consider breakout setups.
  - In HIGH_VOLATILITY regimes, reduce leverage and position sizes; in LOW_VOLATILITY, focus on mean-reversion or range strategies.

[No sources needed since this section provides general guidance]

### Examples of Volatility-Based Trading Signals
- Breakout signal:
  - Trigger when realized volatility drops below LOW_VOLATILITY threshold and price breaks above SMA20 with positive slope.
- Volatility expansion signal:
  - Increase exposure cautiously when volatility shifts from CONTRACTING to EXPANDING, with tighter stops and reduced leverage.
- Consolidation filter:
  - Avoid trend-following entries when Bollinger Bandwidth is below consolidation threshold; wait for breakout confirmation.

[No sources needed since this section provides conceptual examples]

### Integration with Portfolio Optimization Frameworks
- Volatility targeting:
  - Scale portfolio weights inversely to realized volatility to maintain constant risk contribution.
- Covariance estimation:
  - Combine realized volatilities with return correlations to construct efficient frontiers.
- Regime-aware optimization:
  - Adjust constraints and objectives based on regime labels (e.g., higher cash in HIGH_VOLATILITY, lower leverage in adverse regimes).

[No sources needed since this section provides conceptual guidance]

### Test Coverage
- VolatilityAnalyzer tests confirm ATR positivity and Bollinger Band ordering.
- RegimeDetector tests assert trend classification on synthetic data.

**Section sources**
- [test_market_analysis.py:9-19](file://tests/test_market_analysis.py#L9-L19)
- [test_market_analysis.py:33-40](file://tests/test_market_analysis.py#L33-L40)