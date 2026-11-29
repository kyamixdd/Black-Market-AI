# Order Processing & Execution Flow

<cite>
**Referenced Files in This Document**
- [simulator.py](file://paper_trading/simulator.py)
- [fee_calculator.py](file://paper_trading/fee_calculator.py)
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
This document explains the order processing and execution flow in the paper trading simulator. The main entry point is `execute_signal`, which serializes risk validation, quantity sizing, fill price calculation, collateral reservation, position creation, persistence, and event publishing. It also covers limit-order placement, limit-order filling, idempotency through `order_id`, recovery handling for interrupted orders, the FILLING to FILLED state transition, and integration with the event bus for real-time updates.

## Project Structure
The paper trading subsystem lives under `paper_trading`. The primary execution logic is implemented in `simulator.py`, while realistic fill costs are modeled in `fee_calculator.py`. Event types and event construction are provided by `core.event_models.py` and dispatched through `core.event_bus.py`. Tests under `tests/test_paper_trading_phase5.py` validate behavior such as exception safety during limit-order execution and cancellation idempotency.

```mermaid
graph TB
subgraph "Paper Trading"
SIM["Simulator<br/>Order lifecycle"]
FEE["FeeCalculator<br/>Spread, slippage, fees"]
end
subgraph "Core"
BUS["EventBus"]
MODELS["EventType / make_event"]
end
SIM --> FEE
SIM --> BUS
BUS --> MODELS
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [event_models.py:1-200](file://core/event_models.py#L1-L200)
- [event_bus.py:1-200](file://core/event_bus.py#L1-L200)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [fee_calculator.py:1-81](file://paper_trading/fee_calculator.py#L1-L81)

## Core Components
- **Simulator**: Holds balances, positions, open orders, closed trades, daily P&L, and callbacks for persisting orders, positions, partial trades, and daily equity baselines. It coordinates signal validation, sizing, risk checks, fill pricing, collateral reservation, position creation, and event publication.
- **FeeCalculator**: Computes maker/taker fees, spread cost, slippage based on 24-hour volume, and the final fill price for market and limit orders.
- **Event Bus Integration**: Uses `EventType` values and `make_event` to publish order and position lifecycle events.
- **Risk Manager and Calculators**: Used indirectly through `Simulator` methods for position limits, exposure, leverage, PnL, funding, and liquidation.

Key responsibilities:
- Signal validation and risk gating.
- Quantity sizing using stop-distance risk and balance constraints.
- Realistic fill price computation including spread, slippage, and volume impact.
- Idempotent execution via `order_id`.
- Recovery-safe ordering of persistence and state mutations.
- Publishing `ORDER_PLACED`, `ORDER_FILLED`, `POSITION_OPENED`, `POSITION_CLOSED`, `TRADE_CANCELLED`, and `RISK_ALERT` events.

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:181-258](file://paper_trading/simulator.py#L181-L258)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)

## Architecture Overview
The execution architecture centers on a locked account model. All mutating operations acquire `_account_lock` to prevent concurrent balance or position changes. The flow is:

1. Caller invokes `execute_signal`.
2. Simulator validates the signal and enforces risk rules.
3. Simulator calculates quantity and leverage.
4. Simulator computes a realistic fill price using spread, slippage, and 24h volume.
5. Simulator reserves collateral and deducts fees.
6. Simulator persists an intermediate order claim.
7. Simulator creates and persists the position.
8. Simulator publishes position-opened and order-filled events.

```mermaid
sequenceDiagram
participant Client as "Caller"
participant Sim as "Simulator.execute_signal"
participant Lock as "_account_lock"
participant Risk as "validate_new_position"
participant Size as "_calculate_order_quantity"
participant Fee as "FeeCalculator.get_fill_price"
participant Store as "Persistence callbacks"
participant Bus as "EventBus"
Client->>Sim : execute_signal(signal, quantity_override?)
Sim->>Lock : acquire
Sim->>Risk : validate signal and risk limits
Risk-->>Sim : ok/reason
Sim->>Size : compute qty and leverage
Size-->>Sim : qty, leverage
Sim->>Fee : get_fill_price(market, direction, type, entry, qty, leverage, volume_24h)
Fee-->>Sim : fill_price
Sim->>Store : persist_order_callback(FILLING order)
Sim->>Store : persist_position_callback(OPEN position)
Sim->>Store : persist_order_callback(FILLED order)
Sim->>Bus : publish POSITION_OPENED
Sim->>Bus : publish ORDER_FILLED
Sim-->>Client : position_id or None
```

**Diagram sources**
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)
- [simulator.py:389-621](file://paper_trading/simulator.py#L389-L621)
- [fee_calculator.py:68-81](file://paper_trading/fee_calculator.py#L68-L81)

## Detailed Component Analysis

### Entry Point: `execute_signal`
`execute_signal` is the public API for executing a signal. It:
- Measures execution duration.
- Serializes execution through `_account_lock`.
- Catches exceptions, logs a failure event, and re-raises.
- Logs completion or rejection outcomes.
- Returns a `position_id` when successful, or `None` when rejected.

Important behaviors:
- No live exchange order is submitted; this is paper-only.
- Failures are logged with component, operation, market, symbol, outcome, and recommendation fields.

**Section sources**
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)

### Locked Execution: `_execute_signal_locked`
This method performs the core execution pipeline under the account lock.

Key steps:
1. **Idempotency key resolution**: If `order_id` is missing, it derives one from `signal_id` or generates a random ID.
2. **Duplicate prevention**: If an open position already claims the same `order_id`, it returns that position. If the order appears in closed trades, it rejects duplicate execution.
3. **Signal validation**: Calls `validate_new_position`.
4. **Quantity and leverage recalculation**: Reuses adaptive leverage decisions and applies overrides.
5. **Fill price calculation**: Uses `FeeCalculator.get_fill_price` with market, direction, order type, entry price, quantity, leverage, and 24h volume.
6. **Risk budget adjustment**: For auto-sized orders, adjusts quantity if slippage changes the effective stop distance beyond the per-trade risk budget.
7. **Final risk checks**: Per-trade risk, total open risk, position notional, and asset exposure.
8. **Collateral reservation and fee deduction**: Reserves Spot notional or Futures margin plus fees, accounting for pending orders.
9. **Recovery-safe persistence**: Persists a recoverable order record with status `FILLING` before mutating balances.
10. **Position creation**: Creates a position with entry price equal to the computed fill price, reserves collateral, and updates balances.
11. **Position persistence**: Persists the position before publishing events; rollback occurs on persistence failure.
12. **Order completion**: Updates the order record to `FILLED`, persists it, and publishes `POSITION_OPENED` and `ORDER_FILLED` events.

```mermaid
flowchart TD
Start(["_execute_signal_locked"]) --> ResolveID["Resolve or generate order_id"]
ResolveID --> CheckDup{"Open position or closed trade<br/>claims order_id?"}
CheckDup --> |Yes| ReturnExisting["Return existing position_id or reject duplicate"]
CheckDup --> |No| Validate["validate_new_position"]
Validate --> Valid{"Valid?"}
Valid --> |No| Reject["Return None"]
Valid --> Size["_calculate_order_quantity"]
Size --> FillPrice["get_fill_price with spread/slippage/volume"]
FillPrice --> AdjustRisk{"Auto-size exceeds risk budget?"}
AdjustRisk --> |Yes| RecalcQty["Adjust qty and refill price"]
AdjustRisk --> |No| FinalChecks["Final risk checks"]
RecalcQty --> FinalChecks
FinalChecks --> Collateral["Reserve collateral and deduct fees"]
Collateral --> PersistOrder["Persist FILLING order"]
PersistOrder --> CreatePos["Create OPEN position and update balances"]
CreatePos --> PersistPos["Persist position"]
PersistPos --> UpdateOrder["Update order to FILLED"]
UpdateOrder --> PublishEvents["Publish POSITION_OPENED and ORDER_FILLED"]
PublishEvents --> End(["Return position_id"])
```

**Diagram sources**
- [simulator.py:389-621](file://paper_trading/simulator.py#L389-L621)

**Section sources**
- [simulator.py:389-621](file://paper_trading/simulator.py#L389-L621)

### Signal Validation: `validate_new_position`
Validation ensures:
- Market and direction are supported.
- Entry and stop-loss prices are finite and positive.
- Stop-loss and take-profit directions are consistent with side.
- Position count and symbol exposure limits are respected.
- Daily loss limits are enforced using mark-to-market equity baseline.
- Leverage is valid.
- Calculated quantity is positive and within override constraints.
- Notional and aggregate exposure limits are satisfied.

For Spot buys, it also caps quantity to available cash including fees.

**Section sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)

### Quantity Calculation: `_calculate_order_quantity`
Sizing uses stop-distance risk:
- Computes risk distance between entry and stop-loss.
- Determines effective risk percentage, optionally through adaptive risk.
- Validates leverage.
- Calculates base quantity using the risk manager.
- For Spot longs, iteratively recalculates affordable quantity considering fill price and per-unit fee.
- Returns capped quantity and leverage.

**Section sources**
- [simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)

### Fill Price Calculation: Spread, Slippage, and Volume Impact
`FeeCalculator.get_fill_price` computes realistic execution prices:
- Limit orders return the limit price.
- Market orders add spread and slippage against the trader.
- Spread is a fixed basis-point cost per market.
- Slippage scales with order notional relative to 24-hour quote volume.
- Direction determines whether the price moves up (buy/long) or down (sell/short).

```mermaid
flowchart TD
Start(["get_fill_price"]) --> TypeCheck{"Order type == LIMIT?"}
TypeCheck --> |Yes| ReturnLimit["Return limit price"]
TypeCheck --> |No| ComputeSpread["Calculate spread from BPS"]
ComputeSpread --> ComputeSlip["Calculate slippage from base BPS + volume impact"]
ComputeSlip --> Direction{"Direction BUY/LONG or SELL/SHORT?"}
Direction --> |BUY/LONG| AddCosts["price + spread + slippage"]
Direction --> |SELL/SHORT| SubtractCosts["price - spread - slippage"]
AddCosts --> End(["Return adjusted price"])
SubtractCosts --> End
```

**Diagram sources**
- [fee_calculator.py:68-81](file://paper_trading/fee_calculator.py#L68-L81)

**Section sources**
- [fee_calculator.py:1-81](file://paper_trading/fee_calculator.py#L1-L81)
- [simulator.py:438-456](file://paper_trading/simulator.py#L438-L456)

### Idempotency and Duplicate Prevention
Idempotency is centered on `order_id`:
- If absent, `order_id` is derived deterministically from `signal_id` when possible, otherwise generated randomly.
- Existing open positions claiming the same `order_id` cause immediate reuse of their `position_id`.
- Orders appearing in closed trades are rejected to prevent double execution.
- Limit orders use deterministic IDs based on `signal_id` to avoid duplicate pending orders.

**Section sources**
- [simulator.py:396-417](file://paper_trading/simulator.py#L396-L417)
- [simulator.py:1115-1132](file://paper_trading/simulator.py#L1115-L1132)

### Recovery Handling for Interrupted Orders
Recovery handles ambiguous states after crashes:
- A durable order claim is persisted with status `FILLING` before mutating balances.
- On restart, `restore_state` reconciles `FILLING` orders:
  - If a position or closed trade already claims the order, it marks the order `FILLED` and removes it from open orders.
  - Otherwise, it marks the order `RECOVERY_REVIEW` for manual reconciliation.
- If order persistence fails after position creation, the order remains `FILLING` so restart can reconcile against the authoritative position.

```mermaid
stateDiagram-v2
[*] --> OPEN : "place_limit_order"
OPEN --> FILLING : "check_limit_orders hits limit"
FILLING --> FILLED : "execute_signal succeeds"
FILLING --> OPEN : "execution fails but no position created"
FILLING --> RECOVERY_REVIEW : "restart without matching position/trade"
FILLED --> [*]
OPEN --> CANCELLED : "cancel_limit_order"
```

**Diagram sources**
- [simulator.py:1196-1319](file://paper_trading/simulator.py#L1196-L1319)
- [simulator.py:1336-1380](file://paper_trading/simulator.py#L1336-L1380)

**Section sources**
- [simulator.py:503-600](file://paper_trading/simulator.py#L503-L600)
- [simulator.py:1196-1319](file://paper_trading/simulator.py#L1196-L1319)
- [simulator.py:1336-1380](file://paper_trading/simulator.py#L1336-L1380)

### Order Lifecycle: From Signal to Event Publication
The complete lifecycle includes:
1. **Signal receipt**: Caller provides market, symbol, direction, entry, stop-loss, take-profit, leverage, and optional strategy metadata.
2. **Validation**: `validate_new_position` enforces business rules and risk limits.
3. **Sizing**: `_calculate_order_quantity` computes quantity and leverage.
4. **Fill price**: `FeeCalculator.get_fill_price` applies spread, slippage, and volume impact.
5. **Risk re-check**: Final checks ensure actual fill respects per-trade, total, notional, and exposure limits.
6. **Fee deduction and collateral reservation**: Fees are deducted upfront; Spot reserves notional, Futures reserves margin.
7. **Order persistence**: Intermediate `FILLING` order is persisted.
8. **Position creation**: Position is created with entry price equal to fill price and reserved collateral.
9. **Position persistence**: Position is persisted before events.
10. **Order completion**: Order updated to `FILLED`.
11. **Event publishing**: `POSITION_OPENED` and `ORDER_FILLED` events are published.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Sim as "Simulator"
participant Store as "Persistence"
participant Bus as "EventBus"
Caller->>Sim : execute_signal(signal)
Sim->>Sim : validate_new_position()
Sim->>Sim : _calculate_order_quantity()
Sim->>Sim : get_fill_price()
Sim->>Store : persist_order_callback(FILLING)
Sim->>Store : persist_position_callback(OPEN)
Sim->>Store : persist_order_callback(FILLED)
Sim->>Bus : publish POSITION_OPENED
Sim->>Bus : publish ORDER_FILLED
Sim-->>Caller : position_id
```

**Diagram sources**
- [simulator.py:389-621](file://paper_trading/simulator.py#L389-L621)

**Section sources**
- [simulator.py:389-621](file://paper_trading/simulator.py#L389-L621)

### Example: Executing Different Order Types

#### MARKET Order Execution
- Use `execute_signal` with `order_type="MARKET"` or omit it.
- Fill price includes spread and slippage.
- Immediate position creation after validation and risk checks.
- Events: `POSITION_OPENED`, `ORDER_FILLED`.

#### LIMIT Order Placement and Filling
- Use `place_limit_order` to create a pending order with status `OPEN`.
- Pending orders reserve collateral and risk slots.
- `check_limit_orders` evaluates eligible orders against current price.
- When hit, the order transitions to `FILLING`, then calls `execute_signal`.
- Successful fill transitions to `FILLED`; failures keep it `OPEN` or move to `RECOVERY_REVIEW` after restart.
- Events: `ORDER_PLACED`, `ORDER_FILLED`.

**Section sources**
- [simulator.py:1073-1167](file://paper_trading/simulator.py#L1073-L1167)
- [simulator.py:1196-1319](file://paper_trading/simulator.py#L1196-L1319)

### Handling Order Rejections
Rejections occur at multiple stages:
- Invalid market/direction or price inputs.
- Stop-loss or take-profit direction mismatches.
- Position count or symbol exposure limits exceeded.
- Daily loss limit exceeded.
- Invalid leverage.
- Zero calculated quantity.
- Insufficient balance/margin after pending reservations.
- Actual fill exceeds per-trade, total, notional, or exposure limits.

Rejected signals log warnings and return `None`.

**Section sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:419-501](file://paper_trading/simulator.py#L419-L501)

### Monitoring Order Status
Statuses used across the system:
- `OPEN`: Pending limit order or active position.
- `FILLING`: Order being executed or limit order transitioning to fill.
- `FILLED`: Order completed.
- `CANCELLED`: Limit order cancelled.
- `RECOVERY_REVIEW`: Order needs manual reconciliation after restart.

Clients should monitor:
- `open_orders` for pending and transitional orders.
- `spot_positions` and `futures_positions` for active positions.
- `closed_trades` for realized outcomes.
- Event bus events for real-time updates.

**Section sources**
- [simulator.py:1133-1149](file://paper_trading/simulator.py#L1133-L1149)
- [simulator.py:1169-1194](file://paper_trading/simulator.py#L1169-L1194)
- [simulator.py:1336-1380](file://paper_trading/simulator.py#L1336-L1380)

### Callback-Based Persistence System
The simulator supports callback-based persistence:
- `persist_order_callback`: Persists order records for placement, FILLING, FILLED, and cancellation.
- `persist_position_callback`: Persists positions for creation and updates.
- `persist_partial_trade_callback`: Persists partial close trades.
- `persist_daily_equity_callback`: Persists daily equity baseline.

Callbacks are wrapped in try/except blocks:
- Failure to persist an order may abort execution or leave it in `FILLING` for recovery.
- Failure to persist a position triggers rollback of in-memory state.
- Failure to publish events is tolerated when persistence exists; otherwise, it may raise depending on context.

**Section sources**
- [simulator.py:503-600](file://paper_trading/simulator.py#L503-L600)
- [simulator.py:1151-1165](file://paper_trading/simulator.py#L1151-L1165)
- [simulator.py:1177-1192](file://paper_trading/simulator.py#L1177-L1192)

### Error Handling During Execution Failures
Error handling strategies:
- `execute_signal` catches exceptions, logs a failure event, and re-raises.
- Limit order filling wraps `execute_signal` in try/except:
  - If a position was already created, it marks the order `FILLED` and publishes a recovered event.
  - If no position was created, it restores the order to `OPEN` and logs the failure.
- Persistence failures trigger rollback or recovery-aware state adjustments.
- Event publication failures are logged and sometimes tolerated if persistence succeeded.

**Section sources**
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)
- [simulator.py:1247-1319](file://paper_trading/simulator.py#L1247-L1319)

### Integration with the Event Bus
The simulator publishes several event types:
- `ORDER_PLACED`: When a limit order is placed.
- `ORDER_FILLED`: When an order completes.
- `POSITION_OPENED`: When a position opens.
- `POSITION_CLOSED`: When a position closes or partially closes.
- `TRADE_CANCELLED`: When a limit order is cancelled.
- `RISK_ALERT`: For margin risk and liquidation alerts.

Events are constructed using `make_event` and dispatched through `EventBus`.

**Section sources**
- [simulator.py:603-614](file://paper_trading/simulator.py#L603-L614)
- [simulator.py:704-733](file://paper_trading/simulator.py#L704-L733)
- [simulator.py:892-896](file://paper_trading/simulator.py#L892-L896)
- [simulator.py:1038-1041](file://paper_trading/simulator.py#L1038-L1041)
- [simulator.py:1158-1161](file://paper_trading/simulator.py#L1158-L1161)
- [simulator.py:1185-1188](file://paper_trading/simulator.py#L1185-L1188)
- [simulator.py:1280-1283](file://paper_trading/simulator.py#L1280-L1283)
- [simulator.py:1312-1315](file://paper_trading/simulator.py#L1312-L1315)

## Dependency Analysis
The simulator depends on:
- `FeeCalculator` for fees, spread, slippage, and fill price.
- `RiskManager` for position limits, exposure, leverage, and risk budgets.
- `PnLCalculator` for unrealized and realized PnL.
- `LiquidationEngine` for futures liquidation checks.
- `FundingCalculator` for periodic funding payments.
- `EventBus` and `EventType` for event-driven updates.
- `market_cache` for 24-hour volume data.

```mermaid
classDiagram
class Simulator {
+execute_signal(signal, quantity_override)
+place_limit_order(signal, quantity_override)
+check_limit_orders(market, symbol, price)
+cancel_limit_order(order_id)
+update_prices(market, symbol, price, mark_price, funding_rate)
+get_account_equity_breakdown()
+get_state_snapshot()
+restore_state(state)
}
class FeeCalculator {
+calculate(market, direction, amount, price, leverage, order_type)
+calculate_slippage(market, order_type, amount, price, leverage, volume_24h)
+calculate_spread(market, price)
+get_fill_price(market, direction, order_type, price, amount, leverage, volume_24h)
}
class EventBus {
+publish(event)
}
class EventType {
<<enumeration>>
}
Simulator --> FeeCalculator : "uses"
Simulator --> EventBus : "publishes events"
EventBus --> EventType : "consumes"
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [event_models.py:1-200](file://core/event_models.py#L1-L200)
- [event_bus.py:1-200](file://core/event_bus.py#L1-L200)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)

## Performance Considerations
- Account locking serializes all mutating operations, ensuring consistency at the cost of concurrency.
- Fill price calculation is iterative for Spot sizing to converge on affordable quantity.
- Volume impact increases slippage for larger orders relative to 24-hour volume, protecting against unrealistic fills.
- Event publication is decoupled from persistence to allow resilience when the event bus is slow or unavailable.
- Daily P&L and equity baseline calculations are refreshed only when the UTC day changes.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- **Execution failure logs**: Check `paper_order_execution_failed` events for exception type, market, symbol, and recommendation.
- **Order stuck in FILLING**: After restart, check whether a position or closed trade claims the order. If yes, mark it `FILLED`; otherwise, review manually.
- **Limit order not filling**: Verify price conditions, collateral availability, and pending order reservations.
- **Event not received**: Ensure persistence callbacks are configured; event publication failures may be tolerated when persistence exists.
- **Duplicate execution blocked**: Confirm unique `order_id` usage; duplicates are intentionally rejected.

**Section sources**
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)
- [simulator.py:1336-1380](file://paper_trading/simulator.py#L1336-L1380)
- [test_paper_trading_phase5.py:584-625](file://tests/test_paper_trading_phase5.py#L584-L625)

## Conclusion
The paper trading simulator implements a robust, recovery-aware order execution pipeline. `execute_signal` serves as the main entry point, enforcing strict validation, realistic fill pricing, collateral reservation, and safe persistence. Idempotency through `order_id` prevents duplicate executions, while recovery logic reconciles interrupted orders. The system integrates with the event bus for real-time updates and supports both immediate market orders and pending limit orders. Together, these components provide a reliable simulation environment for testing trading strategies without live exchange exposure.

[No sources needed since this section summarizes without analyzing specific files]