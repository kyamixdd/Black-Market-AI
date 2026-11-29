# Simulation Engine & Account Management

<cite>
**Referenced Files in This Document**   
- [simulator.py](file://paper_trading/simulator.py)
- [fee_calculator.py](file://paper_trading/fee_calculator.py)
- [pnl_calculator.py](file://paper_trading/pnl_calculator.py)
- [funding_calculator.py](file://paper_trading/funding_calculator.py)
- [liquidation_engine.py](file://paper_trading/liquidation_engine.py)
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [event_models.py](file://core/event_models.py)
- [config.py](file://config.py)
- [test_paper_trading_phase5.py](file://tests/test_paper_trading_phase5.py)
- [test_strategies_and_simulator.py](file://tests/test_strategies_and_simulator.py)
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
This document explains the paper trading simulation engine and its account management system. The central component is the `Simulator` class, which orchestrates virtual Spot and Futures accounts, validates and executes trading signals, manages order lifecycles, tracks positions, calculates P&L, enforces risk limits, handles futures funding and liquidation, and publishes structured events for external consumers.

The simulator is designed for realistic paper trading: it applies spread, slippage, fees, margin reservations, stop-loss/take-profit exits, partial closes, idempotent duplicate prevention, restart recovery, and concurrent access protection through an asynchronous lock.

## Project Structure
The simulation engine lives under `paper_trading/`. Its main responsibilities are split into focused modules:

| Module | Responsibility |
|---|---|
| `simulator.py` | Orchestrates accounts, orders, positions, execution flow, risk checks, persistence callbacks, event publishing, price updates, limit orders, and restart recovery. |
| `fee_calculator.py` | Computes trading fees, spread, slippage, and realistic fill prices. |
| `pnl_calculator.py` | Calculates unrealized and realized P&L for long/short positions. |
| `funding_calculator.py` | Computes 8-hour UTC futures funding payments. |
| `liquidation_engine.py` | Calculates liquidation prices, margin ratios, and liquidation triggers. |
| `risk_manager.py` | Enforces daily loss, position count, symbol exposure, notional size, total open risk, leverage caps, and asset exposure limits. |
| `event_models.py` | Defines event types and the shared event model used by the simulator. |
| `config.py` | Provides initial balances and risk configuration constants. |
| Test files | Demonstrate setup, signal execution, limit orders, funding, liquidation, state snapshots, and concurrency behavior. |

```mermaid
graph TB
Simulator["Simulator<br/>paper_trading/simulator.py"] --> FeeCalculator["FeeCalculator<br/>paper_trading/fee_calculator.py"]
Simulator --> PnLCalculator["PnLCalculator<br/>paper_trading/pnl_calculator.py"]
Simulator --> FundingCalculator["FundingCalculator<br/>paper_trading/funding_calculator.py"]
Simulator --> LiquidationEngine["LiquidationEngine<br/>paper_trading/liquidation_engine.py"]
Simulator --> RiskManager["RiskManager<br/>paper_trading/risk_manager.py"]
Simulator --> EventBus["EventBus / EventType<br/>core/event_models.py"]
Simulator --> Config["Config Constants<br/>config.py"]
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [config.py:53-67](file://config.py#L53-L67)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [config.py:53-67](file://config.py#L53-L67)

## Core Components
The core components form a layered architecture:

1. **Simulator**: Central orchestrator with two virtual balances (`spot_balance`, `futures_balance`), position dictionaries, pending orders, closed trades, daily P&L tracking, and callback-based persistence hooks.
2. **Risk Manager**: Policy layer that validates new positions, sizes orders based on stop distance, and enforces multiple risk constraints.
3. **Fee Calculator**: Market realism layer that adds spread and volume-aware slippage to fill prices and computes maker/taker fees.
4. **P&L Calculator**: Accounting layer for unrealized and realized profit or loss.
5. **Funding Calculator**: Futures-specific layer for periodic funding payments.
6. **Liquidation Engine**: Futures-specific layer for maintenance-margin-driven liquidation.
7. **Event Model**: Structured event bus contract for position opened/closed, order placed/filled, trade cancelled, and risk alerts.

Key responsibilities:
- Initialize Spot and Futures accounts using `SPOT_INITIAL_BALANCE` and `FUTURES_INITIAL_BALANCE`.
- Track available balance, reserved capital/margin, unrealized P&L, and total equity.
- Validate signals before execution.
- Compute realistic fill prices.
- Create positions and publish lifecycle events.
- Handle stop-loss, take-profit, partial close, full close, funding, and liquidation.
- Protect concurrent access with `asyncio.Lock`.
- Persist orders, positions, trades, and partial trades through callbacks.
- Recover interrupted orders after restart.

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

## Architecture Overview
The simulator follows a signal-to-position pipeline with strict validation, deterministic sizing, realistic fills, and durable state transitions.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Simulator as "Simulator.execute_signal"
participant Risk as "RiskManager"
participant Fees as "FeeCalculator"
participant Accounts as "Spot/Futures Balances"
participant Positions as "Position Store"
participant Events as "Event Bus"
Caller->>Simulator : "execute_signal(signal)"
Simulator->>Simulator : "validate_new_position(signal)"
Simulator->>Risk : "check limits, sizing, exposure"
Risk-->>Simulator : "approved or rejected"
Simulator->>Fees : "get_fill_price(market, direction, type, entry, qty, leverage, volume)"
Fees-->>Simulator : "realistic fill price"
Simulator->>Accounts : "reserve collateral + fee"
Simulator->>Positions : "create OPEN position"
Simulator->>Events : "publish POSITION_OPENED"
Simulator->>Events : "publish ORDER_FILLED"
Simulator-->>Caller : "position_id"
```

**Diagram sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [risk_manager.py:22-124](file://paper_trading/risk_manager.py#L22-L124)
- [fee_calculator.py:68-81](file://paper_trading/fee_calculator.py#L68-L81)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

## Detailed Component Analysis

### Simulator Class
The `Simulator` is the single source of truth for paper trading state. It owns:

- Virtual balances: `spot_balance` and `futures_balance`.
- Position stores: `spot_positions` and `futures_positions`.
- Pending orders: `open_orders`.
- Closed trades: `closed_trades`.
- Daily P&L ledger: `daily_pnl`, `daily_pnl_date`, `daily_start_equity`.
- Callbacks: `persist_order_callback`, `persist_position_callback`, `persist_trade_callback`, `persist_partial_trade_callback`, `persist_daily_equity_callback`.
- Concurrency control: `_account_lock`.
- Subcomponents: `FeeCalculator`, `FundingCalculator`, `LiquidationEngine`, `PnLCalculator`, `RiskManager`.

#### Account Initialization and Balance Tracking
On construction, the simulator initializes Spot and Futures balances from configuration:

- `initial_spot_balance = SPOT_INITIAL_BALANCE`
- `initial_futures_balance = FUTURES_INITIAL_BALANCE`
- `spot_balance` and `futures_balance` start at those values.

Configuration defaults are:
- `SPOT_INITIAL_BALANCE = 500.0`
- `FUTURES_INITIAL_BALANCE = 500.0`

These can be overridden via environment variables.

**Section sources**
- [simulator.py:37-58](file://paper_trading/simulator.py#L37-L58)
- [config.py:53-55](file://config.py#L53-L55)

#### Equity Breakdown and Reserved Capital
The method `get_account_equity_breakdown` returns a detailed view of account health:

| Field | Meaning |
|---|---|
| `spot_available_balance` | Free Spot cash. |
| `futures_available_balance` | Free Futures cash. |
| `total_available_balance` | Sum of free Spot and Futures cash. |
| `spot_used_capital` | Notional reserved for Spot positions. |
| `futures_used_margin` | Initial margin reserved for Futures positions. |
| `total_used_capital` | Combined reserved capital and margin. |
| `spot_unrealized_pnl` | Unrealized P&L across Spot positions. |
| `futures_unrealized_pnl` | Unrealized P&L across Futures positions. |
| `spot_equity` | Spot available + reserved + unrealized. |
| `futures_equity` | Futures available + reserved + unrealized. |
| `total_equity` | Combined Spot and Futures equity. |

Reserved capital is calculated as:
- Spot: sum of `reserved_notional` per open or closing position.
- Futures: sum of `reserved_margin`, falling back to `entry_price * amount / leverage`.

Unrealized P&L is summed from each position’s `unrealized_pnl`.

Daily equity baseline is tracked per UTC day. When the date changes, the simulator resets daily P&L, recomputes the baseline from current total equity, and persists the baseline through `persist_daily_equity_callback`.

**Section sources**
- [simulator.py:78-162](file://paper_trading/simulator.py#L78-L162)

#### Signal Validation
Before any state mutation, `validate_new_position` performs comprehensive checks:

1. Market and direction must be supported.
2. Entry and stop-loss must be finite positive prices.
3. Long stop-loss must be below entry; short stop-loss must be above entry.
4. Take-profit must be finite, positive, and consistent with direction.
5. Position count and symbol exposure limits are enforced.
6. Daily loss limit is checked against mark-to-market equity drawdown.
7. Order quantity is sized using stop distance and effective risk percentage.
8. Leverage is validated and capped for Futures.
9. For Spot, only long/buy directions are allowed.
10. Futures margin plus fees must fit in available balance.
11. Notional size and aggregate asset exposure are checked.
12. Total open risk budget is respected.

If any check fails, the signal is rejected with a reason.

**Section sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [risk_manager.py:22-124](file://paper_trading/risk_manager.py#L22-L124)

#### Order Execution Flow
`execute_signal` serializes all balance mutations and position creation through `_account_lock`. The internal locked path:

1. Assigns or reuses `order_id` for idempotency.
2. Blocks duplicate execution if an open position or closed trade already claims the same order ID.
3. Validates the signal.
4. Calculates quantity and leverage.
5. Computes realistic fill price using market data volume.
6. Reapplies risk checks after slippage-adjusted fill price.
7. Reserves collateral and fees.
8. Persists the order claim.
9. Creates the position.
10. Persists the position.
11. Publishes `POSITION_OPENED` and `ORDER_FILLED` events.

```mermaid
flowchart TD
Start(["Signal Received"]) --> Idempotency["Check order_id<br/>duplicate prevention"]
Idempotency --> Valid{"Signal valid?"}
Valid --> |No| Reject["Reject signal"]
Valid --> |Yes| Size["Calculate quantity and leverage"]
Size --> Fill["Compute realistic fill price"]
Fill --> RiskChecks["Reapply risk checks"]
RiskChecks --> |Fail| Reject
RiskChecks --> Reserve["Reserve collateral and fees"]
Reserve --> PersistOrder["Persist order claim"]
PersistOrder --> CreatePos["Create OPEN position"]
CreatePos --> PersistPos["Persist position"]
PersistPos --> PublishOpen["Publish POSITION_OPENED"]
PublishOpen --> PublishFill["Publish ORDER_FILLED"]
PublishFill --> ReturnId["Return position_id"]
```

**Diagram sources**
- [simulator.py:389-621](file://paper_trading/simulator.py#L389-L621)

**Section sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)

#### Idempotency and Duplicate Prevention
The simulator uses `order_id` as its idempotency key:

- If no `order_id` is provided, it derives one from `signal_id` or generates a random ID.
- If an open position already references the same `order_id`, the existing position is returned instead of creating a duplicate.
- If a closed trade already references the same `order_id`, the duplicate execution is blocked.
- Limit orders use deterministic IDs when possible, preventing repeated pending orders for the same signal.

**Section sources**
- [simulator.py:389-417](file://paper_trading/simulator.py#L389-L417)
- [simulator.py:1115-1132](file://paper_trading/simulator.py#L1115-L1132)

#### Recovery Handling for Interrupted Orders
Restart recovery distinguishes between completed, ambiguous, and safe states:

- `get_state_snapshot` exports balances, positions, orders, trades, and daily P&L metadata.
- `restore_state` restores balances and collections.
- Orders with status `FILLING` are reconciled:
  - If a position or closed trade already owns the order ID, the order is marked `FILLED`.
  - Otherwise, the order is marked `RECOVERY_REVIEW` so manual reconciliation can decide whether to retry or cancel.
- Daily equity baseline is restored safely; if invalid, it falls back to current equity.

```mermaid
flowchart TD
Restore["restore_state(state)"] --> LoadState["Load balances, positions, orders, trades"]
LoadState --> CheckFilling{"Order status == FILLING?"}
CheckFilling --> |No| KeepOrder["Keep order as-is"]
CheckFilling --> |Yes| HasEvidence{"Position or trade owns order_id?"}
HasEvidence --> |Yes| MarkFilled["Mark order FILLED and remove from open_orders"]
HasEvidence --> |No| MarkReview["Mark order RECOVERY_REVIEW"]
MarkFilled --> DailyBaseline["Restore daily equity baseline"]
MarkReview --> DailyBaseline
DailyBaseline --> Done(["Restored state"])
```

**Diagram sources**
- [simulator.py:1322-1381](file://paper_trading/simulator.py#L1322-L1381)

**Section sources**
- [simulator.py:1322-1381](file://paper_trading/simulator.py#L1322-L1381)

#### Event Publishing
The simulator publishes structured events through the event bus:

- `POSITION_OPENED`: published after a position is created and persisted.
- `ORDER_FILLED`: published after an order is marked filled.
- `ORDER_PLACED`: published when a limit order is placed.
- `TRADE_CANCELLED`: published when a limit order is cancelled.
- `POSITION_CLOSED`: published when a position is fully or partially closed.
- `RISK_ALERT`: published for margin risk and liquidation warnings.

Events use `EventType` from `core.event_models.py`, ensuring consistent event types such as `POSITION_OPENED`, `ORDER_FILLED`, `ORDER_PLACED`, `TRADE_CANCELLED`, `POSITION_CLOSED`, and `RISK_ALERT`.

**Section sources**
- [simulator.py:602-619](file://paper_trading/simulator.py#L602-L619)
- [simulator.py:1157-1165](file://paper_trading/simulator.py#L1157-L1165)
- [simulator.py:1184-1192](file://paper_trading/simulator.py#L1184-L1192)
- [simulator.py:891-898](file://paper_trading/simulator.py#L891-L898)
- [simulator.py:1037-1045](file://paper_trading/simulator.py#L1037-L1045)
- [simulator.py:704-733](file://paper_trading/simulator.py#L704-L733)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

#### Price Updates, Stop-Loss, Take-Profit, Funding, and Liquidation
`update_prices` updates open positions’ current price and unrealized P&L, then:

1. Checks Futures liquidation first.
2. Checks stop-loss or take-profit if still open.
3. Applies funding for Futures when a funding rate is provided.

Stop-loss and take-profit logic:
- Long: exit if price hits stop-loss below or take-profit above.
- Short: exit if price hits stop-loss above or take-profit below.

Funding logic:
- Applied every 8 hours at UTC boundaries.
- Uses position notional, not initial margin.
- Long pays when funding rate is positive; short receives.
- Idempotent per settlement boundary.

Liquidation logic:
- Uses `LiquidationEngine` to compute liquidation price and margin ratio.
- Emits margin risk alerts before actual liquidation.
- Forces close when mark price crosses liquidation threshold.

**Section sources**
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)

#### Partial Close
Partial close realizes proportional P&L, releases proportional collateral, updates remaining position size, records a partial trade, and publishes a `POSITION_CLOSED` event with partial metadata. It includes accounting verification and audit fields to detect discrepancies.

**Section sources**
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)

#### Full Close
Full close marks the position closed, credits released collateral plus net P&L minus fees, records a closed trade, updates daily P&L, and publishes `POSITION_CLOSED`. It also supports liquidation capping where losses cannot exceed reserved margin.

**Section sources**
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

#### Limit Orders
Limit orders are placed through `place_limit_order`, stored in `open_orders`, and filled later by `check_limit_orders` when market price reaches the limit. They reserve available balance and risk capacity without immediately creating a position. Cancellation is idempotent and publishes a cancellation event.

**Section sources**
- [simulator.py:1072-1320](file://paper_trading/simulator.py#L1072-L1320)

#### Concurrent Access Protection
All mutating operations acquire `_account_lock`, an `asyncio.Lock`, before modifying balances, positions, or orders. This prevents:

- Double-filling the same limit order.
- Double-realizing the same position close.
- Race conditions between price updates and order execution.
- Inconsistent balance and position state during persistence failures.

**Section sources**
- [simulator.py:358-363](file://paper_trading/simulator.py#L358-L363)
- [simulator.py:646-675](file://paper_trading/simulator.py#L646-L675)
- [simulator.py:1073-1076](file://paper_trading/simulator.py#L1073-L1076)
- [simulator.py:1169-1194](file://paper_trading/simulator.py#L1169-L1194)
- [simulator.py:1196-1320](file://paper_trading/simulator.py#L1196-L1320)

### Fee Calculator
The fee calculator models realistic execution costs:

- Maker fee for limit orders.
- Taker fee for market orders.
- Spread cost based on basis points.
- Volume-aware slippage: larger notional relative to 24h quote volume increases slippage.
- Fill price adjustment: buys pay more, sells receive less.

For limit orders, `get_fill_price` returns the limit price directly, preserving the rule that a limit order cannot execute worse than its limit.

**Section sources**
- [fee_calculator.py:1-81](file://paper_trading/fee_calculator.py#L1-L81)

### P&L Calculator
The P&L calculator provides simple directional math:

- Long: profit when exit price is higher than entry.
- Short: profit when exit price is lower than entry.
- Unrealized P&L uses current price.
- Realized P&L uses exit price.

**Section sources**
- [pnl_calculator.py:1-16](file://paper_trading/pnl_calculator.py#L1-L16)

### Funding Calculator
The funding calculator computes futures funding payments:

- Positive funding rate means longs pay shorts.
- Negative funding rate means shorts pay longs.
- Payment is based on position notional, not leverage.
- Settlement occurs every 8 hours at UTC boundaries.
- Helper methods determine eligibility and list funding timestamps.

**Section sources**
- [funding_calculator.py:1-66](file://paper_trading/funding_calculator.py#L1-L66)

### Liquidation Engine
The liquidation engine simulates Futures maintenance margin liquidation:

- Calculates liquidation price for long and short positions.
- Checks whether mark price has crossed the liquidation threshold.
- Computes a simplified margin ratio for display and ranking.
- Detects near-liquidation risk using a configurable buffer.

**Section sources**
- [liquidation_engine.py:1-105](file://paper_trading/liquidation_engine.py#L1-L105)

### Risk Manager
The risk manager enforces portfolio-level safety:

- Daily loss limit based on equity drawdown.
- Maximum number of open positions per market.
- One active position per symbol.
- Total open risk cap.
- Per-trade risk budget.
- Position notional cap.
- Asset exposure cap across related symbols.
- Leverage validation and cap for Futures.

**Section sources**
- [risk_manager.py:1-124](file://paper_trading/risk_manager.py#L1-L124)

## Dependency Analysis
The simulator depends on several specialized calculators and managers. The dependency graph shows clear separation of concerns:

```mermaid
graph LR
Simulator["Simulator"] --> RiskManager["RiskManager"]
Simulator --> FeeCalculator["FeeCalculator"]
Simulator --> PnLCalculator["PnLCalculator"]
Simulator --> FundingCalculator["FundingCalculator"]
Simulator --> LiquidationEngine["LiquidationEngine"]
Simulator --> EventModels["EventType / make_event"]
Simulator --> Config["Initial balances and risk config"]
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [config.py:53-67](file://config.py#L53-L67)

Coupling characteristics:
- High cohesion within each calculator module.
- Low coupling between calculators; they do not depend on each other.
- The simulator is the only component coordinating them.
- External integration points are limited to the event bus and persistence callbacks.

Potential risks:
- The simulator holds significant state and orchestration logic, making it a critical component.
- Persistence callback failures are handled defensively, but callers must ensure reliable storage implementations.
- Event publication failures are logged and sometimes tolerated depending on whether persistence is configured.

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:503-619](file://paper_trading/simulator.py#L503-L619)

## Performance Considerations
- Sizing loop: Spot buy sizing iteratively adjusts quantity to include fees and slippage, up to four iterations. This keeps calculations bounded while improving accuracy.
- Volume impact: Slippage scales with notional-to-volume ratio, penalizing large orders on low-liquidity symbols.
- Lock granularity: The account lock protects all mutable state, reducing race conditions at the cost of serialized execution.
- Copying positions: Price updates iterate over a copy of positions to avoid dictionary mutation during iteration.
- Funding idempotency: Funding uses UTC 8-hour boundaries and persisted timestamps to prevent double-charging.
- Event publication: Events are published after durable state changes where possible, minimizing inconsistency.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Rejection Reasons
| Symptom | Likely Cause | Resolution |
|---|---|---|
| Signal rejected with “Unsupported market or direction” | Invalid market or direction field | Use `SPOT` or `FUTURES` and `BUY`/`LONG`/`SELL`/`SHORT`. |
| Signal rejected with “Entry and stop-loss must be finite positive prices” | Non-positive or non-finite entry/stop | Ensure both are positive numbers. |
| Signal rejected with “Long stop-loss must be below entry” | Stop-loss placement wrong for long | Place stop-loss below entry for longs. |
| Signal rejected with “Short stop-loss must be above entry” | Stop-loss placement wrong for short | Place stop-loss above entry for shorts. |
| Signal rejected with “Max SPOT positions reached” | Too many open Spot positions | Close existing positions or increase limits. |
| Signal rejected with “Position already open or pending” | Same symbol already exposed | Avoid duplicate symbol exposure. |
| Signal rejected with “Daily loss limit exceeded” | Account equity drawdown too high | Wait for next UTC day or reduce risk. |
| Signal rejected with “Insufficient available Futures balance for margin and fees” | Margin plus fees exceed balance | Reduce size or increase balance. |
| Signal rejected with “Maximum position size exceeded” | Notional too large relative to equity | Reduce position size. |
| Signal rejected with “Maximum asset exposure exceeded” | Aggregate exposure across similar symbols too high | Diversify or reduce exposure. |
| Signal rejected with “Total open risk limit exceeded” | Stop-distance risk exceeds aggregate cap | Reduce size or close risky positions. |

### Duplicate Execution Blocked
If the same `order_id` is submitted twice, the simulator returns the existing open position or blocks the second execution. This protects against retries and recovery ambiguity.

### Persistent State Failures
Persistence callbacks can fail independently of in-memory state. The simulator:
- Rolls back balance and position changes when persistence fails.
- Marks ambiguous `FILLING` orders as `RECOVERY_REVIEW` on restart.
- Retries or recovers limit-order fills when safe.

### Monitoring Account States
Use these simulator methods to inspect state:

| Method | Purpose |
|---|---|
| `get_balance("SPOT")` | Get available Spot balance. |
| `get_balance("FUTURES")` | Get available Futures balance. |
| `get_account_equity_breakdown()` | Get available balance, reserved capital/margin, unrealized P&L, and total equity. |
| `get_daily_pnl()` | Get current-day P&L including unrealized losses. |
| `get_daily_equity_baseline()` | Get the UTC-day opening equity baseline. |
| `get_state_snapshot()` | Export complete state for persistence/recovery. |
| `restore_state(state)` | Restore balances, positions, orders, and daily P&L. |

**Section sources**
- [simulator.py:75-162](file://paper_trading/simulator.py#L75-L162)
- [simulator.py:1322-1381](file://paper_trading/simulator.py#L1322-L1381)

## Conclusion
The paper trading simulation engine centers on the `Simulator` class, which coordinates virtual Spot and Futures accounts, realistic order execution, position lifecycle management, risk enforcement, and event-driven observability. It is designed for robustness: idempotent order handling, restart recovery, concurrent access protection, callback-based persistence, and realistic market mechanics including spread, slippage, fees, funding, and liquidation.

For users, the recommended workflow is:
1. Configure initial balances and risk parameters.
2. Instantiate the simulator with an event bus.
3. Set persistence callbacks for orders, positions, trades, and daily equity.
4. Submit signals through `execute_signal`.
5. Optionally place limit orders through `place_limit_order`.
6. Feed market prices through `update_prices`.
7. Monitor account state through equity breakdown and daily P&L.
8. Inspect closed trades and events for performance and risk analysis.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Example: Setting Up a Simulator Instance
A typical setup involves:
- Creating an `EventBus`.
- Instantiating `Simulator(event_bus)`.
- Optionally assigning `persist_order_callback`, `persist_position_callback`, `persist_trade_callback`, `persist_partial_trade_callback`, and `persist_daily_equity_callback`.
- Executing a signal with required fields: `signal_id`, `symbol`, `market`, `direction`, `entry`, `stop_loss`, `take_profit`, and optionally `leverage`.

Example patterns are demonstrated in the test suite.

**Section sources**
- [test_paper_trading_phase5.py:193-215](file://tests/test_paper_trading_phase5.py#L193-L215)
- [test_strategies_and_simulator.py:35-59](file://tests/test_strategies_and_simulator.py#L35-L59)

### Example: Executing Signals
Signals should include:
- A unique `signal_id`.
- A valid `market` (`SPOT` or `FUTURES`).
- A valid `direction` (`BUY`/`LONG` or `SELL`/`SHORT`).
- A positive `entry` price.
- A valid `stop_loss`.
- Optional `take_profit`.
- Optional `leverage` (capped for Futures).

After execution, the simulator returns a `position_id` if approved, or `None` if rejected.

**Section sources**
- [test_paper_trading_phase5.py:193-215](file://tests/test_paper_trading_phase5.py#L193-L215)
- [test_strategies_and_simulator.py:35-59](file://tests/test_strategies_and_simulator.py#L35-L59)

### Example: Monitoring Account States
After executing signals and updating prices:
- Call `get_account_equity_breakdown()` to inspect available balance, reserved capital/margin, unrealized P&L, and total equity.
- Call `get_daily_pnl()` to monitor daily performance.
- Inspect `spot_positions`, `futures_positions`, `open_orders`, and `closed_trades` for detailed state.
- Use `get_state_snapshot()` and `restore_state()` for persistence and restart scenarios.

**Section sources**
- [test_paper_trading_phase5.py:402-433](file://tests/test_paper_trading_phase5.py#L402-L433)
- [simulator.py:78-162](file://paper_trading/simulator.py#L78-L162)
- [simulator.py:1322-1381](file://paper_trading/simulator.py#L1322-L1381)