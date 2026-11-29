# Paper Trading System

<cite>
**Referenced Files in This Document**   
- [simulator.py](file://paper_trading/simulator.py)
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [fee_calculator.py](file://paper_trading/fee_calculator.py)
- [funding_calculator.py](file://paper_trading/funding_calculator.py)
- [liquidation_engine.py](file://paper_trading/liquidation_engine.py)
- [pnl_calculator.py](file://paper_trading/pnl_calculator.py)
- [adaptive_risk.py](file://risk/adaptive_risk.py)
- [config.py](file://config.py)
- [orchestrator.py](file://core/orchestrator.py)
- [test_manual_paper_trading.py](file://tests/test_manual_paper_trading.py)
- [test_paper_trading_phase5.py](file://tests/test_paper_trading_phase5.py)
- [performance_analyzer.py](file://learning/performance_analyzer.py)
</cite>

## Update Summary
**Changes Made**   
- Enhanced simulator with autonomous decision-making pipeline integration
- Improved liquidation engine with better position controls and margin ratio calculations
- Added adaptive risk management system for dynamic position controls
- Updated architecture to support enhanced risk assessment and mitigation actions
- Enhanced position lifecycle management with better recovery and state persistence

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
This document explains the enhanced paper trading simulation engine that provides realistic trading simulation without real money risk. The system now features an autonomous decision-making pipeline integration and improved liquidation engine with better position controls. It covers virtual Spot and Futures accounts, order processing, position tracking, trade lifecycle management, adaptive risk enforcement, P&L accounting, fee modeling, funding payments, and advanced liquidation simulation.

The system is designed to be deterministic under replayed or simulated market data while remaining robust against concurrency, restarts, and partial failures. It separates concerns into an enhanced simulator orchestrator, adaptive risk manager, traditional risk manager, fee calculator, funding calculator, improved liquidation engine, and P&L calculator.

## Project Structure
The paper trading subsystem lives under `paper_trading` and integrates with configuration, event bus, adaptive risk engine, and optional persistence callbacks. Tests demonstrate manual API payloads, slippage, limit orders, funding, liquidation, daily loss protection, recovery behavior, and autonomous decision integration.

```mermaid
graph TB
subgraph "Enhanced Paper Trading Core"
SIM["Simulator"]
ARM["AdaptiveRiskEngine"]
RM["RiskManager"]
FC["FeeCalculator"]
FUND["FundingCalculator"]
LIQ["LiquidationEngine"]
PNL["PnLCalculator"]
end
subgraph "Configuration & Orchestration"
CFG["config.py"]
ORCH["Orchestrator"]
end
subgraph "Tests"
T1["test_paper_trading_phase5.py"]
T2["test_manual_paper_trading.py"]
end
subgraph "Learning Analytics"
PERF["PerformanceAnalyzer"]
end
SIM --> ARM
SIM --> RM
SIM --> FC
SIM --> FUND
SIM --> LIQ
SIM --> PNL
SIM --> CFG
ORCH --> SIM
ORCH --> ARM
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
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [fee_calculator.py:19-27](file://paper_trading/fee_calculator.py#L19-L27)
- [funding_calculator.py:8-38](file://paper_trading/funding_calculator.py#L8-L38)
- [liquidation_engine.py:7-30](file://paper_trading/liquidation_engine.py#L7-L30)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)
- [config.py:53-67](file://config.py#L53-L67)
- [orchestrator.py:79-81](file://core/orchestrator.py#L79-L81)

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [config.py:53-67](file://config.py#L53-L67)
- [test_paper_trading_phase5.py:17-190](file://tests/test_paper_trading_phase5.py#L17-L190)
- [test_manual_paper_trading.py:14-76](file://tests/test_manual_paper_trading.py#L14-L76)

## Core Components
- **Enhanced Simulator**: Manages virtual Spot and Futures balances, open positions, pending orders, closed trades, daily P&L, and the full trade lifecycle from signal execution through stop-loss/take-profit/liquidation closures. It coordinates adaptive risk checks, traditional risk validation, fee deduction, collateral reservation, and event publishing. Now supports autonomous decision-making pipeline integration.
- **Adaptive Risk Engine**: Provides dynamic risk assessment and mitigation actions including position size reduction, leverage adjustment, position count limits, entry pauses, cooldown activation, daily loss limit reduction, and automatic closing of riskiest positions. Monitors 10 risk factors including volatility, drawdown, consecutive losses, correlation exposure, concentration, funding risk, liquidation distance, daily loss, data quality, and system health.
- **Traditional Risk Manager**: Enforces per-trade risk budgets, daily loss limits, total open risk, leverage caps, maximum number of positions, symbol exposure, notional size limits, and asset-level exposure across markets.
- **Fee Calculator**: Models maker/taker fees, spread, and volume-dependent slippage for both Spot and Futures. It computes realistic fill prices and cost components.
- **Funding Calculator**: Computes periodic funding payments on Futures positions at UTC 8-hour boundaries, applying them to account balance and position fees.
- **Enhanced Liquidation Engine**: Calculates liquidation prices, margin ratios, and proximity-to-liquidation alerts for Futures positions with improved position controls and better risk assessment.
- **P&L Calculator**: Computes unrealized and realized P&L for long and short positions.

**Section sources**
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:7-105](file://paper_trading/liquidation_engine.py#L7-L105)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Architecture Overview
The Enhanced Simulator is the central coordinator with integrated adaptive risk management. It validates signals through both adaptive and traditional risk systems, sizes positions with dynamic adjustments, reserves capital/margin, persists state, opens positions, updates mark-to-market values, applies stop-loss/take-profit, handles Futures funding, and triggers liquidation when needed. It publishes events via an event bus and supports persistence callbacks for orders, positions, and daily equity baselines.

```mermaid
sequenceDiagram
participant Client as "Client or Strategy"
participant Orchestrator as "Orchestrator"
participant Sim as "Enhanced Simulator"
participant ARM as "AdaptiveRiskEngine"
participant RM as "RiskManager"
participant FC as "FeeCalculator"
participant LIQ as "LiquidationEngine"
participant PNL as "PnLCalculator"
participant Bus as "EventBus"
Client->>Orchestrator : evaluate_signal(signal)
Orchestrator->>ARM : assess_risk(portfolio_data)
ARM-->>Orchestrator : risk_assessment
Orchestrator->>Sim : execute_signal(signal)
Sim->>ARM : can_open_position(market, count)
ARM-->>Sim : allowed/reason
Sim->>RM : validate_new_position(signal)
RM-->>Sim : ok/reason
Sim->>ARM : get_effective_risk_per_trade()
ARM-->>Sim : effective_risk_pct
Sim->>ARM : get_effective_leverage(market, requested)
ARM-->>Sim : effective_leverage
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
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [risk_manager.py:22-124](file://paper_trading/risk_manager.py#L22-L124)
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)
- [pnl_calculator.py:5-16](file://paper_trading/pnl_calculator.py#L5-L16)

## Detailed Component Analysis

### Enhanced Simulator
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
- **New**: Adaptive risk integration for dynamic position controls and autonomous decision-making pipeline support.

Key behaviors:
- Account equity breakdown includes available balances, reserved capital/margin, and unrealized P&L.
- **Enhanced**: Adaptive risk integration allows dynamic leverage and position count adjustments when enabled.
- Concurrency safety via an async lock around balance mutations.
- Recovery-aware order handling: FILLING orders are marked RECOVERY_REVIEW after restart if not proven completed.
- **New**: Integrated with adaptive risk engine for real-time risk assessment and mitigation.

```mermaid
flowchart TD
Start([Signal Received]) --> AdaptiveCheck["Adaptive Risk Assessment"]
AdaptiveCheck --> TraditionalCheck["Traditional Risk Validation"]
TraditionalCheck --> Size["Calculate quantity and leverage with adaptive adjustments"]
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

### Adaptive Risk Engine
**New Component**: Provides intelligent risk assessment and dynamic mitigation actions based on multiple market and portfolio factors.

Capabilities:
- **Multi-factor Risk Assessment**: Monitors 10 risk factors including volatility, drawdown, consecutive losses, correlation exposure, concentration, funding risk, liquidation distance, daily loss, data quality, and system health.
- **Dynamic Mitigation Actions**: Automatically reduces position sizes, leverage, position counts, pauses new entries, activates cooldowns, reduces daily loss limits, and closes riskiest positions.
- **Risk Level Classification**: Classifies overall risk as NORMAL, ELEVATED, HIGH, CRITICAL, UNAVAILABLE, or NOT_APPLICABLE.
- **Configurable Thresholds**: Supports customizable warning and critical thresholds for each risk factor.
- **Cooldown Management**: Implements cooldown periods to prevent rapid risk escalation.
- **Integration Support**: Provides callbacks for automatic position closure and status monitoring.

Risk Assessment Factors:
- **Volatility**: ATR-based volatility measurement with configurable thresholds
- **Portfolio Drawdown**: All-time high-water mark drawdown calculation
- **Consecutive Losses**: Tracks losing streaks to trigger protective measures
- **Correlation Exposure**: Identifies correlated asset clusters and their combined exposure
- **Asset Concentration**: Monitors single-asset concentration risks
- **Funding Risk**: Calculates futures funding payment exposure
- **Liquidation Distance**: Measures proximity to liquidation for futures positions
- **Daily Loss**: Tracks daily loss relative to configured limits
- **Data Quality**: Validates data integrity and reliability scores
- **System Health**: Monitors system operational health metrics

```mermaid
classDiagram
class AdaptiveRiskEngine {
+RiskThresholds thresholds
+float _effective_risk_per_trade
+float _effective_daily_loss
+float _effective_total_open
+float _effective_leverage
+int _effective_max_spot_positions
+int _effective_max_futures_positions
+bool _paused
+datetime _cooldown_until
+assess_risk(portfolio_value, daily_pnl, open_positions, ...) RiskAssessment
+can_open_position(market, current_positions) tuple[bool, str]
+get_effective_risk_per_trade() float
+get_effective_leverage(market, requested) float
+record_trade_result(pnl) void
+reset_cooldown() void
+get_status() dict
}
class RiskAssessment {
+datetime timestamp
+RiskLevel overall_level
+list[RiskFactor] factors
+list[RiskAction] actions
+datetime cooldown_until
+float risk_budget_used_pct
+list unavailable_factors
}
class RiskFactor {
+string name
+float current_value
+float warning_threshold
+float critical_threshold
+RiskLevel level
+string message
+string basis
}
AdaptiveRiskEngine --> RiskAssessment
RiskAssessment --> RiskFactor
```

**Diagram sources**
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [adaptive_risk.py:102-112](file://risk/adaptive_risk.py#L102-L112)
- [adaptive_risk.py:90-100](file://risk/adaptive_risk.py#L90-L100)

**Section sources**
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)
- [adaptive_risk.py:837-906](file://risk/adaptive_risk.py#L837-L906)
- [adaptive_risk.py:965-990](file://risk/adaptive_risk.py#L965-L990)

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

### Enhanced Liquidation Engine
**Enhanced Capabilities**:
- Calculates liquidation price for long and short Futures positions using a maintenance margin rate.
- Checks whether current mark price has breached liquidation conditions.
- Provides a margin ratio metric and proximity-to-liquidation alerting threshold.
- **New**: Improved position controls with better risk assessment and margin ratio calculations.
- **New**: Enhanced proximity detection with configurable thresholds for early warning alerts.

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
Result --> MarginRatio["Calculate margin ratio for monitoring"]
MarginRatio --> ProximityAlert["Check proximity threshold for alerts"]
ProximityAlert --> End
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
The Enhanced Simulator composes all supporting calculators and managers with integrated adaptive risk management. Configuration drives default balances, risk parameters, and feature flags. Tests validate each component's behavior and integration scenarios.

```mermaid
graph LR
CFG["config.py"] --> SIM["simulator.py"]
ARM["adaptive_risk.py"] --> SIM
RM["risk_manager.py"] --> SIM
FC["fee_calculator.py"] --> SIM
FUND["funding_calculator.py"] --> SIM
LIQ["liquidation_engine.py"] --> SIM
PNL["pnl_calculator.py"] --> SIM
ORCH["orchestrator.py"] --> SIM
T1["test_paper_trading_phase5.py"] --> SIM
T2["test_manual_paper_trading.py"] --> SIM
```

**Diagram sources**
- [config.py:53-67](file://config.py#L53-L67)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [orchestrator.py:79-81](file://core/orchestrator.py#L79-L81)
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
- **New**: Adaptive risk assessments are computationally intensive but run asynchronously to avoid blocking core trading operations.
- **New**: Risk factor calculations use efficient algorithms for correlation and concentration analysis.

Recommendations:
- Keep market cache volume data fresh to avoid inflated slippage estimates.
- Monitor event bus backpressure; failed event publishing should not block core state changes.
- Tune risk parameters via environment variables to match desired volatility and drawdown tolerance.
- **New**: Configure adaptive risk thresholds based on historical performance and risk appetite.
- **New**: Monitor adaptive risk engine status and cooldown periods for operational awareness.

## Troubleshooting Guide
Common issues and resolutions:
- Orders rejected due to daily loss limit: Review daily equity baseline and recent drawdown; reduce position sizes or wait for next UTC day.
- Insufficient margin/cash after reservations: Pending orders reserve capital/margin; cancel or reduce pending orders before placing new ones.
- Limit orders not filling: Ensure price condition met and sufficient balance; re-run limit order checks after price moves.
- Liquidation triggered unexpectedly: Verify leverage, entry price, and stop-loss placement relative to liquidation price.
- Funding charges applied: Confirm position opened before previous funding boundary and that funding rate is non-zero.
- **New**: Positions rejected by adaptive risk: Check risk engine status, cooldown periods, and effective limits; review risk assessment factors.
- **New**: Autonomous decisions blocked: Verify model governance status, calibration requirements, and risk policy compliance.

Operational tips:
- Use order_id idempotency to safely retry executions.
- Inspect RECOVERY_REVIEW orders after restart to reconcile partially filled orders.
- Log and monitor RISK_ALERT events for margin calls and liquidations.
- **New**: Monitor adaptive risk engine status and effective limits through get_status() method.
- **New**: Track risk assessment history to understand mitigation actions taken.

**Section sources**
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)
- [simulator.py:623-779](file://paper_trading/simulator.py#L623-L779)
- [adaptive_risk.py:933-963](file://risk/adaptive_risk.py#L933-L963)
- [test_manual_paper_trading.py:114-167](file://tests/test_manual_paper_trading.py#L114-L167)

## Conclusion
The enhanced paper trading system provides a comprehensive, realistic simulation environment for Spot and Futures trading with advanced autonomous decision-making capabilities and improved risk management. It enforces robust risk controls through both adaptive and traditional risk systems, models fees, spread, slippage, and funding, and simulates liquidation dynamics with better position controls. Its design emphasizes safety, recoverability, observability, and intelligent risk mitigation, making it suitable for strategy development, backtesting, shadow trading comparisons, and autonomous trading simulations.

## Appendices

### Setup Examples
- Initialize a simulator with an event bus, market cache, and adaptive risk engine integration.
- Place a Spot BUY market order with stop-loss and take-profit.
- Place a Futures LONG limit order with leverage.
- Update prices to trigger stop-loss, take-profit, or liquidation.
- Apply funding rates to simulate Futures settlement.
- **New**: Configure adaptive risk thresholds and monitor risk assessments.
- **New**: Integrate with autonomous decision-making pipeline for ML-generated trades.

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
- **New**: Adaptive risk factors provide additional accuracy through multi-dimensional risk assessment including volatility, correlation, concentration, and system health metrics.

**Section sources**
- [fee_calculator.py:19-81](file://paper_trading/fee_calculator.py#L19-L81)
- [funding_calculator.py:8-66](file://paper_trading/funding_calculator.py#L8-L66)
- [liquidation_engine.py:11-105](file://paper_trading/liquidation_engine.py#L11-L105)
- [adaptive_risk.py:213-475](file://risk/adaptive_risk.py#L213-L475)

### Comparison With Hypothetical Live Trading Results
- Use the same risk parameters and fee/slippage assumptions as live to align simulation with expected live costs.
- Track daily P&L and equity baseline to compare drawdown profiles.
- Analyze closed trades and reasons (STOP_LOSS, TAKE_PROFIT, LIQUIDATION) to understand exit behavior.
- Integrate with performance analytics to evaluate prediction accuracy and simulated returns.
- **New**: Compare adaptive risk mitigation effectiveness against static risk controls.
- **New**: Evaluate autonomous decision quality through prediction accuracy and risk-adjusted returns.

Analytics reference:
- Performance report generation and grouping by strategy, regime, model, confidence: [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)

**Section sources**
- [performance_analyzer.py:15-78](file://learning/performance_analyzer.py#L15-L78)

### Adaptive Risk Management Configuration
The adaptive risk engine provides sophisticated risk management through configurable thresholds and automated mitigation actions:

**Risk Factors Monitored**:
- Volatility (ATR-based): Warning at 2%, Critical at 5% daily ATR
- Portfolio Drawdown: Warning at 5%, Critical at 10% from all-time high
- Consecutive Losses: Warning at 3, Critical at 5 consecutive losses
- Correlation Exposure: Warning at 60%, Critical at 80% in correlated clusters
- Asset Concentration: Warning at 20%, Critical at 35% in single asset
- Funding Risk: Warning at 5%, Critical at 10% of balance per funding period
- Liquidation Distance: Warning at 20%, Critical at 10% from liquidation price
- Daily Loss: Warning at 50% of admin limit, Critical at 80% of admin limit
- Data Quality: Warning at 70%, Critical at 40% health score
- System Health: Warning at 70%, Critical at 40% health score

**Mitigation Actions**:
- Reduce position size (50% for critical, 70% for high/elevated)
- Reduce maximum positions (50% for critical, 70% for high/elevated)
- Reduce leverage (50% for critical, 70% for high/elevated)
- Pause new entries (critical/high levels)
- Activate cooldown (2-4 hours depending on severity)
- Reduce daily loss limit (50% for critical, 70% for high)
- Close riskiest positions (automatic intervention)

**Section sources**
- [adaptive_risk.py:46-87](file://risk/adaptive_risk.py#L46-L87)
- [adaptive_risk.py:837-906](file://risk/adaptive_risk.py#L837-L906)
- [adaptive_risk.py:933-963](file://risk/adaptive_risk.py#L933-L963)