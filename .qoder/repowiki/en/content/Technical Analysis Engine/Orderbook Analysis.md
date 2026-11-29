# Orderbook Analysis

<cite>
**Referenced Files in This Document**
- [orderbook_analyzer.py](file://market/orderbook_analyzer.py)
- [analytics.py](file://market/analytics.py)
- [market_cache.py](file://market/market_cache.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [MarketBreadthPanel.tsx](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx)
- [fee_calculator.py](file://paper_trading/fee_calculator.py)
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
This document explains the orderbook analysis system and how it fits into the broader market data pipeline. The current implementation provides:

- A deterministic orderbook imbalance calculation from top-of-book depth.
- A normalized bid-ask spread metric derived from the best bid and ask.
- Exposure of these metrics through backend snapshots, API schemas, and a desktop breadth panel.
- Clear boundaries between live orderbook-derived signals and ticker-based breadth analytics.

The system is intentionally lightweight for real-time use. It does not yet implement full support/resistance detection, large-order detection, or institutional activity inference; those are described as extension points with practical guidance.

## Project Structure
The orderbook-related logic spans several layers:

| Layer | Responsibility | Relevant Files |
|---|---|---|
| Market analytics | Core math utilities and deterministic indicators | [analytics.py](file://market/analytics.py) |
| Orderbook analyzer | Imbalance and spread calculations | [orderbook_analyzer.py](file://market/orderbook_analyzer.py) |
| Market cache | Ticker snapshot storage and default fields | [market_cache.py](file://market/market_cache.py) |
| Backend bridge | Aggregation, freshness, and exposure of metrics | [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py) |
| API schema | Typed response model including orderbook fields | [schemas.py](file://src_tauri/backend/api/routes/schemas.py) |
| Desktop UI | Breadth panel displaying average spread and imbalance | [MarketBreadthPanel.tsx](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx) |
| Execution simulation | Spread and slippage assumptions for paper trading | [fee_calculator.py](file://paper_trading/fee_calculator.py) |

```mermaid
graph TB
Analyzer["OrderBookAnalyzer<br/>Imbalance & Spread"] --> Bridge["OrchestratorBridge<br/>Snapshots & Freshness"]
Cache["MarketCache<br/>Ticker Storage"] --> Bridge
Bridge --> Schema["API Schemas<br/>MarketSnapshotResponse"]
Bridge --> UI["MarketBreadthPanel<br/>Desktop Breadth View"]
Bridge --> FeeCalc["FeeCalculator<br/>Spread & Slippage Assumptions"]
```

**Diagram sources**
- [orderbook_analyzer.py:9-32](file://market/orderbook_analyzer.py#L9-L32)
- [orchestrator_bridge.py:80-140](file://src_tauri/backend/bridge/orchestrator_bridge.py#L80-L140)
- [market_cache.py:100-137](file://market/market_cache.py#L100-L137)
- [schemas.py:90-105](file://src_tauri/backend/api/routes/schemas.py#L90-L105)
- [MarketBreadthPanel.tsx:90-103](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L90-L103)
- [fee_calculator.py:60-81](file://paper_trading/fee_calculator.py#L60-L81)

**Section sources**
- [orderbook_analyzer.py:1-32](file://market/orderbook_analyzer.py#L1-L32)
- [orchestrator_bridge.py:80-140](file://src_tauri/backend/bridge/orchestrator_bridge.py#L80-L140)
- [market_cache.py:100-137](file://market/market_cache.py#L100-L137)
- [schemas.py:90-105](file://src_tauri/backend/api/routes/schemas.py#L90-L105)
- [MarketBreadthPanel.tsx:90-103](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L90-L103)
- [fee_calculator.py:60-81](file://paper_trading/fee_calculator.py#L60-L81)

## Core Components
The core orderbook component is `OrderBookAnalyzer`. It exposes two static methods:

- **Imbalance**: Computes a normalized difference between the total volume of the top N bid levels and the top N ask levels.
- **Spread**: Computes a normalized spread using the best bid and best ask.

These methods operate on a simple depth structure containing lists of price-level entries. They do not require external state, making them suitable for high-frequency processing.

Key behaviors:

- Imbalance returns zero when there is no meaningful total depth.
- Spread returns `None` when bids or asks are missing or malformed.
- Both functions perform defensive type conversion and error handling to avoid crashes during live data ingestion.

**Section sources**
- [orderbook_analyzer.py:9-32](file://market/orderbook_analyzer.py#L9-L32)

## Architecture Overview
The orderbook metrics flow from raw depth into backend snapshots and then into the frontend breadth view.

```mermaid
sequenceDiagram
participant Depth as "Orderbook Depth"
participant Analyzer as "OrderBookAnalyzer"
participant Bridge as "OrchestratorBridge"
participant Schema as "MarketSnapshotResponse"
participant UI as "MarketBreadthPanel"
Depth->>Analyzer : depth snapshot
Analyzer-->>Bridge : imbalance, spread
Bridge->>Schema : populate snapshot fields
Schema-->>UI : avg_spread_bps, avg_orderbook_imbalance
UI->>UI : display breadth metrics
```

**Diagram sources**
- [orderbook_analyzer.py:11-30](file://market/orderbook_analyzer.py#L11-L30)
- [orchestrator_bridge.py:80-140](file://src_tauri/backend/bridge/orchestrator_bridge.py#L80-L140)
- [schemas.py:90-105](file://src_tauri/backend/api/routes/schemas.py#L90-L105)
- [MarketBreadthPanel.tsx:98-103](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L98-L103)

## Detailed Component Analysis

### Orderbook Imbalance Calculation
The imbalance function:

1. Takes the top N bid and ask levels.
2. Sums their volumes.
3. Normalizes the difference by total depth.
4. Returns zero when total depth is zero.

This produces a value in the range [-1, 1], where positive values indicate buy-side pressure and negative values indicate sell-side pressure.

```mermaid
flowchart TD
Start(["Depth Snapshot"]) --> Slice["Slice Top N Bids and Asks"]
Slice --> SumVolumes["Sum Bid Volume and Ask Volume"]
SumVolumes --> TotalCheck{"Total Depth > 0?"}
TotalCheck --> |No| Zero["Return 0.0"]
TotalCheck --> |Yes| Normalize["Compute (BidVolume - AskVolume) / Total"]
Normalize --> End(["Imbalance Value"])
```

**Diagram sources**
- [orderbook_analyzer.py:11-19](file://market/orderbook_analyzer.py#L11-L19)

Practical interpretation:

- Values near +1 suggest strong immediate buy-side liquidity.
- Values near -1 suggest strong immediate sell-side liquidity.
- Values near 0 suggest balanced depth at the sampled levels.

Limitations:

- Only uses the top N levels, so deeper liquidity is ignored.
- Does not account for price distance beyond the top levels.
- Does not distinguish between resting orders and spoofing without additional context.

**Section sources**
- [orderbook_analyzer.py:11-19](file://market/orderbook_analyzer.py#L11-L19)

### Bid-Ask Spread Analysis
The spread function:

1. Reads the best bid and best ask.
2. Validates that both exist.
3. Computes a normalized spread relative to the ask price.
4. Returns `None` if inputs are invalid.

This metric is useful for measuring short-term liquidity conditions and execution cost risk.

```mermaid
flowchart TD
Start(["Depth Snapshot"]) --> CheckLevels{"Bids and Asks Present?"}
CheckLevels --> |No| None["Return None"]
CheckLevels --> |Yes| ReadPrices["Read Best Bid and Best Ask"]
ReadPrices --> Validate{"Ask > 0 and Valid Numbers?"}
Validate --> |No| None
Validate --> |Yes| Compute["Compute (Ask - Bid) / Ask"]
Compute --> End(["Normalized Spread"])
```

**Diagram sources**
- [orderbook_analyzer.py:22-32](file://market/orderbook_analyzer.py#L22-L32)

Integration notes:

- The backend snapshot model includes a `bid_ask_spread` field.
- The breadth panel currently displays an average spread in basis points, but the bridge’s breadth aggregation sets this to unavailable unless live orderbook depth samples are provided.
- Paper trading uses fixed spread assumptions for realistic fill modeling.

**Section sources**
- [orderbook_analyzer.py:22-32](file://market/orderbook_analyzer.py#L22-L32)
- [schemas.py:90-105](file://src_tauri/backend/api/routes/schemas.py#L90-L105)
- [orchestrator_bridge.py:990-992](file://src_tauri/backend/bridge/orchestrator_bridge.py#L990-L992)
- [MarketBreadthPanel.tsx:101-102](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L101-L102)
- [fee_calculator.py:60-81](file://paper_trading/fee_calculator.py#L60-L81)

### Large Order Detection Algorithms
The current codebase does not include a dedicated large-order detection algorithm. However, the following components provide related building blocks:

- Aggregate trade sampling is used to estimate aggressor flow.
- Paper trading models slippage based on notional size relative to 24-hour volume.
- Orderbook imbalance can be extended to detect unusually large resting orders at key price levels.

Recommended extension approach:

1. Define a threshold based on recent average level size or a percentage of 24-hour volume.
2. Scan top N levels for orders exceeding the threshold.
3. Classify detected orders as potential institutional or whale activity.
4. Combine imbalance direction with large-order presence to strengthen signals.

```mermaid
flowchart TD
Start(["Top N Levels"]) --> EstimateBaseline["Estimate Average Level Size"]
EstimateBaseline --> Threshold["Set Large-Order Threshold"]
Threshold --> Scan["Scan Levels for Oversized Orders"]
Scan --> Direction{"Buy Side or Sell Side?"}
Direction --> |Buy| Bullish["Potential Support Pressure"]
Direction --> |Sell| Bearish["Potential Resistance Pressure"]
Bullish --> Signal["Combine With Imbalance"]
Bearish --> Signal
Signal --> Output["Large-Order Signal"]
```

[No sources needed since this diagram shows conceptual workflow, not actual code structure]

### Interpretation of Orderflow Data
The backend aggregates aggregate trades to estimate buy and sell pressure over a recent sample window. This is exposed through volume statistics rather than direct orderbook depth.

Key characteristics:

- Uses the last 500 aggregate trades.
- Separates buyer-initiated and seller-initiated volume.
- Reports freshness and sample scope.

Interpretation guidance:

- Rising buy volume with improving imbalance suggests short-term bullish pressure.
- Rising sell volume with worsening imbalance suggests short-term bearish pressure.
- Divergence between trade flow and orderbook imbalance may indicate passive liquidity changes or spoofing.

**Section sources**
- [orchestrator_bridge.py:997-1054](file://src_tauri/backend/bridge/orchestrator_bridge.py#L997-L1054)

### Practical Orderbook-Based Trading Strategies
The current system provides foundational metrics. Below are practical strategies that can be built on top of them.

#### Imbalance Reversion Strategy
- Entry: Enter when imbalance crosses a threshold toward balance after extreme imbalance.
- Exit: Close when imbalance reverts or a time stop triggers.
- Risk: Use spread and volatility to size positions.

#### Liquidity Grab Strategy
- Entry: Enter when price sweeps a large resting order and imbalance flips.
- Exit: Target mean-reverting move back into the liquidity pool.
- Risk: Avoid low-liquidity periods with wide spreads.

#### Spread-Wide Breakout Filter
- Entry: Only allow breakouts when spread narrows below a threshold.
- Exit: Trail stops or use volatility-based exits.
- Risk: Avoid false breakouts during illiquid sessions.

#### Institutional Footprint Strategy
- Entry: Detect large resting orders followed by aggressive trades in the same direction.
- Exit: Exit when large orders disappear or aggression reverses.
- Risk: High latency sensitivity; requires fast data and execution.

[No sources needed since this section provides general guidance]

### Latency Considerations
High-frequency orderbook data requires careful attention to latency:

- Prefer small, focused depth windows for imbalance and spread.
- Avoid heavy computation per tick; batch or throttle where possible.
- Use deterministic functions like `OrderBookAnalyzer` to minimize overhead.
- Monitor data freshness and staleness in the backend.
- Separate analysis from execution to reduce coupling.

The bridge already adds freshness metadata to snapshots, which helps downstream consumers decide whether to trust a signal.

**Section sources**
- [orchestrator_bridge.py:92-107](file://src_tauri/backend/bridge/orchestrator_bridge.py#L92-L107)

### Data Preprocessing Techniques
Before computing orderbook metrics, consider:

- Removing zero-price or zero-volume levels.
- Capping maximum depth to prevent memory spikes.
- Normalizing prices and volumes consistently.
- Handling missing or malformed exchange messages gracefully.
- Aligning timestamps across depth, trades, and ticker data.

The existing analyzer already performs basic validation and safe fallbacks.

**Section sources**
- [orderbook_analyzer.py:11-32](file://market/orderbook_analyzer.py#L11-L32)

## Dependency Analysis
The orderbook analysis depends on clean input depth data and integrates with the backend snapshot pipeline.

```mermaid
graph LR
Depth["Raw Depth"] --> Analyzer["OrderBookAnalyzer"]
Analyzer --> Bridge["OrchestratorBridge"]
Bridge --> Cache["MarketCache"]
Bridge --> Schema["MarketSnapshotResponse"]
Schema --> UI["MarketBreadthPanel"]
```

**Diagram sources**
- [orderbook_analyzer.py:9-32](file://market/orderbook_analyzer.py#L9-L32)
- [orchestrator_bridge.py:80-140](file://src_tauri/backend/bridge/orchestrator_bridge.py#L80-L140)
- [market_cache.py:100-137](file://market/market_cache.py#L100-L137)
- [schemas.py:90-105](file://src_tauri/backend/api/routes/schemas.py#L90-L105)
- [MarketBreadthPanel.tsx:90-103](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L90-L103)

**Section sources**
- [orderbook_analyzer.py:9-32](file://market/orderbook_analyzer.py#L9-L32)
- [orchestrator_bridge.py:80-140](file://src_tauri/backend/bridge/orchestrator_bridge.py#L80-L140)
- [market_cache.py:100-137](file://market/market_cache.py#L100-L137)
- [schemas.py:90-105](file://src_tauri/backend/api/routes/schemas.py#L90-L105)
- [MarketBreadthPanel.tsx:90-103](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L90-L103)

## Performance Considerations
- Keep imbalance and spread calculations O(N) over the top N levels.
- Avoid recomputing unnecessary metrics on every tick.
- Use bounded depth slices to control memory usage.
- Leverage the bridge’s caching and freshness checks for non-critical analytics.
- For higher-frequency needs, consider moving heavy computations to optimized languages or vectorized libraries.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

| Issue | Symptom | Resolution |
|---|---|---|
| Missing depth data | Imbalance or spread is unavailable | Verify exchange WebSocket or REST depth feed is active. |
| Malformed depth | Functions return `None` or zero | Add preprocessing to filter invalid price/volume entries. |
| Stale breadth metrics | UI shows unavailable spread or imbalance | Confirm live orderbook sample path is enabled in the bridge. |
| Wide spreads | Poor fills or slippage | Use spread filters and adjust position sizing. |
| No large-order signals | Institutional patterns not detected | Implement threshold-based large-order scanning. |

Relevant implementation details:

- The analyzer returns safe defaults instead of raising exceptions.
- The bridge marks data freshness explicitly.
- The breadth panel reports unavailable status when live orderbook samples are not present.
- Paper trading assumes fixed spread and slippage for simulation realism.

**Section sources**
- [orderbook_analyzer.py:11-32](file://market/orderbook_analyzer.py#L11-L32)
- [orchestrator_bridge.py:92-107](file://src_tauri/backend/bridge/orchestrator_bridge.py#L92-L107)
- [orchestrator_bridge.py:990-992](file://src_tauri/backend/bridge/orchestrator_bridge.py#L990-L992)
- [MarketBreadthPanel.tsx:101-103](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L101-L103)
- [fee_calculator.py:60-81](file://paper_trading/fee_calculator.py#L60-L81)

## Conclusion
The orderbook analysis system currently provides robust, deterministic building blocks for imbalance and spread analysis. These metrics integrate cleanly into the backend snapshot pipeline and are visible in the desktop breadth panel. To evolve toward full microstructure analysis, the system should add:

- Support/resistance detection from clustered liquidity.
- Large-order detection with adaptive thresholds.
- Institutional footprint identification combining orderbook and trade flow.
- Real-time integration with execution systems while preserving latency safety.

Until those extensions are implemented, traders should treat imbalance and spread as early-stage signals and combine them with volatility, regime, and volume context before acting.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### API Fields Related to Orderbook Metrics
| Field | Type | Meaning |
|---|---:|---|
| `bid_ask_spread` | float or null | Normalized spread from best bid and ask |
| `orderbook_imbalance` | float or null | Normalized imbalance from top N depth levels |
| `avg_spread_bps` | float or null | Average spread in basis points across sampled symbols |
| `avg_orderbook_imbalance` | float or null | Average imbalance across sampled symbols |
| `spread_status` | string | Status of spread availability |
| `orderbook_status` | string | Status of orderbook availability |

**Section sources**
- [schemas.py:90-105](file://src_tauri/backend/api/routes/schemas.py#L90-L105)
- [orchestrator_bridge.py:990-992](file://src_tauri/backend/bridge/orchestrator_bridge.py#L990-L992)
- [MarketBreadthPanel.tsx:22-25](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L22-L25)