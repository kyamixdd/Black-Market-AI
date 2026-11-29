# Position Lifecycle & State Management

<cite>
**Referenced Files in This Document**
- [simulator.py](file://paper_trading/simulator.py)
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [pnl_calculator.py](file://paper_trading/pnl_calculator.py)
- [funding_calculator.py](file://paper_trading/funding_calculator.py)
- [liquidation_engine.py](file://paper_trading/liquidation_engine.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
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
This document explains the position lifecycle and state management system used by the paper trading simulator. It covers:
- The position data model, including identifiers, market metadata, entry and exit parameters, leverage, P&L metrics, and excursion tracking.
- Position state transitions from OPEN to CLOSING to CLOSED.
- Partial close operations and proportional P&L realization.
- Real-time price updates, unrealized P&L calculation, and excursion tracking.
- Exit condition checking for stop-loss and take-profit triggers.
- Futures liquidation handling and funding rate application.
- Examples of creating, monitoring, exiting, and recovering positions after restarts.
- Integration with risk management for position limits, exposure controls, and sizing.

## Project Structure
The position lifecycle is implemented primarily in the paper trading layer, with supporting modules for P&L, funding, liquidation, and risk checks. Restart recovery integrates with the database layer to reconcile open positions and orders.

```mermaid
graph TB
Simulator["Simulator<br/>position lifecycle"] --> RiskManager["RiskManager<br/>limits & sizing"]
Simulator --> PnLCalculator["PnLCalculator<br/>unrealized & realized P&L"]
Simulator --> FundingCalculator["FundingCalculator<br/>futures funding"]
Simulator --> LiquidationEngine["LiquidationEngine<br/>margin & liquidation"]
Simulator --> DisasterRecovery["PositionRecoveryManager<br/>restart reconciliation"]
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [funding_calculator.py:8-38](file://paper_trading/funding_calculator.py#L8-L38)
- [liquidation_engine.py:7-30](file://paper_trading/liquidation_engine.py#L7-L30)
- [disaster_recovery.py:513-590](file://core/disaster_recovery.py#L513-L590)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

## Core Components
- Simulator: Central orchestrator for position creation, real-time valuation, exits, partial closes, funding, liquidation, and persistence.
- RiskManager: Enforces per-trade risk, daily loss, total open risk, position count, symbol exposure, notional size, asset exposure, and leverage caps.
- PnLCalculator: Computes unrealized and realized P&L based on side, amount, entry, and exit prices.
- FundingCalculator: Calculates futures funding payments at 8-hour UTC boundaries.
- LiquidationEngine: Computes liquidation price, margin ratio, proximity-to-liquidation alerts, and liquidation triggers.
- PositionRecoveryManager: Reconstructs in-memory positions and orders from the database after restarts.

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [disaster_recovery.py:513-699](file://core/disaster_recovery.py#L513-L699)

## Architecture Overview
The position lifecycle flows through a well-defined sequence:
1. Signal validation and risk checks.
2. Order execution and position creation.
3. Real-time price updates updating current price, unrealized P&L, and excursion metrics.
4. Exit checks for stop-loss, take-profit, and liquidation.
5. Full or partial closure with P&L realization and collateral release.
6. Persistence and event publication.
7. Restart recovery reconciling ambiguous states.

```mermaid
sequenceDiagram
participant Client as "Client"
participant Sim as "Simulator"
participant Risk as "RiskManager"
participant PnL as "PnLCalculator"
participant Fund as "FundingCalculator"
participant Liq as "LiquidationEngine"
participant DB as "Database Recovery"
Client->>Sim : execute_signal(signal)
Sim->>Risk : validate_new_position()
Risk-->>Sim : allowed / rejected
Sim->>Sim : create position (OPEN)
Note over Sim : Persist position before events
loop Price updates
Client->>Sim : update_prices(market, symbol, price, mark_price, funding_rate)
Sim->>PnL : unrealized(position, price)
Sim->>Sim : update max_favorable_excursion_pct / max_adverse_excursion_pct
alt Futures
Sim->>Liq : check_liquidation()
Liq-->>Sim : trigger?
Sim->>Sim : _close_position(reason=LIQUIDATION)
end
Sim->>Sim : _check_exit(stop_loss/take_profit)
alt Funding boundary
Sim->>Fund : calculate(position, funding_rate)
Fund-->>Sim : payment
Sim->>Sim : apply funding to fees_paid & balance
end
end
Client->>Sim : partial_close(position_id, quantity)
Sim->>Sim : _partial_close_position(proportional P&L)
Client->>DB : restore_state()
DB->>Sim : recover_positions()
```

**Diagram sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)
- [disaster_recovery.py:521-657](file://core/disaster_recovery.py#L521-L657)

## Detailed Component Analysis

### Position Data Model
A position is represented as a dictionary containing:
- Identity and market context:
  - position_id: unique identifier for the position.
  - symbol: traded instrument.
  - market: SPOT or FUTURES.
  - side: BUY/LONG or SELL/SHORT.
- Entry and sizing:
  - entry_price: fill price at opening.
  - amount: quantity held.
  - leverage: only relevant for FUTURES; defaults to 1.0 for SPOT.
- Risk parameters:
  - stop_loss: hard exit threshold.
  - take_profit: target profit threshold.
- Valuation and accounting:
  - current_price: latest observed price.
  - unrealized_pnl: mark-to-market gain/loss.
  - realized_pnl: cumulative realized gains/losses across full and partial closures.
  - fees_paid: accumulated fees, including entry fees and funding payments.
  - reserved_notional: SPOT principal reserved at entry.
  - reserved_margin: FUTURES initial margin reserved at entry.
- Lifecycle and audit fields:
  - status: OPEN, CLOSING, or CLOSED.
  - opened_at, closed_at: timestamps.
  - order_type: MARKET or LIMIT.
  - signal_id, order_id: linkage to originating signals/orders.
  - strategy: strategy label.
  - decision_snapshot: serialized decision context.
  - max_favorable_excursion_pct: best favorable return since entry.
  - max_adverse_excursion_pct: worst adverse return since entry.
  - risk_calculation_verified: audit flag indicating whether independent P&L matches recorded P&L.
  - last_funding_time: last applied funding interval timestamp (FUTURES).

These fields are created during position initialization and updated throughout the lifecycle by price updates, exits, partial closes, and funding applications.

**Section sources**
- [simulator.py:532-565](file://paper_trading/simulator.py#L532-L565)
- [simulator.py:623-675](file://paper_trading/simulator.py#L623-L675)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)
- [disaster_recovery.py:531-589](file://core/disaster_recovery.py#L531-L589)

### Position State Transitions
Positions transition through three primary states:
- OPEN: Active position being monitored for exits and funding.
- CLOSING: Temporary state while closing logic executes; prevents duplicate closures.
- CLOSED: Final state after successful closure; removed from active position maps.

Transitions occur via:
- Stop-loss or take-profit triggers calling _close_position.
- Liquidation triggering _close_position with reason LIQUIDATION.
- Manual or programmatic partial close calling _partial_close_position, which temporarily sets status to CLOSING during computation but restores OPEN if the remaining amount is non-zero.

```mermaid
stateDiagram-v2
[*] --> OPEN : "execute_signal creates position"
OPEN --> CLOSING : "_check_exit or _check_liquidation"
OPEN --> CLOSING : "_partial_close_position"
CLOSING --> CLOSED : "_close_position completes"
CLOSING --> OPEN : "_partial_close_position completes with remaining amount"
```

**Diagram sources**
- [simulator.py:532-565](file://paper_trading/simulator.py#L532-L565)
- [simulator.py:677-694](file://paper_trading/simulator.py#L677-L694)
- [simulator.py:696-733](file://paper_trading/simulator.py#L696-L733)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

**Section sources**
- [simulator.py:677-694](file://paper_trading/simulator.py#L677-L694)
- [simulator.py:696-733](file://paper_trading/simulator.py#L696-L733)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

### Partial Close Operations and Proportional P&L Realization
Partial closes allow reducing exposure without fully exiting:
- Quantity must be positive and strictly less than the open amount.
- Fill price is computed using the fee calculator with slippage and volume considerations.
- Gross P&L is calculated proportionally using the portion of the position being closed.
- Entry fees are allocated proportionally; exit fee is charged on the partial amount.
- Net P&L equals gross P&L minus allocated entry fees and exit fee.
- Reserved collateral is released proportionally.
- Remaining position retains its original entry price and adjusts unrealized P&L based on the reduced amount.
- A partial trade record is appended to closed_trades with an audit JSON comparing independent net P&L against recorded net P&L.

```mermaid
flowchart TD
Start(["Partial Close Entry"]) --> Validate["Validate quantity and price"]
Validate --> Valid{"Valid?"}
Valid --> |No| Error["Raise ValueError"]
Valid --> |Yes| ComputeFill["Compute fill price"]
ComputeFill --> ComputePnL["Compute gross P&L for partial amount"]
ComputePnL --> AllocateFees["Allocate proportional entry fees"]
AllocateFees --> NetPnL["Net P&L = gross - allocated_entry_fees - exit_fee"]
NetPnL --> ReleaseCollateral["Release proportional collateral"]
ReleaseCollateral --> UpdatePosition["Update amount, collateral, fees_paid, realized_pnl, unrealized_pnl"]
UpdatePosition --> RecordTrade["Append partial trade with audit JSON"]
RecordTrade --> PublishEvent["Publish POSITION_CLOSED with partial payload"]
PublishEvent --> End(["Partial Close Complete"])
```

**Diagram sources**
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)

**Section sources**
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)

### Real-Time Price Updates, Unrealized P&L, and Excursion Tracking
The update_prices method manages:
- Current price and mark price validation.
- Iterating over matching open positions for the given market and symbol.
- Updating current_price and computing unrealized_pnl via PnLCalculator.unrealized.
- Tracking max_favorable_excursion_pct and max_adverse_excursion_pct based on percentage return relative to entry.
- Persisting positions when excursion metrics change.
- For FUTURES:
  - Checking liquidation first.
  - Checking stop-loss and take-profit exits.
  - Applying funding at scheduled UTC boundaries.

```mermaid
flowchart TD
Entry(["update_prices(market, symbol, price, mark_price, funding_rate)"]) --> ValidatePrice["Validate price/mark/funding"]
ValidatePrice --> Iterate["Iterate open positions for symbol"]
Iterate --> UpdateMetrics["Update current_price & unrealized_pnl"]
UpdateMetrics --> TrackExcursion["Track max_favorable_excursion_pct & max_adverse_excursion_pct"]
TrackExcursion --> PersistIfChanged{"Excursion changed?"}
PersistIfChanged --> |Yes| PersistPos["Persist position"]
PersistIfChanged --> |No| NextStep["Next step"]
NextStep --> FuturesCheck{"Market == FUTURES?"}
FuturesCheck --> |Yes| CheckLiquidation["_check_liquidation"]
CheckLiquidation --> CheckExit["_check_exit"]
CheckExit --> ApplyFunding{"Funding boundary?"}
ApplyFunding --> |Yes| ApplyFundingCalc["_apply_funding"]
ApplyFunding --> |No| Done(["Done"])
FuturesCheck --> |No| CheckExit
```

**Diagram sources**
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)

**Section sources**
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)

### Exit Condition Checking: Stop-Loss and Take-Profit
Exit conditions are evaluated after price updates:
- LONG/BUY:
  - Stop-loss triggered if price <= stop_loss.
  - Take-profit triggered if price >= take_profit.
- SHORT/SELL:
  - Stop-loss triggered if price >= stop_loss.
  - Take-profit triggered if price <= take_profit.

When triggered, the position is closed via _close_position with reason STOP_LOSS or TAKE_PROFIT.

```mermaid
flowchart TD
Start(["_check_exit(position, price, market)"]) --> SideCheck{"Side == LONG/BUY or SHORT/SELL?"}
SideCheck --> LongPath["LONG/BUY path"]
SideCheck --> ShortPath["SHORT/SELL path"]
LongPath --> SLLong{"stop_loss set and price <= stop_loss?"}
LongPath --> TPLong{"take_profit set and price >= take_profit?"}
ShortPath --> SLSHORT{"stop_loss set and price >= stop_loss?"}
ShortPath --> TPSHORT{"take_profit set and price <= take_profit?"}
SLLong --> Hit{"Hit?"}
TPLong --> Hit
SLSHORT --> Hit
TPSHORT --> Hit
Hit --> |Yes| Close["_close_position(reason)"]
Hit --> |No| End(["No exit"])
```

**Diagram sources**
- [simulator.py:677-694](file://paper_trading/simulator.py#L677-L694)

**Section sources**
- [simulator.py:677-694](file://paper_trading/simulator.py#L677-L694)

### Futures Liquidation Handling
Liquidation is handled separately from stop-loss/take-profit:
- LiquidationEngine calculates the liquidation price based on leverage and side.
- Margin ratio is computed for alerting and ranking.
- Pre-liquidation margin risk alerts are published when near liquidation.
- If mark price crosses the liquidation threshold, _close_position is invoked with reason LIQUIDATION.
- During liquidation closure, balance delta is capped to the reserved margin to avoid negative balances beyond collateral.

```mermaid
flowchart TD
Start(["_check_liquidation(position, mark_price)"]) --> AtRisk{"is_at_risk?"}
AtRisk --> |Yes| Alert["Publish RISK_ALERT MARGIN_RISK"]
AtRisk --> |No| CheckThreshold["check_liquidation()"]
Alert --> CheckThreshold
CheckThreshold --> Triggered{"Liquidated?"}
Triggered --> |Yes| Close["_close_position(reason=LIQUIDATION)"]
Triggered --> |No| End(["No liquidation"])
Close --> AlertLiq["Publish RISK_ALERT LIQUIDATION"]
```

**Diagram sources**
- [simulator.py:696-733](file://paper_trading/simulator.py#L696-L733)
- [liquidation_engine.py:11-50](file://paper_trading/liquidation_engine.py#L11-L50)
- [liquidation_engine.py:77-105](file://paper_trading/liquidation_engine.py#L77-L105)

**Section sources**
- [simulator.py:696-733](file://paper_trading/simulator.py#L696-L733)
- [liquidation_engine.py:11-50](file://paper_trading/liquidation_engine.py#L11-L50)
- [liquidation_engine.py:77-105](file://paper_trading/liquidation_engine.py#L77-L105)

### Funding Rate Application
Funding applies to FUTURES positions at 8-hour UTC boundaries:
- FundingCalculator.calculate computes payment based on notional value and side.
- Positive funding rate means longs pay shorts; negative means shorts pay longs.
- Funding is applied only when the current UTC boundary is newer than both the position’s last funding time and its opened_at timestamp.
- Payment is added to fees_paid and deducted from futures_balance.
- Idempotency is ensured by persisting last_funding_time alongside fees_paid.

```mermaid
flowchart TD
Start(["_apply_funding(position, funding_rate, mark_price)"]) --> Boundary["Compute current 8h UTC boundary"]
Boundary --> Eligible{"Boundary > last_funding_time AND boundary > opened_at?"}
Eligible --> |No| Skip["Skip funding"]
Eligible --> |Yes| Calc["FundingCalculator.calculate()"]
Calc --> ValidatePayment{"Payment finite?"}
ValidatePayment --> |No| Raise["Raise ValueError"]
ValidatePayment --> |Yes| Apply["Add payment to fees_paid<br/>Deduct from futures_balance<br/>Set last_funding_time"]
Apply --> Persist["Persist position"]
Persist --> End(["Done"])
```

**Diagram sources**
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)

**Section sources**
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)
- [funding_calculator.py:12-38](file://paper_trading/funding_calculator.py#L12-L38)

### Full Closure and P&L Realization
Full closure occurs via _close_position:
- Claims the position by setting status to CLOSING to prevent duplicate closures.
- Computes fill price, realized P&L, and fees.
- For liquidations, caps balance delta to reserved margin.
- Records trade details, including pnl, pnl_pct, fee, timestamps, close_reason, excursion metrics, and audit JSON.
- Updates daily P&L ledger and persists trade records.
- Removes position from active maps and publishes POSITION_CLOSED event.

```mermaid
flowchart TD
Start(["_close_position(position, exit_price, reason)"]) --> Claim["Set status=CLOSING"]
Claim --> Compute["Compute fill_price, pnl, fee"]
Compute --> LiquidationCap{"reason == LIQUIDATION?"}
LiquidationCap --> |Yes| CapDelta["Cap balance_delta to reserved_margin"]
LiquidationCap --> |No| Continue["Continue"]
CapDelta --> Record["Record trade with audit JSON"]
Continue --> Record
Record --> UpdateDaily["Update daily_pnl"]
UpdateDaily --> PersistTrade["Persist trade"]
PersistTrade --> RemovePos["Remove position from active map"]
RemovePos --> Publish["Publish POSITION_CLOSED"]
Publish --> End(["Closed"])
```

**Diagram sources**
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

**Section sources**
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)

### Example Workflows

#### Creating a Position
- Call execute_signal with a signal containing symbol, market, direction, entry, stop_loss, take_profit, and optional leverage.
- Risk checks validate position limits, exposure, daily loss, notional size, and total risk.
- Position is created with OPEN status, balances reserved, and persisted before events are published.

Key steps:
- validate_new_position enforces constraints.
- _calculate_order_quantity sizes the position based on risk budget and adaptive leverage.
- Position dictionary includes all required fields and audit snapshots.

**Section sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [risk_manager.py:22-124](file://paper_trading/risk_manager.py#L22-L124)

#### Monitoring Position Performance
- Call update_prices periodically with current price, optional mark price, and optional funding rate.
- Unrealized P&L is recalculated; excursion metrics are tracked.
- For FUTURES, liquidation and funding are checked and applied.

**Section sources**
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)

#### Handling Exits
- Stop-loss and take-profit are checked automatically during price updates.
- Liquidation is checked for FUTURES positions.
- Manual or programmatic partial closes reduce exposure proportionally.

**Section sources**
- [simulator.py:677-694](file://paper_trading/simulator.py#L677-L694)
- [simulator.py:696-733](file://paper_trading/simulator.py#L696-L733)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)

#### Recovering Positions After System Restarts
- PositionRecoveryManager loads open positions and orders from the database.
- FILLING orders are reconciled: if a corresponding position or completed trade exists, order status becomes FILLED; otherwise RECOVERY_REVIEW.
- Balances and daily P&L are reconstructed from trade history.
- Simulator.restore_state handles in-memory state restoration and baseline equity setup.

**Section sources**
- [disaster_recovery.py:521-657](file://core/disaster_recovery.py#L521-L657)
- [simulator.py:1322-1381](file://paper_trading/simulator.py#L1322-L1381)

## Dependency Analysis
The position lifecycle depends on several components:
- RiskManager provides limit enforcement and sizing.
- PnLCalculator provides P&L math.
- FundingCalculator provides funding calculations.
- LiquidationEngine provides liquidation thresholds and alerts.
- Disaster recovery integrates with database repositories to reconstruct state.

```mermaid
graph LR
Simulator --> RiskManager
Simulator --> PnLCalculator
Simulator --> FundingCalculator
Simulator --> LiquidationEngine
Simulator --> DisasterRecovery
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [disaster_recovery.py:513-699](file://core/disaster_recovery.py#L513-L699)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

## Performance Considerations
- Concurrency control: Simulator uses an asyncio lock around critical sections to prevent race conditions during balance mutations and position state changes.
- Iteration safety: update_prices iterates over a copy of positions to avoid dictionary modification errors.
- Validation robustness: numeric inputs are validated for finiteness and positivity to prevent invalid computations.
- Persistence resilience: callbacks for persisting orders, positions, and trades are wrapped in try/except blocks to maintain in-memory consistency even if persistence fails.
- Auditability: trade records include calculation audit JSON to detect discrepancies between independent and recorded P&L.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Invalid input values: Ensure prices, amounts, leverage, and funding rates are finite and positive where required.
- Duplicate executions: Order IDs act as idempotency keys; duplicate submissions are blocked if the order already executed.
- Partial close errors: Verify that partial quantities are positive and less than open amounts; ensure exit prices are valid.
- Funding anomalies: Confirm that funding boundaries align with UTC 8-hour intervals and that last_funding_time is persisted correctly.
- Liquidation alerts: Monitor margin_ratio and pre-liquidation alerts; adjust leverage or add collateral to avoid forced closures.
- Restart reconciliation: Check FILLING orders; if a position exists, order should be marked FILLED; otherwise review RECOVERY_REVIEW orders.

**Section sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [simulator.py:781-899](file://paper_trading/simulator.py#L781-L899)
- [simulator.py:901-1047](file://paper_trading/simulator.py#L901-L1047)
- [disaster_recovery.py:521-657](file://core/disaster_recovery.py#L521-L657)

## Conclusion
The position lifecycle and state management system provides a robust framework for simulating spot and futures positions. It enforces risk limits, tracks performance metrics, handles exits and partial closes, applies funding, and supports restart recovery. By integrating risk management, P&L calculation, funding, and liquidation logic within a resilient architecture, the system ensures accurate simulation and reliable operational continuity.

[No sources needed since this section summarizes without analyzing specific files]