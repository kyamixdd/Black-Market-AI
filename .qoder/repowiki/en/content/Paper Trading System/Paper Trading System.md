# Paper Trading System

<cite>
**Referenced Files in This Document**   
- [simulator.py](file://paper_trading/simulator.py)
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [fee_calculator.py](file://paper_trading/fee_calculator.py)
- [funding_calculator.py](file://paper_trading/funding_calculator.py)
- [liquidation_engine.py](file://paper_trading/liquidation_engine.py)
- [pnl_calculator.py](file://paper_trading/pnl_calculator.py)
- [config.py](file://config.py)
- [test_manual_paper_trading.py](file://tests/test_manual_paper_trading.py)
- [test_paper_trading_phase5.py](file://tests/test_paper_trading_phase5.py)
- [performance_analyzer.py](file://learning/performance_analyzer.py)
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
This document explains the paper trading simulation engine that provides realistic trading simulation without real money risk. It covers virtual Spot and Futures accounts, order processing, position tracking, trade lifecycle management, risk enforcement, P&L accounting, fee modeling, funding payments, and liquidation simulation. It also includes setup examples, performance analysis guidance, market impact modeling, and comparison with hypothetical live trading results.

The system is designed to be deterministic under replayed or simulated market data while remaining robust against concurrency, restarts, and partial failures. It separates concerns into a simulator orchestrator, risk manager, fee calculator, funding calculator, liquidation engine, and P&L calculator.

## Project Structure
The paper trading subsystem lives under `paper_trading` and integrates with configuration, event bus, and optional persistence callbacks. Tests demonstrate manual API payloads, slippage, limit orders, funding, liquidation, daily loss protection, and recovery behavior.

```mermaid
graph TB
subgraph "Paper Trading Core"
SIM["Simulator"]
RM["RiskManager"]
FC["FeeCalculator"]
FUND["FundingCalculator"]
LIQ["LiquidationEngine"]
PNL["PnLCalculator"]
end
subgraph "Configuration"
CFG["config.py"]
end
subgraph "Tests"
T1["test_paper_trading_phase5.py"]
T2["test_manual_paper_trading.py"]
end
subgraph "Learning Analytics"
PERF["PerformanceAnalyzer"]
end
SIM --> RM
SIM --> FC
SIM --> FUND
SIM --> LIQ
SIM --> PNL
SIM --> CFG
T1 --> SIM
T1 --> FC
T1 --> FUND
T1 --> LIQ
T1 --> RM
T2 --> SIM
PERF --> SIM
```

**Diagram sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [fee_calculator.py:19-27](file://paper_trading/fee_calculator.py#L19-L27)
- [funding_calculator.py:8-38](file://paper_trading/funding_calculator.py#L8-L38)
- [liquidation_engine.py:7-30](file://paper_trading/liquidation_engine.py#L7-L30)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [config.py:53-67](file://config.py#L53-L67)
- [test_paper_trading_phase5.py:17-190](file://tests/test_paper_trading_phase5.py#L17-L190)
- [test_manual_paper_trading.py:14-76](file://tests/test_manual_paper_trading.py#L14-L76)
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [config.py:53-67](file://config.py#L53-L67)
- [test_paper_trading_phase5.py:17-190](file://tests/test_paper_trading_phase5.py#L17-L190)
- [test_manual_paper_trading.py:14-76](file://tests/test_manual_paper_trading.py#L14-L76)

## Core Components
- Simulator: Manages virtual Spot and Futures balances, open positions, pending orders, closed trades, daily P&L, and the full trade lifecycle from signal execution through stop-loss/take-profit/liquidation closures. It coordinates risk checks, fee deduction, collateral reservation, and event publishing.
- Risk Manager: Enforces per-trade risk budgets, daily loss limits, total open risk, leverage caps, maximum number of positions, symbol exposure, notional size limits, and asset-level exposure across markets.
- Fee Calculator: Models maker/taker fees, spread, and volume-dependent slippage for both Spot and Futures. It computes realistic fill prices and cost components.
- Funding Calculator: Computes periodic funding payments on Futures positions at UTC 8-hour boundaries, applying them to account balance and position fees.
- Liquidation Engine: Calculates liquidation prices, margin ratios, and proximity-to-liquidation alerts for Futures positions.
- P&L Calculator: Computes unrealized and realized P&L for long and short positions.

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Architecture Overview
The Simulator is the central coordinator. It validates signals, sizes positions, reserves capital/margin, persists state, opens positions, updates mark-to-market values, applies stop-loss/take-profit, handles Futures funding, and triggers liquidation when needed. It publishes events via an event bus and supports persistence callbacks for orders, positions, and daily equity baselines.

```mermaid
sequenceDiagram
participant Client as "Client or Strategy"
participant Sim as "Simulator"
participant RM as "RiskManager"
participant FC as "FeeCalculator"
participant LIQ as "LiquidationEngine"
participant PNL as "PnLCalculator"
participant Bus as "EventBus"
Client->>Sim : execute_signal(signal)
Sim->>RM : validate_new_position(signal)
RM-->>Sim : ok/reason
Sim->>FC : get_fill_price(market, side, type, entry, qty, leverage, vol)
FC-->>Sim : fill_price
Sim->>RM : check_trade_risk / check_total_risk / check_notional / check_exposure
RM-->>Sim : ok/reason
Sim->>FC : calculate_fee(...)
FC-->>Sim : fee
Sim->>Sim : reserve collateral/margin and deduct fee
Sim->>Bus : POSITION_OPENED
Sim->>Bus : ORDER_FILLED
Note over Sim,Bus : Position persisted before event publication
Client->>Sim : update_prices(market, symbol, price, mark_price, funding_rate)
Sim->>PNL : unrealized(position, price)
PNL-->>Sim : unrealized_pnl
Sim->>LIQ : check_liquidation(position, mark_price)
LIQ-->>Sim : liquidated?
alt liquidation
Sim->>Sim : _close_position(mark_price, "LIQUIDATION")
Sim->>Bus : RISK_ALERT
else normal exit
Sim->>Sim : _check_exit(stop_loss, take_profit)
end
Sim->>Sim : _apply_funding(position, funding_rate)
```

**Diagram sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [risk_manager.py:22-124](file://paper_trading/risk_manager.py#L22-L124)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Detailed Component Analysis

### Simulator
Responsibilities:
- Virtual account management for Spot and Futures.
- Signal validation and idempotent execution using order IDs.
- Realistic fill pricing with spread and slippage.
- Capital reservation and fee deduction.
- Position lifecycle: OPEN, CLOSING, CLOSED; pending LIMIT orders; recovery states.
- Daily P&L baseline and roll-over at UTC day boundary.
- Stop-loss, take-profit, and liquidation checks.
- Futures funding payment application at scheduled boundaries.
- Event publishing and persistence callback integration.

Key behaviors:
- Account equity breakdown includes available balances, reserved capital/margin, and unrealized P&L.
- Adaptive risk integration allows dynamic leverage and position count adjustments when enabled.
- Concurrency safety via an async lock around balance mutations.
- Recovery-aware order handling: FILLING orders are marked RECOVERY_REVIEW after restart if not proven completed.

```mermaid
flowchart TD
Start([Signal Received]) --> Validate["Validate signal and risk limits"]
Validate --> Size["Calculate quantity and leverage"]
Size --> FillPrice["Compute realistic fill price"]
FillPrice --> Recheck["Re-check risk with actual fill"]
Recheck --> Reserve["Reserve collateral/margin and deduct fee"]
Reserve --> PersistOrder["Persist order claim"]
PersistOrder --> OpenPos["Open position and persist"]
OpenPos --> PublishEvents["Publish POSITION_OPENED and ORDER_FILLED"]
PublishEvents --> End([Position Active])
```

**Diagram sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:75-139](file://paper_trading/simulator.py#L75-L139)
- [simulator.py:192-258](file://paper_trading/simulator.py#L192-L258)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)

### Risk Manager
Enforcement points:
- Daily loss limit based on total equity drawdown from the fixed UTC-day opening baseline.
- Maximum number of open positions per market.
- One position per symbol within a market (unless explicitly overridden).
- Total open risk budget across all positions and pending orders.
- Per-trade risk budget relative to equity.
- Notional position-size cap relative to equity.
- Asset-level exposure cap across Spot and Futures combined.
- Leverage validation and capping for Futures.

Complexity considerations:
- Exposure calculation aggregates absolute notional across positions and optionally other positions, stripping quote currency suffixes to group by base asset.

```mermaid
classDiagram
class RiskManager {
+float max_risk_pct
+float max_daily_loss_pct
+float max_open_risk_pct
+float max_leverage
+int max_spot_positions
+int max_futures_positions
+float max_position_size_pct
+float max_asset_exposure_pct
+check_daily_loss(daily_pnl, equity_baseline) bool
+check_position_limit(positions, max_positions) bool
+check_symbol_exposure(positions, symbol, max_per_symbol) bool
+check_total_risk(current_risk, new_risk, total_balance) bool
+calculate_position_size(balance, risk_amount, max_risk_pct) float
+validate_leverage(market, leverage) float
+check_trade_risk(risk_amount, equity) bool
+check_position_notional(notional, equity) bool
+check_asset_exposure(positions, symbol, new_notional, equity, other_positions) bool
}
```

**Diagram sources**
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)

**Section sources**
- [risk_manager.py:22-124](file://paper_trading/risk_manager.py#L22-L124)

### Fee Calculator
Models:
- Maker/taker fees for Spot and Futures.
- Spread assumptions in basis points.
- Volume-dependent slippage scaling for market orders.
- Realistic fill price computation that penalizes buys and benefits sells less than mid-price.

Accuracy notes:
- Limit orders do not incur slippage and cannot execute worse than the limit price.
- Slippage scales with order notional relative to 24h exchange volume.

```mermaid
flowchart TD
A["get_fill_price(market, direction, order_type, price, amount, leverage, volume_24h)"] --> B{"order_type == LIMIT?"}
B --> |Yes| C["return price"]
B --> |No| D["spread = calculate_spread(market, price)"]
D --> E["slippage = calculate_slippage(market, order_type, amount, price, leverage, volume_24h)"]
E --> F{"direction in BUY/LONG?"}
F --> |Yes| G["return price + spread + slippage"]
F --> |No| H["return price - spread - slippage"]
```

**Diagram sources**
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)

**Section sources**
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)

### Funding Calculator
Behavior:
- Applies funding every 8 hours at UTC boundaries (00:00, 08:00, 16:00).
- Longs pay when funding rate is positive; shorts receive.
- Uses current notional value (amount × mark price), not initial margin.
- Prevents double-charging by tracking last funding timestamp and position opened time.

```mermaid
flowchart TD
Start(["Apply funding"]) --> CheckMarket{"market == FUTURES?"}
CheckMarket --> |No| End(["Return 0"])
CheckMarket --> |Yes| Boundary["Compute current UTC 8h boundary"]
Boundary --> Eligible{"boundary > max(last_funding, opened_at)?"}
Eligible --> |No| End
Eligible --> |Yes| Calc["payment = notional * rate (sign depends on side)"]
Calc --> Update["Update position.fees_paid, futures_balance, last_funding_time"]
Update --> End
```

**Diagram sources**
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)

**Section sources**
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [simulator.py:735-779](file://paper_trading/simulator.py#L735-L779)

### Liquidation Engine
Capabilities:
- Calculates liquidation price for long and short Futures positions using a maintenance margin rate.
- Checks whether current mark price has breached liquidation conditions.
- Provides a margin ratio metric and proximity-to-liquidation alerting threshold.

```mermaid
flowchart TD
Start(["Check liquidation"]) --> Compute["liq_price = calculate_liquidation_price(position)"]
Compute --> Valid{"liq_price > 0?"}
Valid --> |No| End(["False"])
Valid --> |Yes| Compare{"side == LONG?"}
Compare --> |Yes| LongCheck["price <= liq_price ?"]
Compare --> |No| ShortCheck["price >= liq_price ?"]
LongCheck --> Result["True/False"]
ShortCheck --> Result
```

**Diagram sources**
- [liquidation_engine.py:11-49](file://paper_trading/liquidation_engine.py#L11-L49)

**Section sources**
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)

### P&L Calculator
Simplifies:
- Unrealized P&L based on current price vs entry price and position side.
- Realized P&L upon close using exit price vs entry price and position side.

```mermaid
flowchart TD
Start(["unrealized(position, current_price)"]) --> Side{"side in LONG/BUY?"}
Side --> |Yes| LongCalc["(current_price - entry_price) * amount"]
Side --> |No| ShortCalc["(entry_price - current_price) * amount"]
LongCalc --> End
ShortCalc --> End
```

**Diagram sources**
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

**Section sources**
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Dependency Analysis
The Simulator composes all supporting calculators and managers. Configuration drives default balances, risk parameters, and feature flags. Tests validate each component’s behavior and integration scenarios.

```mermaid
graph LR
CFG["config.py"] --> SIM["simulator.py"]
RM["risk_manager.py"] --> SIM
FC["fee_calculator.py"] --> SIM
FUND["funding_calculator.py"] --> SIM
LIQ["liquidation_engine.py"] --> SIM
PNL["pnl_calculator.py"] --> SIM
T1["test_paper_trading_phase5.py"] --> SIM
T2["test_manual_paper_trading.py"] --> SIM
```

**Diagram sources**
- [config.py:53-67](file://config.py#L53-L67)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [test_paper_trading_phase5.py:17-190](file://tests/test_paper_trading_phase5.py#L17-L190)
- [test_manual_paper_trading.py:14-76](file://tests/test_manual_paper_trading.py#L14-L76)

**Section sources**
- [config.py:53-67](file://config.py#L53-L67)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)

## Performance Considerations
- Sizing loop: Spot buy sizing iteratively adjusts quantity to include fees and slippage up to four iterations. This keeps calculations bounded while ensuring affordability.
- Market impact: Slippage increases with order notional relative to 24h volume, preventing unrealistic fills for large orders.
- Concurrency: The simulator uses an async lock to prevent race conditions during balance mutations and position openings.
- Persistence: Order claims and positions are persisted before event publication to support recovery; events may fail independently without losing state.
- Daily P&L: Reset at UTC day boundary and computed from mark-to-market equity, including unrealized losses.

Recommendations:
- Keep market cache volume data fresh to avoid inflated slippage estimates.
- Monitor event bus backpressure; failed event publishing should not block core state changes.
- Tune risk parameters via environment variables to match desired volatility and drawdown tolerance.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Orders rejected due to daily loss limit: Review daily equity baseline and recent drawdown; reduce position sizes or wait for next UTC day.
- Insufficient margin/cash after reservations: Pending orders reserve capital/margin; cancel or reduce pending orders before placing new ones.
- Limit orders not filling: Ensure price condition met and sufficient balance; re-run limit order checks after price moves.
- Liquidation triggered unexpectedly: Verify leverage, entry price, and stop-loss placement relative to liquidation price.
- Funding charges applied: Confirm position opened before previous funding boundary and that funding rate is non-zero.

Operational tips:
- Use order_id idempotency to safely retry executions.
- Inspect RECOVERY_REVIEW orders after restart to reconcile partially filled orders.
- Log and monitor RISK_ALERT events for margin calls and liquidations.

**Section sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [test_manual_paper_trading.py:114-167](file://tests/test_manual_paper_trading.py#L114-L167)

## Conclusion
The paper trading system provides a comprehensive, realistic simulation environment for Spot and Futures trading. It enforces robust risk controls, models fees, spread, slippage, and funding, and simulates liquidation dynamics. Its design emphasizes safety, recoverability, and observability, making it suitable for strategy development, backtesting, and shadow trading comparisons.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Setup Examples
- Initialize a simulator with an event bus and optional market cache.
- Place a Spot BUY market order with stop-loss and take-profit.
- Place a Futures LONG limit order with leverage.
- Update prices to trigger stop-loss, take-profit, or liquidation.
- Apply funding rates to simulate Futures settlement.

Example references:
- Manual order schema validation and route behavior: [test_manual_paper_trading.py:14-76](file://tests/test_manual_paper_trading.py#L14-L76)
- Slippage and limit order tests: [test_paper_trading_phase5.py:194-243](file://tests/test_paper_trading_phase5.py#L194-L243)
- Funding and liquidation tests: [test_paper_trading_phase5.py:246-303](file://tests/test_paper_trading_phase5.py#L246-L303)

**Section sources**
- [test_manual_paper_trading.py:14-76](file://tests/test_manual_paper_trading.py#L14-L76)
- [test_paper_trading_phase5.py:194-303](file://tests/test_paper_trading_phase5.py#L194-L303)

### Simulation Accuracy and Market Impact Modeling
- Fees: Maker/taker rates differ between Spot and Futures; limit orders are maker-like.
- Spread: Half-spread modeled in basis points; affects fill price directionally.
- Slippage: Scales with order size relative to 24h volume; prevents unrealistic fills.
- Funding: Applied at UTC 8-hour boundaries; longs pay when rate positive, shorts receive.
- Liquidation: Uses maintenance margin rate; margin ratio and proximity alerts help manage risk.

**Section sources**
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)

### Comparison With Hypothetical Live Trading Results
- Use the same risk parameters and fee/slippage assumptions as live to align simulation with expected live costs.
- Track daily P&L and equity baseline to compare drawdown profiles.
- Analyze closed trades and reasons (STOP_LOSS, TAKE_PROFIT, LIQUIDATION) to understand exit behavior.
- Integrate with performance analytics to evaluate prediction accuracy and simulated returns.

Analytics reference:
- Performance report generation and grouping by strategy, regime, model, confidence: [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)

**Section sources**
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)