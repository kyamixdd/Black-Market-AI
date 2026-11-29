# Markets & Data Endpoints

<cite>
**Referenced Files in This Document**
- [markets.py](file://src_tauri/backend/api/routes/markets.py)
- [research.py](file://src_tauri/backend/api/routes/research.py)
- [signals.py](file://src_tauri/backend/api/routes/signals.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [market_cache.py](file://market/market_cache.py)
- [candle_manager.py](file://market/candle_manager.py)
- [scanner.py](file://market/scanner.py)
- [market_discovery.py](file://exchange/market_discovery.py)
- [rate_limiter.py](file://exchange/rate_limiter.py)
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
This document provides detailed API documentation for market data and research endpoints exposed by the backend. It covers REST endpoints for symbol discovery, candle data retrieval, technical analysis indicators, market scanners, and signal generation. For each endpoint, it specifies HTTP methods, URL patterns, query parameters, request/response schemas, and error responses. It also explains data caching mechanisms, rate limiting behavior, performance optimization strategies, exchange integration relationships, and troubleshooting guidance for data availability and connection issues.

## Project Structure
The market and research APIs are implemented as FastAPI routers under the Tauri backend. The primary routes are:
- Market data and analytics: `/markets`
- Research persistence: `/research`
- Signal queries: `/signals`

These routes delegate to an orchestrator bridge that reads from in-memory caches, historical candle storage, and the event repository. Exchange metadata discovery and public REST calls are handled by dedicated exchange modules.

```mermaid
graph TB
Client["Client"] --> Markets["FastAPI /markets"]
Client --> Signals["FastAPI /signals"]
Client --> Research["FastAPI /research"]
Markets --> Bridge["OrchestratorBridge"]
Signals --> Bridge
Bridge --> Cache["MarketCache"]
Bridge --> Candles["CandleManager"]
Bridge --> Repo["Repository"]
Bridge --> Spot["SpotClient"]
Bridge --> Futures["FuturesClient"]
Discovery["MarketDiscovery"] --> Registry["SymbolRegistry"]
Scanner["Scanner"] --> Cache
Scanner --> Candles
Scanner --> Spot
Scanner --> Futures
```

**Diagram sources**
- [markets.py:25-141](file://src_tauri/backend/api/routes/markets.py#L25-L141)
- [signals.py:12-62](file://src_tauri/backend/api/routes/signals.py#L12-L62)
- [research.py:84-205](file://src_tauri/backend/api/routes/research.py#L84-L205)
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [market_cache.py:13-29](file://market/market_cache.py#L13-L29)
- [candle_manager.py:23-32](file://market/candle_manager.py#L23-L32)
- [market_discovery.py:26-38](file://exchange/market_discovery.py#L26-L38)
- [scanner.py:24-63](file://market/scanner.py#L24-L63)

**Section sources**
- [markets.py:25-141](file://src_tauri/backend/api/routes/markets.py#L25-L141)
- [signals.py:12-62](file://src_tauri/backend/api/routes/signals.py#L12-L62)
- [research.py:84-205](file://src_tauri/backend/api/routes/research.py#L84-L205)

## Core Components
- OrchestratorBridge: Central adapter between FastAPI routes and internal services. It exposes market snapshots, candles, analytics, correlation, signals, portfolio, positions, trades, intelligence, learning, and risk data.
- MarketCache: Thread-safe in-memory store for latest prices, volumes, changes, marks, funding, open interest, timestamps, and data sources.
- CandleManager: In-process OHLCV series manager with validation, deduplication, missing-candle detection, and multi-timeframe support.
- Scanner: Background coordinator that refreshes tickers and candles, runs strategy analysis, manages stream subscriptions, and tracks scan status.
- MarketDiscovery: Public REST client for Binance exchange info, building a SymbolRegistry of eligible symbols.
- RateLimiter: Token-bucket limiter used by exchange clients to respect public API limits.

Key responsibilities:
- REST endpoints validate inputs and return Pydantic models defined in schemas.py.
- Bridge enriches cache data with freshness metrics and computed analytics.
- Candles are fetched from exchange clients when needed and cached locally.
- Scanner drives periodic data collection and analysis across SPOT and FUTURES markets.

**Section sources**
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [market_cache.py:13-29](file://market/market_cache.py#L13-L29)
- [candle_manager.py:23-32](file://market/candle_manager.py#L23-L32)
- [scanner.py:24-63](file://market/scanner.py#L24-L63)
- [market_discovery.py:26-38](file://exchange/market_discovery.py#L26-L38)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

## Architecture Overview
The market data pipeline integrates public exchange REST endpoints, WebSocket streams, in-memory caches, and local candle storage. The API layer is thin; most logic resides in the bridge and supporting modules.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "FastAPI /markets"
participant Bridge as "OrchestratorBridge"
participant Cache as "MarketCache"
participant Candles as "CandleManager"
participant Spot as "SpotClient"
participant Futures as "FuturesClient"
Client->>API : GET /markets/{symbol}/candles?timeframe=1h&limit=200
API->>Bridge : get_candles(symbol, market, timeframe, limit, end_time)
alt Historical window (end_time provided)
Bridge->>Spot : get_klines(symbol, timeframe, end_ms, limit)
Spot-->>Bridge : klines[]
Bridge-->>API : validated candles[]
else Current or recent candles
Bridge->>Candles : get_series(market, symbol, timeframe, 1000)
alt Missing or stale series
Bridge->>Candles : collect_historical(spot_client, futures_client, market, symbol, timeframe, 500)
Candles->>Spot : get_klines(symbol, timeframe, limit=500)
Spot-->>Candles : klines[]
Candles-->>Bridge : updated series
end
Bridge-->>API : candles[]
end
```

**Diagram sources**
- [markets.py:120-131](file://src_tauri/backend/api/routes/markets.py#L120-L131)
- [orchestrator_bridge.py:142-216](file://src_tauri/backend/bridge/orchestrator_bridge.py#L142-L216)
- [candle_manager.py:209-280](file://market/candle_manager.py#L209-L280)

## Detailed Component Analysis

### REST Endpoints: Markets
Base path: `/markets`

- GET `/markets`
  - Purpose: List all market snapshots.
  - Response schema: `MarketListResponse` containing `markets`, `total`, `spot_count`, `futures_count`.
  - Notes: Aggregates SPOT and FUTURES snapshots from the bridge.

- GET `/markets/symbols`
  - Purpose: List eligible symbols with basic trading metadata and current price fields.
  - Response schema: list of `MarketSymbolResponse`.
  - Notes: Symbols originate from exchange metadata discovery and registry.

- GET `/markets/heatmap`
  - Purpose: Return heatmap data for visualization.
  - Response schema: `MarketHeatmapResponse`.

- GET `/markets/analytics/{symbol}`
  - Query parameters:
    - `market`: SPOT or FUTURES (default SPOT).
    - `timeframe`: Supported timeframe pattern (default 1h).
  - Purpose: Return supported interval changes and indicator completeness for a symbol.
  - Response: Dictionary including price change percentages, volatility, ATR, volume comparison, required candle counts, and data completeness flags.

- GET `/markets/correlation`
  - Query parameters:
    - `symbol_a`: First asset symbol.
    - `symbol_b`: Second asset symbol.
    - `market`: SPOT or FUTURES (default SPOT).
    - `timeframe`: Supported timeframe pattern (default 1h).
    - `limit`: Number of aligned candles (21–1000, default 200).
  - Purpose: Compute Pearson correlation of aligned close-to-close logarithmic returns.
  - Response: Correlation value, aligned candle count, return sample count, method description, and readiness status.

- GET `/markets/scanner-status`
  - Purpose: Return scanner configuration and last per-market scan outcome.
  - Response: Scanner status snapshot including running state, configured timeframes, batch size, and per-market scan details.

- GET `/markets/breadth`
  - Purpose: Get market breadth statistics.
  - Response schema: `MarketBreadthResponse`.

- GET `/markets/volume`
  - Query parameters:
    - `symbol`: Asset symbol (default BTCUSDT).
    - `market`: SPOT or FUTURES (default SPOT).
  - Purpose: Retrieve measured trade flow and 24-hour ticker volume.
  - Error response: 503 if public trade-flow data is temporarily unavailable.
  - Response schema: `VolumeResponse`.

- GET `/markets/long-short`
  - Query parameters:
    - `symbol`: Asset symbol (default BTCUSDT).
  - Purpose: Retrieve public Futures account ratio, open interest, and funding.
  - Error response: 503 if public Futures analytics are temporarily unavailable.
  - Response schema: `LongShortResponse`.

- GET `/markets/{symbol}/candles`
  - Path parameter:
    - `symbol`: Asset symbol.
  - Query parameters:
    - `market`: SPOT or FUTURES (default SPOT).
    - `timeframe`: Supported timeframe pattern (default 1h).
    - `limit`: Number of candles (1–1000, default 200).
    - `end_time`: Unix milliseconds to fetch historical candles up to this timestamp.
  - Purpose: Load current or completed historical Binance candles.
  - Response schema: `CandleListResponse`.

- GET `/markets/{symbol}`
  - Path parameter:
    - `symbol`: Asset symbol.
  - Query parameters:
    - `market`: SPOT or FUTURES (default SPOT).
  - Purpose: Get latest market snapshot for a specific symbol.
  - Error response: 404 if snapshot not found.
  - Response schema: `MarketSnapshotResponse`.

Example usage patterns:
- Market data query: GET `/markets/BTCUSDT` with `market=FUTURES`.
- Multi-timeframe analysis: Call `/markets/analytics/BTCUSDT?timeframe=1h`, then repeat for other supported timeframes.
- Correlation request: GET `/markets/correlation?symbol_a=BTCUSDT&symbol_b=ETHUSDT&market=SPOT&timeframe=1h&limit=500`.

Error handling:
- 404: Snapshot not found.
- 503: Temporary unavailability of public trade-flow or Futures analytics.
- Validation errors: FastAPI returns 422 for invalid query parameters.

**Section sources**
- [markets.py:25-141](file://src_tauri/backend/api/routes/markets.py#L25-L141)
- [orchestrator_bridge.py:65-107](file://src_tauri/backend/bridge/orchestrator_bridge.py#L65-L107)
- [orchestrator_bridge.py:218-299](file://src_tauri/backend/bridge/orchestrator_bridge.py#L218-L299)
- [schemas.py:88-148](file://src_tauri/backend/api/routes/schemas.py#L88-L148)
- [schemas.py:480-542](file://src_tauri/backend/api/routes/schemas.py#L480-L542)

### REST Endpoints: Signals
Base path: `/signals`

- GET `/signals`
  - Purpose: Get all recent signals.
  - Response schema: `SignalListResponse`.

- GET `/signals/market/{market}`
  - Path parameter:
    - `market`: SPOT or FUTURES.
  - Purpose: Filter signals by market.
  - Response schema: `SignalListResponse`.

- GET `/signals/strategy/{strategy}`
  - Path parameter:
    - `strategy`: Strategy name.
  - Purpose: Filter signals by strategy.
  - Response schema: `SignalListResponse`.

- GET `/signals/stats`
  - Purpose: Get aggregate signal statistics.
  - Response schema: `SignalStatisticsResponse`.

Notes:
- Signals are derived from persisted system events with types SIGNAL_PROPOSED, SIGNAL_VALIDATED, SIGNAL_REJECTED, or SIGNAL_EXPIRED.
- Freshness is computed based on event timestamps.

**Section sources**
- [signals.py:12-62](file://src_tauri/backend/api/routes/signals.py#L12-L62)
- [orchestrator_bridge.py:303-372](file://src_tauri/backend/bridge/orchestrator_bridge.py#L303-L372)
- [schemas.py:150-177](file://src_tauri/backend/api/routes/schemas.py#L150-L177)
- [schemas.py:299-304](file://src_tauri/backend/api/routes/schemas.py#L299-L304)

### REST Endpoints: Research
Base path: `/research`

- GET `/research/strategies`
  - Purpose: List saved strategies.
  - Response: Dictionary with `strategies`.

- POST `/research/strategies`
  - Request body: `StrategyRequest` with fields `name`, `strategy_key`, `description`, `definition`, `tags`, `version`.
  - Purpose: Save a new strategy definition.
  - Validation: `strategy_key` must be one of the supported built-in strategies; JSON payloads are bounded in size.

- GET `/research/strategies/{strategy_id}`
  - Purpose: Retrieve a saved strategy by ID.
  - Error response: 422 for invalid ID format; 404 if not found.

- PUT `/research/strategies/{strategy_id}`
  - Purpose: Update an existing strategy definition with version increment.
  - Error response: 422 for invalid ID; 404 if not found.

- DELETE `/research/strategies/{strategy_id}`
  - Purpose: Delete a saved strategy.
  - Error response: 422 for invalid ID; 404 if not found.

- GET `/research/reports`
  - Purpose: List backtest reports.
  - Response: Dictionary with `reports`.

- POST `/research/reports`
  - Request body: `ReportRequest` with fields `strategy_id`, `strategy_name`, `symbol`, `market`, `timeframe`, `status`, `config`, `report`.
  - Purpose: Save a backtest report.
  - Validation: Symbol uppercase alphanumeric; market restricted to SPOT/FUTURES; timeframe pattern enforced; JSON payloads bounded.

- GET `/research/reports/{report_id}`
  - Purpose: Retrieve a backtest report by ID.
  - Error response: 422 for invalid ID; 404 if not found.

- DELETE `/research/reports/{report_id}`
  - Purpose: Delete a backtest report.
  - Error response: 422 for invalid ID; 404 if not found.

- GET `/research/workspaces`
  - Purpose: List workspaces owned by the local owner.
  - Response: Dictionary with `workspaces`.

- POST `/research/workspaces`
  - Request body: `WorkspaceRequest` with fields `name`, `payload`, `schema_version`.
  - Purpose: Save a workspace payload.
  - Validation: Payload bounded in size.

- GET `/research/workspaces/{workspace_id}`
  - Purpose: Retrieve a workspace by ID.
  - Error response: 422 for invalid ID; 404 if not found.

- PUT `/research/workspaces/{workspace_id}`
  - Purpose: Update a workspace.
  - Error response: 422 for invalid ID; 404 if not found.

- DELETE `/research/workspaces/{workspace_id}`
  - Purpose: Delete a workspace.
  - Error response: 422 for invalid ID; 404 if not found.

**Section sources**
- [research.py:84-205](file://src_tauri/backend/api/routes/research.py#L84-L205)
- [research.py:35-82](file://src_tauri/backend/api/routes/research.py#L35-L82)

### Data Models and Schemas
Key response models relevant to market data and research:
- `MarketSnapshotResponse`: Symbol, market, timestamp, price, volume, change, mark/funding/OI, spread/imbalance, regime, freshness, source.
- `CandleListResponse` and `CandleResponse`: OHLCV series with open/close times.
- `MarketSymbolResponse`: Eligible symbol metadata plus live price fields.
- `SignalResponse` and `SignalListResponse`: Signal attributes and lists.
- `SignalStatisticsResponse`: Aggregate stats over direction and strategy.
- `VolumeResponse` and `LongShortResponse`: Trade flow and Futures analytics.
- `MarketHeatmapResponse` and `MarketBreadthResponse`: Visualization and breadth summaries.

Validation and constraints:
- Timeframe pattern enforced via configuration.
- JSON payload sizes bounded to prevent oversized requests.
- Enumerated values for market type, signal direction/status, and event types.

**Section sources**
- [schemas.py:88-148](file://src_tauri/backend/api/routes/schemas.py#L88-L148)
- [schemas.py:150-177](file://src_tauri/backend/api/routes/schemas.py#L150-L177)
- [schemas.py:299-304](file://src_tauri/backend/api/routes/schemas.py#L299-L304)
- [schemas.py:480-542](file://src_tauri/backend/api/routes/schemas.py#L480-L542)
- [config.py:49-51](file://config.py#L49-L51)

### Data Caching Mechanisms
- MarketCache:
  - Stores latest price, volume, change, mark price, funding rate, open interest, update timestamps, and data source per market/symbol.
  - Provides snapshots and market-wide ticker lists.
  - Computes data freshness using timestamps and age thresholds.
- OrchestratorBridge:
  - Enriches snapshots with volatility and ATR metrics.
  - Adds data_age_seconds and data_freshness labels (LIVE/DELAYED/STALE/UNKNOWN).
  - Maintains an LRU-style `_candle_refresh_at` cache to throttle historical refreshes.

Freshness rules:
- If timestamp exists and age ≤ 90 seconds → LIVE.
- If age ≤ 300 seconds → DELAYED.
- Otherwise → STALE.
- If no timestamp → UNKNOWN.

**Section sources**
- [market_cache.py:31-117](file://market/market_cache.py#L31-L117)
- [market_cache.py:140-157](file://market/market_cache.py#L140-L157)
- [orchestrator_bridge.py:65-107](file://src_tauri/backend/bridge/orchestrator_bridge.py#L65-L107)
- [orchestrator_bridge.py:200-216](file://src_tauri/backend/bridge/orchestrator_bridge.py#L200-L216)

### Rate Limiting and Exchange Integration
- RateLimiter:
  - Token-bucket implementation with configurable rates per bucket name.
  - Supports weighted throttling when Binance X-MBX-USED-WEIGHT-1M approaches limits.
  - Default rates: spot buckets at 20 tokens/sec, futures buckets at 35 tokens/sec, others at 5 tokens/sec.
- MarketDiscovery:
  - Fetches public exchange info from Binance Spot and USD-M Futures endpoints.
  - Applies rate limiter before requests and retries on transient errors.
  - Builds SymbolRegistry entries for eligible TRADING symbols.

Exchange endpoints:
- Spot exchange info: https://api.binance.com/api/v3/exchangeInfo
- Futures exchange info: https://fapi.binance.com/fapi/v1/exchangeInfo

Integration notes:
- Candle retrieval uses SpotClient/FuturesClient.get_klines.
- Scanner periodically retrieves tickers and updates MarketCache.
- WebSocket streams feed best bid/ask or ticker events into MarketCache and EventBus.

**Section sources**
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:22-24](file://exchange/market_discovery.py#L22-L24)
- [market_discovery.py:57-88](file://exchange/market_discovery.py#L57-L88)
- [market_discovery.py:90-178](file://exchange/market_discovery.py#L90-L178)
- [scanner.py:333-384](file://market/scanner.py#L333-L384)

### Scanner and Signal Generation
- Scanner:
  - Coordinates ticker retrieval, candle refresh, and strategy analysis.
  - Selects candidates by quote volume and eligibility, rotating through the universe in batches.
  - Uses a semaphore to bound concurrent scans.
  - Tracks refresh successes/failures and sets scan state to COMPLETE or DEGRADED.
  - Manages WebSocket subscriptions for top liquid symbols.
- Signal generation:
  - Signals are produced by the intelligence core and persisted as system events.
  - API endpoints retrieve and filter these events, formatting them into SignalResponse objects.

```mermaid
flowchart TD
Start(["Start Scan"]) --> Tickers["Retrieve Tickers"]
Tickers --> Candidates["Filter & Rank Candidates"]
Candidates --> Refresh{"Needs Refresh?"}
Refresh --> |Yes| Collect["Collect Historical Candles"]
Refresh --> |No| Analyze["Run Strategy Analysis"]
Collect --> Status{"Collection Success?"}
Status --> |Yes| Analyze
Status --> |No| RetryState["Record Retry State"]
RetryState --> Analyze
Analyze --> Publish["Publish Events & Update Cache"]
Publish --> End(["Scan Complete"])
```

**Diagram sources**
- [scanner.py:82-255](file://market/scanner.py#L82-L255)
- [scanner.py:333-384](file://market/scanner.py#L333-L384)
- [candle_manager.py:209-280](file://market/candle_manager.py#L209-L280)

**Section sources**
- [scanner.py:24-63](file://market/scanner.py#L24-L63)
- [scanner.py:82-255](file://market/scanner.py#L82-L255)
- [scanner.py:333-384](file://market/scanner.py#L333-L384)
- [orchestrator_bridge.py:303-372](file://src_tauri/backend/bridge/orchestrator_bridge.py#L303-L372)

## Dependency Analysis
```mermaid
graph LR
Markets["markets.py"] --> Bridge["orchestrator_bridge.py"]
Signals["signals.py"] --> Bridge
Research["research.py"] --> Repo["database.repositories"]
Bridge --> Cache["market_cache.py"]
Bridge --> Candles["candle_manager.py"]
Bridge --> Spot["exchange.spot_client"]
Bridge --> Futures["exchange.futures_client"]
Scanner["market/scanner.py"] --> Cache
Scanner --> Candles
Scanner --> Spot
Scanner --> Futures
Discovery["exchange/market_discovery.py"] --> Registry["exchange/symbol_registry.py"]
```

**Diagram sources**
- [markets.py:25-141](file://src_tauri/backend/api/routes/markets.py#L25-L141)
- [signals.py:12-62](file://src_tauri/backend/api/routes/signals.py#L12-L62)
- [research.py:84-205](file://src_tauri/backend/api/routes/research.py#L84-L205)
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [market_cache.py:13-29](file://market/market_cache.py#L13-L29)
- [candle_manager.py:23-32](file://market/candle_manager.py#L23-L32)
- [scanner.py:24-63](file://market/scanner.py#L24-L63)
- [market_discovery.py:26-38](file://exchange/market_discovery.py#L26-L38)

**Section sources**
- [markets.py:25-141](file://src_tauri/backend/api/routes/markets.py#L25-L141)
- [signals.py:12-62](file://src_tauri/backend/api/routes/signals.py#L12-L62)
- [research.py:84-205](file://src_tauri/backend/api/routes/research.py#L84-L205)
- [orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)

## Performance Considerations
- Candle refresh throttling:
  - Bridge maintains `_candle_refresh_at` to avoid frequent historical refreshes; refresh occurs only when series is missing or older than a short threshold.
  - Historical collection uses a bounded limit and validates candles before insertion.
- Concurrency control:
  - Scanner uses a semaphore to limit concurrent candle refresh jobs.
  - Stream subscriptions are limited to top liquid symbols to reduce bandwidth.
- Data freshness:
  - Freshness labels help clients decide whether to use cached data or trigger refreshes.
- Rate limiting:
  - Token-bucket limiter adapts to exchange weight usage and network conditions.
- Memory management:
  - CandleManager caps series length and removes oldest candles beyond the limit.
  - OrchestratorBridge caches analytics results with LRU eviction.

Recommendations:
- Prefer querying completed candles (`end_time`) for stable historical analysis.
- Use multi-timeframe analytics endpoints iteratively rather than requesting excessively large limits.
- Monitor scanner status and data freshness to detect stalls early.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- No eligible symbols:
  - Ensure exchange metadata discovery succeeded and symbols are marked TRADING.
  - Check logs for exchange_metadata_failed events and verify public API reachability.
- Candle refresh failures:
  - Inspect collection status for FAILED states and error messages such as empty_response, no_valid_closed_candles, or stale_latest_candle.
  - Verify symbol eligibility, interval support, and exchange rate limits.
- Scanner degraded state:
  - Review refresh_successes vs refresh_failures and last_error fields in scanner status.
  - Confirm candle manager and intelligence core are initialized before starting scans.
- WebSocket stream issues:
  - Validate stream subscription limits and ensure websocket manager is available.
  - Check event timestamps and data source labels in MarketCache.
- Connection problems:
  - Network/DNS issues may cause exchange_info or kline requests to fail; retry with exponential backoff and check rate limiter timeouts.

Operational checks:
- Use `/markets/scanner-status` to inspect scan coverage and outcomes.
- Use `/markets` and `/markets/{symbol}` to verify data freshness and source.
- Review logs for scanner and market_discovery events to identify root causes.

**Section sources**
- [scanner.py:82-255](file://market/scanner.py#L82-L255)
- [scanner.py:333-384](file://market/scanner.py#L333-L384)
- [candle_manager.py:209-280](file://market/candle_manager.py#L209-L280)
- [market_discovery.py:90-178](file://exchange/market_discovery.py#L90-L178)
- [markets.py:79-85](file://src_tauri/backend/api/routes/markets.py#L79-L85)

## Conclusion
The market and research endpoints provide a robust interface for symbol discovery, candle retrieval, technical analytics, scanning, and signal querying. The architecture emphasizes reliable data ingestion from public exchanges, strict validation, efficient caching, and controlled concurrency. By leveraging freshness indicators, scanner status, and rate-limited exchange integrations, clients can build responsive and resilient market data applications. When issues arise, the documented operational checks and logs offer clear paths to diagnosis and recovery.