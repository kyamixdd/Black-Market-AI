# Account Management & Balance Tracking

<cite>
**Referenced Files in This Document**   
- [simulator.py](file://paper_trading/simulator.py)
- [config.py](file://config.py)
- [daily_equity_state.py](file://core/daily_equity_state.py)
- [orchestrator.py](file://core/orchestrator.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
- [adaptive_risk.py](file://risk/adaptive_risk.py)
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
This document explains the paper trading simulator’s account management and balance tracking system. It covers the dual-account architecture for SPOT and FUTURES markets, initial capital configuration, equity breakdown calculations, daily P&L baseline handling, collateral reservation logic, risk-limit integration, concurrent access protection, and recovery behavior. The goal is to make the accounting model clear for both developers and non-technical users who need to understand how virtual balances, reserved capital, unrealized P&L, and daily drawdowns are tracked and enforced.

## Project Structure
The account and balance logic lives primarily in the paper trading simulator, with supporting pieces in configuration, daily equity state persistence, orchestrator initialization, disaster recovery, and adaptive risk evaluation.

```mermaid
graph TB
Config["config.py<br/>Initial balances and risk limits"] --> Simulator["paper_trading/simulator.py<br/>Dual-market accounts, equity, P&L, orders"]
DailyState["core/daily_equity_state.py<br/>UTC-day baseline persistence"] --> Orchestrator["core/orchestrator.py<br/>Startup baseline loading"]
Orchestrator --> Simulator
DisasterRecovery["core/disaster_recovery.py<br/>Balance/P&L reconstruction"] --> Simulator
AdaptiveRisk["risk/adaptive_risk.py<br/>Adaptive risk assessment"] --> Orchestrator
Orchestrator --> AdaptiveRisk
```

**Diagram sources**
- [config.py:54-55](file://config.py#L54-L55)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [daily_equity_state.py:14-30](file://core/daily_equity_state.py#L14-L30)
- [orchestrator.py:120-127](file://core/orchestrator.py#L120-L127)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)

**Section sources**
- [config.py:54-55](file://config.py#L54-L55)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [daily_equity_state.py:14-30](file://core/daily_equity_state.py#L14-L30)
- [orchestrator.py:120-127](file://core/orchestrator.py#L120-L127)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)

## Core Components
- Dual-market accounts: SPOT and FUTURES each maintain their own balance, positions, and collateral.
- Initial balances: `SPOT_INITIAL_BALANCE` and `FUTURES_INITIAL_BALANCE` define starting capital.
- Equity breakdown: Available cash, reserved capital/margin, unrealized P&L, and total equity per market and combined.
- Daily P&L baseline: UTC day boundary resets realized P&L and captures a fixed opening equity baseline.
- Collateral reservation: Spot uses notional; Futures uses margin based on leverage. Pending orders also reserve capacity.
- Risk integration: Position sizing, notional caps, asset exposure, total open risk, daily loss limit, and leverage checks.
- Concurrency safety: An asyncio lock serializes order execution, price updates, and limit-order lifecycle changes.
- Recovery: Restart paths reconstruct balances, daily P&L, and daily equity baselines from durable records.

**Section sources**
- [config.py:54-55](file://config.py#L54-L55)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:75-162](file://paper_trading/simulator.py#L75-L162)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)
- [orchestrator.py:120-127](file://core/orchestrator.py#L120-L127)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)

## Architecture Overview
The simulator owns the authoritative account state. The orchestrator wires it into the broader engine, loads the daily equity baseline, and periodically evaluates adaptive risk using the latest equity and daily P&L. Disaster recovery rebuilds state after restarts while preserving the same-day baseline when possible.

```mermaid
sequenceDiagram
participant User as "Caller"
participant Orchestrator as "Orchestrator"
participant Simulator as "Simulator"
participant DailyState as "Daily Equity State"
participant Risk as "Adaptive Risk Engine"
User->>Orchestrator : Initialize engine
Orchestrator->>DailyState : Load daily equity baseline
DailyState-->>Orchestrator : {date, equity}
Orchestrator->>Simulator : Set daily_pnl_date and daily_start_equity
User->>Simulator : execute_signal(signal)
Simulator->>Simulator : validate_new_position()
Simulator->>Simulator : get_account_equity_breakdown()
Simulator->>Simulator : get_daily_pnl()
Simulator-->>User : position_id or rejection reason
Orchestrator->>Simulator : get_account_equity_breakdown()
Orchestrator->>Risk : assess_risk(equity, daily_pnl, positions)
```

**Diagram sources**
- [orchestrator.py:120-127](file://core/orchestrator.py#L120-L127)
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [simulator.py:78-162](file://paper_trading/simulator.py#L78-L162)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)

## Detailed Component Analysis

### Dual-Account Model and Initialization
The simulator initializes two independent balances:
- `spot_balance` starts at `SPOT_INITIAL_BALANCE`.
- `futures_balance` starts at `FUTURES_INITIAL_BALANCE`.

These values are configurable through environment variables and can be applied at runtime only before any trading activity exists.

Key behaviors:
- `get_balance(market)` returns the correct market balance.
- On restore, balances fall back to configured initial values if no persisted state exists.
- Runtime settings update both initial and current balances only when no activity is present.

```mermaid
flowchart TD
Start(["Simulator.__init__"]) --> InitSpot["Set spot_balance = SPOT_INITIAL_BALANCE"]
Start --> InitFutures["Set futures_balance = FUTURES_INITIAL_BALANCE"]
InitSpot --> Positions["Initialize empty position/order/trade collections"]
InitFutures --> Positions
Positions --> DailyBaseline["Set daily_pnl=0, daily_pnl_date=UTC date,<br/>daily_start_equity = sum of initial balances"]
DailyBaseline --> End(["Ready for orders"])
```

**Diagram sources**
- [simulator.py:37-58](file://paper_trading/simulator.py#L37-L58)
- [config.py:54-55](file://config.py#L54-L55)

**Section sources**
- [simulator.py:37-58](file://paper_trading/simulator.py#L37-L58)
- [simulator.py:1322-1381](file://paper_trading/simulator.py#L1322-L1381)
- [config.py:54-55](file://config.py#L54-L55)
- [orchestrator.py:151-232](file://core/orchestrator.py#L151-L232)

### Equity Breakdown: `get_account_equity_breakdown`
This method computes a complete view of available cash, reserved capital, unrealized P&L, and equity for each market and the combined portfolio.

Definitions:
- Spot reserved capital: entry price × amount for open/closing Spot positions.
- Futures reserved margin: explicitly stored `reserved_margin`, or derived as entry price × amount / max(leverage, 1).
- Unrealized P&L: per-position unrealized value summed across open/closing positions.
- Market equity: available balance + reserved capital/margin + unrealized P&L.
- Total equity: Spot equity + Futures equity.

Important properties:
- Non-finite or missing numeric fields are safely ignored by a helper that sums only finite numbers.
- The returned dictionary exposes granular fields useful for dashboards and risk checks.

```mermaid
flowchart TD
Start(["get_account_equity_breakdown"]) --> FilterSpot["Filter Spot positions OPEN/CLOSING"]
Start --> FilterFutures["Filter Futures positions OPEN/CLOSING"]
FilterSpot --> SumSpotReserved["Sum Spot reserved_notional or entry×amount"]
FilterFutures --> SumFuturesMargin["Sum reserved_margin or entry×amount/leverage"]
SumSpotReserved --> SumSpotUnrealized["Sum Spot unrealized_pnl"]
SumFuturesMargin --> SumFuturesUnrealized["Sum Futures unrealized_pnl"]
SumSpotUnrealized --> ComputeSpotEquity["Spot equity = available + reserved + unrealized"]
SumFuturesUnrealized --> ComputeFuturesEquity["Futures equity = available + margin + unrealized"]
ComputeSpotEquity --> TotalEquity["Total equity = Spot equity + Futures equity"]
ComputeFuturesEquity --> TotalEquity
TotalEquity --> ReturnDict["Return breakdown dict"]
```

**Diagram sources**
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)

**Section sources**
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)

### Daily Equity Baseline and UTC Day Boundary
The daily P&L system tracks realized net P&L since the start of the current UTC day and maintains a fixed baseline equity used to measure daily drawdown.

Behavior:
- `get_daily_pnl()` detects a new UTC day. If so, it resets `daily_pnl`, updates `daily_pnl_date`, sets `daily_start_equity` to current total equity, marks the baseline as loaded, and persists it.
- `get_daily_equity_baseline()` ensures the baseline is current and returns it.
- `_persist_daily_equity_baseline()` writes the UTC day string and baseline equity via a callback provided by the orchestrator.
- The persistent file format requires a finite positive equity value and fails startup if invalid.

```mermaid
flowchart TD
Entry(["get_daily_pnl"]) --> TodayCheck{"Is today != daily_pnl_date?"}
TodayCheck --> |Yes| Reset["Reset daily_pnl=0<br/>Update daily_pnl_date to today<br/>daily_start_equity = total_equity<br/>Mark baseline loaded"]
Reset --> Persist["Persist daily equity baseline"]
TodayCheck --> |No| UseExisting["Use existing baseline"]
Persist --> ComputePnL["Compute equity - daily_start_equity"]
UseExisting --> ComputePnL
ComputePnL --> ReturnPnL["Return daily P&L"]
```

**Diagram sources**
- [simulator.py:142-162](file://paper_trading/simulator.py#L142-L162)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)
- [daily_equity_state.py:33-58](file://core/daily_equity_state.py#L33-L58)

**Section sources**
- [simulator.py:142-162](file://paper_trading/simulator.py#L142-L162)
- [daily_equity_state.py:17-58](file://core/daily_equity_state.py#L17-L58)
- [orchestrator.py:120-127](file://core/orchestrator.py#L120-L127)

### Balance Validation and Collateral Reservation
Before opening a position, the simulator validates signals, risk limits, and available collateral.

Spot validation highlights:
- Long buys must have stop-loss below entry and take-profit above entry.
- Quantity is sized by stop distance and effective risk budget.
- For Spot buys, affordability includes fill price plus fee per unit, iteratively capped against available cash.
- Reserved capital equals notional; fees are deducted upfront.

Futures validation highlights:
- Required margin equals notional divided by leverage.
- Margin plus fees must fit within available Futures balance.
- Leverage is validated and may be reduced by adaptive risk.

Pending orders:
- Open limit orders reserve capacity and collateral so concurrent orders cannot overcommit balances.

```mermaid
flowchart TD
Start(["validate_new_position"]) --> ValidateSignal["Validate market, direction, prices, stops, targets"]
ValidateSignal --> CheckLimits["Position count, symbol exposure, daily loss limit"]
CheckLimits --> SizeOrder["Calculate quantity and leverage"]
SizeOrder --> MarketCheck{"Market type?"}
MarketCheck --> |Spot| SpotAfford["Cap buy quantity by affordable cash including fees"]
MarketCheck --> |Futures| FuturesMargin["Check required margin + fees <= available balance"]
SpotAfford --> NotionalExposure["Check position notional and asset exposure"]
FuturesMargin --> NotionalExposure
NotionalExposure --> TotalRisk["Check total open risk"]
TotalRisk --> Result{"All checks pass?"}
Result --> |Yes| OK["OK"]
Result --> |No| Reject["Reject with reason"]
```

**Diagram sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)

**Section sources**
- [simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)

### Order Execution and Collateral Deduction
When a signal executes:
1. Idempotency prevents duplicate fills for the same order ID.
2. Risk checks run again with realistic fill price and slippage.
3. Fees are calculated and deducted.
4. Spot reserves notional; Futures reserves margin.
5. Pending orders’ collateral requirements are considered before allowing a new reservation.
6. The order is durably claimed before mutating balances.
7. The position is created, balances updated, and events published.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Sim as "Simulator"
participant Risk as "Risk Manager"
participant Fee as "Fee Calculator"
participant Events as "Event Bus"
Caller->>Sim : execute_signal(signal)
Sim->>Sim : Acquire _account_lock
Sim->>Sim : Idempotency check by order_id
Sim->>Sim : validate_new_position()
Sim->>Fee : calculate fill price and fee
Sim->>Risk : Re-check trade risk, notional, exposure, total risk
Sim->>Sim : Reserve Spot notional or Futures margin
Sim->>Sim : Deduct fees from market balance
Sim->>Events : Publish POSITION_OPENED and ORDER_FILLED
Sim-->>Caller : position_id
```

**Diagram sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)

**Section sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)

### Partial Close and Full Close Accounting
Partial closes realize proportional P&L, release proportional collateral, and update remaining position state. Full closes close the entire position, record the trade, and adjust balances accordingly. Both paths:
- Clamp liquidation losses for Futures to reserved margin.
- Record audit fields comparing independent net P&L to recorded P&L.
- Update `daily_pnl` after successful persistence.
- Publish position closed events.

```mermaid
flowchart TD
Start(["Close path"]) --> ComputeFill["Compute fill price and exit fee"]
ComputeFill --> ComputePnL["Compute realized P&L and trade P&L"]
ComputePnL --> AdjustCollateral["Release reserved_notional or reserved_margin proportionally"]
AdjustCollateral --> UpdateBalance["Add released collateral + P&L - fees to market balance"]
UpdateBalance --> RecordTrade["Record partial/full trade with audit fields"]
RecordTrade --> UpdateDailyPnL["Call get_daily_pnl() and add realized P&L"]
UpdateDailyPnL --> Publish["Publish POSITION_CLOSED event"]
Publish --> End(["Done"])
```

**Diagram sources**
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

**Section sources**
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

### Integration with Risk Limits and Adaptive Risk
The simulator integrates multiple risk controls:
- Per-trade risk budget based on stop distance and effective risk percentage.
- Maximum position size relative to equity.
- Asset exposure limits per symbol.
- Total open risk cap.
- Daily loss limit measured against the UTC-day baseline equity.
- Leverage validation and adaptive leverage reduction.

The orchestrator periodically calls the adaptive risk engine with:
- Portfolio value from `total_equity`.
- Current daily P&L.
- Open positions.

The adaptive engine can reduce effective limits such as per-trade risk, leverage, maximum positions, and daily loss limits, but never exceeds admin-configured maximums.

```mermaid
classDiagram
class Simulator {
+get_account_equity_breakdown() dict
+get_daily_pnl() float
+get_daily_equity_baseline() float
+execute_signal(signal) str?
+validate_new_position(signal) tuple
+place_limit_order(signal) str?
}
class RiskManager {
+check_position_limit(...)
+check_symbol_exposure(...)
+check_position_notional(...)
+check_asset_exposure(...)
+check_total_risk(...)
+check_trade_risk(...)
+check_daily_loss(...)
+calculate_position_size(...)
+validate_leverage(...)
}
class AdaptiveRiskEngine {
+assess_risk(...)
+effective_risk_per_trade
+effective_leverage
+effective_max_spot_positions
+effective_max_futures_positions
}
class Orchestrator {
+_evaluate_adaptive_risk()
+apply_runtime_settings(settings)
}
Simulator --> RiskManager : "uses"
Orchestrator --> Simulator : "reads equity and P&L"
Orchestrator --> AdaptiveRiskEngine : "periodic assessment"
AdaptiveRiskEngine --> RiskManager : "reduces effective limits"
```

**Diagram sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [orchestrator.py:978-995](file://core/orchestrator.py#L978-L995)

**Section sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [orchestrator.py:978-995](file://core/orchestrator.py#L978-L995)

### Concurrent Access Protection
The simulator uses an asyncio lock to serialize critical operations:
- Signal execution.
- Limit order placement and cancellation.
- Limit order fill checks.
- Price updates and position mark-to-market adjustments.

This prevents race conditions where concurrent price updates, order fills, and manual closures could otherwise corrupt balances or create duplicate positions.

**Section sources**
- [simulator.py:358-387](file://paper_trading/simulator.py#L358-L387)
- [simulator.py:623-676](file://paper_trading/simulator.py#L623-L676)
- [simulator.py:1073-1320](file://paper_trading/simulator.py#L1073-L1320)

### Error Handling for Invalid Balance States
Several safeguards protect against invalid states:
- Equity breakdown sums only finite numeric values.
- Close and partial-close accounting raise errors for non-finite or negative values.
- Liquidation losses for Futures are clamped to reserved margin.
- Daily equity baseline persistence rejects non-finite or non-positive values.
- Disaster recovery raises an error if reconstructed daily baseline is non-positive.
- Runtime settings reject changing initial balances after trading activity.

**Section sources**
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)
- [simulator.py:801-810](file://paper_trading/simulator.py#L801-L810)
- [simulator.py:924-934](file://paper_trading/simulator.py#L924-L934)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)
- [daily_equity_state.py:33-58](file://core/daily_equity_state.py#L33-L58)
- [disaster_recovery.py:749-755](file://core/disaster_recovery.py#L749-L755)
- [orchestrator.py:151-168](file://core/orchestrator.py#L151-L168)

## Dependency Analysis
The following diagram shows key dependencies between account management components.

```mermaid
graph LR
Config["config.py"] --> Simulator["paper_trading/simulator.py"]
Simulator --> RiskManager["paper_trading/risk_manager.py"]
Simulator --> FeeCalculator["paper_trading/fee_calculator.py"]
Simulator --> FundingCalculator["paper_trading/funding_calculator.py"]
Simulator --> PnLCalculator["paper_trading/pnl_calculator.py"]
Simulator --> LiquidationEngine["paper_trading/liquidation_engine.py"]
Orchestrator["core/orchestrator.py"] --> Simulator
Orchestrator --> DailyState["core/daily_equity_state.py"]
Orchestrator --> AdaptiveRisk["risk/adaptive_risk.py"]
DisasterRecovery["core/disaster_recovery.py"] --> Simulator
```

**Diagram sources**
- [config.py:54-55](file://config.py#L54-L55)
- [simulator.py:25-32](file://paper_trading/simulator.py#L25-L32)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [orchestrator.py:120-127](file://core/orchestrator.py#L120-L127)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)

**Section sources**
- [simulator.py:25-32](file://paper_trading/simulator.py#L25-L32)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [orchestrator.py:120-127](file://core/orchestrator.py#L120-L127)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)

## Performance Considerations
- Equity breakdown iterates over open positions and open orders; keep position counts reasonable and avoid excessive pending orders.
- Daily P&L baseline computation calls equity breakdown once per day reset; subsequent calls reuse the cached baseline until the next UTC day.
- Risk checks are performed twice during execution: once during validation and again after realistic fill pricing. This improves accuracy but adds CPU overhead.
- Async locks serialize critical sections; high-frequency price updates should batch updates where possible to reduce lock contention.
- Persistent daily equity state uses atomic file replacement and private permissions to minimize I/O risks.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Orders rejected due to insufficient funds:
  - Spot: reserved notional plus fees exceed available cash after considering pending orders.
  - Futures: required margin plus fees exceed available balance after pending reservations.
  - Action: reduce quantity, lower leverage, cancel pending orders, or increase initial balance before activity.

- Daily loss limit reached:
  - Daily P&L relative to the UTC-day baseline exceeds the configured limit.
  - Action: wait for the next UTC day or reduce strategy risk parameters.

- Invalid daily equity baseline:
  - Persisted baseline is non-finite or non-positive.
  - Action: delete or repair `data/daily_equity_state.json`; ensure the process restarts cleanly.

- Duplicate order attempts:
  - Same order ID already executed or has an open position.
  - Action: ensure upstream deduplication; the simulator blocks duplicate executions.

- Balance inconsistencies after crash:
  - Recovery reconstructs balances from trade history and open positions.
  - Action: verify database trade history and position records; allow disaster recovery to reconcile FILLING orders.

**Section sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)

## Conclusion
The paper trading simulator implements a robust dual-account model for SPOT and FUTURES markets. It separates available cash from reserved capital and margin, tracks unrealized P&L, and enforces comprehensive risk limits. The UTC-day baseline system provides a stable reference for daily drawdown monitoring, while asyncio locks and careful persistence strategies protect against concurrency and crash-related inconsistencies. Together, these mechanisms deliver reliable account management suitable for simulation, testing, and controlled autonomous trading workflows.

[No sources needed since this section summarizes without analyzing specific files]