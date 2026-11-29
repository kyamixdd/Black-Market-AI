# Recovery & Persistence System

<cite>
**Referenced Files in This Document**
- [simulator.py](file://paper_trading/simulator.py)
- [orchestrator.py](file://core/orchestrator.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
- [repositories.py](file://database/repositories.py)
- [test_paper_trading_persistence.py](file://tests/test_paper_trading_persistence.py)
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
This document explains the paper trading recovery and persistence system that ensures durable state for orders, positions, trades, and balances. It focuses on:

- The callback-based persistence architecture using `persist_order_callback`, `persist_position_callback`, `persist_trade_callback`, and `persist_partial_trade_callback`.
- The recovery mechanism for interrupted orders, including moving them to `RECOVERY_REVIEW` when completion cannot be proven.
- Reconciliation between persisted state and in-memory state.
- Transaction-like ordering where order claims are persisted before balance mutations and position persistence happens before event publishing.
- Idempotency guarantees based on `order_id` and `position_id`, duplicate execution prevention, and crash recovery scenarios.
- Examples of implementing custom persistence handlers, handling recovery scenarios, and debugging persistence issues.
- How real-time events remain decoupled from durable state while preserving consistency.

## Project Structure
The recovery and persistence logic spans four main layers:

| Layer | Responsibility | Key Files |
|---|---|---|
| Paper Trading Simulator | In-memory state, risk checks, order/position lifecycle, callbacks | `paper_trading/simulator.py` |
| Orchestrator | Wires callbacks to repositories, subscribes to events, initializes disaster recovery | `core/orchestrator.py` |
| Disaster Recovery | Backups, restart recovery, position/order reconciliation, idempotent processing helpers | `core/disaster_recovery.py` |
| Database Repository | SQLite persistence for orders, positions, trades, signals, and system events | `database/repositories.py` |

```mermaid
graph TB
Simulator["Simulator<br/>In-memory state + callbacks"] --> Orchestrator["Orchestrator<br/>Callback wiring + event subscriptions"]
Orchestrator --> Repositories["Repository<br/>SQLite persistence"]
Orchestrator --> DisasterRecovery["Disaster Recovery<br/>Backups + restart reconciliation"]
DisasterRecovery --> Repositories
Repositories --> State["Durable State<br/>Orders / Positions / Trades / Balances"]
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [orchestrator.py:78-86](file://core/orchestrator.py#L78-L86)
- [disaster_recovery.py:513-657](file://core/disaster_recovery.py#L513-L657)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [orchestrator.py:78-86](file://core/orchestrator.py#L78-L86)
- [disaster_recovery.py:513-657](file://core/disaster_recovery.py#L513-L657)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)

## Core Components
The core components form a callback-driven durability pipeline:

| Component | Role | Persistence Contract |
|---|---|---|
| `Simulator` | Executes paper signals, manages open orders, positions, balances, and P&L | Emits state through configured callbacks; publishes events after durable writes |
| `Orchestrator` | Connects simulator callbacks to repository methods and subscribes to critical events | Ensures database-backed persistence for orders, positions, and trade history |
| `PositionRecoveryManager` | Restores in-memory state from persistent records at startup | Rebuilds positions, orders, balances, daily P&L, and closed-trade cache |
| `Repository` | Persists orders, positions, trades, signals, predictions, and system events | Provides upsert semantics and transactional trade closure |

Key callback fields are initialized in the simulator and wired by the orchestrator:

- `persist_order_callback`: Persists order state transitions such as claim, fill, cancel, or recovery review.
- `persist_position_callback`: Persists position creation, updates, funding adjustments, and partial closes.
- `persist_trade_callback`: Persists completed trades and closes the corresponding position.
- `persist_partial_trade_callback`: Persists partial realization while keeping the remaining position open.

**Section sources**
- [simulator.py:41-44](file://paper_trading/simulator.py#L41-L44)
- [orchestrator.py:83-86](file://core/orchestrator.py#L83-L86)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)

## Architecture Overview
The system separates durable state from real-time event delivery:

1. **Order claim**: A market-style order is first recorded as a durable claim with status `FILLING`.
2. **Balance reservation**: Only after the order claim is durably claimed does the simulator reserve Spot notional or Futures margin and deduct fees.
3. **Position persistence**: The new position is persisted before any event is published.
4. **Event publishing**: Position opened and order filled events are published after persistence succeeds.
5. **Failure handling**: If persistence fails, the simulator rolls back in-memory changes or keeps the order in a recoverable state.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Simulator as "Simulator"
participant Repo as "Repository"
participant EventBus as "Event Bus"
Caller->>Simulator : execute_signal(signal)
Simulator->>Repo : persist_order_callback(order claim FILLING)
alt Order claim persists
Simulator->>Simulator : reserve balance + fee
Simulator->>Repo : persist_position_callback(position OPEN)
Repo-->>Simulator : success
Simulator->>Repo : persist_order_callback(order FILLED)
Simulator->>EventBus : publish POSITION_OPENED
Simulator->>EventBus : publish ORDER_FILLED
Simulator-->>Caller : position_id
else Order claim fails
Simulator-->>Caller : None
end
```

**Diagram sources**
- [simulator.py:503-620](file://paper_trading/simulator.py#L503-L620)
- [orchestrator.py:83-86](file://core/orchestrator.py#L83-L86)
- [repositories.py:252-292](file://database/repositories.py#L252-L292)

**Section sources**
- [simulator.py:503-620](file://paper_trading/simulator.py#L503-L620)
- [orchestrator.py:83-86](file://core/orchestrator.py#L83-L86)

## Detailed Component Analysis

### Callback-Based Persistence Architecture
The simulator exposes four persistence hooks:

| Callback | When Called | Purpose |
|---|---|---|
| `persist_order_callback` | On initial order claim and final order state (e.g., `FILLED`) | Records durable order identity, side, amount, price, leverage, and status |
| `persist_position_callback` | On position creation, price-driven MFE/MAE updates, funding payments, and partial close | Records position lifecycle and current state |
| `persist_trade_callback` | On full position close | Records realized trade and marks position closed |
| `persist_partial_trade_callback` | On partial close | Records partial realization and updated remaining position |

The orchestrator wires these callbacks to repository methods:

- `persist_order_callback` → `repo.save_order`
- `persist_position_callback` → `repo.save_position`
- `persist_trade_callback` → `repo.save_trade_history`
- `persist_partial_trade_callback` → `repo.save_partial_trade`

```mermaid
classDiagram
class Simulator {
+persist_order_callback
+persist_position_callback
+persist_trade_callback
+persist_partial_trade_callback
+execute_signal(signal)
+update_prices(market, symbol, price)
+get_state_snapshot()
}
class Orchestrator {
+initialize()
+_on_order_placed(event)
+_on_order_filled(event)
+_on_order_cancelled(event)
}
class Repository {
+save_order(order)
+save_position(pos)
+save_trade_history(trade)
+save_partial_trade(trade, position)
}
Orchestrator --> Simulator : "configures callbacks"
Simulator --> Repository : "persists through callbacks"
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [orchestrator.py:83-86](file://core/orchestrator.py#L83-L86)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)

**Section sources**
- [simulator.py:503-620](file://paper_trading/simulator.py#L503-L620)
- [simulator.py:659-663](file://paper_trading/simulator.py#L659-L663)
- [simulator.py:772-778](file://paper_trading/simulator.py#L772-L778)
- [simulator.py:877-880](file://paper_trading/simulator.py#L877-L880)
- [orchestrator.py:83-86](file://core/orchestrator.py#L83-L86)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)

### Transaction-Like Behavior During Order Execution
The simulator enforces a strict write order:

1. Build an order record with status `FILLING`.
2. Persist the order claim via `persist_order_callback`.
3. If persistence fails, abort execution and return no position.
4. Reserve Spot notional or Futures margin and deduct fees.
5. Create the position in memory.
6. Persist the position via `persist_position_callback`.
7. Update the order record to `FILLED`.
8. Publish `POSITION_OPENED` and `ORDER_FILLED` events.

If position persistence fails, the simulator removes the position from memory and restores the reserved balance before re-raising the error. This prevents a scenario where the in-memory state shows a position but the database does not.

```mermaid
flowchart TD
Start(["Start execute_signal"]) --> BuildOrder["Build order record with status FILLING"]
BuildOrder --> ClaimOrder["Call persist_order_callback"]
ClaimOrder --> ClaimOK{"Claim persisted?"}
ClaimOK --> |No| Abort["Abort execution<br/>Return None"]
ClaimOK --> |Yes| Reserve["Reserve balance + fee"]
Reserve --> CreatePosition["Create position in memory"]
CreatePosition --> PersistPosition["Call persist_position_callback"]
PersistPosition --> PosOK{"Position persisted?"}
PosOK --> |No| Rollback["Remove position + restore balance"]
PosOK --> |Yes| MarkFilled["Update order to FILLED"]
MarkFilled --> PublishEvents["Publish POSITION_OPENED and ORDER_FILLED"]
PublishEvents --> End(["Return position_id"])
Rollback --> End
Abort --> End
```

**Diagram sources**
- [simulator.py:503-620](file://paper_trading/simulator.py#L503-L620)

**Section sources**
- [simulator.py:503-620](file://paper_trading/simulator.py#L503-L620)

### Recovery Mechanism and RECOVERY_REVIEW Status
On restart, the recovery manager loads open positions and open orders from the database. For orders with status `FILLING`, it determines whether the order actually completed:

- If the `order_id` appears in recovered positions or completed trade history, the order is treated as `FILLED`.
- Otherwise, the order is marked `RECOVERY_REVIEW` because its completion cannot be proven.

This protects against lost fills during crashes between order claim and position/trade persistence.

```mermaid
flowchart TD
Start(["Restart recovery"]) --> LoadPositions["Load open positions from database"]
LoadPositions --> LoadOrders["Load open orders from database"]
LoadOrders --> CheckFill["Check FILLING orders"]
CheckFill --> HasEvidence{"Order ID in positions or completed trades?"}
HasEvidence --> |Yes| MarkFilled["Mark order FILLED"]
HasEvidence --> |No| MarkReview["Mark order RECOVERY_REVIEW"]
MarkFilled --> RestoreOrders["Restore non-FILLED orders into open_orders"]
MarkReview --> RestoreOrders
RestoreOrders --> RebuildBalances["Rebuild balances and daily P&L"]
RebuildBalances --> End(["Recovered state"])
```

**Diagram sources**
- [disaster_recovery.py:600-648](file://core/disaster_recovery.py#L600-L648)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)

**Section sources**
- [disaster_recovery.py:600-648](file://core/disaster_recovery.py#L600-L648)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)
- [repositories.py:265-272](file://database/repositories.py#L265-L272)

### Reconciliation Between Persisted State and In-Memory State
Reconciliation occurs in two phases:

1. **State restoration**: Open positions and orders are loaded from the database into the simulator’s in-memory dictionaries.
2. **Balance reconstruction**: Balances are rebuilt from completed trades and outstanding positions, including unrealized P&L and fees.

The recovery process also reconstructs today’s daily P&L baseline. If no same-day baseline was previously persisted, it derives one from current equity minus recovered daily P&L, then persists that baseline.

```mermaid
flowchart TD
Start(["Recovery start"]) --> RestorePositions["Restore spot and futures positions"]
RestorePositions --> RestoreOrders["Restore open orders"]
RestoreOrders --> RebuildTrades["Rebuild closed trades list"]
RebuildTrades --> RebuildBalances["Rebuild balances from trades + positions"]
RebuildBalances --> DailyPnL["Reconstruct daily P&L and baseline"]
DailyPnL --> PersistBaseline["Persist daily equity baseline if missing"]
PersistBaseline --> End(["Consistent in-memory state"])
```

**Diagram sources**
- [disaster_recovery.py:521-657](file://core/disaster_recovery.py#L521-L657)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)

**Section sources**
- [disaster_recovery.py:521-657](file://core/disaster_recovery.py#L521-L657)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)

### Idempotency Guarantees and Duplicate Execution Prevention
Idempotency is enforced at multiple levels:

| Guarantee | Mechanism |
|---|---|
| Order-level idempotency | The simulator uses `order_id` to detect already-executed positions or closed trades and blocks duplicate execution. |
| Position-level idempotency | Existing open positions linked to an `order_id` are returned instead of creating a second position. |
| Order persistence idempotency | `save_order` performs an upsert by `order_id`. |
| Position persistence idempotency | `save_position` performs an upsert by `position_id`. |
| Partial trade idempotency | `save_partial_trade` avoids booking the same partial realization twice by checking position ID, close time, and amount. |

```mermaid
flowchart TD
Start(["Duplicate check"]) --> HasOrderId{"Has order_id?"}
HasOrderId --> |No| GenerateId["Generate deterministic or random order_id"]
HasOrderId --> |Yes| CheckOpenPos["Check existing open position by order_id"]
CheckOpenPos --> FoundPos{"Found open position?"}
FoundPos --> |Yes| ReturnExisting["Return existing position_id"]
FoundPos --> |No| CheckClosed["Check closed trades for order_id"]
CheckClosed --> FoundClosed{"Found closed trade?"}
FoundClosed --> |Yes| BlockDuplicate["Block duplicate execution"]
FoundClosed --> |No| ContinueExecution["Continue normal execution"]
```

**Diagram sources**
- [simulator.py:396-417](file://paper_trading/simulator.py#L396-L417)
- [repositories.py:252-292](file://database/repositories.py#L252-L292)
- [repositories.py:318-397](file://database/repositories.py#L318-L397)

**Section sources**
- [simulator.py:396-417](file://paper_trading/simulator.py#L396-L417)
- [repositories.py:252-292](file://database/repositories.py#L252-L292)
- [repositories.py:318-397](file://database/repositories.py#L318-L397)

### Event-Driven Real-Time Updates With Durable Consistency
The event bus provides real-time notifications, but event publication is intentionally separated from durable state:

- Events can be delayed or lost without breaking durability because the simulator persists state first.
- The orchestrator subscribes to order and position events and persists them again if needed, marking orders as `_durably_persisted` to avoid redundant work.
- If event publishing fails but persistence succeeded, the system logs the issue rather than rolling back durable state.

```mermaid
sequenceDiagram
participant Simulator as "Simulator"
participant Repo as "Repository"
participant EventBus as "Event Bus"
participant Orchestrator as "Orchestrator"
Simulator->>Repo : save_order(FILLING)
Simulator->>Repo : save_position(OPEN)
Simulator->>Repo : save_order(FILLED)
Simulator->>EventBus : publish POSITION_OPENED
Simulator->>EventBus : publish ORDER_FILLED
EventBus-->>Orchestrator : event received
Orchestrator->>Repo : save_order(order if not yet durable)
```

**Diagram sources**
- [simulator.py:586-620](file://paper_trading/simulator.py#L586-L620)
- [orchestrator.py:1024-1044](file://core/orchestrator.py#L1024-L1044)

**Section sources**
- [simulator.py:586-620](file://paper_trading/simulator.py#L586-L620)
- [orchestrator.py:1024-1044](file://core/orchestrator.py#L1024-L1044)

### Custom Persistence Handler Implementation
To implement custom persistence handlers:

1. Provide functions matching the expected callback signatures.
2. Assign them to the simulator’s persistence attributes.
3. Ensure handlers are idempotent because they may be called more than once during retries or recovery.
4. Handle exceptions gracefully so that transient failures do not corrupt in-memory state.

Example patterns supported by the codebase:

- `persist_order_callback(order)`
- `persist_position_callback(position)`
- `persist_trade_callback(trade)`
- `persist_partial_trade_callback(trade, position)`

The orchestrator demonstrates wiring these callbacks to repository methods, and tests demonstrate injecting failure behavior to verify rollback logic.

**Section sources**
- [orchestrator.py:83-86](file://core/orchestrator.py#L83-L86)
- [test_paper_trading_phase5.py:918-965](file://tests/test_paper_trading_phase5.py#L918-L965)

### Recovery Scenarios and Debugging Guidance
Common recovery scenarios include:

| Scenario | Expected Behavior | Debugging Focus |
|---|---|---|
| Crash after order claim but before position persistence | Order remains `FILLING`; recovery marks it `RECOVERY_REVIEW` unless evidence proves completion | Check persisted order status and whether position/trade exists |
| Crash after position persistence but before event publishing | Position is durable; events may be republished by orchestrator | Check position table and event logs |
| Crash after partial close | Partial trade and reduced position should both exist | Check trade history and remaining position amount |
| Duplicate retry of signal | Existing position or closed trade blocks re-execution | Check `order_id` deduplication logs |
| Balance mismatch after recovery | Balances are reconstructed from trades and positions | Compare daily P&L baseline and equity breakdown |

Useful diagnostic locations:

- Simulator order and position persistence paths.
- Recovery manager order reconciliation.
- Repository upsert methods for orders, positions, and trades.
- Tests that simulate persistence failures and validate rollback behavior.

**Section sources**
- [simulator.py:503-620](file://paper_trading/simulator.py#L503-L620)
- [disaster_recovery.py:600-648](file://core/disaster_recovery.py#L600-L648)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)
- [test_paper_trading_persistence.py:167-170](file://tests/test_paper_trading_persistence.py#L167-L170)
- [test_paper_trading_phase5.py:918-985](file://tests/test_paper_trading_phase5.py#L918-L985)

## Dependency Analysis
The persistence system has clear directional dependencies:

- The simulator depends on callbacks but not directly on the database.
- The orchestrator depends on both the simulator and repository.
- The disaster recovery module depends on the repository and simulator to reconcile state.
- The repository depends on SQLAlchemy models and session management.

```mermaid
graph LR
Simulator["Simulator"] --> Callbacks["Persistence Callbacks"]
Orchestrator["Orchestrator"] --> Simulator
Orchestrator --> Repository["Repository"]
DisasterRecovery["Disaster Recovery"] --> Repository
DisasterRecovery --> Simulator
Repository --> Database["SQLite Database"]
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [orchestrator.py:78-86](file://core/orchestrator.py#L78-L86)
- [disaster_recovery.py:513-657](file://core/disaster_recovery.py#L513-L657)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [orchestrator.py:78-86](file://core/orchestrator.py#L78-L86)
- [disaster_recovery.py:513-657](file://core/disaster_recovery.py#L513-L657)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)

## Performance Considerations
- Persistence callbacks are synchronous function calls inside async execution paths. They should be fast and idempotent.
- Repository methods use short-lived sessions and commit within explicit scopes, reducing lock duration.
- Event publishing is decoupled from persistence to avoid blocking durable state writes.
- Recovery rebuilds balances and daily P&L from durable records; large trade histories may increase startup time.
- Backup and restore operations perform integrity checks and optional compression, which adds I/O overhead but improves safety.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
When diagnosing persistence or recovery issues:

1. **Check order status**: Look for `FILLING` or `RECOVERY_REVIEW` orders that indicate interrupted execution.
2. **Verify position existence**: Confirm whether the position was persisted even if the order fill event was not delivered.
3. **Inspect trade history**: Ensure completed and partial trades are recorded and that positions are marked appropriately.
4. **Validate idempotency**: Confirm that retries do not create duplicate positions or double-book realized P&L.
5. **Review rollback behavior**: If position or trade persistence fails, balances and positions should roll back to their previous state.
6. **Examine daily equity baseline**: After recovery, ensure the baseline reflects actual equity and losses rather than being reset incorrectly.

Recommended investigation points:

- Simulator persistence callbacks and exception logging.
- Recovery manager order reconciliation and balance reconstruction.
- Repository upsert and trade closure logic.
- Test cases that simulate persistence failures and assert rollback behavior.

**Section sources**
- [simulator.py:503-620](file://paper_trading/simulator.py#L503-L620)
- [disaster_recovery.py:600-755](file://core/disaster_recovery.py#L600-L755)
- [repositories.py:252-397](file://database/repositories.py#L252-L397)
- [test_paper_trading_phase5.py:941-985](file://tests/test_paper_trading_phase5.py#L941-L985)

## Conclusion
The paper trading recovery and persistence system is built around durable, callback-driven state writes and careful restart reconciliation. By persisting order claims before balance mutations and positions before events, the system ensures that transient failures do not lead to inconsistent state. Idempotency keys (`order_id`, `position_id`) and explicit duplicate checks prevent accidental re-execution. The `RECOVERY_REVIEW` status provides a safe middle ground for interrupted orders until their completion can be proven. Together, these mechanisms make the paper trading engine resilient to crashes, retries, and restarts while still supporting real-time event-driven updates.