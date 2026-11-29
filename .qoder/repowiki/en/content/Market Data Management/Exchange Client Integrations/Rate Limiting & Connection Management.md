# Rate Limiting & Connection Management

<cite>
**Referenced Files in This Document**   
- [exchange/rate_limiter.py](file://exchange/rate_limiter.py)
- [exchange/base_client.py](file://exchange/base_client.py)
- [exchange/websocket_manager.py](file://exchange/websocket_manager.py)
- [database/connection.py](file://database/connection.py)
- [core/observability.py](file://core/observability.py)
- [src_tauri/backend/main.py](file://src_tauri/backend/main.py)
- [src_tauri/backend/api/websocket/manager.py](file://src_tauri/backend/api/websocket/manager.py)
- [config.py](file://config.py)
- [blackmarket-desktop/src-tauri/src/backend.rs](file://blackmarket-desktop/src-tauri/src/backend.rs)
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
This document explains the rate limiting and connection management system used by the application for external exchange access, internal API protection, WebSocket streaming, and database connectivity. It covers:

- Token bucket algorithm implementation for API rate limiting
- Weight-based request throttling and quota management
- Connection pool configuration, reuse strategies, and resource cleanup
- Request queuing mechanisms for burst traffic and fair access
- Configuration examples for rate limits and quotas
- Monitoring and alerting for rate limit violations and connection issues
- Connection timeout handling, socket optimization, and memory management for long-running operations

The goal is to make these systems understandable for both developers and operators while providing actionable guidance for tuning and troubleshooting.

## Project Structure
The relevant components are spread across exchange clients, backend API middleware, WebSocket managers, database connection management, observability, and desktop process supervision.

```mermaid
graph TB
subgraph "Exchange Layer"
RL["TokenBucket / RateLimiter"]
RPC["BasePublicClient"]
WSM["WebSocketManager (Binance)"]
end
subgraph "Backend API"
MWS["FastAPI Middleware<br/>Auth + Rate Limit"]
WSAPI["WebSocketManager (Frontend)"]
SSE["SSE Event Stream"]
end
subgraph "Data Layer"
DB["Database (SQLite)"]
OBS["Observability & SQL Write Observer"]
end
subgraph "Desktop Supervisor"
SUP["BackendSupervisor (Rust)"]
end
RL --> RPC
RPC --> RL
WSM --> RL
MWS --> DB
WSAPI --> DB
DB --> OBS
SUP --> MWS
```

**Diagram sources**
- [exchange/rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [exchange/base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [exchange/websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [src_tauri/backend/main.py:236-347](file://src_tauri/backend/main.py#L236-L347)
- [src_tauri/backend/api/websocket/manager.py:87-340](file://src_tauri/backend/api/websocket/manager.py#L87-L340)
- [database/connection.py:18-183](file://database/connection.py#L18-L183)
- [core/observability.py:90-215](file://core/observability.py#L90-L215)
- [blackmarket-desktop/src-tauri/src/backend.rs:701-735](file://blackmarket-desktop/src-tauri/src/backend.rs#L701-L735)

**Section sources**
- [exchange/rate_limiter.py:1-58](file://exchange/rate_limiter.py#L1-L58)
- [exchange/base_client.py:1-136](file://exchange/base_client.py#L1-L136)
- [exchange/websocket_manager.py:1-266](file://exchange/websocket_manager.py#L1-L266)
- [database/connection.py:1-199](file://database/connection.py#L1-L199)
- [core/observability.py:1-216](file://core/observability.py#L1-L216)
- [src_tauri/backend/main.py:236-435](file://src_tauri/backend/main.py#L236-L435)
- [src_tauri/backend/api/websocket/manager.py:1-350](file://src_tauri/backend/api/websocket/manager.py#L1-L350)
- [config.py:88-103](file://config.py#L88-L103)
- [blackmarket-desktop/src-tauri/src/backend.rs:701-735](file://blackmarket-desktop/src-tauri/src/backend.rs#L701-L735)

## Core Components
- Token bucket rate limiter with per-bucket weights and adaptive throttling based on exchange headers
- REST client with bounded retries, concurrency control, session pooling, and clock synchronization
- Binance WebSocket manager with stream multiplexing, reconnection backoff, and message dispatch limits
- Backend API fixed-window rate limiter and authentication middleware
- Frontend WebSocket manager with channel subscriptions, outbox queues, and graceful shutdown
- SQLite connection manager with engine lifecycle, PRAGMA tuning, and write observation
- Observability layer with structured logging and redaction

**Section sources**
- [exchange/rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [exchange/base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [exchange/websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [src_tauri/backend/main.py:236-347](file://src_tauri/backend/main.py#L236-L347)
- [src_tauri/backend/api/websocket/manager.py:87-340](file://src_tauri/backend/api/websocket/manager.py#L87-L340)
- [database/connection.py:18-183](file://database/connection.py#L18-L183)
- [core/observability.py:36-78](file://core/observability.py#L36-L78)

## Architecture Overview
The system enforces rate limits at multiple layers:

- External API calls are throttled using a token bucket that adapts to exchange-provided weight usage.
- Internal HTTP requests are protected by a fixed-window counter per client host.
- WebSocket connections are authenticated and rate-limited before acceptance.
- Database writes are observed and aggregated without exposing sensitive SQL content.

```mermaid
sequenceDiagram
participant Client as "Caller"
participant API as "FastAPI Middleware"
participant REST as "BasePublicClient"
participant RL as "RateLimiter"
participant Exchange as "Binance REST"
participant WS as "WebSocketManager"
participant DB as "Database"
participant OBS as "Observability"
Client->>API : HTTP Request
API->>API : Fixed-window rate limit check
API-->>Client : 429 if exceeded
API->>REST : Execute REST call
REST->>RL : acquire(name, tokens=1.0)
RL-->>REST : allow or wait
REST->>Exchange : GET path
Exchange-->>REST : Response + X-MBX-USED-WEIGHT-1M
REST->>RL : update_used_weight(name, used_weight)
REST-->>API : JSON response
API-->>Client : Success response
Note over WS,DB : WebSocket streams and DB writes are monitored via observers
```

**Diagram sources**
- [src_tauri/backend/main.py:236-347](file://src_tauri/backend/main.py#L236-L347)
- [exchange/base_client.py:84-127](file://exchange/base_client.py#L84-L127)
- [exchange/rate_limiter.py:36-58](file://exchange/rate_limiter.py#L36-L58)

**Section sources**
- [src_tauri/backend/main.py:236-347](file://src_tauri/backend/main.py#L236-L347)
- [exchange/base_client.py:84-127](file://exchange/base_client.py#L84-L127)
- [exchange/rate_limiter.py:36-58](file://exchange/rate_limiter.py#L36-L58)

## Detailed Component Analysis

### Token Bucket Algorithm and Weight-Based Throttling
The token bucket implementation provides:

- A simple `consume` method that refills tokens based on elapsed time and deducts them when available.
- An async `acquire` method that waits until tokens are available or a timeout expires.
- A multi-bucket `RateLimiter` that creates buckets per name and supports dynamic rate selection based on market type.
- Weight-based throttling: when the exchange reports high used weight, the limiter reduces bucket tokens proportionally to avoid exceeding limits.

```mermaid
flowchart TD
Start(["Request"]) --> CheckTokens["Check tokens >= required?"]
CheckTokens --> |Yes| Consume["Consume tokens"]
CheckTokens --> |No| Wait["Sleep until refill or timeout"]
Wait --> Refill["Refill tokens based on elapsed time"]
Refill --> CheckTokens
Consume --> Allow["Allow request"]
Wait --> Timeout{"Timeout reached?"}
Timeout --> |Yes| Reject["Raise TimeoutError"]
Timeout --> |No| CheckTokens
```

**Diagram sources**
- [exchange/rate_limiter.py:8-34](file://exchange/rate_limiter.py#L8-L34)

Key behaviors:
- Default capacity is derived from rate; explicit capacity can be provided.
- Adaptive rates: spot vs futures vs websocket_conn use different base rates.
- Weight-based throttling adjusts bucket tokens when near exchange limits.

**Section sources**
- [exchange/rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

### REST Client: Connection Pooling, Retries, and Clock Sync
The REST client manages:

- Session pooling via aiohttp with connector limits and DNS TTL.
- Bounded concurrency using an asyncio semaphore.
- Exponential backoff with jitter for retries on network errors and server errors.
- Respect for Retry-After headers when present.
- Clock synchronization with the exchange to ensure consistent timestamps.

```mermaid
sequenceDiagram
participant Client as "BasePublicClient"
participant Session as "aiohttp.ClientSession"
participant Limiter as "RateLimiter"
participant Exchange as "Binance REST"
Client->>Client : _ensure_session()
Client->>Limiter : acquire("name_rest", 1.0)
Limiter-->>Client : allowed
Client->>Session : GET path
Session->>Exchange : HTTP request
Exchange-->>Session : Response + Used-Weight header
Session-->>Client : Response
Client->>Limiter : update_used_weight(name, used_weight)
alt Error or 4xx/5xx
Client->>Client : compute delay (Retry-After or exponential backoff)
Client->>Limiter : acquire again after delay
else Success
Client-->>Caller : JSON or raw bytes
end
```

**Diagram sources**
- [exchange/base_client.py:73-127](file://exchange/base_client.py#L73-L127)
- [exchange/rate_limiter.py:47-58](file://exchange/rate_limiter.py#L47-L58)

Important details:
- Connector limits: total connections and per-host limits are set to prevent overload.
- Timeout handling: aiohttp.ClientTimeout wraps request timeouts.
- Retry strategy: capped attempts with randomized jitter and respect for Retry-After.
- Clock sync: periodic refresh of local-to-exchange offset with fallback behavior.

**Section sources**
- [exchange/base_client.py:17-136](file://exchange/base_client.py#L17-L136)

### WebSocket Manager: Stream Multiplexing and Reconnection
The Binance WebSocket manager handles:

- Stream chunking per connection to balance load.
- Automatic reconnection with exponential backoff.
- Message dispatch with handler task limits to avoid overwhelming consumers.
- Freshness tracking per market and overall status reporting.

```mermaid
stateDiagram-v2
[*] --> OFFLINE
OFFLINE --> RECONNECTING : "start()"
RECONNECTING --> LIVE : "connected + fresh messages"
LIVE --> STALE : "no recent messages"
STALE --> RECONNECTING : "timeout"
LIVE --> PARTIAL : "one market stale/offline"
PARTIAL --> LIVE : "all markets live"
PARTIAL --> STALE : "partial becomes stale"
STALE --> PARTIAL : "some markets recover"
```

**Diagram sources**
- [exchange/websocket_manager.py:125-186](file://exchange/websocket_manager.py#L125-L186)

Operational notes:
- Ping interval and timeout are configured for liveness checks.
- Handler tasks are limited to prevent queue buildup.
- Status snapshot exposes state, message age, reconnect attempts, and active streams.

**Section sources**
- [exchange/websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)

### Backend API Rate Limiting and Authentication
The FastAPI middleware enforces:

- Fixed-window sliding counter per client host for HTTP endpoints.
- Loopback-only policy unless explicitly enabled.
- Bearer token authentication for protected routes.
- Structured request observability with safe path extraction and duration metrics.

```mermaid
flowchart TD
Req["Incoming HTTP Request"] --> CheckHost["Extract client host"]
CheckHost --> RateLimit["Fixed-window rate limit check"]
RateLimit --> |Exceeded| Return429["Return 429 with Retry-After"]
RateLimit --> RemoteCheck{"Remote access allowed?"}
RemoteCheck --> |No| Return403["Return 403"]
RemoteCheck --> |Yes| AuthCheck{"Bearer token valid?"}
AuthCheck --> |No| Return401["Return 401"]
AuthCheck --> |Yes| Route["Call route handler"]
Route --> Observe["Log structured event"]
Observe --> Resp["Return response"]
```

**Diagram sources**
- [src_tauri/backend/main.py:236-347](file://src_tauri/backend/main.py#L236-L347)

Configuration highlights:
- Window size and limits are configurable via environment variables.
- Sweep intervals clean up expired buckets to bound memory growth.

**Section sources**
- [src_tauri/backend/main.py:236-347](file://src_tauri/backend/main.py#L236-L347)

### Frontend WebSocket Manager: Subscription and Outbox Queues
The frontend WebSocket manager provides:

- Channel-based subscriptions mapped to event types.
- Per-connection outbox queues with bounded sizes.
- Graceful disconnect handling and send loop cancellation.
- Statistics for monitoring active connections and channel distribution.

```mermaid
classDiagram
class WebSocketManager {
+is_running bool
+start() void
+shutdown() void
+connect(websocket) string
+disconnect(websocket) void
+handle_message(websocket, message) void
+get_stats() dict
}
class EventBus {
+subscribe(event_type, callback) void
+unsubscribe_all(callback) void
}
WebSocketManager --> EventBus : "subscribes to events"
```

**Diagram sources**
- [src_tauri/backend/api/websocket/manager.py:87-340](file://src_tauri/backend/api/websocket/manager.py#L87-L340)

Behavioral notes:
- High-frequency market updates may evict older messages to keep the latest data flowing.
- Slow clients trigger warnings and disconnections to protect server resources.

**Section sources**
- [src_tauri/backend/api/websocket/manager.py:87-340](file://src_tauri/backend/api/websocket/manager.py#L87-L340)

### Database Connection Management and Resource Cleanup
The database module manages:

- Engine creation with thread-safety and SQLite-specific PRAGMAs for performance and integrity.
- Session maker initialization and lazy loading.
- Integrity checks and foreign key validation for SQLite.
- Lifecycle methods to dispose engines and release file locks.

```mermaid
flowchart TD
Init["Database(url)"] --> Engine["Create Engine"]
Engine --> Configure["Configure SQLite PRAGMAs"]
Configure --> SessionMaker["Create Session Maker"]
SessionMaker --> Use["Use Sessions"]
Use --> Health["Health Check"]
Use --> Close["Dispose Engine"]
```

**Diagram sources**
- [database/connection.py:18-57](file://database/connection.py#L18-L57)
- [database/connection.py:176-183](file://database/connection.py#L176-L183)

Resource cleanup:
- The close method disposes the engine and clears session maker references.
- Integrity checks help detect corruption early.

**Section sources**
- [database/connection.py:18-183](file://database/connection.py#L18-L183)

### Observability and Structured Logging
The observability layer provides:

- Redaction of sensitive fields in log messages and extra fields.
- JSON formatter for structured logs.
- SQL write observer aggregating successful writes and reporting failures without exposing SQL values.

```mermaid
classDiagram
class JsonLogFormatter {
+format(record) str
}
class SQLWriteObserver {
-_lock Lock
-_window_counts Counter
-_total_successful int
-_total_failed int
+record_success(operation, table, duration_ms, row_count) void
+record_failure() void
+flush(force) void
+snapshot() dict
}
class Observability {
+configure_structured_logging(level) void
+log_event(logger, level, event, **fields) void
+instrument_sql_engine(engine) SQLWriteObserver
}
Observability --> JsonLogFormatter : "uses"
Observability --> SQLWriteObserver : "creates"
```

**Diagram sources**
- [core/observability.py:36-78](file://core/observability.py#L36-L78)
- [core/observability.py:90-215](file://core/observability.py#L90-L215)

**Section sources**
- [core/observability.py:1-216](file://core/observability.py#L1-L216)

## Dependency Analysis
The following diagram shows how components depend on each other:

```mermaid
graph LR
RL["exchange/rate_limiter.py"] --> RPC["exchange/base_client.py"]
RL --> WSM["exchange/websocket_manager.py"]
RPC --> RL
WSM --> RL
MWS["src_tauri/backend/main.py"] --> DB["database/connection.py"]
WSAPI["src_tauri/backend/api/websocket/manager.py"] --> DB
DB --> OBS["core/observability.py"]
SUP["blackmarket-desktop/src-tauri/src/backend.rs"] --> MWS
```

**Diagram sources**
- [exchange/rate_limiter.py:1-58](file://exchange/rate_limiter.py#L1-L58)
- [exchange/base_client.py:1-136](file://exchange/base_client.py#L1-L136)
- [exchange/websocket_manager.py:1-266](file://exchange/websocket_manager.py#L1-L266)
- [src_tauri/backend/main.py:236-435](file://src_tauri/backend/main.py#L236-L435)
- [src_tauri/backend/api/websocket/manager.py:1-350](file://src_tauri/backend/api/websocket/manager.py#L1-L350)
- [database/connection.py:1-199](file://database/connection.py#L1-L199)
- [core/observability.py:1-216](file://core/observability.py#L1-L216)
- [blackmarket-desktop/src-tauri/src/backend.rs:701-735](file://blackmarket-desktop/src-tauri/src/backend.rs#L701-L735)

Coupling and cohesion:
- Rate limiter is cohesive and reused across REST and WebSocket layers.
- REST client depends on rate limiter but encapsulates retry logic and session management.
- Backend middleware is independent of exchange clients but coordinates auth and rate limiting.
- Database module is isolated with clear lifecycle methods.

Potential circular dependencies:
- None detected among core modules; imports are directional from higher layers to lower layers.

External dependencies:
- aiohttp for REST sessions
- websockets for Binance streams
- SQLAlchemy for database abstraction
- FastAPI/Starlette for API and WebSocket handling

**Section sources**
- [exchange/rate_limiter.py:1-58](file://exchange/rate_limiter.py#L1-L58)
- [exchange/base_client.py:1-136](file://exchange/base_client.py#L1-L136)
- [exchange/websocket_manager.py:1-266](file://exchange/websocket_manager.py#L1-L266)
- [src_tauri/backend/main.py:236-435](file://src_tauri/backend/main.py#L236-L435)
- [src_tauri/backend/api/websocket/manager.py:1-350](file://src_tauri/backend/api/websocket/manager.py#L1-L350)
- [database/connection.py:1-199](file://database/connection.py#L1-L199)
- [core/observability.py:1-216](file://core/observability.py#L1-L216)
- [blackmarket-desktop/src-tauri/src/backend.rs:701-735](file://blackmarket-desktop/src-tauri/src/backend.rs#L701-L735)

## Performance Considerations
- Token bucket refill is O(1) per consume/acquire call; multi-bucket lookup is O(1) average due to dictionary indexing.
- REST client uses bounded concurrency via semaphore to prevent overwhelming the exchange or local resources.
- WebSocket manager limits handler tasks to avoid excessive memory growth during bursts.
- Backend fixed-window rate limiter sweeps expired entries periodically to bound memory usage.
- SQLite PRAGMAs improve concurrency and durability; WAL mode enables concurrent reads.
- Observability aggregates write metrics to reduce logging overhead.

Recommendations:
- Tune connector limits and semaphore size based on expected throughput.
- Adjust sweep intervals and bucket limits to match traffic patterns.
- Monitor dropped messages and reconnect attempts to identify bottlenecks.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Rate limit exceeded (HTTP 429):
  - Check fixed-window counters and adjust window size or limits.
  - Inspect Retry-After headers and backoff behavior in REST client.
  - Verify exchange-used-weight adjustments in rate limiter.

- WebSocket instability:
  - Review reconnect attempts and message freshness.
  - Ensure ping/timeout settings align with network conditions.
  - Monitor handler task limits and dropped message counters.

- Database integrity or lock contention:
  - Run integrity checks and foreign key checks.
  - Confirm PRAGMA busy_timeout and journal_mode settings.
  - Dispose engines properly to release file locks.

- Memory growth:
  - Ensure bucket sweep runs regularly.
  - Cap outbound queues and cancel send tasks on disconnect.
  - Avoid retaining large payloads in logs; rely on redaction.

Monitoring and alerting:
- Use structured logs to track API request outcomes and durations.
- Track database write summaries and failures via SQL write observer.
- Expose WebSocket manager stats and health snapshots for dashboards.

**Section sources**
- [src_tauri/backend/main.py:236-347](file://src_tauri/backend/main.py#L236-L347)
- [exchange/base_client.py:84-127](file://exchange/base_client.py#L84-L127)
- [exchange/websocket_manager.py:125-186](file://exchange/websocket_manager.py#L125-L186)
- [database/connection.py:146-183](file://database/connection.py#L146-L183)
- [core/observability.py:90-215](file://core/observability.py#L90-L215)

## Conclusion
The rate limiting and connection management system combines token bucket throttling, weight-based adaptation, bounded concurrency, and robust WebSocket handling to protect both internal and external resources. Backend middleware adds another layer of protection for API endpoints, while database and observability components provide resilience and visibility. Proper configuration and monitoring are essential to maintain stability under bursty trading workloads.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Configuration Examples
- Environment variables for rate limits:
  - BLACKMARKET_RATE_LIMIT_WINDOW_SECONDS
  - BLACKMARKET_API_RATE_LIMIT
  - BLACKMARKET_LOGIN_RATE_LIMIT
- WebSocket and scanner limits:
  - MAX_WEBSOCKET_CONNECTIONS
  - MAX_STREAMS_PER_CONNECTION
  - MAX_CONCURRENT_SCANS
- Database URL and paths:
  - DATABASE_URL
  - BLACKMARKET_DATA_DIR
  - BLACKMARKET_LOG_DIR

**Section sources**
- [src_tauri/backend/main.py:227-233](file://src_tauri/backend/main.py#L227-L233)
- [config.py:88-103](file://config.py#L88-L103)

### Custom Throttling Rules
To implement custom throttling rules:

- Extend RateLimiter with additional bucket names and rates.
- Integrate custom headers or metrics into update_used_weight logic.
- Add middleware checks for specific routes or clients.

Example integration points:
- REST client: override acquire calls or add pre-checks.
- Backend middleware: add route-specific rate limit functions.
- WebSocket manager: apply per-client or per-channel limits.

**Section sources**
- [exchange/rate_limiter.py:36-58](file://exchange/rate_limiter.py#L36-L58)
- [src_tauri/backend/main.py:236-347](file://src_tauri/backend/main.py#L236-L347)

### Monitoring and Alerting
- Use structured logs to detect rate limit violations and connection errors.
- Track WebSocket manager status snapshots for live/stale states.
- Monitor SQL write observer snapshots for database health.
- Integrate with external alerting systems using log sinks or metrics exporters.

**Section sources**
- [core/observability.py:36-78](file://core/observability.py#L36-L78)
- [exchange/websocket_manager.py:150-186](file://exchange/websocket_manager.py#L150-L186)
- [database/connection.py:166-174](file://database/connection.py#L166-L174)