# P&L Calculations

<cite>
**Referenced Files in This Document**   
- [pnl_calculator.py](file://paper_trading/pnl_calculator.py)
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
This document explains how profit and loss (P&L) is computed for paper trading positions, focusing on the `PnLCalculator` class and its integration with the paper trading simulator. It covers:

- How unrealized P&L reflects current price changes while a position remains open.
- How realized P&L is calculated when a position is closed or partially closed.
- The mathematical formulas used for LONG/BUY and SHORT/SELL positions.
- Practical examples showing how position size and market direction affect profits and losses.
- How real-time P&L values are updated during the simulator’s price update cycle and exposed through account equity breakdowns.

The goal is to make these calculations understandable for both technical and non-technical readers while remaining fully grounded in the actual implementation.

## Project Structure
The P&L logic lives in the paper trading subsystem:

- `paper_trading/pnl_calculator.py`: Contains the `PnLCalculator` class with the core unrealized and realized P&L methods.
- `paper_trading/simulator.py`: Implements the paper trading simulation lifecycle, including opening positions, updating prices, checking stop-loss/take-profit, applying funding, partial/full closures, and publishing events.
- `tests/test_paper_trading_phase5.py`: Contains tests that verify P&L behavior, including leverage independence and short-position correctness.

```mermaid
graph TB
Simulator["Simulator<br/>position lifecycle, pricing, risk"] --> PnLCalculator["PnLCalculator<br/>unrealized(), realized()"]
Simulator --> FeeCalculator["FeeCalculator<br/>fees and fill prices"]
Simulator --> FundingCalculator["FundingCalculator<br/>funding payments"]
Simulator --> LiquidationEngine["LiquidationEngine<br/>margin and liquidation checks"]
Simulator --> EventBus["EventBus<br/>position/order/trade events"]
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:623-676](file://paper_trading/simulator.py#L623-L676)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

**Section sources**
- [pnl_calculator.py:1-16](file://paper_trading/pnl_calculator.py#L1-L16)
- [simulator.py:1-73](file://paper_trading/simulator.py#L1-L73)

## Core Components
The primary component for P&L math is `PnLCalculator`. It provides two methods:

| Method | Purpose | Inputs | Output | Position Handling |
|---|---|---|---|---|
| `unrealized(position, current_price)` | Computes mark-to-market P&L for an open position | Position dictionary and current market price | Float representing unrealized P&L | Uses different formulas for LONG/BUY vs SHORT/SELL |
| `realized(position, exit_price)` | Computes realized P&L when closing or partially closing a position | Position dictionary and exit/fill price | Float representing realized P&L | Uses different formulas for LONG/BUY vs SHORT/SELL |

Key design points:

- Both methods treat `"LONG"` and `"BUY"` as equivalent long exposure.
- Both methods treat any other side (typically `"SHORT"` or `"SELL"`) as short exposure.
- P&L is proportional to position `amount`, not directly to leverage.
- Unrealized P&L uses the current price; realized P&L uses the exit price.

**Section sources**
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Architecture Overview
The simulator owns the position lifecycle and calls `PnLCalculator` at key moments:

1. **Position creation**: A new position starts with zero unrealized and realized P&L.
2. **Price updates**: Every time market data arrives, the simulator updates each matching open position’s `current_price` and recomputes `unrealized_pnl`.
3. **Exit checks**: Stop-loss, take-profit, and liquidation can trigger full or partial closures.
4. **Realization**: When a position closes, the simulator computes realized P&L using `realized()`, applies fees, updates balances, records trades, and publishes events.

```mermaid
sequenceDiagram
participant Market as "Market Data Feed"
participant Simulator as "Simulator.update_prices()"
participant Position as "Open Position"
participant Calculator as "PnLCalculator.unrealized()"
participant Equity as "Account Equity Breakdown"
Market->>Simulator : "price, mark_price, funding_rate"
Simulator->>Position : "update current_price"
Simulator->>Calculator : "unrealized(position, current_price)"
Calculator-->>Simulator : "unrealized_pnl"
Simulator->>Position : "store unrealized_pnl"
Simulator->>Equity : "sum unrealized P&L across positions"
Equity-->>Simulator : "total_equity, spot_equity, futures_equity"
```

**Diagram sources**
- [simulator.py:623-676](file://paper_trading/simulator.py#L623-L676)
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)
- [pnl_calculator.py:6-10](file://paper_trading/pnl_calculator.py#L6-L10)

## Detailed Component Analysis

### PnLCalculator Class
The `PnLCalculator` class is intentionally small and focused. It does not manage state, balances, fees, or risk limits. Its responsibility is pure P&L arithmetic based on position direction and quantity.

#### Class Diagram
```mermaid
classDiagram
class PnLCalculator {
+unrealized(position, current_price) float
+realized(position, exit_price) float
}
```

**Diagram sources**
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

#### Unrealized P&L Logic
Unrealized P&L measures how much the current position value has changed since entry, without actually closing the trade.

For a **long position** (`"LONG"` or `"BUY"`):
- If the current price rises above the entry price, unrealized P&L is positive.
- If the current price falls below the entry price, unrealized P&L is negative.
- The magnitude scales linearly with position `amount`.

For a **short position** (`"SHORT"` or `"SELL"`):
- If the current price falls below the entry price, unrealized P&L is positive.
- If the current price rises above the entry price, unrealized P&L is negative.
- The magnitude also scales linearly with position `amount`.

Mathematically:
- Long: `(current_price - entry_price) * amount`
- Short: `(entry_price - current_price) * amount`

Important implications:
- Larger positions produce proportionally larger unrealized gains or losses.
- Leverage does not change the P&L formula itself; it affects margin requirements and collateral, but the P&L per unit of underlying asset remains the same.

#### Realized P&L Logic
Realized P&L is the actual profit or loss when a position is closed or partially closed.

For a **long position**:
- Profit occurs when the exit price is higher than the entry price.
- Loss occurs when the exit price is lower than the entry price.
- Formula: `(exit_price - entry_price) * amount`

For a **short position**:
- Profit occurs when the exit price is lower than the entry price.
- Loss occurs when the exit price is higher than the entry price.
- Formula: `(entry_price - exit_price) * amount`

The simulator uses this method when:
- Fully closing a position.
- Partially closing a portion of a position.

In partial closures, the simulator passes a temporary position copy with only the closed portion’s `amount`, so realized P&L applies only to the closed slice.

#### Flowchart: Unrealized P&L Decision Path
```mermaid
flowchart TD
Start(["Compute unrealized P&L"]) --> CheckSide["Check position side"]
CheckSide --> IsLong{"Is side LONG or BUY?"}
IsLong --> |Yes| LongFormula["(current_price - entry_price) * amount"]
IsLong --> |No| ShortFormula["(entry_price - current_price) * amount"]
LongFormula --> ReturnResult["Return unrealized P&L"]
ShortFormula --> ReturnResult
```

**Diagram sources**
- [pnl_calculator.py:6-10](file://paper_trading/pnl_calculator.py#L6-L10)

#### Flowchart: Realized P&L Decision Path
```mermaid
flowchart TD
Start(["Compute realized P&L"]) --> CheckSide["Check position side"]
CheckSide --> IsLong{"Is side LONG or BUY?"}
IsLong --> |Yes| LongFormula["(exit_price - entry_price) * amount"]
IsLong --> |No| ShortFormula["(entry_price - exit_price) * amount"]
LongFormula --> ReturnResult["Return realized P&L"]
ShortFormula --> ReturnResult
```

**Diagram sources**
- [pnl_calculator.py:12-16](file://paper_trading/pnl_calculator.py#L12-L16)

**Section sources**
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

### Simulator Integration: Real-Time P&L Updates
The simulator integrates `PnLCalculator` into its price update loop. When market data arrives:

1. The simulator validates and normalizes the incoming price and optional mark price.
2. It locks account state to avoid concurrent mutations.
3. For each open position matching the symbol:
   - It updates `current_price`.
   - It calls `pnl_calc.unrealized()` and stores the result in `unrealized_pnl`.
   - It tracks favorable and adverse excursion percentages.
   - For futures, it may check liquidation.
   - It may trigger stop-loss or take-profit exits.
   - For futures, it may apply funding.

```mermaid
sequenceDiagram
participant PriceFeed as "Price Feed"
participant Simulator as "Simulator.update_prices()"
participant Position as "Matching Open Position"
participant PnL as "PnLCalculator.unrealized()"
participant ExitLogic as "_check_exit()"
participant CloseLogic as "_close_position() / _partial_close_position()"
PriceFeed->>Simulator : "update_prices(market, symbol, price)"
Simulator->>Position : "set current_price"
Simulator->>PnL : "unrealized(position, price)"
PnL-->>Simulator : "unrealized_pnl"
Simulator->>Position : "write unrealized_pnl"
Simulator->>ExitLogic : "check stop-loss / take-profit"
alt Exit triggered
ExitLogic->>CloseLogic : "full or partial close"
CloseLogic->>PnL : "realized(position, exit_price)"
PnL-->>CloseLogic : "realized_pnl"
end
```

**Diagram sources**
- [simulator.py:623-676](file://paper_trading/simulator.py#L623-L676)
- [simulator.py:677-694](file://paper_trading/simulator.py#L677-L694)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)
- [pnl_calculator.py:6-16](file://paper_trading/pnl_calculator.py#L6-L16)

**Section sources**
- [simulator.py:623-676](file://paper_trading/simulator.py#L623-L676)
- [simulator.py:677-694](file://paper_trading/simulator.py#L677-L694)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

### Practical P&L Examples

#### Example 1: Long Position with Price Increase
- Entry price: 100
- Current price: 110
- Amount: 2 units
- Direction: LONG

Unrealized P&L:
- `(110 - 100) * 2 = 20`

If closed at 110:
- Realized P&L: `(110 - 100) * 2 = 20`

Interpretation:
- The trader profits from buying low and selling higher.
- Doubling the position size doubles the profit.

#### Example 2: Long Position with Price Decrease
- Entry price: 100
- Current price: 90
- Amount: 2 units
- Direction: LONG

Unrealized P&L:
- `(90 - 100) * 2 = -20`

If closed at 90:
- Realized P&L: `(90 - 100) * 2 = -20`

Interpretation:
- The trader loses because the market moved against the long position.

#### Example 3: Short Position with Price Decrease
- Entry price: 100
- Current price: 90
- Amount: 2 units
- Direction: SHORT

Unrealized P&L:
- `(100 - 90) * 2 = 20`

If closed at 90:
- Realized P&L: `(100 - 90) * 2 = 20`

Interpretation:
- The trader profits by selling high and buying back lower.

#### Example 4: Short Position with Price Increase
- Entry price: 100
- Current price: 110
- Amount: 2 units
- Direction: SHORT

Unrealized P&L:
- `(100 - 110) * 2 = -20`

If closed at 110:
- Realized P&L: `(100 - 110) * 2 = -20`

Interpretation:
- The trader loses because the market moved against the short position.

#### Example 5: Impact of Position Size
With a price move of 10 units:

| Amount | Long P&L | Short P&L |
|---:|---:|---:|
| 1 | 10 | -10 |
| 2 | 20 | -20 |
| 5 | 50 | -50 |
| 10 | 100 | -100 |

This demonstrates that P&L scales linearly with position size.

#### Example 6: Leverage Does Not Change P&L Formula
Tests in the repository confirm that unrealized and realized P&L are independent of leverage. Leverage affects margin and risk controls, but the P&L calculation itself uses the underlying asset amount and price difference.

**Section sources**
- [test_paper_trading_phase5.py:1181-1217](file://tests/test_paper_trading_phase5.py#L1181-L1217)

### Account Equity and Display Integration
The simulator aggregates unrealized P&L into account-level metrics:

- Spot positions contribute `spot_unrealized_pnl`.
- Futures positions contribute `futures_unrealized_pnl`.
- Total equity includes available balance, reserved capital/margin, and unrealized P&L.

This means users see real-time P&L reflected in:
- Individual position `unrealized_pnl`.
- Account equity breakdown returned by the simulator.
- Daily P&L, which combines realized and unrealized effects through equity changes.

```mermaid
flowchart TD
Positions["Open Positions"] --> SumUnrealized["Sum unrealized_pnl per market"]
SumUnrealized --> EquityBreakdown["get_account_equity_breakdown()"]
EquityBreakdown --> Dashboard["Dashboard / API Response"]
Dashboard --> User["User Sees Real-Time P&L"]
```

**Diagram sources**
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)
- [simulator.py:152-162](file://paper_trading/simulator.py#L152-L162)
- [simulator.py:652-658](file://paper_trading/simulator.py#L652-L658)

**Section sources**
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)
- [simulator.py:152-162](file://paper_trading/simulator.py#L152-L162)
- [simulator.py:652-658](file://paper_trading/simulator.py#L652-L658)

## Dependency Analysis
`PnLCalculator` is a dependency of the simulator. The relationship is one-way: the simulator depends on `PnLCalculator`, but `PnLCalculator` does not depend on the simulator.

```mermaid
graph LR
Simulator["Simulator"] --> PnLCalculator["PnLCalculator"]
```

**Diagram sources**
- [simulator.py:30](file://paper_trading/simulator.py#L30)
- [simulator.py:62](file://paper_trading/simulator.py#L62)
- [simulator.py:652](file://paper_trading/simulator.py#L652)
- [simulator.py:803](file://paper_trading/simulator.py#L803)
- [simulator.py:920](file://paper_trading/simulator.py#L920)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

Coupling characteristics:
- Low coupling: `PnLCalculator` is stateless and relies only on simple dictionaries and floats.
- High cohesion: All P&L math is centralized in one class.
- Clear contract: Methods expect a position dictionary with `side`, `entry_price`, and `amount`, plus a price input.

Potential risks:
- If callers pass malformed position dictionaries, the calculator will raise errors rather than returning safe defaults.
- The calculator does not validate inputs; validation belongs to callers like the simulator.

**Section sources**
- [simulator.py:30](file://paper_trading/simulator.py#L30)
- [simulator.py:62](file://paper_trading/simulator.py#L62)
- [simulator.py:652](file://paper_trading/simulator.py#L652)
- [simulator.py:803](file://paper_trading/simulator.py#L803)
- [simulator.py:920](file://paper_trading/simulator.py#L920)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Performance Considerations
- The `PnLCalculator` methods are O(1) operations: they perform a constant number of arithmetic operations.
- In the simulator’s price update loop, P&L computation runs once per matching open position.
- With many open positions, total P&L computation cost grows linearly with the number of positions.
- Because the calculator is stateless and fast, it is suitable for frequent real-time updates.
- Fees, funding, liquidation checks, and persistence are separate concerns and may add overhead beyond P&L math.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common P&L Issues
| Symptom | Likely Cause | Resolution |
|---|---|---|
| Unrealized P&L stays zero after price updates | No matching open position for the symbol, or position status is not `OPEN` | Verify `update_prices` is called with the correct market and symbol, and the position remains open. |
| Realized P&L differs from expected gross price difference | Fees or allocated entry fees were applied | Check fee application in `_close_position` or `_partial_close_position`. |
| Short P&L appears inverted | Position side is not recognized as short | Ensure position `side` is `"SHORT"` or `"SELL"`. |
| Long P&L appears inverted | Position side is incorrectly set | Ensure position `side` is `"LONG"` or `"BUY"`. |
| P&L seems affected by leverage | Misunderstanding of P&L vs margin | Remember that P&L uses `amount`, not leverage; leverage affects margin and risk controls. |

### Debugging Steps
1. Inspect the position dictionary fields:
   - `side`
   - `entry_price`
   - `amount`
   - `current_price`
   - `unrealized_pnl`
   - `realized_pnl`
2. Confirm the simulator’s `update_prices` path is executing for the relevant symbol.
3. Check whether stop-loss, take-profit, or liquidation triggered a closure.
4. Review closed trades for realized P&L, fees, and close reason.
5. Use account equity breakdown to verify aggregated unrealized P&L.

**Section sources**
- [simulator.py:623-676](file://paper_trading/simulator.py#L623-L676)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)

## Conclusion
The `PnLCalculator` class provides a clean, minimal, and mathematically consistent foundation for P&L computation in the paper trading system. It separates pure P&L arithmetic from the broader simulation responsibilities held by the `Simulator`. 

Key takeaways:
- Long positions profit when prices rise and lose when prices fall.
- Short positions profit when prices fall and lose when prices rise.
- P&L scales linearly with position size.
- Leverage does not alter the P&L formula; it affects margin and risk management.
- Real-time unrealized P&L is computed during price updates and aggregated into account equity.
- Realized P&L is computed when positions are fully or partially closed, with fees and accounting safeguards handled by the simulator.

This separation of concerns makes the system easier to test, audit, and extend while keeping P&L logic transparent and predictable.