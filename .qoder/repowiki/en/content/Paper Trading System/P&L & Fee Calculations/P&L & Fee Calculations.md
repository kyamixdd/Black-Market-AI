# P&L & Fee Calculations

<cite>
**Referenced Files in This Document**
- [pnl_calculator.py](file://paper_trading/pnl_calculator.py)
- [fee_calculator.py](file://paper_trading/fee_calculator.py)
- [funding_calculator.py](file://paper_trading/funding_calculator.py)
- [simulator.py](file://paper_trading/simulator.py)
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
This document explains how the paper trading system computes profit and loss, models realistic exchange fees, and applies futures funding payments. It focuses on three calculators:

- **PnLCalculator**: Computes unrealized and realized P&L for positions, handling both long and short directions.
- **FeeCalculator**: Models maker/taker fees, spread crossing, and slippage based on order type and market depth assumptions.
- **FundingCalculator**: Calculates periodic futures funding payments using mark price, position size, and funding rate.

It also documents how these calculators integrate with the **Simulator**, which drives real-time P&L updates, fee deductions, liquidation checks, stop/target exits, and funding schedules.

## Project Structure
The relevant implementation lives under `paper_trading`:

```mermaid
graph TB
Simulator["Simulator<br/>Order execution, pricing, risk, events"] --> PnLCalc["PnLCalculator<br/>Unrealized & realized P&L"]
Simulator --> FeeCalc["FeeCalculator<br/>Fees, spread, slippage, fill price"]
Simulator --> FundCalc["FundingCalculator<br/>Futures funding payments"]
Simulator --> Liquidation["LiquidationEngine<br/>Margin ratio & liquidation"]
Simulator --> RiskMgr["RiskManager<br/>Position sizing & limits"]
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

## Core Components
- **PnLCalculator** provides direction-aware P&L math without leverage multipliers. Leverage affects margin requirements and funding notional exposure, but P&L is computed on underlying quantity and price differences.
- **FeeCalculator** separates fee cost from fill price impact:
  - Fees are percentage-based on notional and depend on market (Spot vs Futures) and order type (Maker/Limit vs Taker/Market).
  - Spread and slippage adjust the effective fill price against the trader.
  - Slippage scales with order notional relative to a 24-hour volume proxy.
- **FundingCalculator** charges or credits futures positions at fixed UTC funding boundaries, using mark price and position side.

**Section sources**
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [fee_calculator.py:4-16](file://paper_trading/fee_calculator.py#L4-L16)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [funding_calculator.py:8-38](file://paper_trading/funding_calculator.py#L8-L38)

## Architecture Overview
The simulator orchestrates the lifecycle of a trade and repeatedly calls the calculators during execution and price updates.

```mermaid
sequenceDiagram
participant Client as "Strategy / User"
participant Sim as "Simulator"
participant Fee as "FeeCalculator"
participant PnL as "PnLCalculator"
participant Fund as "FundingCalculator"
Client->>Sim : execute_signal(signal)
Sim->>Fee : get_fill_price(market, direction, order_type, entry, qty, leverage, volume_24h)
Fee-->>Sim : realistic fill price
Sim->>Fee : calculate_fee(market, direction, qty, fill_price, leverage, order_type)
Fee-->>Sim : fee amount
Sim->>Sim : reserve balance/margin + fee
Sim->>Sim : create open position
Note over Sim,PnL : On each price update
Client->>Sim : update_prices(market, symbol, price, mark_price, funding_rate)
Sim->>PnL : unrealized(position, current_price)
PnL-->>Sim : unrealized P&L
alt Futures funding boundary
Sim->>Fund : calculate(position, funding_rate, mark_price)
Fund-->>Sim : funding payment
Sim->>Sim : deduct funding from futures balance
end
```

**Diagram sources**
- [simulator.py:358-620](file://paper_trading/simulator.py#L358-L620)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)

## Detailed Component Analysis

### PnLCalculator
PnLCalculator implements simple, direction-aware P&L formulas:

- **Unrealized P&L**: `(current_price - entry_price) * amount` for longs; `(entry_price - current_price) * amount` for shorts.
- **Realized P&L**: Same logic applied at exit price.

Important design points:
- P&L does not multiply by leverage. Tests assert that leveraged and unleveraged positions produce identical P&L for the same underlying quantity and price move.
- The calculator accepts both `"LONG"/"BUY"` and `"SHORT"/"SELL"` sides.

```mermaid
flowchart TD
Start(["P&L Calculation"]) --> CheckSide{"Position Side?"}
CheckSide --> |Long/Buy| LongPath["(Exit or Current - Entry) * Amount"]
CheckSide --> |Short/Sell| ShortPath["(Entry - Exit or Current) * Amount"]
LongPath --> Result["Return P&L"]
ShortPath --> Result
```

**Diagram sources**
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

#### Example Scenarios
- Long position: Entry 100, current 110, amount 2 → unrealized P&L = 20.
- Short position: Entry 100, current 90, amount 2 → unrealized P&L = 20.
- Realized long exit at 120 after entry 100, amount 1 → realized P&L = 20.
- Realized short exit at 90 after entry 100, amount 1 → realized P&L = 10.

These scenarios align with tests asserting correct sign and magnitude for long and short realized/unrealized P&L.

**Section sources**
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [test_paper_trading_phase5.py:1181-1217](file://tests/test_paper_trading_phase5.py#L1181-L1217)

### FeeCalculator
FeeCalculator models realistic exchange costs through three mechanisms:

1. **Trading Fees**
   - Spot maker/taker rates and Futures maker/taker rates are defined as constants.
   - Maker status is determined by order type: `"LIMIT"` is maker; others are taker.
   - Fee = notional × applicable rate.

2. **Spread Cost**
   - Half-spread cost is modeled in basis points per market.
   - Used to approximate crossing the book when executing market orders.

3. **Slippage Modeling**
   - Base slippage differs between Spot and Futures.
   - Limit orders have zero slippage if filled.
   - Market orders incur additional slippage scaled by order notional relative to 24-hour volume.
   - Larger relative orders increase slippage via a capped multiplier.

4. **Fill Price Adjustment**
   - For buys/longs: fill price increases by spread + slippage.
   - For sells/shorts: fill price decreases by spread + slippage.
   - Limit orders return the limit price directly.

```mermaid
flowchart TD
Start(["get_fill_price"]) --> OrderType{"Order Type?"}
OrderType --> |LIMIT| ReturnLimit["Return limit price"]
OrderType --> |MARKET| Compute["Compute spread + slippage"]
Compute --> Direction{"Direction?"}
Direction --> |Buy/Long| BuyPrice["price + spread + slippage"]
Direction --> |Sell/Short| SellPrice["price - spread - slippage"]
BuyPrice --> End(["Return adjusted fill price"])
SellPrice --> End
ReturnLimit --> End
```

**Diagram sources**
- [fee_calculator.py:68-81](file://paper_trading/fee_calculator.py#L68-L81)

#### Example Scenarios
- Spot market buy: Notional $10,000, maker rate 0.1%, taker rate 0.1% → fee = $10.
- Futures market sell: Notional $10,000, maker rate 0.02%, taker rate 0.05% → fee = $5.
- Limit order: No slippage; fill price equals limit price.
- Market order on low-volume symbol: Higher volume ratio increases slippage multiplier, raising adverse price impact.

Tests verify:
- Fees are independent of leverage.
- Slippage depends on notional and volume, not leverage.

**Section sources**
- [fee_calculator.py:4-16](file://paper_trading/fee_calculator.py#L4-L16)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [test_paper_trading_phase5.py:1157-1177](file://tests/test_paper_trading_phase5.py#L1157-L1177)

### FundingCalculator
FundingCalculator handles periodic futures funding payments:

- **Rate Validation**: Rejects non-finite funding rates.
- **Mark Price Preference**: Uses provided mark price when available; otherwise falls back to position current or entry price.
- **Notional Basis**: Funding is charged on `amount × funding_price`, not initial margin.
- **Directional Payment**:
  - Positive funding rate: longs pay, shorts receive.
  - Negative funding rate: shorts pay, longs receive.
- **Boundary Logic**:
  - Funding occurs at fixed UTC intervals (every 8 hours).
  - Positions become eligible at the first scheduled boundary after opening.
  - Timestamps are persisted to avoid double-charging across restarts.

```mermaid
flowchart TD
Start(["calculate(position, funding_rate, mark_price)"]) --> MarketCheck{"market == FUTURES?"}
MarketCheck --> |No| Zero["Return 0.0"]
MarketCheck --> |Yes| ValidateRate["Validate funding rate finite"]
ValidateRate --> DeterminePrice["Use mark_price or fallback to current/entry"]
DeterminePrice --> ValidatePrice["Validate price finite and positive"]
ValidatePrice --> Notional["notional = amount × funding_price"]
Notional --> Side{"side == LONG/BUY or SHORT/SELL?"}
Side --> |LONG/BUY| Pay["return notional × rate"]
Side --> |SHORT/SELL| Receive["return -notional × rate"]
Side --> |Other| Error["Raise ValueError"]
```

**Diagram sources**
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)

#### Example Scenarios
- Long futures: Amount 1, mark price 110, funding rate 0.01 → payment = 1.1 (long pays).
- Short futures: Amount 0.1, entry 50,000, funding rate 0.0001 → payment = -5.0 (short receives).
- Spot position: Funding always returns 0.

Tests confirm:
- Unknown sides raise errors.
- Invalid mark prices raise errors.
- Mark price is used instead of last price.
- Funding times cover expected boundaries.

**Section sources**
- [funding_calculator.py:8-38](file://paper_trading/funding_calculator.py#L8-L38)
- [funding_calculator.py:40-66](file://paper_trading/funding_calculator.py#L40-L66)
- [test_paper_trading_phase5.py:1099-1147](file://tests/test_paper_trading_phase5.py#L1099-L1147)

### Simulator Integration
The Simulator ties everything together:

- **Order Execution**:
  - Computes realistic fill price using spread and slippage.
  - Deducts fees upfront and reserves capital/margin.
  - Creates positions with tracked entry, amount, leverage, and fees paid.
- **Price Updates**:
  - Updates current price and recalculates unrealized P&L.
  - Checks liquidation for futures.
  - Applies stop-loss and take-profit closures.
  - Applies funding for futures when a boundary is reached.
- **Closing Positions**:
  - Computes realized P&L using PnLCalculator.
  - Applies exit fees and adjusts balances accordingly.
  - Records closed trades with audit fields verifying net P&L consistency.

```mermaid
sequenceDiagram
participant Sim as "Simulator.update_prices"
participant PnL as "PnLCalculator"
participant Liq as "LiquidationEngine"
participant Close as "_check_exit/_close_position"
participant Fund as "FundingCalculator"
Sim->>Sim : validate price/mark/funding inputs
Sim->>PnL : unrealized(position, current_price)
PnL-->>Sim : unrealized P&L
Sim->>Liq : check_liquidation(position, mark_price)
alt Liquidation triggered
Sim->>Close : _close_position(mark_price, "LIQUIDATION")
else Normal close triggers
Sim->>Close : _check_exit(price)
end
alt Futures funding boundary
Sim->>Fund : calculate(position, funding_rate, mark_price)
Fund-->>Sim : funding payment
Sim->>Sim : deduct futures balance and persist
end
```

**Diagram sources**
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [simulator.py:677-779](file://paper_trading/simulator.py#L677-L779)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

#### Real-Time P&L Updates
- Each price tick recalculates unrealized P&L for matching open positions.
- Max favorable/adverse excursion percentages are updated and persisted when changed.
- Daily equity baseline is maintained to compute daily P&L including unrealized losses.

#### Accurate Cost Modeling
- Fill price includes spread and slippage for market orders.
- Fees are deducted at entry and again at exit.
- Position sizing accounts for slippage-adjusted fill price and fee-per-unit affordability for Spot buys.
- Futures margin reservations consider leverage; Spot reservations use full notional.

**Section sources**
- [simulator.py:181-258](file://paper_trading/simulator.py#L181-L258)
- [simulator.py:358-620](file://paper_trading/simulator.py#L358-L620)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

## Dependency Analysis
The main dependencies among components are:

```mermaid
classDiagram
class Simulator {
+execute_signal()
+update_prices()
+validate_new_position()
+_apply_funding()
+_close_position()
}
class PnLCalculator {
+unrealized()
+realized()
}
class FeeCalculator {
+calculate()
+calculate_slippage()
+calculate_spread()
+get_fill_price()
}
class FundingCalculator {
+calculate()
+should_apply_funding()
+get_funding_times()
}
class LiquidationEngine {
+is_at_risk()
+check_liquidation()
+calculate_liquidation_price()
}
class RiskManager {
+validate_leverage()
+calculate_position_size()
+check_*()
}
Simulator --> PnLCalculator : "uses"
Simulator --> FeeCalculator : "uses"
Simulator --> FundingCalculator : "uses"
Simulator --> LiquidationEngine : "uses"
Simulator --> RiskManager : "uses"
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

## Performance Considerations
- **P&L calculations** are O(1) per position and executed per price update.
- **Fee calculations** are O(1) and involve basic arithmetic; slippage uses a constant-time volume ratio adjustment.
- **Funding calculations** are O(1) per position and only applied at scheduled boundaries.
- **Simulator update loop** iterates over open positions once per price update; ensure market data updates are throttled appropriately to avoid excessive computation.
- **Persistence callbacks** can be I/O-bound; batch or debounce where possible to reduce overhead.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and diagnostics:

- **Invalid funding rate or mark price**:
  - FundingCalculator raises `ValueError` for non-finite values.
  - Ensure upstream data providers supply valid numeric funding rates and mark prices.

- **Unexpected P&L signs**:
  - Verify position side (`"LONG"/"BUY"` vs `"SHORT"/"SELL"`).
  - Confirm entry and exit prices are finite and positive.

- **Fee discrepancies**:
  - Check order type: LIMIT orders are makers; MARKET orders are takers.
  - Confirm market classification (SPOT vs FUTURES).
  - Inspect fill price adjustments due to spread and slippage.

- **Funding double-charges**:
  - Ensure `last_funding_time` and `opened_at` are persisted correctly.
  - Verify funding boundaries align with UTC 8-hour intervals.

- **Simulator state inconsistencies**:
  - Review event bus publications and persistence callbacks for failures.
  - Use daily equity baseline and account equity breakdown to reconcile balances.

**Section sources**
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

## Conclusion
The paper trading system’s calculators provide clear, testable foundations for realistic simulation:

- **PnLCalculator** delivers accurate directional P&L independent of leverage.
- **FeeCalculator** models exchange-like costs with maker/taker fees, spread crossing, and volume-sensitive slippage.
- **FundingCalculator** enforces futures funding rules using mark price and scheduled UTC boundaries.
- **Simulator** integrates these components into a robust update cycle that maintains accurate balances, positions, and P&L while supporting risk controls, liquidation, and recovery.

Together, they enable credible paper trading simulations suitable for strategy development, backtesting validation, and live pre-trade analysis.