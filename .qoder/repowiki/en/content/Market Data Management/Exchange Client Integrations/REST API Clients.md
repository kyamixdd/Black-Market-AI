# REST API Clients

<cite>
**Referenced Files in This Document**
- [base_client.py](file://exchange/base_client.py)
- [spot_client.py](file://exchange/spot_client.py)
- [futures_client.py](file://exchange/futures_client.py)
- [rate_limiter.py](file://exchange/rate_limiter.py)
- [websocket_manager.py](file://exchange/websocket_manager.py)
- [market_discovery.py](file://exchange/market_discovery.py)
- [test_exchange.py](file://tests/test_exchange.py)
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
This document explains the REST API client layer used to communicate with Binance Spot and USDⓈ-M Futures public endpoints. The implementation is asynchronous, uses a shared base client for connection management, retry logic, rate limiting, and clock synchronization, and exposes market data methods for both Spot and Futures markets.

The current repository provides:
- A reusable base REST client with bounded retries, exponential backoff, request concurrency control, and optional exchange clock synchronization.
- A Spot client for public Spot market data.
- A Futures client for public USDⓈ-M Futures market data, including funding rate and mark price endpoints.
- A token-bucket rate limiter that adapts to Binance weight headers.

Authentication, private endpoint signing, order placement, account management, leverage management, and position tracking are not implemented in these files. They are documented here as future integration points based on the existing architecture.

## Project Structure
The REST client code lives under the `exchange` package. The most relevant files are:
- `base_client.py`: Shared async HTTP client behavior.
- `spot_client.py`: Binance Spot public REST endpoints.
- `futures_client.py`: Binance USDⓈ-M Futures public REST endpoints.
- `rate_limiter.py`: Token-bucket rate limiter and Binance weight handling.
- `websocket_manager.py`: WebSocket stream URL helpers referenced by tests.
- `market_discovery.py`: Public metadata discovery using Spot exchange info.
- `tests/test_exchange.py`: Smoke tests exercising Spot and Futures clients.

```mermaid
graph TB
subgraph "Exchange Package"
Base["BasePublicClient<br/>HTTP, retries, session, clock sync"]
Spot["SpotClient<br/>Binance Spot public REST"]
Futures["FuturesClient<br/>Binance USDⓈ-M Futures public REST"]
Limiter["RateLimiter<br/>Token bucket + weight adaptation"]
Discovery["MarketDiscovery<br/>Uses Spot exchangeInfo"]
WS["WebSocketManager<br/>Stream URL helpers"]
end
Spot --> Base
Futures --> Base
Base --> Limiter
Discovery --> Spot
WS -. "referenced by tests" .- Spot
WS -. "referenced by tests" .- Futures
```

**Diagram sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:95-121](file://exchange/market_discovery.py#L95-L121)
- [websocket_manager.py:1-200](file://exchange/websocket_manager.py)

**Section sources**
- [base_client.py:1-136](file://exchange/base_client.py#L1-L136)
- [spot_client.py:1-44](file://exchange/spot_client.py#L1-L44)
- [futures_client.py:1-60](file://exchange/futures_client.py#L1-L60)
- [rate_limiter.py:1-58](file://exchange/rate_limiter.py#L1-L58)
- [market_discovery.py:95-121](file://exchange/market_discovery.py#L95-L121)
- [websocket_manager.py:1-200](file://exchange/websocket_manager.py)
- [test_exchange.py:1-45](file://tests/test_exchange.py#L1-L45)

## Core Components
This section summarizes the responsibilities of each core component.

### BasePublicClient
- Manages an `aiohttp.ClientSession` with connection pooling.
- Limits concurrent requests per client instance.
- Implements bounded retries with exponential backoff and jitter.
- Parses Binance `X-MBX-USED-WEIGHT-1M` headers and forwards them to the rate limiter.
- Optionally synchronizes local time with Binance server time.
- Provides `_get` and `_get_raw` helpers for JSON or raw bytes responses.

Key behaviors:
- Connection pooling: TCP connector limits total connections and per-host connections.
- Concurrency: semaphore limits simultaneous requests.
- Retries: handles 418, 429, and 5xx errors; respects `Retry-After`; otherwise uses exponential backoff with jitter.
- Clock sync: calls `/api/v3/time` (Spot) or `/fapi/v1/time` (Futures) to compute offset.

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)

### RateLimiter and TokenBucket
- TokenBucket implements token replenishment over time and blocking acquisition with timeout.
- RateLimiter maintains named buckets and adapts rates when Binance reports high weight usage.
- Default acquire rates differ by prefix: spot vs futures vs generic.
- Weight adaptation reduces available tokens when `X-MBX-USED-WEIGHT-1M` approaches the limit.

**Section sources**
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

### SpotClient
- Inherits from BasePublicClient.
- Targets Binance Spot public REST base URL.
- Exposes klines, 24h ticker, all tickers, depth, trades, aggregate trades, and exchange info.

**Section sources**
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)

### FuturesClient
- Inherits from BasePublicClient.
- Targets Binance USDⓈ-M Futures public REST base URL.
- Exposes klines, 24h ticker, all tickers, mark price, open interest, global long-short ratio, aggregate trades, funding rate history, depth, and exchange info.

**Section sources**
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)

## Architecture Overview
The REST client architecture follows a layered design:
- Consumers call SpotClient or FuturesClient methods.
- Each method builds parameters and delegates to BasePublicClient._get.
- BasePublicClient manages the HTTP session, rate limiting, retries, and response parsing.
- RateLimiter controls request pacing and adapts to Binance weight headers.

```mermaid
sequenceDiagram
participant Caller as "Caller Code"
participant Spot as "SpotClient"
participant Futures as "FuturesClient"
participant Base as "BasePublicClient"
participant Limiter as "RateLimiter"
participant Session as "aiohttp.ClientSession"
participant Binance as "Binance REST API"
Caller->>Spot : get_klines(symbol, interval, ...)
Spot->>Base : _get("/api/v3/klines", params)
Base->>Limiter : acquire("spot_rest", tokens=1.0)
Limiter-->>Base : allowed
Base->>Session : GET url with params
Session->>Binance : HTTP request
Binance-->>Session : HTTP response + X-MBX-USED-WEIGHT-1M
Session-->>Base : JSON or bytes
Base->>Limiter : update_used_weight(name, weight)
Base-->>Spot : parsed result
Spot-->>Caller : list or dict
```

**Diagram sources**
- [spot_client.py:19-26](file://exchange/spot_client.py#L19-L26)
- [base_client.py:84-131](file://exchange/base_client.py#L84-L131)
- [rate_limiter.py:47-58](file://exchange/rate_limiter.py#L47-L58)

## Detailed Component Analysis

### BasePublicClient Analysis
BasePublicClient centralizes HTTP concerns:
- Session lifecycle: creates and closes aiohttp sessions.
- Request pipeline: URL construction, parameter passing, timeout configuration.
- Retry strategy: fixed maximum attempts, status-based retry conditions, jittered exponential backoff.
- Rate limiting integration: acquires tokens before each request and updates weights from headers.
- Clock synchronization: computes exchange offset and warns if drift exceeds threshold.

```mermaid
flowchart TD
Start(["Request Entry"]) --> BuildURL["Build URL and Params"]
BuildURL --> EnsureSession["Ensure ClientSession"]
EnsureSession --> Acquire["Acquire RateLimiter Token"]
Acquire --> SendRequest["Send HTTP GET"]
SendRequest --> CheckStatus{"Status 418/429 or 5xx?"}
CheckStatus --> |Yes| RetryCheck{"Attempts Left?"}
RetryCheck --> |No| RaiseError["Raise HTTP Error"]
RetryCheck --> |Yes| ComputeDelay["Compute Delay<br/>Retry-After or Backoff"]
ComputeDelay --> Sleep["Sleep Delay"]
Sleep --> SendRequest
CheckStatus --> |No| ParseResponse["Parse JSON or Raw Bytes"]
ParseResponse --> UpdateWeight["Update Used Weight"]
UpdateWeight --> ReturnResult["Return Result"]
RaiseError --> End(["Exit"])
ReturnResult --> End
```

**Diagram sources**
- [base_client.py:84-131](file://exchange/base_client.py#L84-L131)

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)

### SpotClient Analysis
SpotClient wraps Binance Spot public REST endpoints:
- Klines: supports symbol, interval, start/end timestamps, and limit.
- Tickers: single-symbol and all-ticker endpoints.
- Depth: order book snapshot.
- Trades and aggregate trades: recent trade history.
- Exchange info: trading rules and symbols.

Usage pattern:
- Initialize with a shared RateLimiter.
- Call methods with required parameters.
- Handle returned dicts or lists according to Binance documentation.

Example initialization and usage flow:
```mermaid
sequenceDiagram
participant App as "Application"
participant Limiter as "RateLimiter"
participant Client as "SpotClient"
App->>Limiter : create()
App->>Client : SpotClient(limiter)
App->>Client : get_exchange_info()
Client-->>App : exchange metadata
App->>Client : close()
```

**Diagram sources**
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [test_exchange.py:14-23](file://tests/test_exchange.py#L14-L23)

**Section sources**
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [test_exchange.py:14-23](file://tests/test_exchange.py#L14-L23)

### FuturesClient Analysis
FuturesClient wraps Binance USDⓈ-M Futures public REST endpoints:
- Klines: same pattern as Spot but under Futures paths.
- Tickers: single and all.
- Mark price: premium index for funding calculations.
- Open interest: market participation metric.
- Global long-short account ratio: sentiment indicator.
- Aggregate trades: aggregated trade stream data.
- Funding rate history: historical funding rates.
- Depth and exchange info: order book and trading rules.

Example initialization and usage flow:
```mermaid
sequenceDiagram
participant App as "Application"
participant Limiter as "RateLimiter"
participant Client as "FuturesClient"
App->>Limiter : create()
App->>Client : FuturesClient(limiter)
App->>Client : get_funding_rate_history(symbol, limit)
Client-->>App : funding rate records
App->>Client : close()
```

**Diagram sources**
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [test_exchange.py:25-34](file://tests/test_exchange.py#L25-L34)

**Section sources**
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [test_exchange.py:25-34](file://tests/test_exchange.py#L25-L34)

### RateLimiter Analysis
RateLimiter provides:
- Named token buckets with default rates based on client name prefixes.
- Adaptive throttling when Binance reports high weight usage via `update_used_weight`.
- Blocking acquisition with configurable timeout.

Behavioral notes:
- Spot buckets use a lower default rate than Futures buckets.
- Weight adaptation reduces token availability proportionally as usage approaches the limit.

**Section sources**
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

### Market Discovery Integration
MarketDiscovery uses Spot exchange info to build a symbol registry:
- Calls Spot exchange info endpoint.
- Filters non-trading symbols.
- Extracts filters such as lot size and price filter.
- Computes precision, tick size, step size, and minimum notional.

```mermaid
flowchart TD
Start(["Discover All Markets"]) --> GetSpot["Call Spot exchangeInfo"]
GetSpot --> FilterSymbols["Filter Trading Symbols"]
FilterSymbols --> ExtractFilters["Extract LOT_SIZE and PRICE_FILTER"]
ExtractFilters --> BuildRegistry["Populate Symbol Registry"]
BuildRegistry --> Count["Return Counts"]
```

**Diagram sources**
- [market_discovery.py:95-121](file://exchange/market_discovery.py#L95-L121)

**Section sources**
- [market_discovery.py:95-121](file://exchange/market_discovery.py#L95-L121)

### WebSocket Manager Reference
Tests reference WebSocket stream URL helpers for Spot and Futures:
- Spot single-stream URLs use the raw stream endpoint.
- Futures combined-stream URLs use the combined stream endpoint.

This indicates the broader exchange integration includes both REST and WebSocket layers, although authentication and private streams are not covered by the current REST client files.

**Section sources**
- [websocket_manager.py:1-200](file://exchange/websocket_manager.py)
- [test_exchange_websocket_urls.py:1-14](file://tests/test_exchange_websocket_urls.py#L1-L14)

## Dependency Analysis
The following diagram shows how components depend on each other:

```mermaid
classDiagram
class BasePublicClient {
+now_ms() int
+sync_clock_if_due(interval_seconds) bool
+close() void
-_ensure_session() ClientSession
-_request(path, params, timeout, raw) Any
+_get(path, params, timeout) Any
+_get_raw(path, params, timeout) bytes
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
class RateLimiter {
+bucket(name, rate) TokenBucket
+update_used_weight(name, used_weight, limit) void
+acquire(name, tokens, timeout) void
}
class TokenBucket {
+consume(tokens) bool
+acquire(tokens, timeout) void
}
SpotClient --|> BasePublicClient
FuturesClient --|> BasePublicClient
BasePublicClient --> RateLimiter : "uses"
RateLimiter --> TokenBucket : "manages"
```

**Diagram sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

## Performance Considerations
- Connection pooling: BasePublicClient configures a TCP connector with global and per-host limits. Reuse sessions to avoid overhead.
- Request concurrency: An internal semaphore limits concurrent requests per client instance.
- Retry and backoff: Bounded retries with exponential backoff and jitter reduce transient failure impact.
- Rate limiting: Token-bucket pacing prevents exceeding Binance limits; weight adaptation further throttles when near capacity.
- Clock synchronization: Reduces timestamp-related issues for time-sensitive operations.
- Response parsing: JSON parsing is performed after successful responses; raw bytes are available for custom processing.

Recommendations:
- Share a single RateLimiter across clients to coordinate global pacing.
- Close clients when no longer needed to release sessions.
- Use appropriate timeouts for different endpoints.
- Monitor Binance weight headers and adjust application-level caching accordingly.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Rate limit errors: If you see 429 or 418 responses, the client retries automatically. Check logs for retry messages and consider reducing request frequency or increasing timeout.
- High weight usage: When Binance reports high weight usage, the rate limiter reduces token availability. Reduce parallelism or batch requests.
- Network failures: Connection errors trigger retries with jitter. Verify DNS, proxy settings, and network stability.
- Clock drift: Large offsets between local time and exchange time trigger warnings. Ensure system time is synchronized.
- Endpoint failures: Non-retryable HTTP errors are raised after exhausting retries. Inspect status codes and response bodies.

Operational tips:
- Use `client.close()` to release resources.
- Log and monitor retry events and weight updates.
- Validate response structures before downstream processing.

**Section sources**
- [base_client.py:84-131](file://exchange/base_client.py#L84-L131)
- [rate_limiter.py:47-58](file://exchange/rate_limiter.py#L47-L58)

## Conclusion
The current REST client layer provides a robust foundation for accessing Binance Spot and USDⓈ-M Futures public market data. It shares common HTTP behavior through BasePublicClient, integrates rate limiting and weight adaptation, and offers focused APIs for Spot and Futures endpoints. Authentication, private endpoints, order placement, account management, leverage management, and position tracking are not present in these files and would require extending the base client with signed request support and additional endpoints.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Client Initialization Examples
- Spot client initialization and closing:
  - Create a RateLimiter.
  - Instantiate SpotClient with the limiter.
  - Call public methods like `get_exchange_info`.
  - Close the client.

- Futures client initialization and closing:
  - Create a RateLimiter.
  - Instantiate FuturesClient with the limiter.
  - Call public methods like `get_funding_rate_history`.
  - Close the client.

These flows are validated by smoke tests.

**Section sources**
- [test_exchange.py:14-34](file://tests/test_exchange.py#L14-L34)

### Making Authenticated Requests
Current scope:
- The provided clients are public-only and do not implement authentication or request signing.

Future extension guidance:
- Extend BasePublicClient to support authenticated requests.
- Add signature generation for HMAC-SHA256 using API keys and secrets.
- Inject signatures into query parameters or headers as required by Binance.
- Separate public and private client classes or add an auth mode flag.

[No sources needed since this section describes future work not present in the codebase]

### Handling Different Response Formats
- JSON responses: Returned by default from `_get`.
- Raw bytes: Available via `_get_raw` for binary or custom payloads.
- Downstream consumers should validate expected structures (lists, dicts) before processing.

**Section sources**
- [base_client.py:129-135](file://exchange/base_client.py#L129-L135)

### Implementing Custom API Endpoints
To add a new public endpoint:
- Add a method to SpotClient or FuturesClient.
- Construct parameters and delegate to `_get`.
- Return typed results consistent with Binance documentation.

Example pattern:
- Method signature with required parameters.
- Parameter dictionary construction.
- Call `_get` with the endpoint path and parameters.

**Section sources**
- [spot_client.py:19-44](file://exchange/spot_client.py#L19-L44)
- [futures_client.py:20-60](file://exchange/futures_client.py#L20-L60)