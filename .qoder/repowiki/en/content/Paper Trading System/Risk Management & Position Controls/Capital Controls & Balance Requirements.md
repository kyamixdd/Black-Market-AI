# Capital Controls & Balance Requirements

<cite>
**Referenced Files in This Document**   
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [simulator.py](file://paper_trading/simulator.py)
- [daily_equity_state.py](file://core/daily_equity_state.py)
- [config.py](file://config.py)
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
This document explains the capital control mechanisms that enforce balance and margin requirements in the paper-trading system. It focuses on:
- Daily equity drawdown monitoring through `check_daily_loss`.
- Position-size validation through `check_position_notional`.
- Leverage capping for futures markets through `validate_leverage`.
- Configuration parameters such as `max_daily_loss_pct`, `max_position_size_pct`, and `max_leverage`.
- Practical scenarios, error handling, account state interaction, mathematical precision, and safety margins.

The goal is to make these controls understandable for both technical developers and non-technical users who need to understand how trading risk is constrained before orders are executed.

## Project Structure
Capital controls are implemented primarily in the paper-trading layer and core daily-equity persistence:
- `paper_trading/risk_manager.py` contains the core risk checks and leverage validation.
- `paper_trading/simulator.py` orchestrates signal validation, position sizing, and execution while applying risk checks.
- `core/daily_equity_state.py` persists and loads the UTC-day opening equity baseline used by daily loss checks.
- `config.py` defines environment-driven configuration values consumed by the simulator and risk manager.

```mermaid
graph TB
Config["config.py<br/>Risk and capital settings"] --> Simulator["paper_trading/simulator.py<br/>Signal validation and execution"]
Config --> RiskManager["paper_trading/risk_manager.py<br/>Capital-control checks"]
DailyState["core/daily_equity_state.py<br/>Daily equity baseline"] --> Simulator
Simulator --> RiskManager
Simulator --> FeeCalc["Fee and slippage helpers"]
Simulator --> PnLCalc["PnL and unrealized P&L"]
```

**Diagram sources**
- [config.py:59-67](file://config.py#L59-L67)
- [simulator.py:13-31](file://paper_trading/simulator.py#L13-L31)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [daily_equity_state.py:14-30](file://core/daily_equity_state.py#L14-L30)

**Section sources**
- [config.py:59-67](file://config.py#L59-L67)
- [simulator.py:13-31](file://paper_trading/simulator.py#L13-L31)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [daily_equity_state.py:14-30](file://core/daily_equity_state.py#L14-L30)

## Core Components
The capital-control system is centered around four responsibilities:
1. **Daily loss monitoring**: Prevent new positions when total equity has dropped too far from the UTC-day opening baseline.
2. **Position notional limits**: Prevent any single position from consuming too large a percentage of total equity.
3. **Leverage validation**: Cap leverage for futures; spot trading remains effectively 1x.
4. **Account-state integration**: Use mark-to-market equity, reserved capital/margin, unrealized P&L, and fees to compute accurate risk metrics.

Key implementation points:
- `RiskManager.check_daily_loss` computes daily loss percentage from realized/unrealized P&L against a fixed baseline.
- `RiskManager.check_position_notional` validates intended or actual notional exposure relative to total equity.
- `RiskManager.validate_leverage` caps futures leverage at `max_leverage` and rejects invalid leverage below 1.0.
- `Simulator.validate_new_position` applies multiple checks including daily loss, position size, asset exposure, and total open risk.

**Section sources**
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [risk_manager.py:87-93](file://paper_trading/risk_manager.py#L87-L93)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:389-621](file://paper_trading/simulator.py#L389-L621)

## Architecture Overview
The capital-control flow integrates configuration, daily equity state, signal validation, and execution.

```mermaid
sequenceDiagram
participant Strategy as "Strategy / Signal Source"
participant Simulator as "Simulator.validate_new_position"
participant Equity as "Simulator.get_account_equity_breakdown"
participant Daily as "Simulator.get_daily_pnl / get_daily_equity_baseline"
participant Risk as "RiskManager"
participant State as "daily_equity_state.json"
Strategy->>Simulator : validate_new_position(signal)
Simulator->>Equity : total_equity, market_equity
Simulator->>Daily : daily_pnl, daily_equity_baseline
Daily->>State : load/save baseline (UTC day)
Simulator->>Risk : check_daily_loss(daily_pnl, baseline)
Risk-->>Simulator : pass/fail
Simulator->>Risk : validate_leverage(market, leverage)
Risk-->>Simulator : capped/valid leverage
Simulator->>Risk : check_position_notional(notional, total_equity)
Risk-->>Simulator : pass/fail
Simulator->>Risk : check_asset_exposure(symbol, notional, equity)
Risk-->>Simulator : pass/fail
Simulator->>Risk : check_total_risk(total_risk, new_risk, equity)
Risk-->>Simulator : pass/fail
Simulator-->>Strategy : OK or rejection reason
```

**Diagram sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:147-162](file://paper_trading/simulator.py#L147-L162)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [risk_manager.py:87-93](file://paper_trading/risk_manager.py#L87-L93)

## Detailed Component Analysis

### Daily Loss Monitoring: `check_daily_loss`
`check_daily_loss` protects the account from excessive drawdown within a UTC calendar day. It compares the current day’s mark-to-market P&L against a fixed baseline established at the start of the day.

Mathematical logic:
- Convert inputs to floats with robust type handling.
- Reject non-finite or invalid baseline values.
- Compute daily loss as the positive part of negative P&L.
- Compute daily loss percentage as `(daily_loss / baseline) * 100`.
- Allow the trade only if the loss percentage is strictly less than `max_daily_loss_pct`.

Integration with account state:
- The baseline is the total-equity value at the beginning of the UTC day, including available balances, reserved capital/margin, and unrealized P&L.
- If the date changes, the baseline is refreshed and persisted via the daily equity state mechanism.

```mermaid
flowchart TD
Start(["check_daily_loss entry"]) --> Parse["Parse daily_pnl and equity_baseline"]
Parse --> ValidInputs{"Finite and valid?"}
ValidInputs --> |No| Reject["Return False"]
ValidInputs --> |Yes| ComputeLoss["daily_loss = max(0, -pnl)"]
ComputeLoss --> ComputePct["loss_pct = daily_loss / baseline * 100"]
ComputePct --> Compare{"loss_pct < max_daily_loss_pct?"}
Compare --> |Yes| Allow["Return True"]
Compare --> |No| Deny["Return False"]
```

**Diagram sources**
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [simulator.py:147-162](file://paper_trading/simulator.py#L147-L162)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)

Practical example:
- Baseline equity: $10,000.
- Current equity: $9,700 due to unrealized losses.
- Daily P&L: -$300.
- Daily loss percentage: 3%.
- If `max_daily_loss_pct` is 2%, the check fails and no new positions are allowed until the daily loss recovers below the threshold.

Error handling:
- Invalid types, NaN, infinity, zero, or negative baselines cause the method to return False rather than raising exceptions.
- This defensive behavior prevents crashes during data corruption or unexpected market conditions.

Safety margins:
- Strict inequality (`<`) ensures that hitting the exact limit still blocks further risk-taking.
- Using mark-to-market equity ensures unrealized losses are included, preventing hidden drawdowns.

**Section sources**
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [simulator.py:147-162](file://paper_trading/simulator.py#L147-L162)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)

### Position Notional Validation: `check_position_notional`
`check_position_notional` prevents over-leveraged or oversized positions by validating that the position’s notional exposure does not exceed a configured percentage of total equity.

Mathematical logic:
- Convert notional and equity to floats with robust type handling.
- Require finite, positive values.
- Compute notional percentage as `(notional / equity) * 100`.
- Allow the position only if the percentage is less than or equal to `max_position_size_pct`.

Where it is applied:
- During initial position validation, using intended entry price and quantity.
- During execution, using actual fill price after slippage and fee adjustments.

```mermaid
flowchart TD
Entry(["check_position_notional entry"]) --> Parse["Parse notional and equity"]
Parse --> Valid{"Finite and positive?"}
Valid --> |No| Reject["Return False"]
Valid --> |Yes| ComputePct["notional_pct = notional / equity * 100"]
ComputePct --> Compare{"notional_pct <= max_position_size_pct?"}
Compare --> |Yes| Allow["Return True"]
Compare --> |No| Deny["Return False"]
```

**Diagram sources**
- [risk_manager.py:87-93](file://paper_trading/risk_manager.py#L87-L93)
- [simulator.py:340-351](file://paper_trading/simulator.py#L340-L351)
- [simulator.py:466-468](file://paper_trading/simulator.py#L466-L468)

Practical example:
- Total equity: $10,000.
- Intended position notional: $6,000.
- `max_position_size_pct`: 50%.
- Notional percentage: 60%.
- Check fails because 60% > 50%, preventing an overly large position.

Interaction with account state:
- Uses total equity from `get_account_equity_breakdown`, which includes available balances, reserved capital/margin, and unrealized P&L.
- Ensures that even if cash appears sufficient, the broader equity picture prevents dangerous concentration.

**Section sources**
- [risk_manager.py:87-93](file://paper_trading/risk_manager.py#L87-L93)
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)
- [simulator.py:340-351](file://paper_trading/simulator.py#L340-L351)
- [simulator.py:466-468](file://paper_trading/simulator.py#L466-L468)

### Leverage Validation: `validate_leverage`
`validate_leverage` enforces leverage constraints differently for spot and futures markets:
- Spot trading is treated as 1x leverage in execution; leverage values other than 1.0 are rejected during execution.
- Futures trading allows leverage but caps it at `max_leverage`.
- Any leverage below 1.0 or non-finite values is rejected.

Behavior summary:
- Input conversion with exception handling.
- Reject leverage less than 1.0 or non-finite.
- For futures, cap leverage at `max_leverage`.
- For spot, allow the requested leverage value here, but execution later enforces 1x.

```mermaid
flowchart TD
Entry(["validate_leverage entry"]) --> Parse["Parse leverage"]
Parse --> Valid{"Finite and >= 1.0?"}
Valid --> |No| Reject["Return 0.0"]
Valid --> |Yes| MarketCheck{"Market == FUTURES?"}
MarketCheck --> |Yes| Cap{"leverage > max_leverage?"}
Cap --> |Yes| ReturnCap["Return max_leverage"]
Cap --> |No| ReturnValue["Return leverage"]
MarketCheck --> |No| ReturnSpot["Return leverage"]
```

**Diagram sources**
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [simulator.py:222-226](file://paper_trading/simulator.py#L222-L226)
- [simulator.py:429-432](file://paper_trading/simulator.py#L429-L432)

Practical example:
- Requested leverage: 5x.
- `max_leverage`: 3x.
- Futures market: returned leverage is capped to 3x.
- Spot market: returned leverage is 5x in validation, but execution rejects non-1x leverage.

Safety considerations:
- Capping prevents extreme futures leverage.
- Execution-time enforcement ensures spot trading remains conservative.

**Section sources**
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [simulator.py:222-226](file://paper_trading/simulator.py#L222-L226)
- [simulator.py:429-432](file://paper_trading/simulator.py#L429-L432)

### Configuration Parameters
The following configuration parameters directly influence capital controls:

| Parameter | Default | Description | Impact on Trading Behavior |
|---|---:|---|---|
| `RISK_MAX_DAILY_LOSS_PCT` | 2.0 | Maximum daily equity drawdown percentage | Tighter values reduce new positions after losses; looser values allow more drawdown before halting activity |
| `RISK_MAX_POSITION_SIZE_PCT` | 50.0 | Maximum position notional as a percentage of total equity | Lower values prevent large single-position exposure; higher values allow larger positions |
| `RISK_MAX_LEVERAGE` | 3.0 | Maximum futures leverage | Lower values reduce futures risk; higher values increase potential gains and losses |
| `RISK_PER_TRADE_PCT` | 0.5 | Risk budget per trade used for position sizing | Smaller values reduce position sizes based on stop distance |
| `RISK_MAX_TOTAL_OPEN_PCT` | 3.0 | Maximum aggregate open risk as a percentage of equity | Limits total concurrent risk across all positions |
| `RISK_MAX_ASSET_EXPOSURE_PCT` | 30.0 | Maximum exposure to a single asset class or symbol group | Prevents concentration risk in one asset family |
| `MAX_SPOT_POSITIONS` | 5 | Maximum concurrent spot positions | Caps portfolio complexity in spot markets |
| `MAX_FUTURES_POSITIONS` | 5 | Maximum concurrent futures positions | Caps portfolio complexity in futures markets |

These values are loaded from environment variables and passed into the `RiskManager` and `Simulator`.

**Section sources**
- [config.py:59-67](file://config.py#L59-L67)
- [simulator.py:13-24](file://paper_trading/simulator.py#L13-L24)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)

### Mathematical Precision and Safety Margins
The capital-control logic uses several techniques to ensure numerical stability and safety:
- Finite-value checks prevent NaN, infinity, and invalid numbers from bypassing controls.
- Positive-value checks prevent division by zero or meaningless ratios.
- Strict inequality for daily loss (`<`) ensures that exactly hitting the limit still blocks additional risk.
- Tolerance-based comparisons are used where appropriate to handle floating-point rounding differences.
- Mark-to-market equity includes unrealized P&L, ensuring drawdowns are captured even without closed trades.
- Reserved capital and margin are accounted for in equity breakdowns, preventing double-counting or underestimation of risk.

Examples of precision safeguards:
- Daily loss calculation uses `max(0, -pnl)` to avoid negative loss percentages.
- Position sizing uses finite checks and positive denominators.
- Execution re-validates leverage and notional after slippage and fee adjustments.

**Section sources**
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [risk_manager.py:87-93](file://paper_trading/risk_manager.py#L87-L93)
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)
- [simulator.py:446-475](file://paper_trading/simulator.py#L446-L475)

### Error Handling for Invalid Inputs
Capital-control methods are designed to fail safely:
- Type conversion errors return False or safe defaults instead of raising exceptions.
- Non-finite or invalid values are rejected early.
- Zero or negative baselines/equity prevent meaningless calculations.
- Execution paths log warnings and reject signals when risk checks fail.

Common failure modes:
- Corrupted daily equity state raises a runtime error during startup to prevent unsafe operation.
- Invalid stop-loss or take-profit prices cause signal validation to fail.
- Insufficient margin or cash after pending-order reservations prevents order execution.

**Section sources**
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [risk_manager.py:87-93](file://paper_trading/risk_manager.py#L87-L93)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:496-501](file://paper_trading/simulator.py#L496-L501)

### Interaction with Account State Management
Capital controls interact closely with account state:
- `get_account_equity_breakdown` computes total equity from available balances, reserved capital/margin, and unrealized P&L.
- Daily equity baseline is set at the start of each UTC day and persisted for recovery.
- Position sizing uses market-specific equity (spot vs futures) to calculate risk budgets.
- Execution reserves funds before opening positions and validates against pending orders.

```mermaid
classDiagram
class RiskManager {
+float max_daily_loss_pct
+float max_position_size_pct
+float max_leverage
+check_daily_loss(daily_pnl, equity_baseline) bool
+check_position_notional(notional, equity) bool
+validate_leverage(market, leverage) float
}
class Simulator {
+float spot_balance
+float futures_balance
+dict spot_positions
+dict futures_positions
+get_account_equity_breakdown() dict
+get_daily_pnl() float
+get_daily_equity_baseline() float
+validate_new_position(signal, quantity_override) tuple
+execute_signal(signal, quantity_override) string
}
class DailyEquityState {
+load_daily_equity_state(path) dict
+save_daily_equity_state(day, equity, path) void
}
Simulator --> RiskManager : "uses"
Simulator --> DailyEquityState : "persists baseline"
```

**Diagram sources**
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [risk_manager.py:22-33](file://paper_trading/risk_manager.py#L22-L33)
- [risk_manager.py:65-77](file://paper_trading/risk_manager.py#L65-L77)
- [risk_manager.py:87-93](file://paper_trading/risk_manager.py#L87-L93)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)
- [simulator.py:147-162](file://paper_trading/simulator.py#L147-L162)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)

**Section sources**
- [simulator.py:78-139](file://paper_trading/simulator.py#L78-L139)
- [simulator.py:147-162](file://paper_trading/simulator.py#L147-L162)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)

## Dependency Analysis
Capital controls depend on configuration, daily equity state, and account state. The relationships are:

```mermaid
graph LR
Config["config.py"] --> RiskManager["paper_trading/risk_manager.py"]
Config --> Simulator["paper_trading/simulator.py"]
DailyState["core/daily_equity_state.py"] --> Simulator
Simulator --> RiskManager
```

**Diagram sources**
- [config.py:59-67](file://config.py#L59-L67)
- [simulator.py:13-31](file://paper_trading/simulator.py#L13-L31)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [daily_equity_state.py:14-30](file://core/daily_equity_state.py#L14-L30)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)

**Section sources**
- [config.py:59-67](file://config.py#L59-L67)
- [simulator.py:13-31](file://paper_trading/simulator.py#L13-L31)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [daily_equity_state.py:14-30](file://core/daily_equity_state.py#L14-L30)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)

## Performance Considerations
- Daily equity baseline computation is triggered once per UTC day and cached for subsequent calls.
- Equity breakdown sums finite values across positions, avoiding expensive operations on invalid data.
- Risk checks are lightweight boolean evaluations with minimal allocations.
- Execution serializes account mutations using an async lock to prevent race conditions.
- Slippage and fee recalculations occur only when necessary during sizing and execution.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- **Daily loss limit exceeded**: Review unrealized losses and recent trades; consider reducing position sizes or increasing `RISK_MAX_DAILY_LOSS_PCT` cautiously.
- **Maximum position size exceeded**: Reduce position quantity or adjust `RISK_MAX_POSITION_SIZE_PCT`; verify that total equity reflects current market conditions.
- **Invalid leverage**: Ensure futures leverage is within `RISK_MAX_LEVERAGE`; spot orders must use 1x leverage during execution.
- **Insufficient margin or cash**: Check pending orders and reserved capital; reduce concurrent positions or increase available balance.
- **Corrupted daily equity state**: Startup will raise an error if the persisted baseline is malformed; inspect `data/daily_equity_state.json` and restore a valid state.

Operational tips:
- Monitor logs for rejection reasons during signal validation and execution.
- Use account equity breakdown to understand why equity is lower than expected.
- Validate configuration values before deployment to ensure they align with risk tolerance.

**Section sources**
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:496-501](file://paper_trading/simulator.py#L496-L501)
- [daily_equity_state.py:17-30](file://core/daily_equity_state.py#L17-L30)

## Conclusion
The capital-control system enforces disciplined trading behavior through daily loss monitoring, position notional limits, leverage capping, and comprehensive account-state integration. By combining robust mathematical checks, defensive error handling, and persistent daily baselines, the system protects accounts from excessive drawdowns and over-leveraged positions. Configuration parameters provide flexibility while maintaining safety, making the controls suitable for both conservative and more aggressive trading strategies when tuned appropriately.

[No sources needed since this section summarizes without analyzing specific files]