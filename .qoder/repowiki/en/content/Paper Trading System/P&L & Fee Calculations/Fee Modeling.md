# Fee Modeling

<cite>
**Referenced Files in This Document**   
- [fee_calculator.py](file://paper_trading/fee_calculator.py)
- [simulator.py](file://paper_trading/simulator.py)
- [pnl_calculator.py](file://paper_trading/pnl_calculator.py)
- [test_paper_trading_phase5.py](file://tests/test_paper_trading_phase5.py)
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
This document explains how the paper trading environment models realistic exchange fees and execution costs through the `FeeCalculator` and its integration with the `Simulator`. It covers:

- Maker/taker fee tiers for spot and futures markets.
- How order type, direction, notional value, and market conditions affect fees.
- Slippage modeling based on base assumptions and 24-hour volume impact.
- Spread modeling as a cost to cross the market.
- Realistic fill price computation used during order execution.
- How fees are deducted from account balances and position accounting.
- Examples showing how fees affect position sizing and profitability in spot and futures scenarios.

The goal is to make the fee and slippage system understandable for both technical and non-technical readers while remaining fully grounded in the repository implementation.

## Project Structure
The fee modeling logic lives primarily in the paper trading subsystem:

- `paper_trading/fee_calculator.py`: Defines fee rates, spread assumptions, slippage assumptions, and the `FeeCalculator` class.
- `paper_trading/simulator.py`: Orchestrates order validation, quantity sizing, realistic fill pricing, balance deductions, and trade lifecycle events.
- `paper_trading/pnl_calculator.py`: Computes unrealized and realized P&L used by the simulator when updating positions and closing trades.
- `tests/test_paper_trading_phase5.py`: Contains tests that validate fee calculations, slippage behavior, and end-to-end paper trading behavior.

```mermaid
graph TB
subgraph "Paper Trading"
FC["FeeCalculator<br/>fees, spread, slippage, fill price"]
SIM["Simulator<br/>order flow, sizing, balances, events"]
PNL["PnLCalculator<br/>unrealized and realized P&L"]
end
TST["Test Suite<br/>fee/slippage/order behavior"] --> SIM
SIM --> FC
SIM --> PNL
```

**Diagram sources**
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [test_paper_trading_phase5.py:17-57](file://tests/test_paper_trading_phase5.py#L17-L57)

**Section sources**
- [fee_calculator.py:1-81](file://paper_trading/fee_calculator.py#L1-L81)
- [simulator.py:1-73](file://paper_trading/simulator.py#L1-L73)
- [pnl_calculator.py:1-16](file://paper_trading/pnl_calculator.py#L1-L16)
- [test_paper_trading_phase5.py:17-57](file://tests/test_paper_trading_phase5.py#L17-L57)

## Core Components
The core fee modeling components are:

| Component | Responsibility | Key Inputs | Key Outputs |
|---|---|---|---|
| `FeeCalculator` | Computes trading fees, spread, slippage, and realistic fill prices | Market, direction, amount, price, leverage, order type, 24h volume | Fee amount, slippage price impact, half-spread, adjusted fill price |
| `Simulator` | Executes signals, validates risk, sizes orders, applies fees, updates balances, publishes events | Signal data, account state, market cache | Position ID, updated balances, closed trades, events |
| `PnLCalculator` | Computes unrealized and realized P&L | Position data, current or exit price | P&L values used in position updates and trade records |

Important design points:

- Fees are calculated on notional value (`amount × price`).
- Maker vs taker is determined by order type: limit orders are treated as maker; market orders are treated as taker.
- Leverage does not change the fee rate itself; it affects margin reservation and liquidation behavior elsewhere.
- Slippage is zero for limit orders and increases for market orders based on base assumptions and volume impact.
- Spread is modeled as a fixed basis-point cost per side.
- Fill price combines spread and slippage so buys pay more and sells receive less than the reference price.

**Section sources**
- [fee_calculator.py:4-16](file://paper_trading/fee_calculator.py#L4-L16)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [simulator.py:192-258](file://paper_trading/simulator.py#L192-L258)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Architecture Overview
The fee modeling architecture connects three layers:

1. **Fee layer**: `FeeCalculator` provides deterministic, configurable assumptions about exchange-like costs.
2. **Execution layer**: `Simulator` uses those assumptions to compute realistic fills, reserve capital, deduct fees, and manage positions.
3. **Accounting layer**: `PnLCalculator` computes P&L, which interacts with fees to produce net realized outcomes.

```mermaid
sequenceDiagram
participant Strategy as "Strategy / User"
participant Simulator as "Simulator"
participant FeeCalc as "FeeCalculator"
participant PnLCalc as "PnLCalculator"
participant Account as "Spot/Futures Balance"
Strategy->>Simulator : "execute_signal(signal)"
Simulator->>Simulator : "validate_new_position()"
Simulator->>Simulator : "_calculate_order_quantity()"
Simulator->>FeeCalc : "get_fill_price(market, direction, order_type, entry, qty, leverage, volume_24h)"
FeeCalc-->>Simulator : "fill_price"
Simulator->>FeeCalc : "calculate(market, direction, qty, fill_price, leverage, order_type)"
FeeCalc-->>Simulator : "fee"
Simulator->>Account : "deduct reserved collateral + fee"
Simulator->>PnLCalc : "unrealized/update later"
Simulator-->>Strategy : "position_id"
```

**Diagram sources**
- [simulator.py:358-478](file://paper_trading/simulator.py#L358-L478)
- [simulator.py:477-571](file://paper_trading/simulator.py#L477-L571)
- [fee_calculator.py:68-81](file://paper_trading/fee_calculator.py#L68-L81)
- [pnl_calculator.py:5-10](file://paper_trading/pnl_calculator.py#L5-L10)

## Detailed Component Analysis

### FeeCalculator
`FeeCalculator` centralizes all exchange-cost assumptions and computations.

#### Fee Tiers
- Spot maker fee: 0.1% of notional.
- Spot taker fee: 0.1% of notional.
- Futures maker fee: 0.02% of notional.
- Futures taker fee: 0.05% of notional.

Maker/taker classification is based on order type:
- Limit orders → maker.
- Market orders → taker.

Fees are computed as:
- `fee = amount × price × fee_rate`
- Leverage is accepted as an argument but does not change the fee rate.

#### Spread Model
Spread is modeled as a fixed basis-point cost per side:
- Spot: 2 basis points.
- Futures: 1 basis point.

The method returns the half-spread cost to cross the market at the given price.

#### Slippage Model
Slippage represents additional price impact beyond spread, primarily for market orders:
- Spot base slippage: 5 basis points.
- Futures base slippage: 3 basis points.
- Limit orders: zero slippage.

Volume impact adjustment:
- The notional is compared to 24-hour quote volume.
- If the notional exceeds 0.1% of 24h volume, slippage scales upward.
- The scaling factor grows with the notional-to-volume ratio, capped at a maximum multiplier.

This means larger orders relative to market depth incur higher slippage, simulating real liquidity constraints.

#### Fill Price Computation
The realistic fill price adjusts the reference price by spread and slippage:
- Buy/Long: `price + spread + slippage`
- Sell/Short: `price - spread - slippage`
- Limit orders: return the limit price directly.

```mermaid
flowchart TD
Start(["get_fill_price"]) --> CheckLimit{"Order type is LIMIT?"}
CheckLimit --> |Yes| ReturnLimit["Return limit price"]
CheckLimit --> |No| ComputeSpread["Compute spread"]
ComputeSpread --> ComputeSlippage["Compute slippage using base BPS and volume impact"]
ComputeSlippage --> DirectionCheck{"Direction is BUY/LONG?"}
DirectionCheck --> |Yes| AddCosts["Return price + spread + slippage"]
DirectionCheck --> |No| SubtractCosts["Return price - spread - slippage"]
```

**Diagram sources**
- [fee_calculator.py:68-81](file://paper_trading/fee_calculator.py#L68-L81)
- [fee_calculator.py:29-58](file://paper_trading/fee_calculator.py#L29-L58)

**Section sources**
- [fee_calculator.py:4-16](file://paper_trading/fee_calculator.py#L4-L16)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [test_paper_trading_phase5.py:20-57](file://tests/test_paper_trading_phase5.py#L20-L57)

### Simulator Integration
The `Simulator` integrates fee modeling into the full order lifecycle.

#### Order Sizing with Fees and Slippage
For spot buy orders, the simulator iteratively recalculates affordable quantity:
1. Estimate initial quantity from risk-based sizing.
2. Compute realistic fill price using `FeeCalculator.get_fill_price`.
3. Compute fee per unit at the fill price.
4. Compute affordable amount as `balance / (fill_price + fee_per_unit)`.
5. Cap quantity to the affordable amount.
6. Repeat until stable or quantity becomes zero.

This ensures that spot orders do not consume more cash than available after including fees and slippage.

#### Execution Flow
When executing a signal:
1. Validate the signal and risk constraints.
2. Calculate quantity and leverage.
3. Retrieve 24h volume from the market cache.
4. Compute realistic fill price.
5. Recheck risk against actual fill distance and notional.
6. Deduct fees and reserved collateral from the appropriate balance.
7. Create and persist the position.
8. Publish position-opened and order-filled events.

```mermaid
sequenceDiagram
participant Sim as "Simulator"
participant Cache as "Market Cache"
participant FC as "FeeCalculator"
participant RM as "Risk Manager"
participant Bal as "Balance"
Sim->>Cache : "_get_volume_24h(market, symbol)"
Cache-->>Sim : "volume_24h"
Sim->>FC : "get_fill_price(...)"
FC-->>Sim : "fill_price"
Sim->>RM : "check_trade_risk(actual_risk, equity)"
RM-->>Sim : "allowed or rejected"
Sim->>FC : "calculate(market, direction, qty, fill_price, leverage, order_type)"
FC-->>Sim : "fee"
Sim->>Bal : "deduct reserved_notional_or_margin + fee"
Sim-->>Caller : "position_id"
```

**Diagram sources**
- [simulator.py:438-478](file://paper_trading/simulator.py#L438-L478)
- [simulator.py:477-571](file://paper_trading/simulator.py#L477-L571)
- [fee_calculator.py:68-81](file://paper_trading/fee_calculator.py#L68-L81)

#### Closing Positions and Net P&L
When closing a position:
1. Compute realistic exit fill price.
2. Compute realized gross P&L using `PnLCalculator.realized`.
3. Compute exit fee.
4. Allocate entry fees proportionally for partial closes.
5. Compute net P&L as gross P&L minus allocated entry fees and exit fee.
6. Update position and balance.
7. Record closed trade with total fees paid and audit information.

For full closes:
- Entry fees already recorded in the position are added to the trade’s total fee.
- Exit fee is added to the position’s cumulative fees.
- Net trade P&L subtracts both entry and exit fees from gross P&L.

```mermaid
flowchart TD
Start(["Close Position"]) --> GetFill["Compute exit fill price"]
GetFill --> GrossPnL["Compute gross P&L"]
GrossPnL --> ExitFee["Compute exit fee"]
ExitFee --> PartialCheck{"Partial close?"}
PartialCheck --> |Yes| AllocateEntry["Allocate proportional entry fees"]
PartialCheck --> |No| FullClose["Use position fees_paid"]
AllocateEntry --> NetPnL["Net P&L = gross - allocated_entry_fees - exit_fee"]
FullClose --> NetPnL
NetPnL --> UpdateBal["Update balance and position"]
UpdateBal --> RecordTrade["Record closed trade with fees and audit info"]
```

**Diagram sources**
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [pnl_calculator.py:12-16](file://paper_trading/pnl_calculator.py#L12-L16)

**Section sources**
- [simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)
- [simulator.py:358-478](file://paper_trading/simulator.py#L358-L478)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

### Fee Tier Application Across Markets and Scenarios

| Scenario | Market | Order Type | Fee Rate Basis | Notes |
|---|---|---|---|---|
| Spot buy with market order | SPOT | MARKET | Taker | Notional-based fee; spread and slippage increase effective buy price |
| Spot buy with limit order | SPOT | LIMIT | Maker | No slippage; fee still applied on notional |
| Futures long with market order | FUTURES | MARKET | Taker | Notional-based fee; leverage affects margin, not fee rate |
| Futures short with limit order | FUTURES | LIMIT | Maker | No slippage; fee applied on notional |
| Large order relative to 24h volume | Any | MARKET | Volume-adjusted slippage | Higher notional-to-volume ratio increases slippage |
| Small order relative to 24h volume | Any | MARKET | Base slippage | Slippage remains near base assumption |

Key observations:
- Spot fees are symmetric between maker and taker in this implementation.
- Futures fees differ between maker and taker.
- Leverage does not multiply fees; it affects margin reservation and liquidation behavior.
- Slippage depends on order type and market depth proxy (24h volume), not directly on leverage.

**Section sources**
- [fee_calculator.py:4-16](file://paper_trading/fee_calculator.py#L4-L16)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [test_paper_trading_phase5.py:20-57](file://tests/test_paper_trading_phase5.py#L20-L57)

### Example Calculations

#### Spot Market Example
Assume:
- Symbol: BTCUSDT
- Market: SPOT
- Direction: LONG
- Entry price: $50,000
- Amount: 0.1 units
- Order type: MARKET
- Leverage: 1.0
- 24h volume: $1,000,000

Steps:
1. Notional = 0.1 × $50,000 = $5,000.
2. Spot taker fee rate = 0.1%.
3. Fee = $5,000 × 0.001 = $5.
4. Spread adds a small positive cost to the buy price.
5. Slippage adds additional cost based on base slippage and volume impact.
6. Fill price is higher than $50,000.
7. Spot balance deduction includes reserved notional plus fee.

Result:
- The effective cost to enter the position is higher than the raw notional due to spread and slippage.
- The fee reduces available spot balance before the position is opened.

#### Futures Market Example
Assume:
- Symbol: BTCUSDT
- Market: FUTURES
- Direction: LONG
- Entry price: $50,000
- Amount: 0.1 units
- Order type: MARKET
- Leverage: 3.0
- 24h volume: $1,000,000

Steps:
1. Notional = 0.1 × $50,000 = $5,000.
2. Futures taker fee rate = 0.05%.
3. Fee = $5,000 × 0.0005 = $2.50.
4. Reserved margin ≈ notional / leverage = $5,000 / 3 ≈ $1,666.67.
5. Futures balance deduction includes reserved margin plus fee.
6. Fill price is adjusted upward for buys due to spread and slippage.
7. Funding may apply over time but is separate from entry/exit fees.

Result:
- Fees are lower than spot taker fees in this configuration.
- Leverage reduces required margin but does not reduce the fee itself.
- Risk checks use actual fill price and notional to ensure the trade stays within limits.

These examples align with test expectations that:
- Spot fees equal notional multiplied by the spot fee rate.
- Futures fees equal notional multiplied by the futures fee rate.
- Slippage is positive for market orders and zero for limit orders.
- Buy fills are worse than the reference price, and sell fills are worse than the reference price from the trader’s perspective.

**Section sources**
- [fee_calculator.py:4-16](file://paper_trading/fee_calculator.py#L4-L16)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [test_paper_trading_phase5.py:20-57](file://tests/test_paper_trading_phase5.py#L20-L57)
- [test_paper_trading_phase5.py:1157-1177](file://tests/test_paper_trading_phase5.py#L1157-L1177)

### How Fees Affect Position Sizing and Profitability

#### Position Sizing
In spot markets, the simulator accounts for fees and slippage when determining how many units can be bought:
- Larger slippage increases the effective buy price.
- Higher fees reduce the amount of cash available for the asset.
- The iterative sizing loop converges to a quantity that fits within the available balance after fees.

In futures markets, sizing is primarily driven by risk budget and leverage, but fees are still deducted from available margin.

#### Profitability
Net profitability considers:
- Gross P&L from price movement.
- Entry fees.
- Exit fees.
- For futures, funding payments over time.
- Slippage impacts both entry and exit prices.

The simulator records:
- Total fees paid per trade.
- Independent net P&L calculation for audit verification.
- Discrepancy flags if recorded net P&L differs significantly from independent calculation.

**Section sources**
- [simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)
- [simulator.py:438-478](file://paper_trading/simulator.py#L438-L478)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

## Dependency Analysis
The fee modeling dependencies are focused and intentional:

- `Simulator` depends on `FeeCalculator` for fee, spread, slippage, and fill price logic.
- `Simulator` depends on `PnLCalculator` for unrealized and realized P&L.
- Tests verify both unit-level fee behavior and end-to-end simulation behavior.
- Market cache integration allows slippage to scale with observed 24h volume.

```mermaid
classDiagram
class FeeCalculator {
+calculate(market, direction, amount, price, leverage, order_type) float
+calculate_slippage(market, order_type, amount, price, leverage, volume_24h) float
+calculate_spread(market, price) float
+get_fill_price(market, direction, order_type, price, amount, leverage, volume_24h) float
}
class Simulator {
+execute_signal(signal, quantity_override) string
+update_prices(market, symbol, price, mark_price, funding_rate) void
+place_limit_order(signal, quantity_override) string
+check_limit_orders(market, symbol, price) void
-_calc_fee(market, side, amount, price, leverage, order_type) float
-_calculate_order_quantity(signal, balance) tuple
}
class PnLCalculator {
+unrealized(position, current_price) float
+realized(position, exit_price) float
}
Simulator --> FeeCalculator : "uses"
Simulator --> PnLCalculator : "uses"
```

**Diagram sources**
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:192-258](file://paper_trading/simulator.py#L192-L258)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

**Section sources**
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:192-258](file://paper_trading/simulator.py#L192-L258)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Performance Considerations
- Fee calculations are simple arithmetic operations and should be inexpensive.
- Slippage calculation involves basic comparisons and multiplications.
- Fill price computation calls spread and slippage methods once per call.
- Order sizing for spot markets uses a small fixed iteration loop (up to four iterations) to converge on affordable quantity.
- Volume lookup comes from the market cache; invalid or missing volume defaults to zero slippage impact.
- Event publishing and persistence callbacks can introduce overhead outside the fee calculation itself.

Recommendations:
- Keep 24h volume data fresh to avoid unrealistic slippage assumptions.
- Avoid excessive retry loops in custom extensions; the simulator already caps iterations.
- Monitor persistence callback failures, as they can affect durability without changing fee math.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Issues
- **Unexpectedly high entry price**: Check whether the order is a market order and whether 24h volume is low, causing higher slippage.
- **Spot order rejected due to insufficient funds**: Verify that fees and reserved notional are included in affordability checks.
- **Futures order rejected due to insufficient margin**: Ensure reserved margin plus fee does not exceed available futures balance.
- **Limit order not filling**: Confirm that the current price crosses the limit price according to direction rules.
- **Net P&L discrepancy flag**: Review the trade’s audit JSON for differences between recorded net P&L and independent calculation.

### Debugging Steps
1. Inspect the fill price returned by `FeeCalculator.get_fill_price`.
2. Compare expected spread and slippage values with base assumptions.
3. Check 24h volume from the market cache.
4. Verify order type: limit orders have no slippage; market orders include slippage.
5. Confirm fee calculation uses notional, not leveraged margin.
6. Review simulator logs for rejection reasons such as daily loss limits, position limits, or exposure limits.

**Section sources**
- [fee_calculator.py:29-81](file://paper_trading/fee_calculator.py#L29-L81)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:438-501](file://paper_trading/simulator.py#L438-L501)
- [simulator.py:1196-1319](file://paper_trading/simulator.py#L1196-L1319)

## Conclusion
The `FeeCalculator` and `Simulator` together provide a realistic paper trading fee and execution model:

- Maker/taker fees are applied based on order type and market.
- Spread and slippage adjust fill prices to simulate market impact.
- Slippage scales with order size relative to 24h volume.
- Fees are deducted from account balances during trade execution.
- Position sizing accounts for fees and slippage, especially in spot markets.
- Net P&L reflects gross price movement minus entry and exit fees, with additional futures funding considerations handled separately.

This design enables strategy testing under realistic cost conditions while keeping the fee logic transparent, testable, and integrated with the broader paper trading workflow.

[No sources needed since this section summarizes without analyzing specific files]