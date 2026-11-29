# Position Limits & Count Controls

<cite>
**Referenced Files in This Document**
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [simulator.py](file://paper_trading/simulator.py)
- [adaptive_risk.py](file://risk/adaptive_risk.py)
- [config.py](file://config.py)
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
This document explains how the risk management system enforces position count and exposure limits in the paper trading simulator. It focuses on:
- `check_position_limit`, which prevents exceeding maximum open positions per market type (spot vs futures).
- `check_symbol_exposure`, which enforces single-position-per-symbol constraints for active or closing positions.
- The configuration parameters `max_spot_positions` and `max_futures_positions`, their defaults, and how they interact with the adaptive risk engine and the simulator’s order validation pipeline.
- Practical enforcement scenarios, edge cases involving mixed position states, performance considerations for large portfolios, and best practices for configuring limits according to trading strategy requirements.

## Project Structure
The relevant implementation is split across four main files:
- `paper_trading/risk_manager.py`: Core risk checks, including position count and symbol exposure.
- `paper_trading/simulator.py`: Order validation pipeline that applies position limits before opening positions.
- `risk/adaptive_risk.py`: Adaptive risk engine that can reduce effective position limits based on portfolio conditions.
- `config.py`: Central environment-driven configuration, including default maximum position counts.
- `tests/test_paper_trading_phase5.py`: Tests validating position limit behavior.

```mermaid
graph TB
Config["config.py<br/>MAX_SPOT_POSITIONS, MAX_FUTURES_POSITIONS"] --> Simulator["paper_trading/simulator.py<br/>Simulator.validate_new_position"]
Config --> RiskManager["paper_trading/risk_manager.py<br/>RiskManager.__init__"]
Config --> AdaptiveRisk["risk/adaptive_risk.py<br/>AdaptiveRiskEngine"]
RiskManager --> Simulator
AdaptiveRisk --> Simulator
Simulator --> RiskManager
```

**Diagram sources**
- [config.py:66-67](file://config.py#L66-L67)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)

**Section sources**
- [config.py:59-67](file://config.py#L59-L67)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)

## Core Components
The position-limiting logic centers on two methods in `RiskManager`:
- `check_position_limit(positions, max_positions)`: Counts positions with status `OPEN` or `CLOSING` and ensures the count is strictly less than the configured maximum for the target market.
- `check_symbol_exposure(positions, symbol, max_per_symbol=1)`: Counts existing active or closing positions for a specific symbol and ensures no more than the allowed number exist.

These checks are invoked by the simulator during new position validation, where it merges current positions with pending open orders so that both filled and reserved slots are respected.

**Section sources**
- [risk_manager.py:35-44](file://paper_trading/risk_manager.py#L35-L44)
- [simulator.py:283-306](file://paper_trading/simulator.py#L283-L306)

## Architecture Overview
The end-to-end flow for enforcing position limits is:
1. A signal arrives at the simulator.
2. The simulator validates basic inputs and determines the market (SPOT or FUTURES).
3. It builds an `occupied` view combining:
   - Existing positions for that market.
   - Pending open orders for that market.
4. If the adaptive risk engine is enabled, it evaluates whether new entries are allowed and computes effective maximum position counts.
5. Otherwise, it uses the static `max_spot_positions` or `max_futures_positions` from `RiskManager`.
6. It calls `check_position_limit` and `check_symbol_exposure`.
7. If either check fails, the signal is rejected with a descriptive reason.

```mermaid
sequenceDiagram
participant Caller as "Strategy / Caller"
participant Simulator as "Simulator.validate_new_position"
participant Adaptive as "AdaptiveRiskEngine"
participant RM as "RiskManager"
Caller->>Simulator : "signal(market, symbol, direction, entry, stop_loss)"
Simulator->>Simulator : "build occupied = positions + pending orders"
alt "Adaptive risk enabled"
Simulator->>Adaptive : "can_open_position(market, open_count)"
Adaptive-->>Simulator : "allowed, effective_max_*_positions"
else "Static limits"
Simulator->>Simulator : "use RiskManager.max_spot/futures_positions"
end
Simulator->>RM : "check_position_limit(occupied, max_positions)"
RM-->>Simulator : "True/False"
Simulator->>RM : "check_symbol_exposure(occupied, symbol)"
RM-->>Simulator : "True/False"
alt "Both checks pass"
Simulator-->>Caller : "OK"
else "Limit exceeded"
Simulator-->>Caller : "Rejected with reason"
end
```

**Diagram sources**
- [simulator.py:260-306](file://paper_trading/simulator.py#L260-L306)
- [risk_manager.py:35-44](file://paper_trading/risk_manager.py#L35-L44)
- [adaptive_risk.py:185-191](file://risk/adaptive_risk.py#L185-L191)

## Detailed Component Analysis

### RiskManager: Position Count and Symbol Exposure
`RiskManager.check_position_limit` counts positions whose status is `OPEN` or `CLOSING`. It returns `True` only if that count is strictly less than `max_positions`. This means:
- A position with status `CLOSED`, `CANCELLED`, or any other non-active state does not consume a slot.
- A position transitioning through `CLOSING` still consumes a slot until fully closed.

`RiskManager.check_symbol_exposure` performs the same status filtering but restricts the count to positions matching the requested symbol. With the default `max_per_symbol=1`, this enforces one active or closing position per symbol per market.

```mermaid
flowchart TD
Start(["Function Entry"]) --> Filter["Filter positions with status OPEN or CLOSING"]
Filter --> Count{"Count matches criteria?"}
Count --> |Position limit| CheckLimit["Compare count < max_positions"]
Count --> |Symbol exposure| CheckSymbol["Compare symbol count < max_per_symbol"]
CheckLimit --> ReturnLimit["Return True if under limit"]
CheckSymbol --> ReturnSymbol["Return True if under symbol limit"]
```

**Diagram sources**
- [risk_manager.py:35-44](file://paper_trading/risk_manager.py#L35-L44)

**Section sources**
- [risk_manager.py:35-44](file://paper_trading/risk_manager.py#L35-L44)

### Simulator: Integration with Order Validation
The simulator composes the position-limit checks into its order validation pipeline:
- It selects the correct position dictionary based on market (`spot_positions` vs `futures_positions`).
- It merges pending open orders into the occupancy view so that reserved slots are counted.
- When the adaptive risk engine is present, it queries effective maximum position counts; otherwise, it falls back to the static values from `RiskManager`.
- It rejects signals when position limits or symbol exposure limits are violated.

```mermaid
flowchart TD
Signal["New signal"] --> ValidateInputs["Validate market, direction, prices"]
ValidateInputs --> BuildOccupied["Build occupied = positions + pending orders"]
BuildOccupied --> AdaptiveCheck{"Adaptive risk enabled?"}
AdaptiveCheck --> |Yes| EffectiveLimits["Get effective_max_spot/futures_positions"]
AdaptiveCheck --> |No| StaticLimits["Use RiskManager.max_spot/futures_positions"]
EffectiveLimits --> ApplyLimits["Apply check_position_limit and check_symbol_exposure"]
StaticLimits --> ApplyLimits
ApplyLimits --> Decision{"Checks passed?"}
Decision --> |Yes| Continue["Continue sizing and execution"]
Decision --> |No| Reject["Reject signal with reason"]
```

**Diagram sources**
- [simulator.py:260-306](file://paper_trading/simulator.py#L260-L306)

**Section sources**
- [simulator.py:260-306](file://paper_trading/simulator.py#L260-L306)

### AdaptiveRiskEngine: Dynamic Reduction of Position Limits
The adaptive risk engine stores admin-configured maximums and maintains effective limits that can be reduced but never increased beyond those admin caps. Its properties expose:
- `effective_max_spot_positions`
- `effective_max_futures_positions`

When the simulator has an adaptive risk engine, it uses these effective values instead of the static configuration. This allows the system to tighten position counts during elevated volatility, drawdown, correlation concentration, funding pressure, or other adverse conditions.

```mermaid
classDiagram
class AdaptiveRiskEngine {
+effective_max_spot_positions int
+effective_max_futures_positions int
+assess_risk(...)
+can_open_position(...)
}
class RiskManager {
+max_spot_positions int
+max_futures_positions int
+check_position_limit(positions, max_positions) bool
+check_symbol_exposure(positions, symbol, max_per_symbol) bool
}
class Simulator {
+validate_new_position(signal, quantity_override) tuple
+adaptive_risk AdaptiveRiskEngine
+risk_manager RiskManager
}
Simulator --> AdaptiveRiskEngine : "uses effective limits"
Simulator --> RiskManager : "uses static limits and checks"
```

**Diagram sources**
- [adaptive_risk.py:185-191](file://risk/adaptive_risk.py#L185-L191)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [simulator.py:291-306](file://paper_trading/simulator.py#L291-L306)

**Section sources**
- [adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)
- [adaptive_risk.py:185-191](file://risk/adaptive_risk.py#L185-L191)
- [simulator.py:291-306](file://paper_trading/simulator.py#L291-L306)

### Configuration Parameters: max_spot_positions and max_futures_positions
The central configuration defines:
- `MAX_SPOT_POSITIONS` with a default value of 5.
- `MAX_FUTURES_POSITIONS` with a default value of 5.

These values are loaded from environment variables and then used to construct:
- `RiskManager.max_spot_positions` and `RiskManager.max_futures_positions`.
- `AdaptiveRiskEngine` admin maximums, which may be reduced by adaptive actions.

```mermaid
flowchart TD
Env["Environment variables<br/>MAX_SPOT_POSITIONS, MAX_FUTURES_POSITIONS"] --> Config["config.py<br/>defaults: 5, 5"]
Config --> RMInit["RiskManager.__init__<br/>max_spot_positions, max_futures_positions"]
Config --> AdaptiveInit["AdaptiveRiskEngine.__init__<br/>admin_max_*_positions"]
RMInit --> SimulatorInit["Simulator.risk_manager"]
AdaptiveInit --> SimulatorAdaptive["Simulator.adaptive_risk"]
```

**Diagram sources**
- [config.py:66-67](file://config.py#L66-L67)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)

**Section sources**
- [config.py:66-67](file://config.py#L66-L67)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)

### Enforcement Scenarios and Edge Cases

#### Scenario 1: Spot Positions Under Limit
- Two spot positions have status `OPEN`.
- `max_spot_positions` is 5.
- `check_position_limit` counts 2 active/closing positions and returns `True`.
- The simulator allows the next spot position if symbol exposure also passes.

#### Scenario 2: Futures Positions At Limit
- Five futures positions have status `OPEN`.
- `max_futures_positions` is 5.
- `check_position_limit` counts 5 active/closing positions and returns `False`.
- The simulator rejects the sixth futures position with a “Max FUTURES positions reached” reason.

#### Scenario 3: Single-Position-Per-Symbol Constraint
- One position exists for `BTCUSDT` with status `OPEN`.
- A new signal targets `BTCUSDT`.
- `check_symbol_exposure` finds one matching active/closing position and returns `False` with default `max_per_symbol=1`.
- The simulator rejects the duplicate symbol exposure.

#### Scenario 4: Mixed Position States
- Some positions are `OPEN`, some are `CLOSING`, and some are `CLOSED`.
- Only `OPEN` and `CLOSING` positions count toward limits.
- `CLOSED` positions do not consume slots.
- This allows partial closes or exit transitions without immediately freeing a slot until the position is fully closed.

#### Scenario 5: Pending Orders Reserve Slots
- An open limit order remains in `open_orders` with status `OPEN`.
- The simulator merges pending orders into `occupied`.
- Both position count and symbol exposure checks consider pending orders, preventing overcommitment before fill.

**Section sources**
- [risk_manager.py:35-44](file://paper_trading/risk_manager.py#L35-L44)
- [simulator.py:283-306](file://paper_trading/simulator.py#L283-L306)
- [test_paper_trading_phase5.py:70-80](file://tests/test_paper_trading_phase5.py#L70-L80)
- [test_paper_trading_phase5.py:331-365](file://tests/test_paper_trading_phase5.py#L331-L365)
- [test_paper_trading_phase5.py:368-378](file://tests/test_paper_trading_phase5.py#L368-L378)

## Dependency Analysis
The position-limit subsystem depends on:
- Configuration for default maximums.
- `RiskManager` for core checks.
- `AdaptiveRiskEngine` for dynamic reduction of effective limits.
- `Simulator` for orchestration and integration with the broader order validation pipeline.

```mermaid
graph LR
Config["config.py"] --> RM["RiskManager"]
Config --> Adaptive["AdaptiveRiskEngine"]
RM --> Simulator["Simulator"]
Adaptive --> Simulator
Simulator --> RM
```

**Diagram sources**
- [config.py:66-67](file://config.py#L66-L67)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)

**Section sources**
- [config.py:66-67](file://config.py#L66-L67)
- [risk_manager.py:7-20](file://paper_trading/risk_manager.py#L7-L20)
- [adaptive_risk.py:130-156](file://risk/adaptive_risk.py#L130-L156)
- [simulator.py:64-73](file://paper_trading/simulator.py#L64-L73)

## Performance Considerations
For large position portfolios:
- `check_position_limit` iterates over all positions once and filters by status. Time complexity is O(n), where n is the number of positions in the provided dictionary.
- `check_symbol_exposure` also iterates over positions and filters by symbol and status. Time complexity is O(n).
- The simulator builds an `occupied` dictionary by merging positions and pending orders. This merge is O(p + o), where p is the number of positions and o is the number of pending orders.
- For very large portfolios, repeated scans can become costly if many signals arrive concurrently. Recommended optimizations include:
  - Maintaining incremental counters for active and closing positions per market.
  - Using a symbol-to-count index for faster symbol exposure checks.
  - Batching signal validations when possible.
  - Avoiding unnecessary recomputation when the portfolio state has not changed since the last validation.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common rejection reasons related to position limits:
- “Max SPOT positions reached”: The number of active or closing spot positions equals or exceeds `max_spot_positions`.
- “Max FUTURES positions reached”: The number of active or closing futures positions equals or exceeds `max_futures_positions`.
- “Position already open or pending for SYMBOL on MARKET”: There is already an active or closing position or pending order for the requested symbol in the target market.

Debugging steps:
1. Inspect the current positions for the market and confirm statuses.
2. Check pending open orders for the same market and symbol.
3. Verify whether the adaptive risk engine is reducing effective maximums.
4. Review logs for rejection reasons emitted by the simulator.
5. Adjust `MAX_SPOT_POSITIONS` or `MAX_FUTURES_POSITIONS` in environment configuration if strategy requirements demand higher capacity.

**Section sources**
- [simulator.py:303-306](file://paper_trading/simulator.py#L303-L306)
- [test_paper_trading_phase5.py:331-365](file://tests/test_paper_trading_phase5.py#L331-L365)

## Conclusion
The position-limit system combines simple, robust checks with flexible configuration and optional adaptive control:
- `check_position_limit` enforces market-specific maximums for active or closing positions.
- `check_symbol_exposure` enforces single-position-per-symbol constraints for active or closing positions.
- `max_spot_positions` and `max_futures_positions` default to 5 and are configurable via environment variables.
- The simulator integrates these checks into its order validation pipeline, considering both existing positions and pending orders.
- The adaptive risk engine can further reduce effective position limits under adverse conditions.
- For large portfolios, consider indexing and incremental counting to improve performance, and set limits based on strategy capacity, liquidity, risk budget, and operational constraints.

[No sources needed since this section summarizes without analyzing specific files]