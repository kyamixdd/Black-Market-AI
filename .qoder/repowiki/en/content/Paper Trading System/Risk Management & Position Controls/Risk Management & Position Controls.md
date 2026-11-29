# Risk Management & Position Controls

<cite>
**Referenced Files in This Document**   
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [simulator.py](file://paper_trading/simulator.py)
- [adaptive_risk.py](file://risk/adaptive_risk.py)
- [config.py](file://config.py)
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
This document explains the risk management and position control system used by the paper trading environment. It focuses on how per-trade risk limits, daily loss caps, maximum position counts, leverage validation, notional value checks, and asset exposure controls are enforced when evaluating and executing simulated trades.

The system has two complementary layers:
- A deterministic enforcement layer implemented by `RiskManager`, which validates limits such as daily drawdown, total open risk, position count, symbol exposure, notional size, and aggregate asset exposure.
- An adaptive risk layer implemented by `AdaptiveRiskEngine`, which monitors market and portfolio conditions and can reduce effective limits for position sizing, position counts, leverage, daily loss allowance, and new-entry permissions.

The paper trading simulator orchestrates these components during signal execution, limit order placement, price updates, stop/take-profit handling, funding, liquidation, and partial/full exits.

## Project Structure
The risk-related code is concentrated in four files:
- `paper_trading/risk_manager.py` implements hard risk checks and position sizing helpers.
- `paper_trading/simulator.py` integrates risk checks into order validation, execution, and lifecycle management.
- `risk/adaptive_risk.py` provides dynamic risk assessment and effective-limit reduction.
- `config.py` defines default configuration values for risk parameters and position limits.

```mermaid
graph TB
Config["config.py<br/>Risk and position defaults"] --> Simulator["paper_trading/simulator.py<br/>Order validation and execution"]
Config --> Adaptive["risk/adaptive_risk.py<br/>Dynamic risk assessment"]
Simulator --> RiskManager["paper_trading/risk_manager.py<br/>Hard risk checks and sizing"]
Simulator --> Adaptive
Adaptive --> Simulator
```

**Diagram sources**
- [config.py:59-67](file://config.py#L59-L67)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)

**Section sources**
- [config.py:59-67](file://config.py#L59-L67)
- [paper_trading/risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [paper_trading/simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk/adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)

## Core Components
### RiskManager
`RiskManager` is the primary enforcement point for paper trading limits. It stores:
- Per-trade risk percentage.
- Maximum daily loss percentage.
- Maximum total open risk percentage.
- Maximum leverage.
- Maximum spot and futures positions.
- Maximum position size as a percentage of equity.
- Maximum asset exposure as a percentage of equity.

Its key responsibilities are:
- Rejecting trades that would exceed daily drawdown.
- Enforcing maximum open positions and per-symbol exposure.
- Capping leverage for futures.
- Sizing positions based on stop-loss distance and account equity.
- Checking notional exposure against total balance.
- Aggregating risk across all open positions and pending orders.
- Computing aggregate exposure per underlying asset, ignoring quote suffixes.

**Section sources**
- [paper_trading/risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [paper_trading/risk_manager.py:22-123](file://paper_trading/risk_manager.py#L22-L123)

### AdaptiveRiskEngine
`AdaptiveRiskEngine` evaluates broader portfolio and market conditions and can reduce effective limits without exceeding administrator-configured maximums. It considers:
- Volatility.
- Portfolio drawdown from an all-time high-water mark.
- Consecutive losses.
- Correlation exposure among assets with validated return series.
- Single-asset concentration.
- Futures funding risk.
- Liquidation distance for futures.
- Daily loss relative to the configured daily-loss cap.
- Data quality score.
- System health score.

It exposes effective limits for:
- Risk per trade.
- Daily loss limit.
- Total open risk.
- Leverage.
- Spot and futures position counts.

It also supports pausing new entries, activating cooldowns, reducing position sizes, reducing leverage, reducing daily loss limits, and closing the riskiest positions through a callback.

**Section sources**
- [risk/adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [risk/adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [risk/adaptive_risk.py:772-990](file://risk/adaptive_risk.py#L772-L990)

### Simulator Integration
The simulator constructs a `RiskManager` using configuration values and uses it throughout:
- Validating new positions.
- Calculating order quantity and leverage.
- Reserving collateral for spot and futures.
- Executing signals idempotently.
- Updating prices, checking stops, take-profits, funding, and liquidation.
- Handling partial and full closes.
- Placing and filling limit orders.

When an adaptive engine is attached, the simulator consults it for:
- Whether new positions may be opened.
- Effective maximum position counts.
- Effective risk-per-trade sizing.
- Effective leverage caps.

**Section sources**
- [paper_trading/simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [paper_trading/simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)
- [paper_trading/simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [paper_trading/simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [paper_trading/simulator.py:1072-1320](file://paper_trading/simulator.py#L1072-L1320)

## Architecture Overview
The risk architecture separates hard enforcement from adaptive adjustment:

```mermaid
sequenceDiagram
participant Strategy as "Signal Source"
participant Simulator as "Simulator"
participant Adaptive as "AdaptiveRiskEngine"
participant Manager as "RiskManager"
participant Exchange as "Paper Order State"
Strategy->>Simulator : "execute_signal(signal)"
Simulator->>Simulator : "validate_new_position(signal)"
alt "Adaptive engine present"
Simulator->>Adaptive : "can_open_position(market, open_count)"
Adaptive-->>Simulator : "allowed or paused"
end
Simulator->>Manager : "check_position_limit()"
Simulator->>Manager : "check_symbol_exposure()"
Simulator->>Simulator : "get_daily_pnl(), get_daily_equity_baseline()"
Simulator->>Manager : "check_daily_loss(daily_pnl, baseline)"
Simulator->>Simulator : "_calculate_order_quantity()"
Simulator->>Manager : "validate_leverage(market, requested_leverage)"
alt "Adaptive engine present"
Simulator->>Adaptive : "get_effective_risk_per_trade()"
Simulator->>Adaptive : "get_effective_leverage(market, leverage)"
end
Simulator->>Manager : "check_position_notional(notional, equity)"
Simulator->>Manager : "check_asset_exposure(positions, symbol, notional, equity)"
Simulator->>Manager : "check_total_risk(current_risk, new_risk, equity)"
Simulator->>Exchange : "reserve balances and create position"
```

**Diagram sources**
- [paper_trading/simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [paper_trading/simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [paper_trading/risk_manager.py:22-123](file://paper_trading/risk_manager.py#L22-L123)
- [risk/adaptive_risk.py:965-990](file://risk/adaptive_risk.py#L965-L990)

## Detailed Component Analysis

### RiskManager Validation Methods

#### check_daily_loss
Purpose:
- Prevent new trades when the current day’s equity drawdown reaches the configured daily-loss percentage.

Inputs:
- `daily_pnl`: current-day mark-to-market P&L.
- `equity_baseline`: fixed UTC-day opening total equity.

Logic:
- Converts inputs to floats and rejects non-finite or invalid baselines.
- Computes daily loss as the positive part of negative P&L.
- Compares loss percentage against `max_daily_loss_pct`.

Behavior:
- Returns `True` if the daily loss is below the limit.
- Returns `False` for invalid inputs or when the limit is reached.

Use case:
- The simulator calls this before allowing any new position, ensuring the entire paper account stays within its daily drawdown budget.

**Section sources**
- [paper_trading/risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [paper_trading/simulator.py:308-314](file://paper_trading/simulator.py#L308-L314)

#### check_position_limit
Purpose:
- Enforce maximum number of open positions per market.

Inputs:
- `positions`: dictionary of positions and/or pending orders.
- `max_positions`: maximum allowed open positions.

Logic:
- Counts positions with status `OPEN` or `CLOSING`.
- Compares count against `max_positions`.

Behavior:
- Returns `True` if the count is below the limit.
- Returns `False` if the limit is reached.

Use case:
- Used for both spot and futures markets, depending on whether the caller passes spot or futures position dictionaries.

**Section sources**
- [paper_trading/risk_manager.py:35-38](file://paper_trading/risk_manager.py#L35-L38)
- [paper_trading/simulator.py:291-304](file://paper_trading/simulator.py#L291-L304)

#### check_symbol_exposure
Purpose:
- Prevent multiple positions in the same symbol on the same market.

Inputs:
- `positions`: positions and/or pending orders.
- `symbol`: target symbol.
- `max_per_symbol`: default is one position per symbol.

Logic:
- Counts active positions matching the exact symbol.
- Compares count against `max_per_symbol`.

Behavior:
- Returns `True` if no conflicting position exists.
- Returns `False` if a position already exists.

Use case:
- Ensures diversification at the symbol level while still allowing separate spot and futures exposures for the same base asset.

**Section sources**
- [paper_trading/risk_manager.py:40-44](file://paper_trading/risk_manager.py#L40-L44)
- [paper_trading/simulator.py:305-306](file://paper_trading/simulator.py#L305-L306)

#### check_total_risk
Purpose:
- Enforce the maximum aggregate open-risk percentage across all positions and pending orders.

Inputs:
- `current_risk`: sum of stop-distance risk for existing open positions and pending orders.
- `new_risk`: proposed additional risk amount.
- `total_balance`: total account equity.

Logic:
- Validates numeric inputs.
- Adds current and new risk.
- Divides by equity and compares against `max_open_risk_pct`.

Behavior:
- Returns `True` if the combined risk percentage is within the limit.
- Returns `False` for invalid inputs or when the limit is exceeded.

Use case:
- Protects the portfolio from overexposure when many stop-loss risks accumulate.

**Section sources**
- [paper_trading/risk_manager.py:46-55](file://paper_trading/risk_manager.py#L46-L55)
- [paper_trading/simulator.py:167-179](file://paper_trading/simulator.py#L167-L179)
- [paper_trading/simulator.py:352-355](file://paper_trading/simulator.py#L352-L355)

#### check_asset_exposure
Purpose:
- Limit exposure to a single underlying asset across spot and futures positions.

Inputs:
- `positions`: positions and/or pending orders.
- `symbol`: target symbol.
- `new_notional`: proposed notional exposure.
- `equity`: total account equity.
- `other_positions`: optional additional position group.

Logic:
- Normalizes symbols by stripping common quote suffixes such as USDT, USDC, BUSD, FDUSD, USD, BTC, ETH.
- Sums absolute entry notional for active positions belonging to the same underlying asset.
- Adds the proposed notional and compares the result against `max_asset_exposure_pct`.

Behavior:
- Returns `True` if the aggregated exposure remains under the limit.
- Returns `False` for invalid inputs or when the limit is exceeded.

Use case:
- Prevents excessive concentration in one asset even when spread across spot and futures.

**Section sources**
- [paper_trading/risk_manager.py:95-123](file://paper_trading/risk_manager.py#L95-L123)
- [paper_trading/simulator.py:344-351](file://paper_trading/simulator.py#L344-L351)

#### calculate_position_size
Purpose:
- Size a position based on stop-loss distance and a risk budget derived from equity.

Inputs:
- `balance`: account equity or market-specific equity.
- `risk_amount`: absolute stop-loss distance.
- `max_risk_pct`: optional override; otherwise uses `self.max_risk_pct`.

Logic:
- Rejects non-finite or invalid inputs.
- Computes position size as `(equity × risk_percentage) / stop_distance`.

Behavior:
- Returns zero for invalid inputs.
- Returns a positive quantity when inputs are valid.

Use case:
- Centralizes the stop-based sizing formula so both manual and adaptive risk paths use consistent logic.

**Section sources**
- [paper_trading/risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [paper_trading/simulator.py:217-230](file://paper_trading/simulator.py#L217-L230)

#### validate_leverage
Purpose:
- Validate and cap leverage for futures.

Inputs:
- `market`: `"SPOT"` or `"FUTURES"`.
- `leverage`: requested leverage.

Logic:
- Rejects non-finite or sub-1 leverage.
- Caps futures leverage at `max_leverage`.
- Leaves spot leverage unchanged here; execution enforces spot leverage equals 1.

Behavior:
- Returns capped or original leverage when valid.
- Returns zero for invalid inputs.

Use case:
- Prevents excessive futures leverage while preserving normal spot behavior.

**Section sources**
- [paper_trading/risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [paper_trading/simulator.py:222-226](file://paper_trading/simulator.py#L222-L226)
- [paper_trading/simulator.py:429-432](file://paper_trading/simulator.py#L429-L432)

#### check_trade_risk
Purpose:
- Ensure the actual fill risk does not exceed the per-trade risk budget.

Inputs:
- `risk_amount`: realized stop-distance risk after fill.
- `equity`: total equity.

Logic:
- Validates inputs.
- Compares risk percentage against `max_risk_pct`.

Behavior:
- Returns `True` if within the per-trade limit.
- Returns `False` otherwise.

Use case:
- Acts as a final safety check after slippage-adjusted fill price calculation.

**Section sources**
- [paper_trading/risk_manager.py:79-85](file://paper_trading/risk_manager.py#L79-L85)
- [paper_trading/simulator.py:457-462](file://paper_trading/simulator.py#L457-L462)

#### check_position_notional
Purpose:
- Ensure the intended or actual notional exposure does not exceed the maximum position-size percentage of equity.

Inputs:
- `notional`: position notional.
- `equity`: total equity.

Logic:
- Validates inputs.
- Compares notional percentage against `max_position_size_pct`.

Behavior:
- Returns `True` if within the limit.
- Returns `False` otherwise.

Use case:
- Prevents oversized positions relative to account size.

**Section sources**
- [paper_trading/risk_manager.py:87-93](file://paper_trading/risk_manager.py#L87-L93)
- [paper_trading/simulator.py:340-343](file://paper_trading/simulator.py#L340-L343)
- [paper_trading/simulator.py:466-468](file://paper_trading/simulator.py#L466-L468)

### Position Sizing Algorithm
The simulator computes position size in `_calculate_order_quantity`:
1. Extract entry and stop-loss prices.
2. Compute risk distance as the absolute difference between entry and stop-loss.
3. Determine effective risk percentage:
   - Use adaptive engine’s effective risk per trade if available.
   - Otherwise use `RiskManager.max_risk_pct`.
4. Validate leverage through `RiskManager.validate_leverage`.
5. Apply adaptive leverage cap if an adaptive engine is present.
6. Derive market-specific equity from the account breakdown.
7. Call `RiskManager.calculate_position_size` with sizing base, risk distance, and effective risk percentage.
8. For spot buys, iteratively adjust quantity to respect fill price, fees, and available cash.

```mermaid
flowchart TD
Start(["Start _calculate_order_quantity"]) --> ReadSignal["Read entry, stop_loss, market, direction"]
ReadSignal --> Distance["Compute risk_distance = abs(entry - stop_loss)"]
Distance --> ValidDistance{"Valid distance and balance?"}
ValidDistance --> |No| ZeroQty["Return zero quantity"]
ValidDistance --> |Yes| EffectivePct["Get effective risk percentage<br/>from adaptive engine or RiskManager"]
EffectivePct --> Leverage["Validate and cap leverage"]
Leverage --> EquityBreakdown["Get market-specific equity"]
EquityBreakdown --> SizeCalc["Call RiskManager.calculate_position_size"]
SizeCalc --> SpotCheck{"Market is SPOT and direction is BUY/LONG?"}
SpotCheck --> |No| ReturnSize["Return quantity and leverage"]
SpotCheck --> |Yes| Iterate["Iterate fill-price and fee adjustment"]
Iterate --> Affordability["Cap quantity by affordable amount"]
Affordability --> ReturnSize
```

**Diagram sources**
- [paper_trading/simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)
- [paper_trading/risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)

**Section sources**
- [paper_trading/simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)
- [paper_trading/risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)

### Limit Enforcement Workflow
The main validation path in `validate_new_position` performs these checks in order:
1. Validate market and direction.
2. Validate entry, stop-loss, and take-profit geometry.
3. Combine open positions and pending orders.
4. If adaptive engine is present, check whether new entries are allowed and determine effective maximum positions.
5. Check position count limit.
6. Check per-symbol exposure.
7. Check daily loss limit using daily P&L and daily equity baseline.
8. Calculate quantity and leverage.
9. For futures, verify margin plus fees fit in available balance.
10. Check notional exposure against total equity.
11. Check aggregate asset exposure.
12. Check total open risk.

```mermaid
flowchart TD
Entry(["validate_new_position"]) --> MarketDir["Validate market and direction"]
MarketDir --> Prices["Validate entry, stop, take-profit"]
Prices --> Occupied["Combine positions and pending orders"]
Occupied --> AdaptiveOpen{"Adaptive engine allows new entry?"}
AdaptiveOpen --> |No| RejectAdaptive["Reject: adaptive restriction"]
AdaptiveOpen --> |Yes| PosLimit["check_position_limit"]
PosLimit --> SymbolExposure["check_symbol_exposure"]
SymbolExposure --> DailyLoss["check_daily_loss"]
DailyLoss --> SizeLev["_calculate_order_quantity"]
SizeLev --> FuturesMargin{"Market is FUTURES?"}
FuturesMargin --> |Yes| MarginCheck["Verify margin + fees"]
FuturesMargin --> |No| Notional["check_position_notional"]
MarginCheck --> Notional
Notional --> AssetExposure["check_asset_exposure"]
AssetExposure --> TotalRisk["check_total_risk"]
TotalRisk --> Approved{"All checks passed?"}
Approved --> |Yes| Allow["Allow position"]
Approved --> |No| Reject["Reject with reason"]
```

**Diagram sources**
- [paper_trading/simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)

**Section sources**
- [paper_trading/simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)

### Configuration Parameters
The following configuration constants define default risk and position limits:

| Parameter | Default Value | Meaning |
|---|---:|---|
| `RISK_PER_TRADE_PCT` | 0.5 | Maximum risk percentage per trade. |
| `RISK_MAX_DAILY_LOSS_PCT` | 2.0 | Maximum daily loss percentage against daily equity baseline. |
| `RISK_MAX_TOTAL_OPEN_PCT` | 3.0 | Maximum aggregate open-risk percentage across all positions and pending orders. |
| `RISK_MAX_LEVERAGE` | 3.0 | Maximum futures leverage. |
| `RISK_MAX_POSITION_SIZE_PCT` | 50.0 | Maximum position notional as a percentage of total equity. |
| `RISK_MAX_ASSET_EXPOSURE_PCT` | 30.0 | Maximum exposure to a single underlying asset as a percentage of total equity. |
| `MAX_SPOT_POSITIONS` | 5 | Maximum concurrent spot positions. |
| `MAX_FUTURES_POSITIONS` | 5 | Maximum concurrent futures positions. |

These values are consumed by:
- `RiskManager` constructor.
- `Simulator` construction of `RiskManager`.
- `AdaptiveRiskEngine` admin maximums.

**Section sources**
- [config.py:59-67](file://config.py#L59-L67)
- [paper_trading/risk_manager.py:8-20](file://paper_trading/risk_manager.py#L8-L20)
- [paper_trading/simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk/adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)

### Adaptive Risk Adjustments
`AdaptiveRiskEngine` maintains immutable administrator maximums and mutable effective limits. When risk factors become elevated or critical, it can:
- Reduce effective risk per trade.
- Reduce effective maximum spot and futures positions.
- Reduce effective leverage.
- Pause new entries.
- Activate a time-bound cooldown.
- Reduce effective daily loss limit.
- Close the riskiest positions via a registered callback.

Effective limits are restored when the overall risk level returns to normal and no actions remain active.

```mermaid
classDiagram
class AdaptiveRiskEngine {
+assess_risk(portfolio_value, daily_pnl, open_positions, ...)
+can_open_position(market, current_positions)
+get_effective_risk_per_trade()
+get_effective_leverage(market, requested)
+record_trade_result(pnl)
+reset_cooldown()
+get_status()
-_apply_actions(actions, assessment)
-_determine_actions(overall, factors)
-_restore_limits()
}
class RiskThresholds {
+volatility_warning_pct
+volatility_critical_pct
+drawdown_warning_pct
+drawdown_critical_pct
+concentration_warning_pct
+concentration_critical_pct
+funding_warning_pct
+funding_critical_pct
+liquidation_distance_warning_pct
+liquidation_distance_critical_pct
+daily_loss_warning_pct
+daily_loss_critical_pct
+data_quality_warning_score
+system_health_warning_score
}
class RiskAssessment {
+timestamp
+overall_level
+factors
+actions
+cooldown_until
+risk_budget_used_pct
+unavailable_factors
}
AdaptiveRiskEngine --> RiskThresholds : "uses thresholds"
AdaptiveRiskEngine --> RiskAssessment : "produces"
```

**Diagram sources**
- [risk/adaptive_risk.py:46-112](file://risk/adaptive_risk.py#L46-L112)
- [risk/adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [risk/adaptive_risk.py:837-931](file://risk/adaptive_risk.py#L837-L931)
- [risk/adaptive_risk.py:933-990](file://risk/adaptive_risk.py#L933-L990)

**Section sources**
- [risk/adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [risk/adaptive_risk.py:477-524](file://risk/adaptive_risk.py#L477-L524)
- [risk/adaptive_risk.py:772-931](file://risk/adaptive_risk.py#L772-L931)
- [risk/adaptive_risk.py:933-990](file://risk/adaptive_risk.py#L933-L990)

### Correlation Between Spot and Futures Positions
Correlation analysis is performed by `AdaptiveRiskEngine._calculate_correlation_exposure`:
- It aggregates notionals by symbol from open positions.
- It requires validated aligned return series rather than relying only on a correlation matrix.
- It computes Pearson correlation between pairs of assets.
- It builds adjacency relationships for strongly correlated assets.
- It finds the largest positively correlated cluster and expresses its gross notional as a percentage of portfolio value.

This metric influences the overall risk level and can trigger reductions in position size, leverage, position counts, or new-entry permissions.

**Section sources**
- [risk/adaptive_risk.py:580-672](file://risk/adaptive_risk.py#L580-L672)
- [risk/adaptive_risk.py:299-322](file://risk/adaptive_risk.py#L299-L322)

### Interaction with the Simulator’s Validation Pipeline
The simulator integrates both layers:
- During initial validation, it uses `RiskManager` for hard limits and optionally consults `AdaptiveRiskEngine.can_open_position`.
- During quantity calculation, it uses adaptive effective risk per trade and effective leverage when available.
- After fill price calculation, it re-validates per-trade risk, total open risk, position notional, and asset exposure.
- During limit order processing, it reserves collateral and then re-executes risk checks when the order fills.
- During price updates, it marks positions, checks exits, applies funding, and triggers liquidation when necessary.

```mermaid
sequenceDiagram
participant Sim as "Simulator"
participant RM as "RiskManager"
participant AR as "AdaptiveRiskEngine"
participant State as "Positions/Balances"
Sim->>RM : "check_position_limit"
Sim->>RM : "check_symbol_exposure"
Sim->>AR : "can_open_position"
AR-->>Sim : "allowed or paused"
Sim->>RM : "check_daily_loss"
Sim->>Sim : "_calculate_order_quantity"
Sim->>RM : "validate_leverage"
Sim->>AR : "get_effective_risk_per_trade"
Sim->>AR : "get_effective_leverage"
Sim->>RM : "check_position_notional"
Sim->>RM : "check_asset_exposure"
Sim->>RM : "check_total_risk"
Sim->>State : "reserve collateral and open position"
```

**Diagram sources**
- [paper_trading/simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [paper_trading/simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [paper_trading/risk_manager.py:22-123](file://paper_trading/risk_manager.py#L22-L123)
- [risk/adaptive_risk.py:965-990](file://risk/adaptive_risk.py#L965-L990)

**Section sources**
- [paper_trading/simulator.py:260-621](file://paper_trading/simulator.py#L260-L621)
- [paper_trading/simulator.py:1072-1320](file://paper_trading/simulator.py#L1072-L1320)

## Dependency Analysis
The dependencies form a layered structure:

```mermaid
graph LR
Config["config.py"] --> RM["RiskManager"]
Config --> Sim["Simulator"]
Config --> AR["AdaptiveRiskEngine"]
Sim --> RM
Sim --> AR
AR --> Sim
```

Key observations:
- `RiskManager` has no internal dependency on `Simulator` or `AdaptiveRiskEngine`; it is stateless beyond its configured limits.
- `Simulator` depends on both `RiskManager` and optionally `AdaptiveRiskEngine`.
- `AdaptiveRiskEngine` reads configuration defaults but does not depend on `Simulator`; it exposes effective limits and callbacks.
- `config.py` centralizes risk defaults, making them reusable across components.

**Diagram sources**
- [config.py:59-67](file://config.py#L59-L67)
- [paper_trading/risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [paper_trading/simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk/adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)

**Section sources**
- [config.py:59-67](file://config.py#L59-L67)
- [paper_trading/risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [paper_trading/simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk/adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)

## Performance Considerations
- `RiskManager` methods are lightweight and primarily perform numeric validation and simple aggregations.
- `check_asset_exposure` iterates over positions and optionally another position group, so large position books increase linear scan cost.
- `AdaptiveRiskEngine.assess_risk` computes multiple risk factors, including correlation analysis over aligned return series, which can be computationally expensive for many symbols.
- The simulator serializes order execution and price updates with locks to avoid race conditions, which improves correctness at the cost of concurrency.
- Repeated validation occurs both during initial position validation and again after fill price calculation; this redundancy improves safety but adds computation.

Recommendations:
- Cache computed notionals and asset keys where possible if position sets change infrequently.
- Avoid calling `assess_risk` excessively; batch assessments when monitoring portfolio-wide metrics.
- Keep position dictionaries clean by removing closed positions promptly.
- Monitor logs for repeated rejections due to daily loss, total risk, or asset exposure to detect strategy drift.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common rejection reasons and their likely causes:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| New positions rejected with daily loss limit exceeded | Account equity drawdown reached `RISK_MAX_DAILY_LOSS_PCT`. | Reduce strategy aggressiveness, wait for next UTC day, or adjust daily loss configuration carefully. |
| Max spot/futures positions reached | Open positions hit `MAX_SPOT_POSITIONS` or `MAX_FUTURES_POSITIONS`. | Close existing positions or reduce strategy breadth. |
| Position already open for symbol | `check_symbol_exposure` detected an existing position or pending order. | Close or cancel the existing position before adding another. |
| Maximum position size exceeded | Notional exceeds `RISK_MAX_POSITION_SIZE_PCT` of total equity. | Reduce quantity or increase account equity. |
| Maximum asset exposure exceeded | Combined exposure to one underlying asset exceeds `RISK_MAX_ASSET_EXPOSURE_PCT`. | Diversify across different base assets. |
| Total open risk limit exceeded | Aggregate stop-loss risk exceeds `RISK_MAX_TOTAL_OPEN_PCT`. | Reduce position sizes or close existing positions. |
| Invalid leverage | Requested leverage is less than 1, non-finite, or exceeds `RISK_MAX_LEVERAGE`. | Use valid leverage; spot must be exactly 1. |
| Calculated quantity is zero | Stop distance is invalid, balance is invalid, or spot short direction is unsupported. | Fix signal geometry and ensure long-only spot logic. |
| Adaptive engine pauses new entries | Cooldown active, consecutive losses, or overall risk level is elevated/critical. | Review adaptive risk status and allow cooldown to expire or reset manually. |

Relevant implementation references:
- Daily loss validation and baseline tracking.
- Position and symbol exposure checks.
- Notional and asset exposure checks.
- Total open risk aggregation.
- Leverage validation.
- Adaptive pause and cooldown behavior.

**Section sources**
- [paper_trading/risk_manager.py:22-123](file://paper_trading/risk_manager.py#L22-L123)
- [paper_trading/simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [paper_trading/simulator.py:457-475](file://paper_trading/simulator.py#L457-L475)
- [risk/adaptive_risk.py:965-990](file://risk/adaptive_risk.py#L965-L990)

## Conclusion
The paper trading risk system combines deterministic enforcement with adaptive portfolio protection. `RiskManager` ensures hard limits around daily drawdown, position counts, symbol exposure, leverage, notional size, asset exposure, and aggregate risk. `AdaptiveRiskEngine` observes broader market and portfolio conditions and can reduce effective limits to protect the account. The simulator coordinates these components during order validation, execution, and lifecycle events, providing a robust framework for testing strategies safely without exposing real capital.

For safe operation:
- Configure risk parameters conservatively.
- Use stop-loss-based position sizing.
- Monitor adaptive risk status and cooldowns.
- Diversify across assets and avoid excessive correlation.
- Treat simulator rejections as early warnings before live deployment.

[No sources needed since this section summarizes without analyzing specific files]