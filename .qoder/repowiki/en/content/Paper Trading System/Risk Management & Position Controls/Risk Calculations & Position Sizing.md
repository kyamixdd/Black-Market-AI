# Risk Calculations & Position Sizing

<cite>
**Referenced Files in This Document**
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [simulator.py](file://paper_trading/simulator.py)
- [test_paper_trading_phase5.py](file://tests/test_paper_trading_phase5.py)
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
This document explains the risk calculation and position sizing logic used by the paper trading system. It focuses on:

- `calculate_position_size`: determining optimal position size from account balance, stop-loss distance, and a risk percentage.
- `check_total_risk`: aggregating current and new trade risk to keep total exposure within configured limits.
- `check_trade_risk`: validating that an individual trade’s risk does not exceed the maximum allowed percentage.
- The mathematical foundations behind these calculations, including percentage math, floating-point validation, and boundary conditions.
- How these methods integrate into the broader risk assessment workflow through the simulator and adaptive risk engine.

The goal is to make the implementation clear for both traders and engineers who need to understand how risk controls translate signals into executable positions.

## Project Structure
The risk and position sizing logic lives primarily in the paper trading layer, with additional adaptive risk controls feeding into it.

```mermaid
graph TB
Simulator["Simulator<br/>Signal execution and order sizing"] --> RiskManager["RiskManager<br/>Position sizing and risk checks"]
Simulator --> AdaptiveRiskEngine["AdaptiveRiskEngine<br/>Effective risk and leverage"]
RiskManager --> Tests["Tests<br/>Behavioral verification"]
```

**Diagram sources**
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [test_paper_trading_phase5.py:60-98](file://tests/test_paper_trading_phase5.py#L60-L98)

**Section sources**
- [risk_manager.py:1-124](file://paper_trading/risk_manager.py#L1-L124)
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)
- [test_paper_trading_phase5.py:60-98](file://tests/test_paper_trading_phase5.py#L60-L98)

## Core Components
The core risk components are:

| Component | Responsibility | Key Methods |
|---|---|---|
| `RiskManager` | Implements position sizing and risk limit checks | `calculate_position_size`, `check_total_risk`, `check_trade_risk`, `check_position_notional`, `check_asset_exposure` |
| `Simulator` | Executes signals, computes stop-based risk distance, applies sizing, and enforces portfolio-level constraints | `_calculate_order_quantity`, `validate_new_position` |
| `AdaptiveRiskEngine` | Adjusts effective risk per trade and leverage based on market conditions | `assess_risk`, `get_effective_risk_per_trade`, `get_effective_leverage` |

**Section sources**
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)

## Architecture Overview
The end-to-end flow from signal to position sizing and risk validation is:

```mermaid
sequenceDiagram
participant User as "Trading Signal"
participant Simulator as "Simulator"
participant RiskManager as "RiskManager"
participant Adaptive as "AdaptiveRiskEngine"
User->>Simulator : "entry, stop_loss, market, direction"
Simulator->>Simulator : "Compute risk_distance = abs(entry - stop_loss)"
Simulator->>Adaptive : "Get effective risk % and leverage"
Adaptive-->>Simulator : "Adjusted limits"
Simulator->>RiskManager : "calculate_position_size(sizing_base, risk_distance, effective_risk_pct)"
RiskManager-->>Simulator : "quantity"
Simulator->>RiskManager : "check_trade_risk(actual_risk, equity)"
RiskManager-->>Simulator : "boolean"
Simulator->>RiskManager : "check_total_risk(total_risk, new_risk, total_balance)"
RiskManager-->>Simulator : "boolean"
Simulator-->>User : "Approved or rejected"
```

**Diagram sources**
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [risk_manager.py:46-85](file://paper_trading/risk_manager.py#L46-L85)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)

## Detailed Component Analysis

### Position Sizing: `calculate_position_size`
`calculate_position_size` converts a dollar-denominated risk budget into a position quantity using the stop-loss distance.

#### Formula
The method implements:

position_size = (balance × risk_percentage) / risk_amount

Where:
- `balance` is the sizing base, typically market-equity for the relevant market.
- `risk_percentage` is the maximum allowed risk per trade, expressed as a percentage.
- `risk_amount` is the stop-loss distance in price units, i.e., `abs(entry - stop_loss)`.

#### Inputs and Validation
- `balance`: must be finite and positive.
- `risk_amount`: must be finite and strictly positive.
- `max_risk_pct`: optional; if omitted, defaults to the manager’s configured `max_risk_pct`.

If any input is invalid, the method returns zero rather than propagating bad data.

#### Output
- Returns a non-negative float representing the maximum allowable position quantity under the configured risk budget.

#### Example Scenarios
| Account Balance | Stop-Loss Distance | Risk Percentage | Resulting Position Size |
|---|---:|---:|---:|
| $500 | $100 | 0.5% | 0.025 |
| $10,000 | $200 | 1.0% | 0.5 |
| $1,000 | $50 | 0.2% | 0.04 |
| $500 | $100 | 0.0% | 0.0 |
| $500 | $0 | 0.5% | 0.0 |

These scenarios match the test expectations where a $500 balance, 0.5% risk, and $100 stop distance produce a size of 0.025.

```mermaid
flowchart TD
Start(["calculate_position_size"]) --> ValidateBalance["Validate balance is finite and > 0"]
ValidateBalance --> ValidateRiskAmount["Validate risk_amount is finite and > 0"]
ValidateRiskAmount --> SetPct["Use provided max_risk_pct or default"]
SetPct --> Compute["Compute (balance × risk_percentage) / risk_amount"]
Compute --> ReturnSize["Return position size"]
ValidateBalance --> Invalid["Return 0.0 on invalid inputs"]
ValidateRiskAmount --> Invalid
```

**Diagram sources**
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)

**Section sources**
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [test_paper_trading_phase5.py:89-93](file://tests/test_paper_trading_phase5.py#L89-L93)

### Total Risk Aggregation: `check_total_risk`
`check_total_risk` ensures that adding a new trade does not push total open risk beyond the configured maximum.

#### Logic
- Accepts `current_risk`, `new_risk`, and `total_balance`.
- Converts inputs to floats and validates finiteness and sign constraints.
- Computes `(current_risk + new_risk) / total_balance × 100`.
- Compares against `max_open_risk_pct`.

#### Boundary Conditions
- Negative risks are rejected.
- Non-positive total balance is rejected.
- Non-finite values cause rejection.
- The check is inclusive at the limit: equal to the threshold is allowed.

#### Example Scenarios
| Current Risk | New Risk | Total Balance | Limit | Outcome |
|---:|---:|---:|---:|---:|
| $10 | $5 | $500 | 3% | Allowed |
| $10 | $6 | $500 | 3% | Rejected |
| $0 | $15 | $500 | 3% | Allowed |
| -$1 | $10 | $500 | 3% | Rejected |
| $10 | $5 | $0 | 3% | Rejected |

**Section sources**
- [risk_manager.py:46-55](file://paper_trading/risk_manager.py#L46-L55)
- [test_paper_trading_phase5.py:82-87](file://tests/test_paper_trading_phase5.py#L82-L87)

### Individual Trade Risk Validation: `check_trade_risk`
`check_trade_risk` validates that a single trade’s risk amount does not exceed the maximum allowed percentage of equity.

#### Logic
- Accepts `risk_amount` and `equity`.
- Validates finiteness and signs.
- Computes `risk_amount / equity × 100`.
- Compares against `max_risk_pct`.

#### Boundary Conditions
- Zero risk is allowed because the comparison uses `>= 0`.
- Zero or negative equity is rejected.
- Non-finite values are rejected.

#### Relationship to Position Sizing
While `calculate_position_size` determines how many units to buy, `check_trade_risk` can be used to validate that the resulting dollar risk remains within the per-trade limit. In the simulator, this check appears during post-sizing validation before final approval.

**Section sources**
- [risk_manager.py:79-85](file://paper_trading/risk_manager.py#L79-L85)
- [simulator.py:456-463](file://paper_trading/simulator.py#L456-L463)

### Integration With the Simulator Workflow
The simulator orchestrates risk calculations around each incoming signal.

#### Key Steps
1. **Compute stop-loss distance**: `risk_distance = abs(entry - stop_loss)`.
2. **Determine effective risk percentage**: pulled from the adaptive risk engine when available; otherwise falls back to `RiskManager.max_risk_pct`.
3. **Select sizing base**: prefers market-specific equity; falls back to raw balance if needed.
4. **Calculate quantity**: calls `calculate_position_size`.
5. **Enforce additional constraints**:
   - Leverage validation.
   - Spot-only buy direction enforcement.
   - Notional and asset exposure limits.
   - Total open risk limit via `check_total_risk`.

```mermaid
flowchart TD
Signal["Incoming Signal"] --> Distance["Compute risk_distance"]
Distance --> EffectiveRisk["Resolve effective_risk_pct"]
EffectiveRisk --> SizingBase["Resolve sizing_base"]
SizingBase --> Quantity["Call calculate_position_size"]
Quantity --> Leverage["Validate leverage"]
Leverage --> MarketChecks["Market-specific checks"]
MarketChecks --> Notional["Check position notional"]
Notional --> Exposure["Check asset exposure"]
Exposure --> TotalRisk["check_total_risk"]
TotalRisk --> Decision{"All checks pass?"}
Decision --> |Yes| Approve["Approve position"]
Decision --> |No| Reject["Reject with reason"]
```

**Diagram sources**
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [risk_manager.py:46-93](file://paper_trading/risk_manager.py#L46-L93)

**Section sources**
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)

### Mathematical Foundations

#### Percentage Calculations
- Per-trade risk percentage: `risk_amount / equity × 100`.
- Total open risk percentage: `(current_risk + new_risk) / total_balance × 100`.
- Position sizing formula: `(balance × risk_percentage) / risk_amount`.

These formulas ensure that risk is expressed consistently as a percentage of account value, while position size translates that percentage into instrument units based on stop-loss distance.

#### Floating-Point Precision Handling
- All numeric inputs are converted to floats.
- `math.isfinite` is used extensively to reject `NaN`, `inf`, and `-inf`.
- Small tolerance comparisons appear in the simulator when capping Spot orders by affordability, using relative tolerances such as `1e-9` and absolute tolerances such as `1e-12`.

#### Boundary Condition Checks
- Positive-only constraints for balances, equities, and risk amounts.
- Zero-risk handling differs between methods:
  - `calculate_position_size` returns zero for zero or negative risk amounts.
  - `check_trade_risk` allows zero risk but still requires positive equity.
- Division-by-zero protection is enforced by rejecting non-positive denominators.

**Section sources**
- [risk_manager.py:22-93](file://paper_trading/risk_manager.py#L22-L93)
- [simulator.py:207-258](file://paper_trading/simulator.py#L207-L258)

### Examples of Position Sizing Scenarios

| Scenario | Balance | Entry | Stop-Loss | Risk Distance | Risk Percentage | Computed Size |
|---|---:|---:|---:|---:|---:|---:|
| Conservative long | $500 | $50,000 | $49,000 | $1,000 | 0.5% | 0.0025 |
| Moderate long | $10,000 | $50,000 | $48,000 | $2,000 | 1.0% | 0.5 |
| Tight stop | $1,000 | $100 | $99 | $1 | 0.2% | 0.2 |
| Wide stop | $1,000 | $100 | $80 | $20 | 0.2% | 0.01 |
| Zero risk budget | $500 | $50,000 | $49,000 | $1,000 | 0.0% | 0.0 |
| Invalid stop distance | $500 | $50,000 | $50,000 | $0 | 0.5% | 0.0 |

These examples illustrate how wider stop-loss distances reduce position size for the same risk budget, while tighter stops allow larger quantities under the same percentage risk.

**Section sources**
- [risk_manager.py:57-63](file://paper_trading/risk_manager.py#L57-L63)
- [test_paper_trading_phase5.py:89-93](file://tests/test_paper_trading_phase5.py#L89-L93)

### Relationship Between Risk Calculations and Position Sizing
- **Stop-loss distance** drives the conversion from dollar risk to unit quantity.
- **Risk percentage** caps how much of the account can be exposed to a single trade.
- **Total risk aggregation** prevents multiple trades from collectively exceeding the open-risk limit.
- **Individual trade validation** ensures no single trade violates the per-trade risk cap.
- **Adaptive risk** can reduce effective risk percentages and leverage, tightening sizing dynamically.

```mermaid
classDiagram
class RiskManager {
+float max_risk_pct
+float max_open_risk_pct
+calculate_position_size(balance, risk_amount, max_risk_pct) float
+check_total_risk(current_risk, new_risk, total_balance) bool
+check_trade_risk(risk_amount, equity) bool
+check_position_notional(notional, equity) bool
+check_asset_exposure(positions, symbol, new_notional, equity, other_positions) bool
}
class Simulator {
+_calculate_order_quantity(signal, balance) tuple
+validate_new_position(signal, quantity_override) tuple
+execute_signal(signal, quantity_override) string
}
class AdaptiveRiskEngine {
+effective_risk_per_trade float
+effective_leverage float
+assess_risk(...) RiskAssessment
}
Simulator --> RiskManager : "uses"
Simulator --> AdaptiveRiskEngine : "reads effective limits"
```

**Diagram sources**
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)

## Dependency Analysis
The risk subsystem has clear dependencies:

- `Simulator` depends on `RiskManager` for sizing and risk checks.
- `Simulator` optionally depends on `AdaptiveRiskEngine` for dynamic adjustments.
- Tests verify behavior across edge cases and integration points.

```mermaid
graph LR
TestPhase5["test_paper_trading_phase5.py"] --> RiskManager["paper_trading/risk_manager.py"]
TestPhase5 --> Simulator["paper_trading/simulator.py"]
Simulator --> RiskManager
Simulator --> AdaptiveRisk["risk/adaptive_risk.py"]
```

**Diagram sources**
- [test_paper_trading_phase5.py:60-98](file://tests/test_paper_trading_phase5.py#L60-L98)
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)

**Section sources**
- [test_paper_trading_phase5.py:60-98](file://tests/test_paper_trading_phase5.py#L60-L98)
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [risk_manager.py:7-124](file://paper_trading/risk_manager.py#L7-L124)
- [adaptive_risk.py:114-167](file://risk/adaptive_risk.py#L114-L167)

## Performance Considerations
- The position sizing calculation is O(1) and involves only basic arithmetic.
- Risk checks are also O(1), except for aggregate exposure checks that iterate over positions.
- The simulator includes a small iterative loop for Spot affordability capping, bounded to four iterations.
- Adaptive risk assessments may involve more complex computations, but they are separate from the fast path of position sizing.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Rejection Reasons
- **Invalid stop loss**: When entry equals stop-loss, risk distance is zero, causing zero quantity.
- **Zero or negative balance**: Prevents meaningful sizing.
- **Non-finite inputs**: NaN or infinity values are rejected early.
- **Total risk exceeded**: Adding the new trade would push total open risk above the configured limit.
- **Per-trade risk exceeded**: The calculated dollar risk exceeds the maximum allowed percentage of equity.
- **Notional or exposure limits**: Position size or asset concentration exceeds configured thresholds.

### Debugging Tips
- Verify that `entry` and `stop_loss` produce a positive `risk_distance`.
- Confirm that `balance` and `equity` are finite and positive.
- Check whether adaptive risk has reduced `effective_risk_pct` below expected levels.
- Inspect whether `check_total_risk` fails due to accumulated open risk.
- For Spot orders, confirm that affordability capping does not reduce quantity to zero after fees and slippage.

**Section sources**
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [risk_manager.py:46-93](file://paper_trading/risk_manager.py#L46-L93)

## Conclusion
The risk calculation and position sizing system is built around three core ideas:

1. **Stop-loss-driven sizing**: Position size is derived from the dollar risk budget divided by the stop-loss distance.
2. **Layered risk checks**: Individual trade risk, total open risk, notional limits, and asset exposure are all validated.
3. **Adaptive tightening**: The adaptive risk engine can reduce effective risk and leverage, making sizing more conservative under adverse conditions.

Together, these mechanisms provide a robust framework for controlling downside exposure while allowing flexible, mathematically grounded position sizing.

[No sources needed since this section summarizes without analyzing specific files]