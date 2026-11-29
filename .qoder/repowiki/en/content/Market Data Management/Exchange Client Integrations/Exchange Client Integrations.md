# Exchange Client Integrations

<cite>
**Referenced Files in This Document**
- [base_client.py](file://exchange/base_client.py)
- [spot_client.py](file://exchange/spot_client.py)
- [futures_client.py](file://exchange/futures_client.py)
- [websocket_manager.py](file://exchange/websocket_manager.py)
- [rate_limiter.py](file://exchange/rate_limiter.py)
- [market_discovery.py](file://exchange/market_discovery.py)
- [symbol_registry.py](file://exchange/symbol_registry.py)
</cite>

## Update Summary
**Changes Made**
- Updated WebSocket Manager section with enhanced connection handling and error recovery features
- Added documentation for improved stream multiplexing and combined URL support
- Enhanced status reporting capabilities with per-market tracking
- Added lifecycle management improvements with atomic operations
- Updated troubleshooting guide with new monitoring capabilities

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
This document explains the exchange client integration layer for Binance Spot and USDⓈ-M Futures markets. It covers:
- Base REST client architecture and inheritance used by Spot and Futures clients
- Binance API endpoints, data formats, and authentication boundaries
- Enhanced WebSocket manager for real-time market data streaming with improved connection handling, error recovery, and exchange connectivity
- Rate limiter implementation for throttling, request queuing, and quota-aware backoff
- Error handling, retries, and fallback strategies
- Practical usage patterns for initialization, API calls, stream subscriptions, and response handling
- Performance guidance for high-frequency trading scenarios

## Project Structure
The exchange integration is implemented as a focused Python package under `exchange/`. The main responsibilities are split across:
- Base REST client with retry, concurrency, session pooling, and clock sync
- Market-specific REST clients for Spot and USDⓈ-M Futures
- Enhanced WebSocket connection and subscription manager with improved resilience
- Token-bucket rate limiter with weight-based throttling
- Market discovery engine that builds an instrument registry from public exchange metadata

```mermaid
graph TB
subgraph "Exchange Layer"
Base["BasePublicClient<br/>REST base"]
Spot["SpotClient<br/>Binance Spot REST"]
Futures["FuturesClient<br/>Binance USD-M Futures REST"]
WS["WebSocketManager<br/>Enhanced stream multiplexing"]
RL["RateLimiter<br/>Token buckets"]
MD["MarketDiscovery<br/>Exchange info fetcher"]
SR["SymbolRegistry<br/>Eligible instruments"]
end
Spot --> Base
Futures --> Base
Base --> RL
WS --> RL
MD --> RL
MD --> SR
```

**Diagram sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:26-202](file://exchange/market_discovery.py#L26-L202)
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)

**Section sources**
- [base_client.py:1-136](file://exchange/base_client.py#L1-L136)
- [spot_client.py:1-44](file://exchange/spot_client.py#L1-L44)
- [futures_client.py:1-60](file://exchange/futures_client.py#L1-L60)
- [websocket_manager.py:1-266](file://exchange/websocket_manager.py#L1-L266)
- [rate_limiter.py:1-58](file://exchange/rate_limiter.py#L1-L58)
- [market_discovery.py:1-202](file://exchange/market_discovery.py#L1-L202)
- [symbol_registry.py:1-63](file://exchange/symbol_registry.py#L1-L63)

## Core Components
- BasePublicClient: Shared REST foundation with bounded retries, exponential backoff, jitter, semaphore-limited concurrency, aiohttp session pooling, optional server time synchronization, and Binance weight header consumption tracking.
- SpotClient: Binance Spot REST client exposing klines, tickers, depth, trades, aggregate trades, and exchange info.
- FuturesClient: Binance USDⓈ-M Futures REST client exposing klines, tickers, mark price, open interest, global long/short ratio, aggregate trades, funding rate history, depth, and exchange info.
- **Enhanced WebSocketManager**: Manages Spot and Futures WebSocket connections with improved connection handling, stream multiplexing, handler dispatch, comprehensive status reporting, automatic reconnection with exponential backoff, and atomic lifecycle management.
- RateLimiter: Multi-bucket token-bucket limiter with per-market rates and dynamic throttling based on Binance X-MBX-USED-WEIGHT-1M headers.
- MarketDiscovery: Public REST-based discovery of eligible symbols from Binance exchangeInfo endpoints; populates SymbolRegistry.
- SymbolRegistry: In-memory registry of eligible instruments with eligibility and trading status.

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:26-202](file://exchange/market_discovery.py#L26-L202)
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)

## Architecture Overview
The system separates concerns between REST data access, WebSocket streaming, rate limiting, and market discovery. Authentication is not required for the public endpoints exposed here; authenticated operations would require additional signing logic not present in these files.

```mermaid
sequenceDiagram
participant App as "Application Code"
participant Spot as "SpotClient"
participant Fut as "FuturesClient"
participant Base as "BasePublicClient"
participant RL as "RateLimiter"
participant BinRest as "Binance REST API"
App->>Spot : get_klines(symbol, interval, ...)
Spot->>Base : _get("/api/v3/klines", params)
Base->>RL : acquire("spot_rest", 1.0)
RL-->>Base : allowed
Base->>BinRest : GET /api/v3/klines
BinRest-->>Base : JSON payload + X-MBX-USED-WEIGHT-1M
Base->>RL : update_used_weight("spot_rest", weight)
Base-->>Spot : list or dict
Spot-->>App : result
App->>Fut : get_funding_rate_history(symbol, limit)
Fut->>Base : _get("/fapi/v1/fundingRate", params)
Base->>RL : acquire("futures_rest", 1.0)
RL-->>Base : allowed
Base->>BinRest : GET /fapi/v1/fundingRate
BinRest-->>Base : JSON payload
Base-->>Fut : list
Fut-->>App : result
```

**Diagram sources**
- [spot_client.py:19-44](file://exchange/spot_client.py#L19-L44)
- [futures_client.py:20-60](file://exchange/futures_client.py#L20-L60)
- [base_client.py:84-136](file://exchange/base_client.py#L84-L136)
- [rate_limiter.py:36-58](file://exchange/rate_limiter.py#L36-L58)

## Detailed Component Analysis

### Base REST Client
Responsibilities:
- Maintain a pooled aiohttp.ClientSession with connector limits
- Enforce concurrent request slots via asyncio.Semaphore(8)
- Implement bounded retries with exponential backoff and jitter
- Respect Retry-After headers when present
- Track and propagate Binance weight headers to the rate limiter
- Optionally synchronize local clock with exchange server time

Key behaviors:
- `_request` handles both JSON and raw responses
- Retries occur on HTTP 418/429/5xx and network errors
- Exponential delay capped at 8 seconds with random jitter
- Session creation uses TCPConnector(limit=16, limit_per_host=8, ttl_dns_cache=300)

```mermaid
flowchart TD
Start(["_request(path, params, timeout, raw)"]) --> BuildURL["Build URL from base_url + path"]
BuildURL --> EnsureSession["Ensure aiohttp.ClientSession"]
EnsureSession --> AcquireSlot["Acquire request slot (Semaphore)"]
AcquireSlot --> AcquireRL["Acquire rate limiter bucket"]
AcquireRL --> DoRequest["HTTP GET with timeout"]
DoRequest --> CheckStatus{"Status 418/429 or 5xx?"}
CheckStatus --> |Yes| RetryCheck{"Attempt < max_retries?"}
RetryCheck --> |No| RaiseError["Raise HTTP error"]
RetryCheck --> |Yes| ComputeDelay["Compute delay from Retry-After or exponential backoff"]
ComputeDelay --> Sleep["Sleep(delay)"]
Sleep --> AcquireRL
CheckStatus --> |No| ParseResponse["Parse JSON or return raw bytes"]
ParseResponse --> Return["Return response"]
```

**Diagram sources**
- [base_client.py:84-136](file://exchange/base_client.py#L84-L136)

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)

### Spot REST Client
Endpoints:
- Klines: `/api/v3/klines`
- 24h ticker: `/api/v3/ticker/24hr`
- All tickers: `/api/v3/ticker/24hr`
- Depth: `/api/v3/depth`
- Recent trades: `/api/v3/trades`
- Aggregate trades: `/api/v3/aggTrades`
- Exchange info: `/api/v3/exchangeInfo`

Data formats:
- Klines returns a list of candle arrays
- Tickers return dictionaries
- Depth returns order book snapshots
- Trades and aggregate trades return lists of trade objects
- Exchange info returns exchange configuration

Authentication:
- Public endpoints; no API key required

Usage example pattern:
- Initialize SpotClient with a shared RateLimiter
- Call methods like get_klines, get_ticker_24h, get_depth, get_trades, get_aggregate_trades, get_exchange_info

**Section sources**
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)

### Futures REST Client
Endpoints:
- Klines: `/fapi/v1/klines`
- 24h ticker: `/fapi/v1/ticker/24hr`
- All tickers: `/fapi/v1/ticker/24hr`
- Mark price: `/fapi/v1/premiumIndex`
- Open interest: `/fapi/v1/openInterest`
- Global long/short account ratio: `/futures/data/globalLongShortAccountRatio`
- Aggregate trades: `/fapi/v1/aggTrades`
- Funding rate history: `/fapi/v1/fundingRate`
- Depth: `/fapi/v1/depth`
- Exchange info: `/fapi/v1/exchangeInfo`

Data formats:
- Klines returns a list of candle arrays
- Tickers return dictionaries
- Mark price returns single or array depending on symbol parameter
- Open interest returns a dictionary
- Global ratio returns a list of historical ratios
- Funding rate history returns a list of funding records
- Depth returns order book snapshots
- Exchange info returns exchange configuration

Authentication:
- Public endpoints; no API key required

Usage example pattern:
- Initialize FuturesClient with a shared RateLimiter
- Call methods like get_mark_price, get_open_interest, get_global_long_short_account_ratio, get_funding_rate_history

**Section sources**
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)

### Enhanced WebSocket Manager
**Updated** The WebSocket Manager has been significantly enhanced with improved connection handling, error recovery, and exchange connectivity features.

Capabilities:
- Connects to Spot (`wss://stream.binance.com:9443`) and Futures (`wss://fstream.binance.com`)
- **Enhanced stream multiplexing** with support for combined URLs when multiple streams are provided
- **Improved connection lifecycle management** with atomic operations using lifecycle locks
- **Advanced error recovery** with exponential backoff up to 30 seconds and reconnect attempt tracking
- **Comprehensive status reporting** with per-market state tracking (SPOT/FUTURES)
- **Enhanced message handling** with handler task limits and dropped message counting
- **Stream chunking** with configurable `max_streams_per_conn` parameter for better resource management

**New Features:**
- **Atomic lifecycle operations** via `_lifecycle_lock` preventing race conditions during start/stop/restart
- **Per-market connection tracking** with `_connected_by_market` dictionary for granular status monitoring
- **Reconnect attempt monitoring** with `_reconnect_attempts` counter for operational visibility
- **Message drop protection** with `_dropped_messages` counter when handler queue exceeds threshold
- **Smart stream updates** that preserve live connections when only stream ordering changes
- **Combined stream URL support** via `_stream_url()` function for efficient multi-stream connections

Lifecycle Management:
- `start(spot_streams, futures_streams)`: Initializes or updates stream sets atomically without tearing down live sockets if only ordering changes
- `stop()`: Cancels all tasks and clears state with proper cleanup
- `restart()`: Stops and starts with current stream sets safely
- `add_handler/remove_handler`: Register/unregister async handlers safely

Connection Details:
- Uses websockets.connect with ping_interval=20 and ping_timeout=20
- Parses JSON messages and attaches `_market` field ("SPOT" or "FUTURES")
- Drops messages if handler task queue exceeds 1000, incrementing dropped_messages counter
- Implements exponential backoff starting at 1.0s and capping at 30.0s

```mermaid
sequenceDiagram
participant Orchestrator as "Orchestrator"
participant WS as "Enhanced WebSocketManager"
participant Conn as "websockets.connect"
participant Handler as "User Handlers"
Orchestrator->>WS : start(spot_streams, futures_streams)
WS->>WS : Acquire lifecycle lock
WS->>Conn : connect(Spot/Futures URL with combined streams)
Conn-->>WS : connected
loop For each incoming message
Conn-->>WS : raw message
WS->>WS : json.loads()
WS->>Handler : await handler(data)
alt Handler queue full
WS->>WS : Increment dropped_messages counter
end
end
Note over WS,Conn : On disconnect or error, exponential backoff reconnect with attempt tracking
```

**Diagram sources**
- [websocket_manager.py:68-124](file://exchange/websocket_manager.py#L68-L124)
- [websocket_manager.py:188-220](file://exchange/websocket_manager.py#L188-L220)

**Section sources**
- [websocket_manager.py:21-266](file://exchange/websocket_manager.py#L21-L266)

### Rate Limiter
Design:
- TokenBucket implements token replenishment over time and blocking acquire with timeout
- RateLimiter manages multiple named buckets
- Per-market default rates: spot ~20 tokens/sec, futures ~35 tokens/sec, others ~5 tokens/sec
- When Binance returns X-MBX-USED-WEIGHT-1M, update_used_weight reduces available tokens proportionally once usage approaches the limit

Behavior:
- acquire(name, tokens, timeout) blocks until tokens are available or timeout expires
- update_used_weight dynamically throttles a bucket based on observed weight usage

```mermaid
classDiagram
class TokenBucket {
+float rate
+int capacity
+float tokens
+float last
+consume(tokens) bool
+acquire(tokens, timeout) void
}
class RateLimiter {
-dict~str,TokenBucket~ _buckets
+bucket(name, rate) TokenBucket
+update_used_weight(name, used_weight, limit) void
+acquire(name, tokens, timeout) void
}
RateLimiter --> TokenBucket : "manages"
```

**Diagram sources**
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

**Section sources**
- [rate_limiter.py:1-58](file://exchange/rate_limiter.py#L1-L58)

### Market Discovery and Symbol Registry
MarketDiscovery:
- Fetches exchangeInfo from Spot and Futures public endpoints
- Filters symbols with status TRADING
- Extracts precision and min_notional filters
- Populates SymbolRegistry
- Logs events for observability

SymbolRegistry:
- Stores instrument metadata keyed by market:symbol
- Provides eligibility checks and listing utilities
- Supports refreshing eligibility and status

```mermaid
flowchart TD
Start(["discover_all()"]) --> FetchSpot["Fetch Spot exchangeInfo"]
FetchSpot --> FilterSpot["Filter TRADING symbols<br/>Extract filters"]
FilterSpot --> RegisterSpot["Register SPOT symbols"]
RegisterSpot --> FetchFutures["Fetch Futures exchangeInfo"]
FetchFutures --> FilterFutures["Filter TRADING symbols<br/>Extract filters"]
FilterFutures --> RegisterFutures["Register FUTURES symbols"]
RegisterFutures --> Result["Return counts"]
```

**Diagram sources**
- [market_discovery.py:57-202](file://exchange/market_discovery.py#L57-L202)
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)

**Section sources**
- [market_discovery.py:1-202](file://exchange/market_discovery.py#L1-L202)
- [symbol_registry.py:1-63](file://exchange/symbol_registry.py#L1-L63)

## Dependency Analysis
Coupling and cohesion:
- BasePublicClient depends on RateLimiter and aiohttp; it encapsulates retry, concurrency, and session management
- SpotClient and FuturesClient depend on BasePublicClient and RateLimiter; they define market-specific endpoints
- **Enhanced WebSocketManager** depends on RateLimiter and websockets; it isolates streaming concerns with improved resilience
- MarketDiscovery depends on RateLimiter, aiohttp, and SymbolRegistry; it orchestrates metadata fetching
- SymbolRegistry is self-contained and provides simple CRUD-like operations for instrument eligibility

External dependencies:
- aiohttp for HTTP requests
- websockets for streaming
- Standard library asyncio, logging, time, random

Potential circular dependencies:
- None detected among core modules; imports are one-directional from higher-level components to lower-level primitives.

```mermaid
graph LR
SpotClient --> BasePublicClient
FuturesClient --> BasePublicClient
BasePublicClient --> RateLimiter
WebSocketManager --> RateLimiter
MarketDiscovery --> RateLimiter
MarketDiscovery --> SymbolRegistry
```

**Diagram sources**
- [spot_client.py:6-7](file://exchange/spot_client.py#L6-L7)
- [futures_client.py:7-8](file://exchange/futures_client.py#L7-L8)
- [base_client.py:12](file://exchange/base_client.py#L12)
- [websocket_manager.py:17](file://exchange/websocket_manager.py#L17)
- [market_discovery.py:16-17](file://exchange/market_discovery.py#L16-L17)

**Section sources**
- [spot_client.py:1-44](file://exchange/spot_client.py#L1-L44)
- [futures_client.py:1-60](file://exchange/futures_client.py#L1-L60)
- [base_client.py:1-136](file://exchange/base_client.py#L1-L136)
- [websocket_manager.py:1-266](file://exchange/websocket_manager.py#L1-L266)
- [market_discovery.py:1-202](file://exchange/market_discovery.py#L1-L202)
- [symbol_registry.py:1-63](file://exchange/symbol_registry.py#L1-L63)

## Performance Considerations
- Connection pooling: BasePublicClient uses aiohttp.TCPConnector with limit=16 and limit_per_host=8; DNS cache TTL is 300 seconds.
- Concurrency control: Semaphore(8) limits concurrent REST requests per client instance.
- **Enhanced WebSocket performance**: 
  - Stream chunking with configurable `max_streams_per_conn` prevents overwhelming connections
  - Handler task limits (1000) prevent unbounded memory growth
  - Atomic lifecycle operations reduce contention during start/stop cycles
  - Per-market connection tracking enables targeted monitoring and optimization
- Reconnection strategy: Exponential backoff capped at 30 seconds avoids thundering herds during outages.
- Rate limiting: Token buckets adapt to Binance weight headers; spot and futures have different base rates.
- Memory management: Close sessions explicitly via close() methods; Enhanced WebSocketManager.stop() cancels and gathers tasks to release resources efficiently.
- High-frequency trading tips:
  - Share a single RateLimiter across clients to coordinate quotas
  - Prefer combined WebSocket streams to reduce connection overhead
  - Monitor enhanced status_snapshot() for LIVE/PARTIAL/STALE states and adjust processing accordingly
  - Use server time synchronization to avoid stale timestamp assumptions
  - Leverage reconnect_attempts and dropped_messages counters for operational insights

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- HTTP 429/418 or 5xx responses:
  - BasePublicClient retries with exponential backoff and respects Retry-After headers
  - Rate limiter may throttle further when X-MBX-USED-WEIGHT-1M approaches limits
  - Check logs for warnings about retries and weight updates
- **Enhanced WebSocket disconnections**:
  - Enhanced WebSocketManager automatically reconnects with exponential backoff (1.0s to 30.0s)
  - Status snapshot will show RECONNECTING or STALE while recovering
  - Dropped messages counter increases if handler queue is saturated
  - Reconnect attempts are tracked for operational visibility
  - Per-market status allows targeted troubleshooting of specific exchanges
- Clock drift:
  - BasePublicClient.sync_clock_if_due attempts to align with exchange time
  - Large offsets trigger warnings; consider using exchange time for critical checks
- Network failures:
  - Both REST and discovery layers implement bounded retries
  - Persistent failures raise exceptions after exhausting retries
- Resource leaks:
  - Ensure BasePublicClient.close(), MarketDiscovery.close(), and Enhanced WebSocketManager.stop() are called during shutdown
  - Enhanced WebSocketManager properly cleans up handler tasks and connection tracking

**Enhanced Monitoring Capabilities:**
- Use Enhanced WebSocketManager.status_snapshot() to monitor:
  - `active_connections`: Total active WebSocket connections across markets
  - `reconnect_attempts`: Number of reconnection attempts for operational visibility
  - `dropped_messages`: Count of messages dropped due to handler queue saturation
  - `markets`: Per-market detailed status including SPOT and FUTURES states
  - `message_age_ms`: Overall message freshness indicator
- Inspect logs for exchange_metadata_failed and market_symbols_discovered events from MarketDiscovery
- Validate that RateLimiter.update_used_weight is invoked when Binance returns weight headers

**Section sources**
- [base_client.py:91-127](file://exchange/base_client.py#L91-L127)
- [websocket_manager.py:111-124](file://exchange/websocket_manager.py#L111-L124)
- [websocket_manager.py:150-186](file://exchange/websocket_manager.py#L150-L186)
- [websocket_manager.py:188-220](file://exchange/websocket_manager.py#L188-L220)
- [market_discovery.py:57-88](file://exchange/market_discovery.py#L57-L88)

## Conclusion
The exchange integration layer provides a robust, modular foundation for interacting with Binance Spot and USDⓈ-M Futures public APIs. BasePublicClient centralizes retry, concurrency, session pooling, and clock synchronization. SpotClient and FuturesClient expose market-specific endpoints with consistent behavior. **The enhanced WebSocketManager delivers resilient, multiplexed streaming with comprehensive status reporting, improved connection handling, and advanced error recovery capabilities.** RateLimiter coordinates throttling and adapts to Binance's weight headers. MarketDiscovery and SymbolRegistry enable efficient instrument eligibility management. Together, these components support reliable, scalable market data ingestion suitable for analytical and trading workflows, with the latest enhancements providing superior resilience and operational visibility for production environments.

[No sources needed since this section summarizes without analyzing specific files]