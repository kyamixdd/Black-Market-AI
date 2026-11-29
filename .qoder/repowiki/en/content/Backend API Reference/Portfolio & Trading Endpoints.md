# Portfolio & Trading Endpoints

<cite>
**Referenced Files in This Document**   
- [portfolio.py](file://src_tauri/backend/api/routes/portfolio.py)
- [positions.py](file://src_tauri/backend/api/routes/positions.py)
- [trades.py](file://src_tauri/backend/api/routes/trades.py)
- [risk.py](file://src_tauri/backend/api/routes/risk.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [simulator.py](file://paper_trading/simulator.py)
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [pnl_calculator.py](file://paper_trading/pnl_calculator.py)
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
This document provides comprehensive API documentation for portfolio management and paper trading endpoints. It covers REST endpoints for portfolio overview, position management, trade history, risk metrics, and paper trading operations. Each endpoint specifies HTTP methods, URL patterns, request/response schemas, business constraints, and integration points with the paper trading simulator and risk management engine.

The system is a FastAPI-based backend that exposes:
- Portfolio balance and summary data
- Open positions and manual position lifecycle controls
- Trade history, statistics, open orders, and order history
- Risk status and alerts
- Manual paper trading execution through limit orders or market-style signals

All trading operations are simulated; they do not submit live exchange orders.

## Project Structure
The relevant API layer consists of route modules under `src_tauri/backend/api/routes`, shared Pydantic schemas under `schemas.py`, an orchestrator bridge under `src_tauri/backend/bridge/orchestrator_bridge.py`, and the paper trading simulation logic under `paper_trading/`.

```mermaid
graph TB
Client["Client"] --> FastAPI["FastAPI Routes"]
FastAPI --> Bridge["OrchestratorBridge"]
Bridge --> Simulator["Paper Trading Simulator"]
Bridge --> Repo["Repository"]
Bridge --> EventBus["Event Bus"]
Simulator --> RiskManager["Risk Manager"]
Simulator --> PnLCalculator["P&L Calculator"]
Simulator --> FeeCalculator["Fee Calculator"]
Simulator --> FundingCalculator["Funding Calculator"]
Simulator --> LiquidationEngine["Liquidation Engine"]
```

**Diagram sources**
- [portfolio.py:9-18](file://src_tauri/backend/api/routes/portfolio.py#L9-L18)
- [positions.py:16-112](file://src_tauri/backend/api/routes/positions.py#L16-L112)
- [trades.py:15-235](file://src_tauri/backend/api/routes/trades.py#L15-L235)
- [risk.py:9-24](file://src_tauri/backend/api/routes/risk.py#L9-L24)
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

**Section sources**
- [portfolio.py:1-20](file://src_tauri/backend/api/routes/portfolio.py#L1-L20)
- [positions.py:1-113](file://src_tauri/backend/api/routes/positions.py#L1-L113)
- [trades.py:1-236](file://src_tauri/backend/api/routes/trades.py#L1-L236)
- [risk.py:1-25](file://src_tauri/backend/api/routes/risk.py#L1-L25)
- [orchestrator_bridge.py:1-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L1-L37)
- [simulator.py:1-73](file://paper_trading/simulator.py#L1-L73)

## Core Components
- **Portfolio routes**: Return portfolio balance, total equity, realized/unrealized P&L, returns, drawdown, and available capital.
- **Position routes**: List open positions, fetch a single position, close fully or partially, and update stop-loss/take-profit levels.
- **Trade routes**: List recent trades, trade statistics, open orders, persisted order history, place manual orders, cancel orders, and review closed trades.
- **Risk routes**: Get current risk metrics and recent risk alerts.
- **Schemas**: Define request and response models, including enums for markets, directions, signal statuses, event types, and validation rules.
- **Orchestrator bridge**: Centralizes access to the orchestrator’s repository, event bus, candle manager, simulator, intelligence, and risk manager.
- **Simulator**: Manages virtual accounts, balances, positions, orders, P&L, funding, liquidation, and risk checks.
- **Risk manager**: Enforces per-trade risk, daily loss, position limits, leverage caps, notional size, asset exposure, and aggregate open-risk limits.
- **P&L calculator**: Computes unrealized and realized P&L based on side, entry price, exit price, and amount.

**Section sources**
- [schemas.py:12-58](file://src_tauri/backend/api/routes/schemas.py#L12-L58)
- [schemas.py:179-231](file://src_tauri/backend/api/routes/schemas.py#L179-L231)
- [schemas.py:233-295](file://src_tauri/backend/api/routes/schemas.py#L233-L295)
- [schemas.py:412-451](file://src_tauri/backend/api/routes/schemas.py#L412-L451)
- [schemas.py:665-692](file://src_tauri/backend/api/routes/schemas.py#L665-L692)
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Architecture Overview
The API layer delegates stateful operations to the orchestrator bridge, which reads from or writes to the simulator and repository. Market snapshots and candles are enriched with freshness metadata before being used by trade validation.

```mermaid
sequenceDiagram
participant Client as "Client"
participant TradesRoute as "Trades Route"
participant Bridge as "OrchestratorBridge"
participant Simulator as "Simulator"
participant Repo as "Repository"
participant RiskMgr as "Risk Manager"
Client->>TradesRoute : POST /trades
TradesRoute->>TradesRoute : Validate request and snapshot price
TradesRoute->>Bridge : get_market_snapshot(symbol, market)
Bridge-->>TradesRoute : Snapshot with freshness
TradesRoute->>Simulator : execute_signal(signal, quantity_override)
Simulator->>RiskMgr : validate_leverage and risk checks
Simulator->>Repo : persist_order_callback(order_record)
Simulator->>Repo : persist_position_callback(position)
Simulator-->>TradesRoute : position_id or None
TradesRoute-->>Client : ManualActionResponse
```

**Diagram sources**
- [trades.py:40-78](file://src_tauri/backend/api/routes/trades.py#L40-L78)
- [trades.py:140-157](file://src_tauri/backend/api/routes/trades.py#L140-L157)
- [orchestrator_bridge.py:65-107](file://src_tauri/backend/bridge/orchestrator_bridge.py#L65-L107)
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)
- [simulator.py:503-621](file://paper_trading/simulator.py#L503-L621)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)

## Detailed Component Analysis

### Portfolio Overview
- **GET `/portfolio`**
  - Returns portfolio balance summary.
  - Response model: `PortfolioBalanceResponse`.
  - Business logic:
    - Uses simulator account equity breakdown.
    - Computes spot/futures/total balance, P&L, return percentages, daily/monthly realized P&L, unrealized P&L, available balances, used capital/margin, and drawdown percentage.
- **GET `/portfolio/balance`**
  - Alias for portfolio balance summary.
- **GET `/portfolio/summary`**
  - Alias for portfolio balance summary.

Example usage:
- Query portfolio balance to see total equity, daily realized P&L, and available capital before placing new orders.

**Section sources**
- [portfolio.py:9-18](file://src_tauri/backend/api/routes/portfolio.py#L9-L18)
- [orchestrator_bridge.py:376-468](file://src_tauri/backend/bridge/orchestrator_bridge.py#L376-L468)
- [schemas.py:179-201](file://src_tauri/backend/api/routes/schemas.py#L179-L201)

### Position Management
- **GET `/positions`**
  - Lists all open positions.
  - Response model: `PositionListResponse`.
  - Aggregates spot and futures positions, counts, total unrealized P&L, and total fees paid.
- **GET `/positions/{position_id}`**
  - Fetches a specific open position.
  - Returns `PositionResponse` or 404 if not found.
- **POST `/positions/{position_id}/close`**
  - Fully closes an open position at the validated market price.
  - Requires fresh market snapshot; rejects if position is missing or not open.
  - Logs closure event and returns success.
- **POST `/positions/{position_id}/partial-close`**
  - Partially closes a position by quantity.
  - Validates partial quantity less than open amount.
  - Uses validated market price and calls simulator partial close.
- **PATCH `/positions/{position_id}`**
  - Updates stop-loss and/or take-profit for an open position.
  - Validates that stop-loss and take-profit remain beyond current price according to side.
  - Persists updated risk levels via simulator callback; rolls back fields on persistence failure.

State management:
- Positions must be open to be modified.
- Closing transitions position state through simulator internal logic.
- Risk level updates are persisted atomically where possible.

```mermaid
flowchart TD
Start(["Position Update Request"]) --> FindPos["Find position by ID"]
FindPos --> Found{"Position exists and OPEN?"}
Found --> |No| NotFound["Return 404"]
Found --> |Yes| ValidateFields["Validate stop_loss and take_profit"]
ValidateFields --> Valid{"At least one field provided<br/>and valid relative to current price?"}
Valid --> |No| BadRequest["Return 422"]
Valid --> Persist["Persist updated position"]
Persist --> PersistOK{"Persistence succeeded?"}
PersistOK --> |No| Rollback["Rollback fields and return 503"]
PersistOK --> |Yes| Success["Return success response"]
```

**Diagram sources**
- [positions.py:74-112](file://src_tauri/backend/api/routes/positions.py#L74-L112)

**Section sources**
- [positions.py:20-112](file://src_tauri/backend/api/routes/positions.py#L20-L112)
- [schemas.py:203-231](file://src_tauri/backend/api/routes/schemas.py#L203-L231)
- [schemas.py:678-692](file://src_tauri/backend/api/routes/schemas.py#L678-L692)

### Trade History and Statistics
- **GET `/trades`**
  - Returns recent closed trades with pagination via `limit`.
  - Response model: `TradeListResponse`.
  - Includes aggregated statistics such as total P&L, win rate, profit factor, and max drawdown.
- **GET `/trades/stats`**
  - Returns trade statistics only.
  - Response model: `TradeStatisticsResponse`.
- **GET `/trades/orders`**
  - Lists currently open simulated orders.
  - Response model: `OpenOrderListResponse`.
- **GET `/trades/order-history`**
  - Returns persisted simulated order lifecycle records, including fills.
  - Supports limit parameter.

Business logic:
- Recent trades merge persisted trade history with simulator session trades without duplicates.
- Statistics compute win rate, profit factor, and maximum drawdown over closed trades.

**Section sources**
- [trades.py:81-137](file://src_tauri/backend/api/routes/trades.py#L81-L137)
- [orchestrator_bridge.py:514-626](file://src_tauri/backend/bridge/orchestrator_bridge.py#L514-L626)
- [schemas.py:233-295](file://src_tauri/backend/api/routes/schemas.py#L233-L295)

### Paper Trading Operations
- **POST `/trades`**
  - Places a manual paper order.
  - Request model: `ManualOrderRequest`.
  - Supports `MARKET` and `LIMIT` order types.
  - For `MARKET`, executes a signal and opens a position.
  - For `LIMIT`, places a limit order into the simulator.
  - Rejects orders violating market/direction rules, missing limit price, invalid stop-loss/take-profit placement, or exceeding risk-sized maximum quantity.
- **DELETE `/trades/orders/{order_id}`**
  - Cancels an open order.
  - Prevents cancellation if order is filling, requires restart reconciliation, or is not in cancellable state.
- **GET `/trades/{position_id}/review`**
  - Reviews a closed paper trade with optional signal and regime context.
  - Never infers trade quality solely from P&L.

Validation highlights:
- Spot supports BUY/LONG only; shorts require Futures.
- Stop-loss and take-profit must be placed correctly relative to entry and direction.
- Quantity is capped by risk manager–calculated position size.
- Fresh market snapshot required for pricing.

```mermaid
sequenceDiagram
participant Client as "Client"
participant TradesRoute as "Trades Route"
participant Bridge as "OrchestratorBridge"
participant Simulator as "Simulator"
Client->>TradesRoute : POST /trades (ManualOrderRequest)
TradesRoute->>TradesRoute : _validated_manual_signal()
TradesRoute->>Bridge : get_market_snapshot()
Bridge-->>TradesRoute : Snapshot
TradesRoute->>Simulator : execute_signal() or place_limit_order()
Simulator-->>TradesRoute : position_id or order_id
TradesRoute-->>Client : ManualActionResponse
```

**Diagram sources**
- [trades.py:40-78](file://src_tauri/backend/api/routes/trades.py#L40-L78)
- [trades.py:140-157](file://src_tauri/backend/api/routes/trades.py#L140-L157)
- [orchestrator_bridge.py:65-107](file://src_tauri/backend/bridge/orchestrator_bridge.py#L65-L107)
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)

**Section sources**
- [trades.py:19-78](file://src_tauri/backend/api/routes/trades.py#L19-L78)
- [trades.py:140-176](file://src_tauri/backend/api/routes/trades.py#L140-L176)
- [trades.py:179-235](file://src_tauri/backend/api/routes/trades.py#L179-L235)
- [schemas.py:665-676](file://src_tauri/backend/api/routes/schemas.py#L665-L676)

### Risk Metrics and Alerts
- **GET `/risk/status`**
  - Returns current risk metrics.
  - Response model: `RiskMetricsResponse`.
  - Includes exposure percentage, used/available risk capacity, daily loss capacity, risk manager status, and configuration-derived limits.
- **GET `/risk/alerts`**
  - Returns recent risk alerts filtered from system events.
  - Response model: `RiskAlertListResponse`.

Business logic:
- Exposure is computed from open positions and open orders with stop-loss values.
- Status is NORMAL, WARNING, or CRITICAL based on daily loss and exposure thresholds.

**Section sources**
- [risk.py:9-24](file://src_tauri/backend/api/routes/risk.py#L9-L24)
- [orchestrator_bridge.py:757-800](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L800)
- [schemas.py:412-451](file://src_tauri/backend/api/routes/schemas.py#L412-L451)

### Data Models and Schemas
Key schema groups:
- Markets and directions: `MarketType`, `SignalDirection`, `SignalStatus`.
- Event types: `EventType`.
- Portfolio and position responses: `PortfolioBalanceResponse`, `PositionResponse`, `PositionListResponse`.
- Trade responses and statistics: `TradeResponse`, `TradeListResponse`, `TradeStatisticsResponse`.
- Order responses: `PaperOrderResponse`, `OpenOrderListResponse`.
- Risk responses: `RiskMetricsResponse`, `RiskAlertListResponse`.
- Requests: `ManualOrderRequest`, `PositionUpdateRequest`, `PartialCloseRequest`.

Constraints:
- Symbol pattern and length validation.
- Positive finite numeric fields.
- Leverage bounds.
- Timeframe validation against supported catalog.
- Risk relationship validation between per-trade risk and maximum total open risk.

**Section sources**
- [schemas.py:12-58](file://src_tauri/backend/api/routes/schemas.py#L12-L58)
- [schemas.py:179-231](file://src_tauri/backend/api/routes/schemas.py#L179-L231)
- [schemas.py:233-295](file://src_tauri/backend/api/routes/schemas.py#L233-L295)
- [schemas.py:412-451](file://src_tauri/backend/api/routes/schemas.py#L412-L451)
- [schemas.py:555-614](file://src_tauri/backend/api/routes/schemas.py#L555-L614)
- [schemas.py:665-692](file://src_tauri/backend/api/routes/schemas.py#L665-L692)

## Dependency Analysis
The API routes depend on:
- Orchestrator bridge for portfolio, positions, trades, risk metrics, market snapshots, and repository access.
- Simulator for stateful paper trading operations, including order placement, position lifecycle, P&L updates, funding, and liquidation.
- Risk manager for enforcing trading constraints.
- P&L calculator for unrealized and realized P&L computations.

```mermaid
classDiagram
class OrchestratorBridge {
+get_portfolio_summary()
+get_open_positions()
+get_recent_trades(limit)
+get_trade_statistics()
+get_risk_metrics()
+get_market_snapshot(symbol, market)
+get_candles(symbol, market, timeframe, limit, end_time)
}
class Simulator {
+execute_signal(signal, quantity_override)
+place_limit_order(signal, quantity)
+cancel_limit_order(order_id)
+update_prices(market, symbol, price, mark_price, funding_rate)
+get_balance(market)
+get_account_equity_breakdown()
+get_daily_pnl()
+get_daily_equity_baseline()
}
class RiskManager {
+check_daily_loss(daily_pnl, equity_baseline)
+check_position_limit(positions, max_positions)
+check_symbol_exposure(positions, symbol)
+check_total_risk(current_risk, new_risk, total_balance)
+calculate_position_size(balance, risk_amount, max_risk_pct)
+validate_leverage(market, leverage)
+check_trade_risk(risk_amount, equity)
+check_position_notional(notional, equity)
+check_asset_exposure(positions, symbol, new_notional, equity)
}
class PnLCalculator {
+unrealized(position, current_price)
+realized(position, exit_price)
}
OrchestratorBridge --> Simulator : "uses"
OrchestratorBridge --> RiskManager : "reads"
Simulator --> RiskManager : "enforces"
Simulator --> PnLCalculator : "computes"
```

**Diagram sources**
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [orchestrator_bridge.py:376-468](file://src_tauri/backend/bridge/orchestrator_bridge.py#L376-L468)
- [orchestrator_bridge.py:472-510](file://src_tauri/backend/bridge/orchestrator_bridge.py#L472-L510)
- [orchestrator_bridge.py:514-626](file://src_tauri/backend/bridge/orchestrator_bridge.py#L514-L626)
- [orchestrator_bridge.py:757-800](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L800)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)
- [simulator.py:623-676](file://paper_trading/simulator.py#L623-L676)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

**Section sources**
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Performance Considerations
- Market snapshot freshness is enforced before trade execution to avoid stale pricing.
- Candles are refreshed periodically and cached to reduce repeated external calls.
- Account mutations are serialized using an async lock to prevent race conditions during balance reservations and position openings.
- Risk calculations use finite-value checks and bounded arithmetic to avoid overflow or NaN propagation.
- Persistence callbacks are wrapped in try/except blocks to ensure consistent state even when storage fails.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common error scenarios and handling:
- **Missing or stale market price**: 409 error indicating a fresh market price is required. Occurs when snapshot is missing, non-finite, too old, or not marked LIVE/DELAYED.
- **Invalid manual order parameters**: 422 errors for unsupported market/direction combinations, missing limit price, incorrect stop-loss/take-profit placement, or quantity exceeding risk-sized maximum.
- **Position not found or already closing**: 404 or 409 errors when attempting to close or modify a position that does not exist or is not in OPEN state.
- **Order cancellation restrictions**: 409 errors when an order is filling, requires restart reconciliation, or is not in a cancellable state.
- **Persistence failures**: 503 errors when position risk levels cannot be saved; fields are rolled back to previous values.

Operational guidance:
- Always verify market snapshot freshness before submitting orders.
- Ensure stop-loss and take-profit are placed correctly relative to entry and direction.
- Monitor risk alerts and exposure metrics to stay within configured limits.
- Use order history and trade review endpoints to reconcile state after restarts or recovery.

**Section sources**
- [trades.py:19-37](file://src_tauri/backend/api/routes/trades.py#L19-L37)
- [trades.py:40-78](file://src_tauri/backend/api/routes/trades.py#L40-L78)
- [trades.py:160-176](file://src_tauri/backend/api/routes/trades.py#L160-L176)
- [positions.py:42-71](file://src_tauri/backend/api/routes/positions.py#L42-L71)
- [positions.py:74-112](file://src_tauri/backend/api/routes/positions.py#L74-L112)

## Conclusion
The portfolio and trading endpoints provide a robust, risk-aware paper trading interface. They enforce strict validation on market data freshness, order parameters, and risk constraints while exposing clear APIs for portfolio monitoring, position lifecycle management, trade history, and risk assessment. The architecture separates concerns between API routing, orchestration, simulation, and risk calculation, enabling reliable state management and consistent P&L computation. Clients should treat all endpoints as paper-trading-only and integrate with risk alerts and order history to maintain operational visibility and data consistency.