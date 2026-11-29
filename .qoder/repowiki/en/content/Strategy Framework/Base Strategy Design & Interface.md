# Base Strategy Design & Interface

<cite>
**Referenced Files in This Document**
- [base_strategy.py](file://strategies/base_strategy.py)
- [momentum.py](file://strategies/momentum.py)
- [breakout.py](file://strategies/breakout.py)
- [intelligence_core.py](file://intelligence/intelligence_core.py)
- [confidence_engine.py](file://intelligence/confidence_engine.py)
- [decision_engine.py](file://intelligence/decision_engine.py)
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
This document explains the base strategy abstraction that defines the common interface for all trading strategies in the system. It focuses on:
- The `BaseStrategy` abstract class design and its required contract.
- The parameter system using `_p()` for tunable parameters with safe defaults.
- The standardized signal creation helper `_make_signal()`.
- The end-to-end strategy lifecycle from initialization through analysis to signal generation.
- Practical guidance for implementing strategies, handling multi-timeframe OHLC data, and producing consistent, auditable signals.

## Project Structure
The strategy layer is centered around a small but important set of files:
- `strategies/base_strategy.py`: Abstract base class defining the strategy contract.
- `strategies/momentum.py` and `strategies/breakout.py`: Concrete strategy implementations demonstrating the contract.
- `intelligence/intelligence_core.py`: Orchestrator that builds multi-timeframe OHLC input and calls each strategy’s `analyze()` method.
- `intelligence/confidence_engine.py` and `intelligence/decision_engine.py`: Downstream components that validate, score, and gate signals after they are produced by strategies.

```mermaid
graph TB
subgraph "Strategies"
BS["BaseStrategy<br/>Abstract contract"]
MS["MomentumStrategy"]
BOS["BreakoutStrategy"]
end
subgraph "Intelligence Pipeline"
IC["IntelligenceCore<br/>Multi-timeframe orchestration"]
CE["ConfidenceEngine<br/>Score normalization"]
DE["DecisionEngine<br/>Validation + gating"]
end
MS --> BS
BOS --> BS
IC --> MS
IC --> BOS
IC --> CE
IC --> DE
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [intelligence_core.py:91-126](file://intelligence/intelligence_core.py#L91-L126)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [decision_engine.py:15-46](file://intelligence/decision_engine.py#L15-L46)

**Section sources**
- [base_strategy.py:1-50](file://strategies/base_strategy.py#L1-L50)
- [momentum.py:1-54](file://strategies/momentum.py#L1-L54)
- [breakout.py:1-55](file://strategies/breakout.py#L1-L55)
- [intelligence_core.py:1-209](file://intelligence/intelligence_core.py#L1-L209)

## Core Components
This section documents the core abstractions and helpers used by every strategy.

### BaseStrategy Abstract Class
`BaseStrategy` defines the shared foundation for all strategies:
- Initialization stores a human-readable `name` and an experiment-level parameter dictionary `params`.
- `_p(key, default)` reads a tunable parameter, returning the provided default when the key is missing or explicitly set to `None`. This allows controlled evolution to override parameters without changing strategy code.
- `analyze(symbol, market, ohlc_data)` is an abstract method. Every concrete strategy must implement it. It receives:
  - `symbol`: the traded asset identifier.
  - `market`: the market context (for example, spot or futures).
  - `ohlc_data`: a mapping from timeframe strings such as `"1m"` or `"15m"` to dictionaries containing NumPy arrays like `close`, `high`, `low`, and `volume`.
- `_make_signal(...)` is a protected helper that creates a standardized signal dictionary with consistent fields.

Key responsibilities:
- Enforce a uniform strategy interface.
- Provide safe parameter access.
- Ensure all signals have a stable schema.

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)

### Parameter System Using `_p()`
The `_p()` method implements a simple but robust parameter lookup:
- It first checks `self.params`, which can be populated by external systems such as the controlled-evolution engine.
- If the value is missing or `None`, it returns the supplied default.
- Strategies should use descriptive keys such as `rsi_period`, `macd_fast`, `atr_period`, and similar indicator-specific names.

Best practices:
- Always provide a sensible default so the strategy works out of the box.
- Use integer conversion where indicators expect integers, as seen in concrete strategies.
- Keep parameter keys flat and readable; avoid nested structures inside `self.params`.

**Section sources**
- [base_strategy.py:15-23](file://strategies/base_strategy.py#L15-L23)
- [momentum.py:26-31](file://strategies/momentum.py#L26-L31)
- [momentum.py:36](file://strategies/momentum.py#L36)
- [breakout.py:38](file://strategies/breakout.py#L38)

### Signal Creation Helper `_make_signal()`
`_make_signal()` centralizes signal construction and guarantees a consistent structure across all strategies. The returned dictionary includes:
- `signal_id`: a unique identifier generated at creation time.
- `symbol`: the asset being analyzed.
- `market`: the market context.
- `strategy`: the strategy name inherited from `self.name`.
- `direction`: typically one of `LONG`, `SHORT`, or market-specific alternatives such as `SELL`.
- `timeframe`: the primary timeframe used for the setup.
- `entry`: the proposed entry price.
- `stop_loss`: the stop-loss price.
- `take_profit`: a list of target prices, allowing multiple profit targets.
- `raw_score`: the strategy’s internal confidence score, usually on a 0–100 scale.
- `confidence`: normalized to `[0.0, 1.0]` by dividing `raw_score` by 100 and clamping the result.
- `reasons`: a list of human-readable explanations describing why the signal was generated.
- `created_at`: UTC timestamp indicating when the signal was created.

Important notes:
- Strategies should pass a meaningful `raw_score` rather than arbitrary values.
- The downstream confidence engine may further adjust `confidence`, but the base helper already provides a normalized baseline.
- Reasons improve transparency and make debugging easier.

**Section sources**
- [base_strategy.py:32-50](file://strategies/base_strategy.py#L32-L50)

## Architecture Overview
The strategy lifecycle spans three main phases: initialization, analysis, and signal processing.

```mermaid
sequenceDiagram
participant Orchestrator as "IntelligenceCore"
participant Strategy as "Concrete Strategy"
participant Base as "BaseStrategy"
participant Validator as "SignalValidator"
participant Confidence as "ConfidenceEngine"
participant Decision as "DecisionEngine"
Orchestrator->>Orchestrator : Build multi-timeframe OHLC data
Orchestrator->>Strategy : analyze(symbol, market, ohlc_data)
Strategy->>Base : _p(key, default)
Strategy->>Strategy : Compute indicators and conditions
Strategy->>Base : _make_signal(...)
Base-->>Strategy : Standardized signal dict
Strategy-->>Orchestrator : Signal or None
Orchestrator->>Decision : evaluate_signal(signal)
Decision->>Validator : validate(signal)
Validator-->>Decision : valid or rejected
Decision->>Confidence : calculate(signal)
Confidence-->>Decision : confidence in [0,1]
Decision-->>Orchestrator : SIGNAL_VALIDATED or SIGNAL_REJECTED
```

**Diagram sources**
- [intelligence_core.py:75-99](file://intelligence/intelligence_core.py#L75-L99)
- [intelligence_core.py:91-126](file://intelligence/intelligence_core.py#L91-L126)
- [base_strategy.py:20-50](file://strategies/base_strategy.py#L20-L50)
- [decision_engine.py:21-46](file://intelligence/decision_engine.py#L21-L46)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

## Detailed Component Analysis

### BaseStrategy Contract and Lifecycle
`BaseStrategy` enforces a clear contract:
- Subclasses must implement `analyze()`.
- Subclasses should not construct raw signal dictionaries directly; they should use `_make_signal()` to maintain consistency.
- Subclasses should read tunable parameters through `_p()` instead of hardcoding values.

Lifecycle steps:
1. **Initialization**: The strategy is instantiated with a name and optional experiment parameters.
2. **Analysis**: The orchestrator supplies multi-timeframe OHLC data. The strategy validates inputs, computes indicators, and decides whether a trade setup exists.
3. **Signal Generation**: If a setup is found, the strategy returns a standardized signal via `_make_signal()`. Otherwise, it returns `None`.
4. **Post-processing**: The intelligence pipeline adds regime information, applies weights, and forwards the signal to validation and confidence evaluation.

```mermaid
flowchart TD
Start(["Strategy.analyze Entry"]) --> CheckTF["Check required timeframe exists"]
CheckTF --> |Missing| ReturnNone["Return None"]
CheckTF --> |Present| LoadData["Load OHLC arrays"]
LoadData --> ValidateLength{"Enough candles?"}
ValidateLength --> |No| ReturnNone
ValidateLength --> |Yes| ComputeIndicators["Compute indicators using _p()"]
ComputeIndicators --> EvaluateConditions{"Setup conditions met?"}
EvaluateConditions --> |No| ReturnNone
EvaluateConditions --> |Yes| CreateSignal["_make_signal()"]
CreateSignal --> ReturnSignal["Return standardized signal"]
```

**Diagram sources**
- [momentum.py:17-54](file://strategies/momentum.py#L17-L54)
- [breakout.py:17-55](file://strategies/breakout.py#L17-L55)
- [base_strategy.py:20-50](file://strategies/base_strategy.py#L20-L50)

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [intelligence_core.py:91-126](file://intelligence/intelligence_core.py#L91-L126)

### MomentumStrategy Example
`MomentumStrategy` demonstrates how a concrete strategy implements the contract:
- It selects a primary timeframe, typically `"15m"`.
- It checks that enough closing prices exist before computing indicators.
- It uses `MomentumAnalyzer` for RSI and MACD, reading parameters through `_p()`.
- It calculates risk-reward levels using ATR from `VolatilityAnalyzer`.
- It returns either a `LONG` or bearish signal depending on market type.

Implementation highlights:
- Parameter usage: `rsi_period`, `macd_fast`, `macd_slow`, `macd_signal`, `atr_period`.
- Direction handling: `SHORT` for futures markets, otherwise `SELL` for spot-like contexts.
- Reason logging: Includes RSI state, MACD behavior, and momentum direction.

```mermaid
classDiagram
class BaseStrategy {
+string name
+dict params
+_p(key, default) Any
+analyze(symbol, market, ohlc_data) dict|None
+_make_signal(symbol, market, direction, timeframe, entry, stop_loss, take_profit, score, reasons) dict
}
class MomentumStrategy {
+__init__()
+analyze(symbol, market, ohlc_data) dict|None
}
BaseStrategy <|-- MomentumStrategy
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)

**Section sources**
- [momentum.py:13-54](file://strategies/momentum.py#L13-L54)

### BreakoutStrategy Example
`BreakoutStrategy` shows another valid implementation pattern:
- It identifies consolidation by examining recent highs and lows.
- It confirms breakout strength using volume expansion.
- It sets stop-loss and take-profit levels relative to support/resistance and ATR.
- It returns standardized signals with explicit reasons.

Parameter usage:
- `atr_period` controls volatility-based risk calculations.

```mermaid
classDiagram
class BreakoutStrategy {
+__init__()
+analyze(symbol, market, ohlc_data) dict|None
}
BaseStrategy <|-- BreakoutStrategy
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)

**Section sources**
- [breakout.py:13-55](file://strategies/breakout.py#L13-L55)

### Multi-Timeframe Data Handling
The orchestrator builds `ohlc_data` by iterating over supported timeframes and only including those with sufficient historical candles. Each strategy then chooses the timeframe(s) relevant to its logic.

Recommended approach:
- Prefer checking the exact timeframe your strategy requires.
- Return `None` early if the required timeframe or minimum candle count is unavailable.
- Avoid assuming all timeframes are present.

**Section sources**
- [intelligence_core.py:75-89](file://intelligence/intelligence_core.py#L75-L89)
- [momentum.py:17-25](file://strategies/momentum.py#L17-L25)
- [breakout.py:17-27](file://strategies/breakout.py#L17-L27)

### Signal Schema and Post-Processing
After a strategy returns a signal, the intelligence pipeline:
- Adds market regime information.
- Sets `data_freshness` based on whether a data-integrity guardian is active.
- Applies a strategy weight based on regime.
- Sends the signal to the decision engine for validation and confidence scoring.

The confidence engine normalizes the strategy’s `raw_score` and combines it with risk-reward and regime factors to produce a final confidence value between 0 and 1.

```mermaid
flowchart TD
S["Strategy signal"] --> AddRegime["Add regime and metadata"]
AddRegime --> Weight["Apply strategy weight"]
Weight --> Validate["Validate fields and risk rules"]
Validate --> Score["Normalize confidence"]
Score --> Gate{"Confidence >= threshold?"}
Gate --> |Yes| Validated["SIGNAL_VALIDATED"]
Gate --> |No| Rejected["SIGNAL_REJECTED"]
```

**Diagram sources**
- [intelligence_core.py:91-107](file://intelligence/intelligence_core.py#L91-L107)
- [intelligence_core.py:128-150](file://intelligence/intelligence_core.py#L128-L150)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [decision_engine.py:21-46](file://intelligence/decision_engine.py#L21-L46)

**Section sources**
- [intelligence_core.py:91-126](file://intelligence/intelligence_core.py#L91-L126)
- [intelligence_core.py:128-150](file://intelligence/intelligence_core.py#L128-L150)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)
- [decision_engine.py:21-46](file://intelligence/decision_engine.py#L21-L46)

## Dependency Analysis
The strategy layer has clear boundaries:
- Concrete strategies depend on `BaseStrategy`.
- Concrete strategies also depend on market analyzers for indicators and volatility/volume features.
- The intelligence orchestrator depends on all registered strategies and downstream validation/confidence components.

```mermaid
graph LR
Base["BaseStrategy"] --> Momentum["MomentumStrategy"]
Base --> Breakout["BreakoutStrategy"]
Momentum --> MarketIndicators["Market Analyzers"]
Breakout --> MarketIndicators
Intelligence["IntelligenceCore"] --> Momentum
Intelligence --> Breakout
Intelligence --> Decision["DecisionEngine"]
Decision --> Confidence["ConfidenceEngine"]
```

**Diagram sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:8-10](file://strategies/momentum.py#L8-L10)
- [breakout.py:8-10](file://strategies/breakout.py#L8-L10)
- [intelligence_core.py:38-52](file://intelligence/intelligence_core.py#L38-L52)
- [intelligence_core.py:91-126](file://intelligence/intelligence_core.py#L91-L126)
- [decision_engine.py:15-46](file://intelligence/decision_engine.py#L15-L46)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

**Section sources**
- [base_strategy.py:12-50](file://strategies/base_strategy.py#L12-L50)
- [momentum.py:1-54](file://strategies/momentum.py#L1-L54)
- [breakout.py:1-55](file://strategies/breakout.py#L1-L55)
- [intelligence_core.py:29-126](file://intelligence/intelligence_core.py#L29-L126)
- [decision_engine.py:15-46](file://intelligence/decision_engine.py#L15-L46)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

## Performance Considerations
- Early exits: Strategies should return `None` quickly when required timeframes or minimum candle counts are missing.
- Indicator computation: Use vectorized NumPy operations through the provided market analyzers rather than manual loops.
- Parameter access: `_p()` is lightweight, but avoid repeated expensive computations inside tight loops.
- Multi-timeframe overhead: The orchestrator only includes timeframes with sufficient data, reducing unnecessary work.
- Signal post-processing: Validation and confidence calculation are applied after strategy execution, keeping strategy code focused on logic.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and how to address them:

- Missing timeframe:
  - Symptom: Strategy returns no signal even though data exists.
  - Cause: The strategy expects a specific timeframe that is absent from `ohlc_data`.
  - Fix: Verify the timeframe string matches the orchestrator’s configuration and ensure enough candles are available.

- Insufficient candle history:
  - Symptom: Indicators fail or produce unreliable results.
  - Cause: The strategy requires a minimum number of bars.
  - Fix: Increase historical data collection or reduce the lookback window.

- Invalid risk-reward:
  - Symptom: Signals are rejected downstream.
  - Cause: Stop-loss and take-profit levels do not satisfy validator rules.
  - Fix: Recalculate SL/TP using ATR or fixed ratios and ensure proper ordering for LONG vs SHORT.

- Low confidence:
  - Symptom: Signals pass validation but are gated by confidence.
  - Cause: `raw_score` is low, RR is weak, or regime bonus is small.
  - Fix: Calibrate `raw_score`, improve entry precision, or refine conditions to align with stronger regimes.

- Parameter overrides not applied:
  - Symptom: Changing `self.params` has no effect.
  - Cause: The override value is `None`, causing `_p()` to fall back to the default.
  - Fix: Set non-`None` values in `self.params` before calling `analyze()`.

**Section sources**
- [momentum.py:17-25](file://strategies/momentum.py#L17-L25)
- [breakout.py:17-27](file://strategies/breakout.py#L17-L27)
- [intelligence_core.py:75-89](file://intelligence/intelligence_core.py#L75-L89)
- [decision_engine.py:21-46](file://intelligence/decision_engine.py#L21-L46)
- [confidence_engine.py:16-44](file://intelligence/confidence_engine.py#L16-L44)

## Conclusion
The base strategy abstraction provides a clean, enforceable contract for all trading strategies. By requiring implementation of `analyze()`, providing safe parameter access through `_p()`, and standardizing signal creation via `_make_signal()`, the system ensures consistent behavior, improved testability, and better observability. Concrete strategies like `MomentumStrategy` and `BreakoutStrategy` demonstrate best practices for handling multi-timeframe OHLC data, computing indicators, managing risk, and producing transparent, well-structured signals ready for validation and downstream decision-making.

[No sources needed since this section summarizes without analyzing specific files]