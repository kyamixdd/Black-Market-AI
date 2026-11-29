# Liquidation & Margin Management

<cite>
**Referenced Files in This Document**   
- [liquidation_engine.py](file://paper_trading/liquidation_engine.py)
- [simulator.py](file://paper_trading/simulator.py)
- [funding_calculator.py](file://paper_trading/funding_calculator.py)
- [event_bus.py](file://core/event_bus.py)
- [event_models.py](file://core/event_models.py)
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
This document explains the Futures liquidation and margin management system implemented in the paper trading simulator. It focuses on:

- The `LiquidationEngine`, which computes liquidation prices, checks whether a position is liquidated, calculates a display-oriented margin ratio, and detects proximity to liquidation.
- The `Simulator`, which integrates liquidation checks into its price update cycle, publishes pre-liquidation margin alerts, executes forced closures, applies funding payments, and supports partial and full position exits.
- The event-driven integration through `EventBus` and `EventType`, including how risk alerts and trade closure events are published.
- The relationship between funding costs and margin requirements, including settlement timing and balance adjustments.
- Edge cases such as invalid inputs, rapid price movements, partial liquidations, and recovery behavior after liquidation events.

The goal is to make the liquidation workflow understandable for both developers and non-specialists while preserving precise references to the source code.

## Project Structure
The liquidation and margin logic lives primarily under the paper trading module, with cross-cutting infrastructure provided by the core event system.

```mermaid
graph TB
subgraph "Paper Trading"
SIM["Simulator<br/>price updates, funding, closes"]
LIQ["LiquidationEngine<br/>liquidation price, margin ratio, at-risk check"]
FUND["FundingCalculator<br/>8-hour funding settlements"]
end
subgraph "Core Event System"
BUS["EventBus<br/>async queue, persistence, dispatch"]
EVT["EventType<br/>RISK_ALERT, POSITION_CLOSED, etc."]
end
TESTS["Test suite<br/>liquidation scenarios"]
SIM --> LIQ
SIM --> FUND
SIM --> BUS
BUS --> EVT
TESTS --> LIQ
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

## Core Components
- **LiquidationEngine**: Provides deterministic liquidation price calculation, liquidation checks, a simplified margin ratio metric, and an at-risk proximity detector.
- **Simulator**: Owns positions, balances, orders, and lifecycle methods; it calls the liquidation engine during price updates, publishes risk alerts, and forces position closure when thresholds are breached.
- **FundingCalculator**: Computes funding payments based on notional exposure and 8-hour UTC settlement boundaries.
- **EventBus and EventType**: Provide structured, asynchronous event publishing and subscription, including risk alerts and trade lifecycle events.

Key responsibilities:
- Compute liquidation price from entry price, leverage, side, and maintenance margin rate.
- Detect when mark price crosses the liquidation threshold.
- Emit pre-liquidation margin alerts before forced closure.
- Close positions fully or partially, adjusting balances, fees, and realized P&L.
- Apply funding payments at scheduled intervals without double-charging.

**Section sources**
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

## Architecture Overview
The liquidation workflow is event-driven and tightly coupled to the simulator’s price update cycle.

```mermaid
sequenceDiagram
participant Market as "Market Data Source"
participant Simulator as "Simulator.update_prices"
participant Engine as "LiquidationEngine"
participant Bus as "EventBus"
participant Types as "EventType"
Market->>Simulator : "price, mark_price, funding_rate"
Simulator->>Simulator : "update unrealized PnL and excursions"
Simulator->>Engine : "is_at_risk(position, mark_price)"
alt Near liquidation
Simulator->>Engine : "get_margin_ratio(position, mark_price)"
Simulator->>Bus : "publish RISK_ALERT (MARGIN_RISK)"
end
Simulator->>Engine : "check_liquidation(position, mark_price)"
alt Liquidated
Simulator->>Simulator : "_close_position(..., reason='LIQUIDATION')"
Simulator->>Bus : "publish RISK_ALERT (LIQUIDATION)"
Simulator->>Bus : "publish POSITION_CLOSED"
else Not liquidated
Simulator->>Simulator : "continue normal stop/TP/funding checks"
end
```

**Diagram sources**
- [simulator.py:623-733](file://paper_trading/simulator.py#L623-L733)
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)
- [event_bus.py:44-107](file://core/event_bus.py#L44-L107)
- [event_models.py:12-36](file://core/event_models.py#L12-L36)

## Detailed Component Analysis

### LiquidationEngine
The liquidation engine encapsulates all mathematical and decision logic for Futures liquidation.

#### Class Responsibilities
- `calculate_liquidation_price`: Returns the liquidation price for a Futures position using entry price, leverage, side, and a default maintenance margin rate.
- `check_liquidation`: Compares current mark price against the computed liquidation price and returns whether liquidation should occur.
- `get_margin_ratio`: Returns a simplified health metric used for display and relative ranking; it is not directly comparable to the maintenance margin rate.
- `is_at_risk`: Determines whether the position is within a configurable buffer around the liquidation price, enabling pre-liquidation alerts.

#### Liquidation Price Formula
For a long position:
- Liquidation price = entry × (1 − 1/leverage + mmr)

For a short position:
- Liquidation price = entry × (1 + 1/leverage − mmr)

Where:
- `entry` is the position entry price.
- `leverage` is the position leverage.
- `mmr` is the maintenance margin rate, currently a constant default of 0.05.

Inputs are validated for finiteness and positivity. Non-Futures markets return safe defaults.

#### Margin Ratio Calculation
The margin ratio is defined as:
- For longs: `(1 + (price − entry)/entry) × leverage`
- For shorts: `(1 + (entry − price)/entry) × leverage`

This metric represents a scaled equity-like health indicator. It is intended for display and relative ordering rather than direct comparison to the maintenance margin rate.

#### At-Risk Detection
A position is considered at risk if the mark price is within a multiplicative buffer around the liquidation price:
- Long: `price ≤ liq_price × threshold`
- Short: `price ≥ liq_price / threshold`

The default threshold is 1.2, meaning a long is at risk when the price is within roughly 20% above the liquidation price.

```mermaid
flowchart TD
Start(["Input: position, mark_price"]) --> Validate["Validate market, price, leverage, entry"]
Validate --> Valid{"Valid inputs?"}
Valid --> |No| ReturnSafe["Return safe default or zero"]
Valid --> |Yes| SideCheck{"Side is LONG/BUY?"}
SideCheck --> |Yes| LongFormula["liq = entry × (1 − 1/leverage + mmr)"]
SideCheck --> |No| ShortFormula["liq = entry × (1 + 1/leverage − mmr)"]
LongFormula --> Compare["Compare mark_price with liq_price"]
ShortFormula --> Compare
Compare --> Result{"Liquidation triggered?"}
Result --> |Yes| Trigger["Return True"]
Result --> |No| SafeExit["Return False"]
```

**Diagram sources**
- [liquidation_engine.py:11-49](file://paper_trading/liquidation_engine.py#L11-L49)

**Section sources**
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)

### Simulator Integration
The simulator orchestrates position lifecycle and integrates liquidation checks into every price update.

#### Price Update Cycle
When `update_prices` receives new market data:
1. Validates and normalizes `price` and `mark_price`.
2. Updates each matching open position’s current price and unrealized P&L.
3. Tracks favorable and adverse excursion percentages.
4. Calls `_check_liquidation` for Futures positions.
5. Checks stop-loss and take-profit exits.
6. Applies funding payments when a funding rate is provided.

#### Pre-Liquidation Alerts
Before forcing a liquidation, the simulator:
- Checks `is_at_risk`.
- Computes `get_margin_ratio`.
- Publishes a `RISK_ALERT` event with alert type `MARGIN_RISK`, including margin ratio, mark price, and calculated liquidation price.

#### Forced Liquidation Execution
If `check_liquidation` returns true:
- Logs a warning with mark price and liquidation price.
- Calls `_close_position` with reason `LIQUIDATION`.
- Publishes a `RISK_ALERT` event with alert type `LIQUIDATION`.
- Eventually publishes `POSITION_CLOSED` through the close routine.

#### Funding Payments
Funding is applied only at UTC 8-hour boundaries (00:00, 08:00, 16:00). The simulator:
- Computes the current boundary in milliseconds.
- Avoids charging immediately upon opening.
- Uses `FundingCalculator.calculate` to compute the payment based on notional exposure and position side.
- Persists updated fees and last funding time atomically with balance changes.

```mermaid
sequenceDiagram
participant Sim as "Simulator"
participant Le as "LiquidationEngine"
participant Fund as "FundingCalculator"
participant Bus as "EventBus"
Sim->>Le : "is_at_risk(position, mark_price)"
alt At risk
Sim->>Le : "get_margin_ratio(position, mark_price)"
Sim->>Bus : "RISK_ALERT MARGIN_RISK"
end
Sim->>Le : "check_liquidation(position, mark_price)"
alt Liquidated
Sim->>Sim : "_close_position(reason='LIQUIDATION')"
Sim->>Bus : "RISK_ALERT LIQUIDATION"
Sim->>Bus : "POSITION_CLOSED"
else Not liquidated
Sim->>Fund : "should_apply_funding(...) via _apply_funding"
Fund-->>Sim : "payment amount"
Sim->>Sim : "adjust futures_balance and position.fees_paid"
end
```

**Diagram sources**
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)
- [event_bus.py:44-107](file://core/event_bus.py#L44-L107)

**Section sources**
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)

### Position Closure and Partial Liquidations
The simulator supports both full and partial closures.

#### Full Closure
`_close_position`:
- Claims the position to prevent duplicate closures.
- Computes fill price using fee calculator slippage model.
- Calculates realized P&L and exit fees.
- Caps loss for liquidation so the balance delta cannot exceed reserved margin.
- Updates position state, closed trades, daily P&L, and persists outcomes.
- Publishes `POSITION_CLOSED` and logs results.

#### Partial Closure
`_partial_close_position`:
- Validates quantity and exit price.
- Computes proportional realized P&L, allocated entry fees, and exit fee.
- Releases proportional collateral.
- Updates remaining position size, fees, and unrealized P&L.
- Records a partial trade with audit fields.
- Publishes `POSITION_CLOSED` with partial metadata.

```mermaid
flowchart TD
Enter(["Close request"]) --> Claim["Claim position status=CLOSING"]
Claim --> FillPrice["Compute fill price with slippage"]
FillPrice --> PnLCalc["Calculate realized PnL and fees"]
PnLCalc --> LiquidationCap{"Reason == LIQUIDATION?"}
LiquidationCap --> |Yes| CapLoss["Cap balance_delta to -reserved_margin"]
LiquidationCap --> |No| Proceed["Use raw balance_delta"]
CapLoss --> UpdateState["Update position, balances, daily_pnl"]
Proceed --> UpdateState
UpdateState --> Persist["Persist trade/partial trade"]
Persist --> Publish["Publish POSITION_CLOSED event"]
Publish --> Exit(["Done"])
```

**Diagram sources**
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

**Section sources**
- [simulator.py:781-1047](file://paper_trading/simulator.py#L781-L1047)

### Event-Driven Notifications
The event bus provides async-safe event distribution with optional persistence and robust error handling.

- `EventType.RISK_ALERT` carries payload details such as alert type, message, margin ratio, mark price, and liquidation price.
- `EventType.POSITION_CLOSED` records trade outcomes, including close reasons like `LIQUIDATION`, `STOP_LOSS`, `TAKE_PROFIT`, and `ADAPTIVE_RISK`.
- The event bus tracks dropped events and handler failures, logging diagnostics and continuing processing.

```mermaid
classDiagram
class EventBus {
+subscribe(event_type, handler)
+publish(event)
+run()
+stop()
+pending int
+dropped int
}
class EventType {
<<enumeration>>
MARKET_DATA
SIGNAL_PROPOSED
TRADE_EXECUTED
POSITION_OPENED
POSITION_CLOSED
ORDER_FILLED
RISK_ALERT
SYSTEM_HEALTH
}
class Event {
+string event_id
+string event_type
+datetime timestamp
+string source
+string symbol
+string market
+dict payload
+to_dict() dict
}
EventBus --> EventType : "uses"
EventBus --> Event : "publishes"
```

**Diagram sources**
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

**Section sources**
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [simulator.py:703-733](file://paper_trading/simulator.py#L703-L733)

### Margin Ratio Examples and Scenario Simulation
The test suite demonstrates expected behavior for liquidation price and margin ratio calculations.

#### Example Scenarios
- Long position at entry price 50,000 with leverage 3.0:
  - Liquidation price ≈ 35,833.33.
  - At entry price 50,000, margin ratio = 3.0.
  - At price 45,000, margin ratio ≈ 2.7.
- Long at-risk detection:
  - With default threshold 1.2, a long near liquidation triggers at-risk when price is within approximately 20% above the liquidation price.

These examples confirm:
- Liquidation price formula correctness.
- Direction-aware liquidation checks.
- Simplified margin ratio scaling with leverage and PnL percentage.

**Section sources**
- [test_paper_trading_phase5.py:101-148](file://tests/test_paper_trading_phase5.py#L101-L148)
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)

## Dependency Analysis
The liquidation system has clear dependencies:

- `Simulator` depends on `LiquidationEngine` for liquidation math and risk proximity.
- `Simulator` depends on `FundingCalculator` for funding payment computation.
- `Simulator` publishes events through `EventBus`, typed by `EventType`.
- Tests validate liquidation engine behavior independently.

```mermaid
graph LR
SIM["Simulator"] --> LE["LiquidationEngine"]
SIM --> FC["FundingCalculator"]
SIM --> EB["EventBus"]
EB --> ET["EventType"]
T["Tests"] --> LE
```

**Diagram sources**
- [simulator.py:25-31](file://paper_trading/simulator.py#L25-L31)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [test_paper_trading_phase5.py:101-148](file://tests/test_paper_trading_phase5.py#L101-L148)

**Section sources**
- [simulator.py:25-31](file://paper_trading/simulator.py#L25-L31)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [test_paper_trading_phase5.py:101-148](file://tests/test_paper_trading_phase5.py#L101-L148)

## Performance Considerations
- **Validation overhead**: Each liquidation and funding operation validates numeric inputs and finiteness. This protects against malformed data but adds small per-tick cost.
- **Event bus capacity**: The event bus uses a bounded queue; overflow drops events and logs diagnostics. High-frequency price updates may require monitoring dropped counts.
- **Position iteration**: Price updates iterate over positions; large portfolios increase per-update work.
- **Funding idempotency**: Funding timestamps prevent double-charging across restarts, reducing reconciliation cost.
- **Partial vs full closure**: Partial closures compute proportional PnL and fees; they add accounting complexity but allow incremental risk reduction.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their indicators:

- **Invalid input values**:
  - Symptoms: Liquidation price returns zero; margin ratio returns zero; no liquidation occurs.
  - Causes: Non-finite or non-positive entry price, leverage, or mark price.
  - Resolution: Ensure market data and position fields are valid before calling liquidation methods.

- **Event bus overflow**:
  - Symptoms: Dropped event count increases; risk alerts may be missed.
  - Causes: Slow subscribers or high event volume.
  - Resolution: Inspect subscriber latency, persist bottlenecks, and consider increasing queue capacity after identifying the bottleneck.

- **Funding double-charges**:
  - Symptoms: Unexpected balance reductions.
  - Causes: Incorrect funding timestamps or restart misalignment.
  - Resolution: Verify `last_funding_time` and opened-at timestamps; ensure funding boundaries align with UTC 8-hour intervals.

- **Liquidation not triggering**:
  - Symptoms: Positions remain open despite adverse price movement.
  - Causes: Non-Futures market, invalid leverage, or incorrect side normalization.
  - Resolution: Confirm market is FUTURES, side is normalized to LONG/SHORT, and leverage is at least 1.0.

- **Partial close discrepancies**:
  - Symptoms: Audit flags indicate discrepancy between independent net PnL and recorded net PnL.
  - Causes: Fee rounding or unexpected fill price behavior.
  - Resolution: Review fee calculations, fill price slippage, and audit JSON fields.

**Section sources**
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)
- [event_bus.py:44-107](file://core/event_bus.py#L44-L107)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)

## Conclusion
The liquidation and margin management system combines deterministic liquidation pricing, proximity-based margin alerts, and robust position closure workflows. The `LiquidationEngine` provides clear formulas and safety checks, while the `Simulator` integrates these capabilities into the price update cycle, funding schedule, and event-driven architecture. Together, they support realistic Futures simulation, including edge cases like rapid price moves, partial closures, and restart-safe funding and liquidation behavior.

[No sources needed since this section summarizes without analyzing specific files]