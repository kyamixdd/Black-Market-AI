# Asset Exposure Control & Correlation Management

<cite>
**Referenced Files in This Document**
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [simulator.py](file://paper_trading/simulator.py)
- [adaptive_risk.py](file://risk/adaptive_risk.py)
- [test_stage6_paper_trading_risk.py](file://tests/test_stage6_paper_trading_risk.py)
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
This document explains the asset exposure control and correlation management mechanisms used to prevent excessive concentration risk across correlated assets. The system normalizes trading symbols to base currencies, aggregates notional exposure across spot and futures positions, and enforces percentage-of-equity limits. It also integrates with a broader adaptive risk engine that evaluates correlation clusters, single-asset concentration, drawdown, volatility, funding, liquidation distance, daily loss, data quality, and system health.

The primary implementation is centered on:
- `RiskManager.check_asset_exposure`, which calculates aggregate exposure per underlying asset by normalizing symbols to base currencies such as USDT, USDC, BUSD, FDUSD, USD, BTC, and ETH.
- `RiskManager._asset_key`, which extracts the base currency from trading pairs regardless of quote currency format.
- The paper trading simulator, which enforces these checks before opening or executing orders.
- The adaptive risk engine, which provides portfolio-level correlation and concentration analysis for higher-level risk decisions.

## Project Structure
The relevant code spans three main areas:
- Paper trading risk enforcement: `paper_trading/risk_manager.py` and `paper_trading/simulator.py`.
- Adaptive portfolio risk assessment: `risk/adaptive_risk.py`.
- Regression tests validating shared exposure between spot and futures: `tests/test_stage6_paper_trading_risk.py`.

```mermaid
graph TB
Simulator["Simulator<br/>Order validation and execution"] --> RiskManager["RiskManager<br/>Exposure and position limits"]
Simulator --> AdaptiveRisk["AdaptiveRiskEngine<br/>Portfolio correlation and concentration"]
RiskManager --> ExposureCheck["check_asset_exposure<br/>Aggregate base-currency exposure"]
RiskManager --> AssetKey["_asset_key<br/>Symbol normalization"]
AdaptiveRisk --> Correlation["Correlation cluster exposure"]
AdaptiveRisk --> Concentration["Single-asset concentration"]
```

**Diagram sources**
- [simulator.py:340-351](file://paper_trading/simulator.py#L340-L351)
- [simulator.py:469-475](file://paper_trading/simulator.py#L469-L475)
- [risk_manager.py:95-123](file://paper_trading/risk_manager.py#L95-L123)
- [adaptive_risk.py:299-339](file://risk/adaptive_risk.py#L299-L339)

**Section sources**
- [risk_manager.py:1-124](file://paper_trading/risk_manager.py#L1-L124)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [test_stage6_paper_trading_risk.py:40-49](file://tests/test_stage6_paper_trading_risk.py#L40-L49)

## Core Components
The core exposure-control logic is implemented in `RiskManager`:
- `_asset_key` normalizes a symbol to its base currency by stripping recognized quote suffixes.
- `check_asset_exposure` sums absolute notional exposure across all open or closing positions that share the same normalized base currency and compares it against a configured percentage of equity.

Key responsibilities:
- Prevent excessive concentration in a single underlying asset.
- Treat spot and futures positions together when computing exposure.
- Reject malformed or non-finite numeric inputs defensively.
- Enforce exposure limits through the paper trading simulator during both initial validation and final execution.

**Section sources**
- [risk_manager.py:95-123](file://paper_trading/risk_manager.py#L95-L123)
- [simulator.py:340-351](file://paper_trading/simulator.py#L340-L351)
- [simulator.py:469-475](file://paper_trading/simulator.py#L469-L475)

## Architecture Overview
The exposure-control flow has two layers:

1. **Pre-trade and post-fill enforcement in the simulator**:
   - Before creating a position, the simulator computes intended notional and calls `check_asset_exposure`.
   - After calculating fill price and actual notional, it calls `check_asset_exposure` again with real values.

2. **Portfolio-level risk assessment in the adaptive engine**:
   - Computes correlation exposure using validated return series.
   - Computes single-asset concentration as a percentage of portfolio value.
   - Produces risk levels and actions that can reduce leverage, pause entries, or close positions.

```mermaid
sequenceDiagram
participant Strategy as "Strategy"
participant Simulator as "Simulator"
participant RiskMgr as "RiskManager"
participant Adaptive as "AdaptiveRiskEngine"
Strategy->>Simulator : execute_signal(signal)
Simulator->>Simulator : calculate quantity and leverage
Simulator->>RiskMgr : check_position_notional(notional, equity)
Simulator->>RiskMgr : check_asset_exposure(positions, symbol, notional, equity)
alt Pre-trade exposure OK
Simulator->>Simulator : compute fill price and actual notional
Simulator->>RiskMgr : check_trade_risk(actual_risk, equity)
Simulator->>RiskMgr : check_total_risk(total_risk, actual_risk, equity)
Simulator->>RiskMgr : check_position_notional(actual_notional, equity)
Simulator->>RiskMgr : check_asset_exposure(positions, symbol, actual_notional, equity)
Simulator-->>Strategy : position_id or rejection
else Exposure exceeded
Simulator-->>Strategy : rejection reason
end
Note over Adaptive,Simulator : Adaptive engine independently assesses correlation and concentration for portfolio risk state.
```

**Diagram sources**
- [simulator.py:340-351](file://paper_trading/simulator.py#L340-L351)
- [simulator.py:447-475](file://paper_trading/simulator.py#L447-L475)
- [adaptive_risk.py:299-339](file://risk/adaptive_risk.py#L299-L339)

## Detailed Component Analysis

### Symbol Normalization: `_asset_key`
`_asset_key` converts a trading pair into a stable base-currency key by removing recognized quote suffixes. Recognized quotes include:
- Stablecoins and fiat-like quotes: USDT, USDC, BUSD, FDUSD, USD
- Crypto quotes: BTC, ETH

If no recognized quote is found, the entire symbol is returned as the key. This allows exposures across different quote currencies to be aggregated under the same base asset.

Examples of normalization behavior:
- `BTCUSDT` → `BTC`
- `ETHUSDC` → `ETH`
- `BNBBUSD` → `BNB`
- `SOLFDUSD` → `SOL`
- `DOGEUSD` → `DOGE`
- `LINKBTC` → `LINK`
- `MATICETH` → `MATIC`
- Unknown quote like `COINXYZ` → `COINXYZ`

```mermaid
flowchart TD
Start(["Input symbol"]) --> Upper["Convert to uppercase"]
Upper --> CheckQuotes{"Ends with known quote?"}
CheckQuotes --> |Yes| StripQuote["Remove quote suffix"]
CheckQuotes --> |No| ReturnFull["Return full symbol"]
StripQuote --> Key["Return base currency key"]
ReturnFull --> Key
```

**Diagram sources**
- [risk_manager.py:95-101](file://paper_trading/risk_manager.py#L95-L101)

**Section sources**
- [risk_manager.py:95-101](file://paper_trading/risk_manager.py#L95-L101)

### Aggregate Exposure Calculation: `check_asset_exposure`
`check_asset_exposure` prevents excessive concentration in a single underlying asset by limiting total notional exposure as a percentage of equity.

Inputs:
- `positions`: Existing positions dictionary.
- `symbol`: New position symbol.
- `new_notional`: Notional value of the new position.
- `equity`: Portfolio equity used as the denominator.
- `other_positions`: Optional additional positions merged into the exposure calculation.

Processing steps:
1. Validate that `new_notional` and `equity` are finite positive numbers.
2. Normalize the new symbol to a base-currency key using `_asset_key`.
3. Iterate over existing positions and optional additional positions.
4. Skip positions that are not open or closing.
5. Compare each position’s normalized base-currency key with the target key.
6. Sum absolute notional exposure as `abs(entry_price * amount)` for matching positions.
7. Add the new notional and compare `(exposure + new_notional) / equity * 100` against `max_asset_exposure_pct`.
8. Return `True` if within limit; otherwise `False`.

Mathematical approach:
- Base-currency aggregation:
  - For each position `i` with base currency `B`:
    - `notional_i = |entry_price_i × amount_i|`
  - Total exposure for base currency `B`:
    - `E_B = Σ notional_i`
- Exposure ratio:
  - `ratio_B = (E_B + new_notional) / equity × 100`
- Decision:
  - Allow if `ratio_B ≤ max_asset_exposure_pct`.

Safety mechanisms:
- Defensive type conversion and `math.isfinite` checks reject NaN, infinity, negative, or zero equity.
- Malformed position fields cause early rejection rather than incorrect aggregation.
- Only open or closing positions contribute to exposure.

```mermaid
flowchart TD
Entry(["check_asset_exposure"]) --> Validate["Validate new_notional and equity"]
Validate --> Valid{"Valid?"}
Valid --> |No| Reject["Return False"]
Valid --> |Yes| Normalize["Normalize symbol to base key"]
Normalize --> LoopPositions["Iterate positions and other_positions"]
LoopPositions --> StatusCheck{"Position OPEN or CLOSING?"}
StatusCheck --> |No| NextPos["Next position"]
StatusCheck --> |Yes| KeyMatch{"Base key matches?"}
KeyMatch --> |No| NextPos
KeyMatch --> |Yes| AddNotional["Add abs(entry_price × amount)"]
AddNotional --> NextPos
NextPos --> DoneLoop{"All positions processed?"}
DoneLoop --> |No| LoopPositions
DoneLoop --> Compute["Compute (exposure + new_notional) / equity × 100"]
Compute --> Limit{"Within max_asset_exposure_pct?"}
Limit --> |Yes| Allow["Return True"]
Limit --> |No| Deny["Return False"]
```

**Diagram sources**
- [risk_manager.py:103-123](file://paper_trading/risk_manager.py#L103-L123)

**Section sources**
- [risk_manager.py:103-123](file://paper_trading/risk_manager.py#L103-L123)

### Multi-Asset Portfolio Examples
Consider a portfolio with multiple positions across different quote currencies but the same underlying asset:

- Spot long `BTCUSDT`: entry price 50,000, amount 0.01 → notional 500
- Futures long `BTCUSDC`: entry price 50,000, amount 0.01 → notional 500
- Spot short `ETHBUSD`: entry price 2,500, amount 0.02 → notional 50

With equity 10,000 and `max_asset_exposure_pct = 30%`:
- BTC exposure: 500 + 500 = 1,000
- ETH exposure: 50
- Adding another BTC position with notional 200:
  - New BTC exposure ratio: `(1,000 + 200) / 10,000 × 100 = 12%`
  - Allowed if 12% ≤ 30%.

Different quote currencies do not create separate exposure buckets because `_asset_key` strips the quote and groups by base currency.

**Section sources**
- [risk_manager.py:95-123](file://paper_trading/risk_manager.py#L95-L123)

### Correlation Handling Between Spot and Futures Positions
The paper trading simulator treats spot and futures positions together when checking asset exposure. A test confirms that once a spot position exists for an asset, a futures position for the same asset can be rejected due to shared exposure limits.

Behavior:
- The simulator merges spot positions, futures positions, and open pending orders into one exposure view.
- `check_asset_exposure` uses normalized base keys, so `BTCUSDT` and `BTCUSDC` are treated as the same underlying asset.
- If the combined exposure exceeds the configured percentage of equity, the second order is rejected.

```mermaid
sequenceDiagram
participant Sim as "Simulator"
participant RM as "RiskManager"
Sim->>RM : check_asset_exposure(spot_positions + futures_positions + open_orders, BTCUSDT, notional, equity)
RM-->>Sim : True or False
alt Rejected
Sim-->>Caller : "Maximum asset exposure exceeded"
else Allowed
Sim-->>Caller : Proceed to execution
end
```

**Diagram sources**
- [simulator.py:344-351](file://paper_trading/simulator.py#L344-L351)
- [simulator.py:469-475](file://paper_trading/simulator.py#L469-L475)
- [test_stage6_paper_trading_risk.py:40-49](file://tests/test_stage6_paper_trading_risk.py#L40-L49)

**Section sources**
- [simulator.py:344-351](file://paper_trading/simulator.py#L344-L351)
- [simulator.py:469-475](file://paper_trading/simulator.py#L469-L475)
- [test_stage6_paper_trading_risk.py:40-49](file://tests/test_stage6_paper_trading_risk.py#L40-L49)

### Integration with Broader Portfolio Risk Management
The adaptive risk engine provides higher-level portfolio risk signals:
- Correlation exposure: measures gross notional in positively correlated clusters relative to portfolio value.
- Single-asset concentration: measures the largest single-asset exposure relative to portfolio value.
- Additional factors: volatility, drawdown, consecutive losses, funding risk, liquidation distance, daily loss, data quality, and system health.

These assessments produce risk levels and recommended actions such as reducing position size, reducing maximum positions, reducing leverage, pausing new entries, activating cooldown, reducing daily loss limits, or closing riskiest positions.

```mermaid
classDiagram
class AdaptiveRiskEngine {
+assess_risk(portfolio_value, daily_pnl, open_positions, current_volatility, correlation_matrix, data_quality_score, system_health_score, asset_returns, equity_high_water_mark, equity_high_water_mark_since) RiskAssessment
+effective_risk_per_trade float
+effective_leverage float
+effective_max_spot_positions int
+effective_max_futures_positions int
+is_paused bool
+cooldown_remaining_seconds float
}
class RiskThresholds {
+volatility_warning_pct float
+volatility_critical_pct float
+drawdown_warning_pct float
+drawdown_critical_pct float
+correlation_warning_pct float
+correlation_critical_pct float
+concentration_warning_pct float
+concentration_critical_pct float
+funding_warning_pct float
+funding_critical_pct float
+liquidation_distance_warning_pct float
+liquidation_distance_critical_pct float
+daily_loss_warning_pct float
+daily_loss_critical_pct float
+data_quality_warning_score float
+data_quality_critical_score float
+system_health_warning_score float
+system_health_critical_score float
}
class RiskAssessment {
+timestamp datetime
+overall_level RiskLevel
+factors list
+actions list
+cooldown_until datetime
+risk_budget_used_pct float
+unavailable_factors list
}
AdaptiveRiskEngine --> RiskThresholds : "uses thresholds"
AdaptiveRiskEngine --> RiskAssessment : "returns"
```

**Diagram sources**
- [adaptive_risk.py:46-111](file://risk/adaptive_risk.py#L46-L111)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [adaptive_risk.py:213-244](file://risk/adaptive_risk.py#L213-L244)

**Section sources**
- [adaptive_risk.py:299-339](file://risk/adaptive_risk.py#L299-L339)
- [adaptive_risk.py:580-672](file://risk/adaptive_risk.py#L580-L672)
- [adaptive_risk.py:690-713](file://risk/adaptive_risk.py#L690-L713)
- [adaptive_risk.py:772-800](file://risk/adaptive_risk.py#L772-L800)

## Dependency Analysis
The exposure-control mechanism depends on:
- `RiskManager` for symbol normalization and exposure calculations.
- `Simulator` for orchestrating order validation, fill pricing, and calling exposure checks at appropriate points.
- `AdaptiveRiskEngine` for portfolio-level correlation and concentration metrics that influence broader risk policy.

```mermaid
graph LR
Simulator["Simulator"] --> RiskManager["RiskManager"]
Simulator --> AdaptiveRiskEngine["AdaptiveRiskEngine"]
RiskManager --> ExposureLogic["check_asset_exposure"]
RiskManager --> SymbolNormalization["_asset_key"]
AdaptiveRiskEngine --> CorrelationAnalysis["Correlation exposure"]
AdaptiveRiskEngine --> ConcentrationAnalysis["Concentration exposure"]
```

**Diagram sources**
- [simulator.py:340-351](file://paper_trading/simulator.py#L340-L351)
- [risk_manager.py:95-123](file://paper_trading/risk_manager.py#L95-L123)
- [adaptive_risk.py:299-339](file://risk/adaptive_risk.py#L299-L339)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:1-124](file://paper_trading/risk_manager.py#L1-L124)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)

## Performance Considerations
- Exposure calculation iterates over all positions once per check. With typical portfolio sizes, this is linear in the number of positions and inexpensive.
- Symbol normalization is constant-time per position after converting to uppercase.
- Adaptive correlation analysis is more expensive because it validates return series, aligns timestamps, and computes pairwise correlations; it should not be called on every tick unless necessary.
- The simulator performs exposure checks twice per signal: once before execution and once after fill pricing. This adds safety but increases CPU usage slightly.

Recommendations:
- Cache normalized base keys if the same symbol is checked repeatedly within a short time window.
- Avoid recomputing correlation exposure unless portfolio composition or return data changes significantly.
- Keep position dictionaries clean and avoid stale or malformed entries to prevent defensive rejections.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

- Order rejected with “Maximum asset exposure exceeded”:
  - Multiple spot and futures positions for the same base currency exceed `max_asset_exposure_pct`.
  - Different quote currencies still count toward the same base-currency bucket.
  - Verify equity and position notionals are correct.

- Exposure check returns false even with valid-looking data:
  - Equity or notional may be non-finite, negative, or zero.
  - Position fields such as `entry_price` or `amount` may be missing or malformed.
  - Position status may not be `OPEN` or `CLOSING`.

- Correlation exposure unavailable:
  - Missing or insufficient aligned return series.
  - Invalid timestamps or non-finite return values.
  - Too few observations to compute meaningful correlation.

- Concentration exposure unavailable:
  - Invalid portfolio value or position notionals.
  - Missing or non-finite `amount` or `price`.

Debugging steps:
- Inspect the equity baseline and account breakdown from the simulator.
- Print normalized base keys for all positions to confirm grouping.
- Validate position fields before calling exposure checks.
- Review adaptive risk assessment factors to understand whether correlation or concentration triggered a higher-level risk action.

**Section sources**
- [risk_manager.py:103-123](file://paper_trading/risk_manager.py#L103-L123)
- [adaptive_risk.py:580-672](file://risk/adaptive_risk.py#L580-L672)
- [adaptive_risk.py:690-713](file://risk/adaptive_risk.py#L690-L713)

## Conclusion
The asset exposure control system prevents dangerous concentration by normalizing symbols to base currencies and aggregating notional exposure across spot and futures positions. `check_asset_exposure` enforces a percentage-of-equity cap, while `_asset_key` ensures consistent grouping regardless of quote currency. The simulator applies these checks both before and after fill pricing to protect against slippage and unexpected notional growth. The adaptive risk engine complements this with portfolio-level correlation and concentration analysis, producing actionable risk states that can reduce leverage, pause entries, or close positions. Together, these mechanisms provide robust protection against correlated concentration risk in multi-asset portfolios.

[No sources needed since this section summarizes without analyzing specific files]