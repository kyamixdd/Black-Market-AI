# Funding Calculations

<cite>
**Referenced Files in This Document**
- [funding_calculator.py](file://paper_trading/funding_calculator.py)
- [simulator.py](file://paper_trading/simulator.py)
- [orchestrator.py](file://core/orchestrator.py)
- [scanner.py](file://market/scanner.py)
- [test_paper_trading_phase5.py](file://tests/test_paper_trading_phase5.py)
- [test_paper_trading_persistence.py](file://tests/test_paper_trading_persistence.py)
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
This document explains how the paper trading system calculates and applies periodic funding payments for Futures positions. It focuses on the `FundingCalculator`, its integration with the `Simulator`, and the broader data flow from market scanning to account balance and P&L updates.

Key concepts covered:
- How funding rates are applied to position notional value.
- The relationship between funding rate, mark price, and position size.
- The 8-hour UTC settlement schedule.
- How positive and negative funding affects long and short positions differently.
- Examples of funding payment calculations across different scenarios.
- How funding is integrated into the simulator’s funding cycle and reflected in balances and P&L.

## Project Structure
The funding calculation logic lives in the paper trading layer and is driven by market data events:

```mermaid
graph TB
Scanner["Market Scanner<br/>Parses exchange snapshots"] --> Cache["Market Cache<br/>Holds latest ticker + funding_rate"]
Orchestrator["Orchestrator<br/>Handles market snapshot events"] --> Simulator["Paper Trading Simulator<br/>update_prices()"]
Simulator --> FundingCalc["FundingCalculator<br/>calculate(), should_apply_funding()"]
Simulator --> Account["Account State<br/>futures_balance, futures_positions"]
```

**Diagram sources**
- [scanner.py:404-411](file://market/scanner.py#L404-L411)
- [orchestrator.py:866-886](file://core/orchestrator.py#L866-L886)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [funding_calculator.py:8-38](file://paper_trading/funding_calculator.py#L8-L38)

**Section sources**
- [scanner.py:404-411](file://market/scanner.py#L404-L411)
- [orchestrator.py:866-886](file://core/orchestrator.py#L866-L886)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [funding_calculator.py:8-38](file://paper_trading/funding_calculator.py#L8-L38)

## Core Components
- `FundingCalculator`: Computes a single funding payment for a Futures position using position amount, funding rate, and mark price. It also provides helpers for determining whether funding should be applied at a given time boundary.
- `Simulator`: Owns account state, open positions, and the funding lifecycle. It calls `FundingCalculator` when a scheduled funding boundary is reached and adjusts the Futures balance and position-level funding fees.
- `Orchestrator`: Bridges market snapshot events to the simulator, passing both mark price and funding rate.
- Market scanner: Extracts funding rate from exchange data and stores it in the market cache so the orchestrator can forward it to the simulator.

**Section sources**
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [orchestrator.py:866-886](file://core/orchestrator.py#L866-L886)
- [scanner.py:404-411](file://market/scanner.py#L404-L411)

## Architecture Overview
The funding flow is event-driven and synchronized to fixed UTC boundaries:

```mermaid
sequenceDiagram
participant Exchange as "Exchange Data"
participant Scanner as "Market Scanner"
participant Cache as "Market Cache"
participant Orchestrator as "Orchestrator"
participant Simulator as "Simulator.update_prices()"
participant FundingCalc as "FundingCalculator"
participant Account as "Futures Balance & Positions"
Exchange-->>Scanner : "Ticker / Funding Rate"
Scanner->>Cache : "Store funding_rate"
Orchestrator->>Cache : "Get snapshot"
Orchestrator->>Simulator : "update_prices(market, symbol, price,<br/>mark_price, funding_rate)"
Simulator->>Simulator : "Check 8h UTC funding boundary"
alt Boundary eligible
Simulator->>FundingCalc : "calculate(position, funding_rate, mark_price)"
FundingCalc-->>Simulator : "payment"
Simulator->>Account : "Update position.fees_paid<br/>Update position.last_funding_time<br/>Adjust futures_balance"
else Not eligible
Simulator-->>Simulator : "Skip funding"
end
```

**Diagram sources**
- [scanner.py:404-411](file://market/scanner.py#L404-L411)
- [orchestrator.py:866-886](file://core/orchestrator.py#L866-L886)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)

## Detailed Component Analysis

### FundingCalculator
`FundingCalculator` implements the core funding math and timing helpers.

#### Key responsibilities
- Calculate funding payment based on position notional, funding rate, and mark price.
- Enforce that only Futures positions receive funding.
- Validate inputs: finite funding rate and finite positive mark price.
- Support both long and short sides, including aliases like BUY/SELL.
- Determine whether a funding interval has been crossed since the position opened or last settled.
- Generate all scheduled funding timestamps over a time range.

#### Funding payment formula
The implementation computes funding as:

- `notional = amount × funding_price`
- For LONG or BUY: `payment = notional × funding_rate`
- For SHORT or SELL: `payment = -notional × funding_rate`

Where `funding_price` is:
- The provided `mark_price` if available.
- Otherwise, `position.current_price`.
- Otherwise, `position.entry_price`.

This means leverage does not directly multiply the funding payment; leverage changes required margin but does not change the underlying exposure used for funding.

```mermaid
flowchart TD
Start(["Calculate Funding"]) --> CheckMarket["Is market FUTURES?"]
CheckMarket --> |No| ReturnZero["Return 0.0"]
CheckMarket --> |Yes| ParseRate["Parse funding_rate"]
ParseRate --> RateValid{"Rate finite?"}
RateValid --> |No| ErrorRate["Raise ValueError"]
RateValid --> |Yes| ResolvePrice["Resolve funding_price:<br/>mark_price OR current_price OR entry_price"]
ResolvePrice --> PriceValid{"Price finite and positive?"}
PriceValid --> |No| ErrorPrice["Raise ValueError"]
PriceValid --> |Yes| ComputeNotional["Compute notional = amount × funding_price"]
ComputeNotional --> SideCheck{"Side is LONG/BUY or SHORT/SELL?"}
SideCheck --> |LONG/BUY| LongPayment["Return notional × rate"]
SideCheck --> |SHORT/SELL| ShortPayment["Return -notional × rate"]
SideCheck --> |Other| ErrorSide["Raise ValueError"]
```

**Diagram sources**
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)

#### Settlement eligibility
`should_apply_funding` checks whether a new 8-hour UTC funding boundary has been crossed since either:
- The position was opened.
- The last recorded funding timestamp.

It uses:
- `FUNDING_INTERVAL_HOURS = 8`
- Millisecond-based boundary alignment to 00:00, 08:00, and 16:00 UTC.

```mermaid
flowchart TD
Entry(["should_apply_funding"]) --> IsFutures{"Position market == FUTURES?"}
IsFutures --> |No| False["Return False"]
IsFutures --> |Yes| Interval["interval_ms = 8 hours in milliseconds"]
Interval --> Boundary["boundary = floor(current_time_ms / interval_ms) * interval_ms"]
Boundary --> LastOpened["last = last_funding_time or 0<br/>opened_ms = opened_at or 0"]
LastOpened --> Eligible{"boundary > max(last, opened_ms)?"}
Eligible --> |Yes| True["Return True"]
Eligible --> |No| False
```

**Diagram sources**
- [funding_calculator.py:40-53](file://paper_trading/funding_calculator.py#L40-L53)

#### Time window helper
`get_funding_times(start_time_ms, end_time_ms)` returns all 8-hour funding timestamps between two millisecond timestamps, rounding up to the next boundary and iterating in 8-hour steps.

**Section sources**
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)

### Simulator Integration
The `Simulator` owns the live paper trading state and integrates funding into the price update loop.

#### Price update and funding trigger
When market data arrives:
1. `update_prices` validates price and mark price.
2. It updates each open position’s current price and unrealized P&L.
3. For Futures positions, it checks liquidation and exit conditions.
4. If a funding rate is present and the position is still open, it calls `_apply_funding`.

```mermaid
sequenceDiagram
participant Orchestrator as "Orchestrator"
participant Simulator as "Simulator.update_prices"
participant Position as "Open Position"
participant Funding as "_apply_funding"
participant Calc as "FundingCalculator"
participant Balance as "futures_balance"
Orchestrator->>Simulator : "update_prices(market, symbol, price,<br/>mark_price, funding_rate)"
Simulator->>Position : "Update current_price and unrealized_pnl"
Simulator->>Position : "Check liquidation and exits"
alt Market == FUTURES and funding_rate provided
Simulator->>Funding : "_apply_funding(position, funding_rate, mark_price)"
Funding->>Funding : "Check 8h UTC boundary and opened_at"
alt Boundary eligible
Funding->>Calc : "calculate(position, funding_rate, mark_price)"
Calc-->>Funding : "payment"
Funding->>Position : "Update fees_paid and last_funding_time"
Funding->>Balance : "Subtract payment"
else Not eligible
Funding-->>Simulator : "Skip"
end
else No funding
Simulator-->>Simulator : "Continue"
end
```

**Diagram sources**
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)

#### Funding application details
`_apply_funding` enforces:
- Fixed UTC 8-hour boundaries, not an arbitrary interval after opening.
- A position cannot be charged immediately on the first tick after opening; it must cross a scheduled boundary after `opened_at`.
- Idempotent persistence: it records `position.fees_paid`, `position.last_funding_time`, and adjusts `self.futures_balance`.
- Transaction-like safety: if persisting the position fails, it rolls back the fee and timestamp changes and restores the previous balance.

```mermaid
flowchart TD
ApplyStart["_apply_funding"] --> Now["Compute current UTC boundary (8h)"]
Now --> Compare["Compare current_boundary_ms with<br/>last_funding_time and opened_at"]
Compare --> Eligible{"Boundary > last and > opened?"}
Eligible --> |No| Skip["Return without charging"]
Eligible --> |Yes| Payment["Call FundingCalculator.calculate()"]
Payment --> Finite{"Payment finite?"}
Finite --> |No| RaiseError["Raise ValueError"]
Finite --> |Yes| UpdateState["Update position.fees_paid<br/>Update position.last_funding_time<br/>Subtract payment from futures_balance"]
UpdateState --> Persist["Persist position via callback"]
Persist --> PersistOK{"Persist succeeded?"}
PersistOK --> |Yes| Done["Done"]
PersistOK --> |No| Rollback["Rollback fees_paid,<br/>last_funding_time, futures_balance"]
```

**Diagram sources**
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)

#### Account equity and daily P&L
Funding reduces the Futures balance when the calculated payment is positive. Because funding is added to `position.fees_paid`, it is treated as a cost component of the position’s realized accounting. Daily P&L is computed from total equity, which includes available balances, reserved collateral/margin, and unrealized P&L. Therefore, funding costs indirectly affect daily P&L through their impact on account equity and position-level fee tracking.

**Section sources**
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [simulator.py:78-162](file://paper_trading/simulator.py#L78-L162)

### Market Data Flow
The funding rate originates from exchange data and flows through the scanner, cache, orchestrator, and simulator:

- The scanner parses exchange funding rate data and stores it in the market cache.
- The orchestrator reads the latest snapshot and forwards `mark_price` and `funding_rate` to `simulator.update_prices`.
- The simulator then decides whether to apply funding based on the 8-hour UTC boundary.

```mermaid
flowchart LR
ExchangeData["Exchange Funding Rate"] --> Scanner["Scanner.parse_funding_rate"]
Scanner --> Cache["Market Cache.funding_rate"]
Cache --> Orchestrator["Orchestrator._on_market_snapshot"]
Orchestrator --> Simulator["Simulator.update_prices"]
Simulator --> FundingCycle["Simulator._apply_funding"]
```

**Diagram sources**
- [scanner.py:404-411](file://market/scanner.py#L404-L411)
- [orchestrator.py:866-886](file://core/orchestrator.py#L866-L886)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)

**Section sources**
- [scanner.py:404-411](file://market/scanner.py#L404-L411)
- [orchestrator.py:866-886](file://core/orchestrator.py#L866-L886)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)

## Dependency Analysis
The funding subsystem has clear separation of concerns:

- `FundingCalculator` is stateless and focused on math and input validation.
- `Simulator` holds state and coordinates timing, persistence, and balance updates.
- `Orchestrator` connects external market events to the simulator.
- Tests validate directionality, mark price usage, invalid inputs, and persistence rollback behavior.

```mermaid
classDiagram
class FundingCalculator {
+FUNDING_INTERVAL_HOURS
+calculate(position, funding_rate, mark_price) float
+should_apply_funding(position, current_time_ms) bool
+get_funding_times(start_time_ms, end_time_ms) list[int]
}
class Simulator {
+futures_balance float
+futures_positions dict
+fee_calc
+funding_calc FundingCalculator
+update_prices(market, symbol, price, mark_price, funding_rate) void
+_apply_funding(position, funding_rate, mark_price) void
}
class Orchestrator {
+_on_market_snapshot(event) void
}
class Scanner {
+parse_funding_rate(item) float
}
Simulator --> FundingCalculator : "uses"
Orchestrator --> Simulator : "calls update_prices"
Scanner --> Orchestrator : "feeds market cache"
```

**Diagram sources**
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [orchestrator.py:866-886](file://core/orchestrator.py#L866-L886)
- [scanner.py:404-411](file://market/scanner.py#L404-L411)

**Section sources**
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [orchestrator.py:866-886](file://core/orchestrator.py#L866-L886)
- [scanner.py:404-411](file://market/scanner.py#L404-L411)

## Performance Considerations
- Funding calculation is O(1) per open position per funding boundary.
- The simulator iterates over open positions once per price update, applying funding only when the 8-hour UTC boundary is crossed.
- Input validation prevents expensive or undefined operations by rejecting non-finite rates and prices early.
- Persistence failures are rolled back to avoid inconsistent state, which adds small overhead but protects correctness.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common issues and diagnostics

- **Unexpected zero funding:**
  - Non-Futures markets return zero funding.
  - Missing or invalid funding rate may cause the simulator to skip funding.
  - Verify that the market is `FUTURES` and that `funding_rate` is provided in the market snapshot.

- **Incorrect sign for shorts:**
  - Shorts receive funding when the rate is positive because the payment is negated.
  - Confirm side aliases (`SHORT`/`SELL`) are handled consistently.

- **Mark price vs last price:**
  - Funding uses mark price when available; otherwise it falls back to current or entry price.
  - Ensure the orchestrator passes `mark_price` from the market snapshot.

- **Funding not applied immediately after opening:**
  - Funding is tied to scheduled UTC boundaries and must occur after the position’s `opened_at` time.
  - A position becomes eligible at the first scheduled funding boundary after opening.

- **Persistence failure during funding:**
  - If persisting the position fails, the simulator rolls back `fees_paid`, `last_funding_time`, and `futures_balance`.
  - Investigate database or callback errors when funding appears missing after restarts.

**Section sources**
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [test_paper_trading_persistence.py:345-368](file://tests/test_paper_trading_persistence.py#L345-L368)

## Conclusion
The funding system models realistic Futures funding mechanics:
- Funding is calculated on position notional, not leveraged margin.
- Mark price is preferred for funding valuation.
- Positive funding favors shorts; negative funding favors longs.
- Settlement occurs at fixed 8-hour UTC boundaries, not relative to position open time.
- The simulator integrates funding into account state and position-level fee tracking, ensuring idempotent and resilient updates.

For practical use:
- Treat funding as a recurring cost or credit depending on position side and funding rate sign.
- Monitor cumulative funding through `position.fees_paid`.
- Track daily P&L awareness, since funding impacts account equity and realized accounting.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Example Scenarios

#### High funding rate environment
- Scenario: Large positive funding rate.
- Effect:
  - Long positions pay funding proportional to notional.
  - Short positions receive funding.
- Calculation reference:
  - Use `FundingCalculator.calculate` with high `funding_rate`.
  - Directional sign follows long pays, short receives.

**Section sources**
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)
- [test_paper_trading_phase5.py:1092-1109](file://tests/test_paper_trading_phase5.py#L1092-L1109)

#### Position size impact
- Scenario: Larger position amounts increase funding exposure linearly.
- Effect:
  - Doubling position size doubles funding payment magnitude.
- Calculation reference:
  - `notional = amount × funding_price`.
  - Payment scales with `amount`.

**Section sources**
- [funding_calculator.py:26-38](file://paper_trading/funding_calculator.py#L26-L38)
- [test_paper_trading_phase5.py:170-178](file://tests/test_paper_trading_phase5.py#L170-L178)

#### Cumulative effect over time
- Scenario: Holding a position across multiple funding intervals.
- Effect:
  - Each eligible boundary applies another funding payment.
  - Cumulative funding is tracked in `position.fees_paid`.
- Calculation reference:
  - Use `get_funding_times` to enumerate boundaries.
  - Sum payments across intervals.

**Section sources**
- [funding_calculator.py:55-66](file://paper_trading/funding_calculator.py#L55-L66)
- [simulator.py:763-779](file://paper_trading/simulator.py#L763-L779)