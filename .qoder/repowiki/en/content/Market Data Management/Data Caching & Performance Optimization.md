# Data Caching & Performance Optimization

<cite>
**Referenced Files in This Document**
- [market_cache.py](file://market/market_cache.py)
- [candle_manager.py](file://market/candle_manager.py)
- [data_reliability.py](file://market/data_reliability.py)
- [runtime_settings_store.py](file://core/runtime_settings_store.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [test_market_data_reliability.py](file://tests/test_market_data_reliability.py)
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
This document explains the data caching and performance optimization system used by the application to serve frequently accessed market data efficiently. It focuses on:
- The in-memory market cache architecture for prices, volumes, changes, mark prices, funding rates, open interest, and timestamps.
- TTL-based caching behavior and freshness evaluation.
- Runtime settings persistence for dynamic configuration without service restarts.
- Memory management techniques including bounded series, pagination, and selective loading.
- Background refresh cycles, concurrent access patterns, and fallback behavior when cache misses occur.
- Monitoring indicators such as data freshness and collection status.

## Project Structure
The caching and performance features are primarily implemented under the `market` package, with runtime configuration persistence under `core`. The backend bridge exposes cache health to the desktop UI.

```mermaid
graph TB
subgraph "Market Layer"
MC["MarketCache<br/>In-memory ticker cache"]
CM["CandleManager<br/>Bounded candle series"]
DR["DataReliability<br/>TTLCache + Health states"]
end
subgraph "Runtime Configuration"
RS["RuntimeSettingsStore<br/>Atomic JSON persistence"]
end
subgraph "Backend Integration"
OB["OrchestratorBridge<br/>Exposes cache status"]
end
MC --> CM
MC --> DR
OB --> MC
RS -.-> OB
```

**Diagram sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_reliability.py:108-146](file://market/data_reliability.py#L108-L146)
- [runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)
- [orchestrator_bridge.py:53-53](file://src_tauri/backend/bridge/orchestrator_bridge.py#L53-L53)

**Section sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_reliability.py:108-146](file://market/data_reliability.py#L108-L146)
- [runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)
- [orchestrator_bridge.py:53-53](file://src_tauri/backend/bridge/orchestrator_bridge.py#L53-L53)

## Core Components
- MarketCache: Thread-safe in-memory store for latest ticker fields and metadata. Provides snapshot and bulk ticker views, top movers, and freshness reporting.
- CandleManager: Manages bounded OHLCV series per symbol and timeframe, supports historical collection, missing-candle detection, and aggregation helpers.
- TTLCache: LRU/TTL cache with configurable capacity and expiration; expired entries are evicted on read or write.
- RuntimeSettingsStore: Atomic JSON persistence for non-secret runtime settings with safe file writes and permission handling.
- OrchestratorBridge: Backend integration that exposes cache status to the frontend via API endpoints.

Key responsibilities:
- Fast reads from memory for real-time dashboards and analytics.
- Bounded memory usage through fixed-size series and LRU eviction.
- Freshness and staleness evaluation for monitoring and UI state.
- Safe, atomic updates to runtime configuration without restarts.

**Section sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_reliability.py:119-146](file://market/data_reliability.py#L119-L146)
- [runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)
- [orchestrator_bridge.py:53-53](file://src_tauri/backend/bridge/orchestrator_bridge.py#L53-L53)

## Architecture Overview
The system combines an in-memory ticker cache with a bounded candle series manager and a small TTL/LRU cache for short-lived computed values. Freshness is tracked per symbol and aggregated per market. The backend bridge exposes this information to the UI.

```mermaid
sequenceDiagram
participant FE as "Frontend"
participant API as "Backend API"
participant Bridge as "OrchestratorBridge"
participant Cache as "MarketCache"
participant CandleMgr as "CandleManager"
participant Reliability as "DataReliability"
FE->>API : GET /markets (or similar)
API->>Bridge : Request market status
Bridge->>Cache : get_data_status(market)
Cache->>Reliability : Evaluate freshness thresholds
Cache-->>Bridge : {state, age_seconds, data_source}
Bridge-->>API : Status payload
API-->>FE : Response with status and cached tickers
Note over Cache,CandleMgr : CandleManager maintains bounded OHLCV series<br/>and supports background historical collection.
```

**Diagram sources**
- [orchestrator_bridge.py:53-53](file://src_tauri/backend/bridge/orchestrator_bridge.py#L53-L53)
- [market_cache.py:140-157](file://market/market_cache.py#L140-L157)
- [candle_manager.py:209-285](file://market/candle_manager.py#L209-L285)
- [data_reliability.py:108-146](file://market/data_reliability.py#L108-L146)

## Detailed Component Analysis

### MarketCache: In-Memory Ticker Cache
MarketCache provides thread-safe access to the latest market data fields. It tracks update timestamps and source metadata, enabling freshness checks and diagnostics.

Key behaviors:
- Updates:
  - Price-only updates from book ticker streams.
  - Full ticker updates including volume and change percentage.
  - Mark price and optional funding rate updates.
  - Open interest updates.
- Reads:
  - Individual field getters.
  - Snapshot retrieval for a single symbol.
  - Bulk ticker listing for a market.
  - Top movers by absolute change.
- Freshness:
  - Aggregated per-market status using the oldest timestamp among symbols.
  - States include LIVE, DELAYED, STALE, UNAVAILABLE based on age thresholds.

Concurrency:
- All public methods use a reentrant lock to ensure consistency across readers and writers.

Memory characteristics:
- Uses nested dictionaries keyed by market and symbol.
- No explicit eviction policy; size grows with active symbols.

Freshness thresholds:
- Default stale threshold is configurable via method parameter.
- Delayed threshold is fixed at 30 seconds.

```mermaid
classDiagram
class MarketCache {
-RLock _lock
-dict _prices
-dict _volumes
-dict _changes
-dict _marks
-dict _funding
-dict _oi
-dict _updated_at
-dict _ticker_updated_at
-dict _sources
-CandleManager _candle_manager
+update_price(market, symbol, price) void
+update_book_ticker(market, symbol, price) void
+update_ticker(market, symbol, price, volume, change_pct, source) void
+update_mark(market, symbol, mark, funding) void
+update_oi(market, symbol, oi) void
+get_price(market, symbol) float?
+get_volume(market, symbol) float?
+get_change(market, symbol) float?
+get_mark(market, symbol) float?
+get_funding(market, symbol) float?
+get_oi(market, symbol) float?
+get_snapshot(market, symbol) dict?
+get_market_tickers(market) list[dict]
+get_data_status(market, stale_after_seconds) dict
+top_movers(market, n) list[tuple]
}
class CandleManager {
+add_candle(...) bool
+get_series(...) list
+collect_historical(...) int
+get_collection_status(...) dict
}
MarketCache --> CandleManager : "uses"
```

**Diagram sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)

**Section sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)

### CandleManager: Bounded Series and Historical Collection
CandleManager manages per-symbol, per-timeframe OHLCV series with a maximum length. It supports:
- Adding and updating candles with validation and deduplication.
- Detecting missing candles by time gaps.
- Retrieving series and derived arrays (close, volume, high, low).
- Background historical collection from exchange clients with error tracking and recovery logging.

Memory management:
- Fixed maximum series length prevents unbounded growth.
- Latest series slice is returned for efficient consumption.

Background refresh:
- Asynchronous collection populates the cache and records status, duration, and errors.
- Clock offset alignment improves timestamp accuracy.

```mermaid
flowchart TD
Start(["Historical Collection"]) --> SelectClient["Select Spot/Futures Client"]
SelectClient --> FetchKlines["Fetch Klines from Exchange"]
FetchKlines --> ValidateAndInsert{"Validate & Insert"}
ValidateAndInsert --> |Valid| AddOrUpdate["Add or Update Current Candle"]
ValidateAndInsert --> |Invalid| Skip["Skip Invalid Candle"]
AddOrUpdate --> TrackAdded["Track Added/Changed Count"]
Skip --> TrackAdded
TrackAdded --> ComputeAge["Compute Latest Candle Age"]
ComputeAge --> DetermineState{"Stale or Error?"}
DetermineState --> |Yes| RecordFailed["Record FAILED State"]
DetermineState --> |No| RecordSuccess["Record SUCCESS State"]
RecordFailed --> LogFailure["Log Suppressed Failure"]
RecordSuccess --> LogRecovery["Log Recovery"]
LogFailure --> End(["Return Added Count"])
LogRecovery --> End
```

**Diagram sources**
- [candle_manager.py:209-285](file://market/candle_manager.py#L209-L285)

**Section sources**
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)

### TTLCache: LRU/TTL Behavior
TTLCache implements a small cache with:
- Configurable maximum entries.
- Time-To-Live expiration measured against monotonic time.
- LRU ordering where recent accesses move items to the end.
- Eviction of the oldest entry when capacity is exceeded.

Use cases:
- Short-lived computed results or intermediate values.
- Avoiding repeated expensive computations within a short window.

```mermaid
classDiagram
class TTLCache {
+int max_entries
+float ttl_seconds
-OrderedDict _items
+get(key, now) Any?
+set(key, value, now) void
+__len__() int
}
```

**Diagram sources**
- [data_reliability.py:119-146](file://market/data_reliability.py#L119-L146)

**Section sources**
- [data_reliability.py:119-146](file://market/data_reliability.py#L119-L146)

### RuntimeSettingsStore: Atomic Configuration Persistence
RuntimeSettingsStore provides:
- Loading persisted settings from a JSON file.
- Validating structure (must be a dictionary).
- Atomic save using temporary files, fsync, and secure permissions.
- Robust error handling for I/O and JSON decoding issues.

Integration:
- Used to persist runtime parameters that can be updated dynamically without restarting services.

```mermaid
flowchart TD
LoadStart(["Load Settings"]) --> Exists{"File Exists?"}
Exists --> |No| ReturnEmpty["Return Empty Dict"]
Exists --> |Yes| ReadFile["Read JSON File"]
ReadFile --> ParseOK{"Parse OK?"}
ParseOK --> |No| RaiseError["Raise RuntimeError"]
ParseOK --> |Yes| ValidateType{"Is Dict?"}
ValidateType --> |No| RaiseTypeError["Raise RuntimeError"]
ValidateType --> |Yes| ReturnValue["Return Parsed Settings"]
SaveStart(["Save Settings"]) --> EnsureDir["Ensure Directory Exists"]
EnsureDir --> CreateTemp["Create Temp File"]
CreateTemp --> WriteJSON["Write JSON + fsync"]
WriteJSON --> ReplaceFile["Replace Target File Atomically"]
ReplaceFile --> SetPerms["Set Secure Permissions"]
SetPerms --> Cleanup["Cleanup Temp if Needed"]
Cleanup --> SaveEnd(["Done"])
```

**Diagram sources**
- [runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)

**Section sources**
- [runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)

### Backend Exposure: OrchestratorBridge
The backend bridge exposes cache status for each market, allowing the UI to reflect live/delayed/stale conditions.

```mermaid
sequenceDiagram
participant UI as "Desktop UI"
participant Bridge as "OrchestratorBridge"
participant Cache as "MarketCache"
UI->>Bridge : Query market status
loop For each market
Bridge->>Cache : get_data_status(market)
Cache-->>Bridge : Status dict
end
Bridge-->>UI : Aggregated statuses
```

**Diagram sources**
- [orchestrator_bridge.py:53-53](file://src_tauri/backend/bridge/orchestrator_bridge.py#L53-L53)
- [market_cache.py:140-157](file://market/market_cache.py#L140-L157)

**Section sources**
- [orchestrator_bridge.py:53-53](file://src_tauri/backend/bridge/orchestrator_bridge.py#L53-L53)
- [market_cache.py:140-157](file://market/market_cache.py#L140-L157)

## Dependency Analysis
The following diagram shows how components depend on each other:

```mermaid
graph LR
MC["MarketCache"] --> CM["CandleManager"]
MC --> DR["DataReliability"]
OB["OrchestratorBridge"] --> MC
RS["RuntimeSettingsStore"] -.-> OB
```

- MarketCache depends on CandleManager for series operations and on DataReliability for validity checks and TTL cache utilities.
- OrchestratorBridge depends on MarketCache to expose status.
- RuntimeSettingsStore is independent but may be used by higher-level components to manage runtime parameters.

**Diagram sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_reliability.py:108-146](file://market/data_reliability.py#L108-L146)
- [orchestrator_bridge.py:53-53](file://src_tauri/backend/bridge/orchestrator_bridge.py#L53-L53)
- [runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)

**Section sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_reliability.py:108-146](file://market/data_reliability.py#L108-L146)
- [orchestrator_bridge.py:53-53](file://src_tauri/backend/bridge/orchestrator_bridge.py#L53-L53)
- [runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)

## Performance Considerations
- Concurrency:
  - MarketCache uses a reentrant lock to serialize access to shared state, ensuring consistent snapshots and preventing race conditions during updates.
- Memory Management:
  - CandleManager enforces a maximum series length per symbol/timeframe to cap memory usage.
  - TTLCache applies LRU eviction when capacity is exceeded, removing the least recently used entries.
- Freshness and Staleness:
  - MarketCache aggregates freshness using the oldest timestamp among symbols, avoiding masking of stalls by isolated fresh updates.
  - Thresholds determine LIVE vs DELAYED vs STALE states.
- Background Refresh:
  - CandleManager’s asynchronous collection fetches historical data, aligns clocks, and records success/failure states with suppression of duplicate warnings.
- Selective Loading:
  - Methods like get_series and get_* arrays accept limits to return only the most recent data slices.
- Fallback Behavior:
  - When no price exists, snapshot returns None; consumers should handle absence gracefully.
  - Invalid inputs (price/volume/change) are rejected early to prevent corrupting cache state.

Monitoring and Metrics:
- Use MarketCache.get_data_status to monitor per-market freshness and data source.
- Use CandleManager.get_collection_status to inspect historical collection outcomes and durations.

Configuration Examples:
- TTLCache:
  - Configure max_entries and ttl_seconds to balance memory footprint and hit rate.
- MarketCache:
  - Adjust stale_after_seconds in get_data_status calls to tune staleness sensitivity.

Hit Rate Estimation:
- While there is no explicit hit counter in MarketCache, you can estimate effective hit rates by comparing request frequency against cache availability and freshness metrics.

**Section sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_reliability.py:119-146](file://market/data_reliability.py#L119-L146)

## Troubleshooting Guide
Common issues and resolutions:
- Cache appears stale:
  - Check get_data_status for age_seconds and state. If STALE, investigate upstream data feeds and WebSocket connectivity.
- Missing candles:
  - Use CandleManager.detect_missing_candles to identify gaps; trigger collect_historical to refill.
- High memory usage:
  - Verify CandleManager series limits and consider reducing limit parameters in analytical queries.
- Runtime settings not persisting:
  - Ensure directory exists and file permissions allow writing; check for JSON parse errors or invalid types.
- Frontend sees offline/degraded:
  - Confirm OrchestratorBridge is returning correct statuses and that MarketCache has received updates.

Validation and Tests:
- TTLCache behavior and capacity enforcement are validated in tests.
- MarketCache freshness and source reporting are covered by tests.

**Section sources**
- [test_market_data_reliability.py:236-249](file://tests/test_market_data_reliability.py#L236-L249)
- [test_market_data_reliability.py:246-253](file://tests/test_market_data_reliability.py#L246-L253)
- [market_cache.py:140-157](file://market/market_cache.py#L140-L157)
- [candle_manager.py:141-159](file://market/candle_manager.py#L141-L159)
- [runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)

## Conclusion
The caching and performance optimization system centers around a thread-safe in-memory MarketCache, bounded candle series managed by CandleManager, and a compact TTL/LRU cache for short-lived values. Freshness is explicitly tracked and exposed to the UI, while background refresh cycles populate historical data safely. Runtime settings are persisted atomically to support dynamic configuration without restarts. Together, these components provide fast, reliable access to market data with clear observability and robust error handling.