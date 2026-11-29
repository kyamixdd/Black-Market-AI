# Market Data Management

<cite>
**Referenced Files in This Document**   
- [base_client.py](file://exchange/base_client.py)
- [spot_client.py](file://exchange/spot_client.py)
- [futures_client.py](file://exchange/futures_client.py)
- [rate_limiter.py](file://exchange/rate_limiter.py)
- [websocket_manager.py](file://exchange/websocket_manager.py)
- [symbol_registry.py](file://exchange/symbol_registry.py)
- [candle_manager.py](file://market/candle_manager.py)
- [scanner.py](file://market/scanner.py)
- [market_cache.py](file://market/market_cache.py)
- [data_integrity.py](file://market/data_integrity.py)
- [data_reliability.py](file://market/data_reliability.py)
- [event_bus.py](file://core/event_bus.py)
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
This document explains the market data management system for BlackMarket AI, focusing on Binance Spot and USDⓈ-M Futures integration. It covers REST clients, WebSocket streaming, rate limiting, candle aggregation, symbol discovery, caching, data quality checks, freshness validation, fallback behavior, and performance techniques for high-frequency market data.

The system is designed to:
- Fetch historical and live market data from Binance public endpoints.
- Maintain validated OHLCV candles across multiple timeframes.
- Discover and filter eligible symbols.
- Provide efficient in-memory access to prices, volumes, futures marks, funding rates, and open interest.
- Monitor data reliability and prevent trading signals from unreliable or stale data.
- Scale safely under rate limits and connection instability.

## Project Structure
The market data subsystem spans three main areas:
- Exchange layer: REST and WebSocket clients with shared rate limiting and connection management.
- Market layer: candle aggregation, scanning, caching, and integrity monitoring.
- Core infrastructure: event bus and configuration used by scanners and observers.

```mermaid
graph TB
subgraph "Exchange Layer"
Base["BasePublicClient"]
Spot["SpotClient"]
Futures["FuturesClient"]
RL["RateLimiter"]
WS["WebSocketManager"]
Reg["SymbolRegistry"]
end
subgraph "Market Layer"
Scan["Scanner"]
CM["CandleManager"]
MC["MarketCache"]
DI["DataIntegrityGuardian"]
DR["DataReliabilityPrimitives"]
end
subgraph "Core Infrastructure"
EB["EventBus"]
CFG["Config"]
end
Spot --> Base
Futures --> Base
Base --> RL
WS --> RL
Scan --> Spot
Scan --> Futures
Scan --> WS
Scan --> CM
Scan --> MC
Scan --> EB
CM --> DR
MC --> DR
DI --> CM
Scan --> Reg
Scan --> CFG
```

**Diagram sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)
- [scanner.py:24-454](file://market/scanner.py#L24-L454)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [config.py:44-96](file://config.py#L44-L96)

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [scanner.py:24-454](file://market/scanner.py#L24-L454)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [config.py:44-96](file://config.py#L44-L96)

## Core Components
- **Binance REST clients**: `SpotClient` and `FuturesClient` extend a shared base client that handles retries, concurrency, clock synchronization, and weight-based throttling.
- **WebSocket manager**: Manages Binance stream connections, subscription updates, reconnection backoff, message dispatch, and per-market status.
- **Rate limiter**: Token-bucket implementation with multi-bucket support and dynamic throttling based on Binance weight headers.
- **Candle manager**: Stores validated OHLCV candles, supports multi-timeframe series, detects gaps, and collects historical data through exchange clients.
- **Scanner**: Coordinates ticker retrieval, symbol filtering, candle refresh, strategy analysis, and live stream handling.
- **Market cache**: Thread-safe in-memory store for latest prices, volumes, changes, futures mark/funding/open interest, and snapshot views.
- **Data integrity and reliability**: Validation primitives, freshness checks, continuity checks, anomaly detection, and health state tracking.
- **Event bus**: Async queue-based pub/sub for structured events with optional persistence and overflow protection.
- **Configuration**: Environment-driven settings controlling enabled markets, timeframes, scanner batch sizes, and concurrency limits.

**Section sources**
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [scanner.py:24-454](file://market/scanner.py#L24-L454)
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [config.py:44-96](file://config.py#L44-L96)

## Architecture Overview
The market data pipeline integrates REST and WebSocket sources into a unified, validated, and queryable in-memory model.

```mermaid
sequenceDiagram
participant Scanner as "Scanner"
participant Spot as "SpotClient"
participant Futures as "FuturesClient"
participant WS as "WebSocketManager"
participant Cache as "MarketCache"
participant CM as "CandleManager"
participant EB as "EventBus"
Note over Scanner : Periodic REST scan
Scanner->>Spot : get_all_tickers()
Spot-->>Scanner : list of tickers
Scanner->>Cache : update_ticker(market, symbol, price, volume, change, source="REST")
Scanner->>WS : start(spot_streams, futures_streams)
WS-->>Scanner : subscriptions updated
Note over WS : Live stream messages
WS->>Scanner : _stream_handler(message)
Scanner->>Cache : update_ticker/update_book_ticker(...)
Scanner->>EB : publish(MARKET_DATA event)
Note over Scanner : Candle refresh
Scanner->>CM : collect_historical(spot_client, futures_client, market, symbol, timeframe)
CM->>Spot/Futures : get_klines(symbol, interval, limit)
Spot/Futures-->>CM : klines
CM->>CM : validate_candle(), add/update series
```

**Diagram sources**
- [scanner.py:333-384](file://market/scanner.py#L333-L384)
- [scanner.py:419-423](file://market/scanner.py#L419-L423)
- [scanner.py:257-311](file://market/scanner.py#L257-L311)
- [scanner.py:209-216](file://market/scanner.py#L209-L216)
- [candle_manager.py:209-280](file://market/candle_manager.py#L209-L280)
- [spot_client.py:19-26](file://exchange/spot_client.py#L19-L26)
- [futures_client.py:20-27](file://exchange/futures_client.py#L20-L27)
- [websocket_manager.py:188-220](file://exchange/websocket_manager.py#L188-L220)

## Detailed Component Analysis

### Exchange Clients: Binance Spot and USDⓈ-M Futures
Both Spot and Futures clients inherit from `BasePublicClient`, which provides:
- Bounded retries with exponential backoff and jitter.
- Concurrency control via an internal semaphore.
- Connection pooling using `aiohttp.ClientSession`.
- Clock synchronization against exchange server time.
- Weight header consumption for adaptive throttling.

Spot-specific endpoints include klines, 24h ticker, depth, trades, aggregate trades, and exchange info. Futures-specific endpoints additionally expose mark price, open interest, global long-short ratio, funding rate history, and futures-specific klines/tickers.

```mermaid
classDiagram
class BasePublicClient {
+string base_url
+string name
+now_ms() int
+sync_clock_if_due(interval_seconds) bool
+_get(path, params) Any
+_get_raw(path, params) bytes
+close() void
}
class SpotClient {
+get_klines(symbol, interval, start_ms, end_ms, limit) list
+get_ticker_24h(symbol) dict
+get_all_tickers() list
+get_depth(symbol, limit) dict
+get_trades(symbol, limit) list
+get_aggregate_trades(symbol, limit) list
+get_exchange_info() dict
}
class FuturesClient {
+get_klines(symbol, interval, start_ms, end_ms, limit) list
+get_ticker_24h(symbol) dict
+get_all_tickers() list
+get_mark_price(symbol) Any
+get_open_interest(symbol) dict
+get_global_long_short_account_ratio(symbol, period, limit) list
+get_aggregate_trades(symbol, limit) list
+get_funding_rate_history(symbol, limit) list
+get_depth(symbol, limit) dict
+get_exchange_info() dict
}
SpotClient --|> BasePublicClient : "extends"
FuturesClient --|> BasePublicClient : "extends"
```

**Diagram sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)

### Rate Limiting and Connection Management
The rate limiter uses token buckets per named bucket (e.g., `spot_rest`, `futures_rest`, `websocket_conn`). It supports:
- Default acquisition with timeouts.
- Dynamic bucket creation when Binance reports high usage via `X-MBX-USED-WEIGHT-1M`.
- Adaptive rate reduction when usage approaches the limit.

Connection management includes:
- REST session reuse with bounded connectors.
- WebSocket multiplexing with chunked streams per connection.
- Reconnection with exponential backoff capped at a maximum delay.
- Per-market status reporting including last message age and active stream counts.

```mermaid
flowchart TD
Start(["Request"]) --> Acquire["Acquire rate limiter bucket"]
Acquire --> Request["HTTP GET / WebSocket recv"]
Request --> Status{"Status 418/429/5xx?"}
Status --> |Yes| Backoff["Compute Retry-After or exponential backoff"]
Backoff --> Sleep["Sleep with jitter"]
Sleep --> Request
Status --> |No| Success["Return JSON or raw bytes"]
```

**Diagram sources**
- [base_client.py:84-127](file://exchange/base_client.py#L84-L127)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [websocket_manager.py:68-123](file://exchange/websocket_manager.py#L68-L123)

**Section sources**
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [base_client.py:73-136](file://exchange/base_client.py#L73-L136)
- [websocket_manager.py:68-123](file://exchange/websocket_manager.py#L68-L123)

### Candle Management System
The candle manager maintains sorted OHLCV series per `(market, symbol, timeframe)` with:
- Validation of timestamps, OHLC relationships, and volume.
- Deduplication by `open_time`.
- Current candle replacement when REST refresh provides newer values.
- Gap detection by comparing consecutive `open_time` intervals.
- Historical collection that estimates exchange clock offset and tracks collection status.

```mermaid
flowchart TD
Add(["add_candle"]) --> Validate["validate_candle(open_time, OHLC, volume, close_time)"]
Validate --> Valid{"Valid?"}
Valid --> |No| Reject["Reject candle"]
Valid --> |Yes| Insert["Insert into sorted series by open_time"]
Insert --> Trim["Trim to max_per_series"]
Trim --> Done(["Return True"])
Update(["update_current_candle"]) --> ValidateU["validate_candle"]
ValidateU --> Found{"Series has matching open_time?"}
Found --> |No| RejectU["Reject update"]
Found --> |Yes| Replace["Replace current candle if newer close_time"]
Replace --> DoneU(["Return True"])
```

**Diagram sources**
- [candle_manager.py:79-139](file://market/candle_manager.py#L79-L139)
- [data_reliability.py:44-64](file://market/data_reliability.py#L44-L64)

**Section sources**
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_reliability.py:44-64](file://market/data_reliability.py#L44-L64)

### Market Scanner: Symbol Discovery, Filtering, and Monitoring
The scanner coordinates:
- Ticker retrieval via REST and WebSocket streams.
- Eligibility filtering using `SymbolRegistry`.
- Ranking candidates by 24h quote volume.
- Rotating analysis batches across the full eligible universe when configured.
- Concurrent candle refresh with bounded retry backoff.
- Streaming book ticker and ticker updates into the cache and event bus.
- Futures extra metrics such as mark price and funding rate.

```mermaid
sequenceDiagram
participant S as "Scanner"
participant R as "SymbolRegistry"
participant C as "MarketCache"
participant CM as "CandleManager"
participant EB as "EventBus"
S->>R : is_eligible(symbol, market)
R-->>S : boolean
S->>C : update_ticker(...)
S->>CM : collect_historical(...)
CM-->>S : added count
S->>EB : publish(MARKET_SNAPSHOT)
S->>S : run_prioritized_scan(prioritized)
```

**Diagram sources**
- [scanner.py:82-255](file://market/scanner.py#L82-L255)
- [scanner.py:333-384](file://market/scanner.py#L333-L384)
- [scanner.py:257-311](file://market/scanner.py#L257-L311)
- [symbol_registry.py:33-35](file://exchange/symbol_registry.py#L33-L35)

**Section sources**
- [scanner.py:24-454](file://market/scanner.py#L24-L454)
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)

### Market Cache: Efficient Access and Memory Management
The market cache provides:
- Thread-safe storage for latest price, volume, change percentage, futures mark/funding, and open interest.
- Source metadata indicating whether data came from REST or WebSocket streams.
- Snapshot generation for UI or downstream consumers.
- Aggregate freshness status using the oldest ticker timestamp to avoid masking stalls.
- Top movers ranking by absolute price change.

Memory management relies on Python dictionaries and lists; there is no explicit TTL eviction in the cache itself, but it exposes freshness and source information for higher-level policies.

**Section sources**
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)

### Data Quality Checks, Freshness Validation, and Fallbacks
Quality and reliability are enforced at multiple layers:
- **Validation primitives**: symbol format, positive finite price, non-negative finite volume, and candle structural rules.
- **Freshness**: candle manager and market cache track ages relative to exchange time and local clocks.
- **Continuity**: gap detection identifies missing candles in recent series.
- **Anomaly detection**: large moves compared to ATR trigger warnings.
- **Health states**: enum-based states (LIVE, DELAYED, STALE, RECONNECTING, OFFLINE, UNAVAILABLE) provide stable contracts for consumers.

Fallback mechanisms include:
- REST retries with exponential backoff and jitter.
- WebSocket reconnection with capped backoff.
- Scanner retry state with bounded delays for failed candle refreshes.
- Dropping invalid or inconsistent stream messages without breaking the pipeline.

```mermaid
flowchart TD
Start(["Incoming Data"]) --> Validate["Validate price/volume/candle"]
Validate --> Fresh{"Within acceptable age?"}
Fresh --> |No| Stale["Mark as STALE/DELAYED"]
Fresh --> |Yes| Healthy["Mark as LIVE"]
Stale --> Fallback["Use cached data or skip signal generation"]
Healthy --> Proceed["Proceed to analysis/publishing"]
```

**Diagram sources**
- [data_reliability.py:24-64](file://market/data_reliability.py#L24-L64)
- [data_integrity.py:24-96](file://market/data_integrity.py#L24-L96)
- [market_cache.py:140-157](file://market/market_cache.py#L140-L157)

**Section sources**
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)

### Real-Time Updates and Event Distribution
Real-time updates flow from WebSocket streams through the scanner into the cache and event bus:
- Book ticker events update best bid/ask-derived price.
- Ticker events update last price, 24h volume, and price change percent.
- Events are published with metadata including market, symbol, exchange event time, and data source.
- The event bus queues events, persists them optionally, and dispatches to subscribers while protecting against queue overflow.

```mermaid
sequenceDiagram
participant WS as "WebSocketManager"
participant S as "Scanner"
participant C as "MarketCache"
participant EB as "EventBus"
WS->>S : _stream_handler(message)
S->>C : update_ticker/update_book_ticker(...)
S->>EB : publish(MARKET_DATA event)
EB-->>EB : persist(subscriber handlers)
```

**Diagram sources**
- [websocket_manager.py:59-103](file://exchange/websocket_manager.py#L59-L103)
- [scanner.py:257-311](file://market/scanner.py#L257-L311)
- [event_bus.py:44-109](file://core/event_bus.py#L44-L109)

**Section sources**
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [scanner.py:257-311](file://market/scanner.py#L257-L311)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)

## Dependency Analysis
Key dependencies and coupling:
- `SpotClient` and `FuturesClient` depend on `BasePublicClient` and `RateLimiter`.
- `Scanner` depends on both clients, `SymbolRegistry`, `MarketCache`, `CandleManager`, `EventBus`, and optionally `WebSocketManager`.
- `CandleManager` depends on `data_reliability` validation functions.
- `MarketCache` depends on `data_reliability` for state enums and validation helpers.
- `DataIntegrityGuardian` depends on `CandleManager` and volatility analyzers.
- Configuration drives scanner behavior, enabled markets, timeframes, and concurrency.

```mermaid
graph LR
Spot["SpotClient"] --> Base["BasePublicClient"]
Futures["FuturesClient"] --> Base
Base --> RL["RateLimiter"]
WS["WebSocketManager"] --> RL
Scan["Scanner"] --> Spot
Scan --> Futures
Scan --> WS
Scan --> Reg["SymbolRegistry"]
Scan --> CM["CandleManager"]
Scan --> MC["MarketCache"]
Scan --> EB["EventBus"]
CM --> DR["DataReliability"]
MC --> DR
DI["DataIntegrityGuardian"] --> CM
```

**Diagram sources**
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [scanner.py:24-454](file://market/scanner.py#L24-L454)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)

**Section sources**
- [scanner.py:24-454](file://market/scanner.py#L24-L454)
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [market_cache.py:13-163](file://market/market_cache.py#L13-L163)
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)

## Performance Considerations
Optimization techniques implemented or available in this subsystem:
- **REST concurrency**: bounded request slots and pooled HTTP sessions reduce overhead and connection churn.
- **Rate limiting**: token buckets with adaptive throttling based on Binance weight headers protect endpoints and maintain throughput.
- **WebSocket batching**: combined stream URLs and chunked stream groups minimize connection count while supporting many symbols.
- **Candle deduplication and trimming**: prevents unbounded memory growth and ensures fast insertion via binary search.
- **Scanner concurrency**: configurable concurrent scans and rotation through eligible symbols balance load and coverage.
- **Event bus overflow protection**: drops events when the queue is full and logs diagnostics to identify slow subscribers.

Recommendations for large datasets and high-frequency processing:
- Tune `MAX_CONCURRENT_SCANS`, `SCANNER_ANALYSIS_BATCH_SIZE`, and `SCANNER_STREAM_SYMBOL_LIMIT` according to exchange limits and hardware capacity.
- Use shorter timeframes only for actively traded symbols to reduce candle volume.
- Monitor event bus pending and dropped counts; increase queue size only after identifying slow consumers.
- Prefer WebSocket book ticker updates for low-latency price refreshes where appropriate.
- Leverage exchange clock synchronization to avoid false staleness due to local clock drift.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and remediation steps:
- **Stale or missing candles**:
  - Check candle collection status and error codes returned by `collect_historical`.
  - Verify symbol eligibility and supported intervals.
  - Inspect REST connectivity and Binance rate limits.
- **WebSocket disconnections**:
  - Review reconnect attempts and message age metrics.
  - Ensure stream subscriptions are refreshed periodically by the scanner.
- **Event bus overload**:
  - Investigate slow subscribers and persistence latency.
  - Reduce event volume or optimize consumer handlers.
- **Data inconsistencies**:
  - Compare ticker price with latest candle close; investigate discrepancies beyond allowed thresholds.
  - Validate freshness and continuity before generating signals.

Operational visibility:
- Scanner status snapshots include state, selected symbols, refresh successes/failures, skipped refreshes, and last errors.
- WebSocket manager status includes overall state, active connections, active streams, reconnect attempts, and dropped messages.
- Market cache data status returns aggregate freshness state, last success timestamp, and source metadata.

**Section sources**
- [scanner.py:65-74](file://market/scanner.py#L65-L74)
- [scanner.py:151-200](file://market/scanner.py#L151-L200)
- [websocket_manager.py:125-186](file://exchange/websocket_manager.py#L125-L186)
- [market_cache.py:140-157](file://market/market_cache.py#L140-L157)
- [candle_manager.py:239-280](file://market/candle_manager.py#L239-L280)

## Conclusion
The market data management system provides robust integration with Binance Spot and USDⓈ-M Futures through resilient REST clients, scalable WebSocket streaming, strict data validation, and efficient in-memory caching. The scanner orchestrates symbol discovery, filtering, and analysis while maintaining data quality and freshness. Together, these components enable reliable, high-performance market data processing suitable for real-time analytics and automated trading workflows.

[No sources needed since this section summarizes without analyzing specific files]