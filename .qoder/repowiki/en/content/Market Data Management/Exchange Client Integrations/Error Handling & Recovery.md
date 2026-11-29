# Error Handling & Recovery

<cite>
**Referenced Files in This Document**
- [base_client.py](file://exchange/base_client.py)
- [spot_client.py](file://exchange/spot_client.py)
- [futures_client.py](file://exchange/futures_client.py)
- [websocket_manager.py](file://exchange/websocket_manager.py)
- [rate_limiter.py](file://exchange/rate_limiter.py)
- [market_discovery.py](file://exchange/market_discovery.py)
- [health_monitor.py](file://core/health_monitor.py)
- [observability.py](file://core/observability.py)
- [diagnostics.py](file://src_tauri/backend/api/routes/diagnostics.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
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
This document explains the error handling and recovery mechanisms across the exchange clients, WebSocket manager, rate limiter, market discovery, health monitoring, observability, diagnostics, and disaster recovery subsystems. It covers:
- Exception classification for network errors, API errors, and validation errors
- Retry strategies with exponential backoff and jitter
- Circuit breaker-like behavior through connection state tracking and reconnection limits
- Fallback mechanisms such as stale data handling, clock offset retention, and partial connectivity
- Recovery procedures for WebSocket disconnections, rate limit exhaustion, and partial data loss
- Custom error handler patterns, structured logging, and system health monitoring
- Graceful degradation, data consistency guarantees, and recovery verification
- Debugging tools and diagnostic information for troubleshooting exchange connectivity issues

## Project Structure
The exchange layer is implemented in Python under `exchange/`. REST clients inherit from a shared base client that centralizes retry logic, concurrency control, and clock synchronization. A WebSocket manager multiplexes streams, tracks per-market freshness, and reconnects on failure. Rate limiting uses token buckets with dynamic throttling based on exchange weight headers. Market discovery fetches public metadata with retries and structured events. Health and observability provide component status and redacted structured logs. Diagnostics expose an ingestion endpoint for frontend diagnostics. Disaster recovery provides backups, idempotency, persistent queues, and position recovery.

```mermaid
graph TB
subgraph "Exchange Layer"
Base["BasePublicClient"]
Spot["SpotClient"]
Futures["FuturesClient"]
WS["WebSocketManager"]
RL["RateLimiter"]
MD["MarketDiscovery"]
end
subgraph "Core"
HM["HealthMonitor"]
OBS["Observability"]
DR["DisasterRecovery"]
end
subgraph "Backend API"
DIAG["Diagnostics Endpoint"]
end
Spot --> Base
Futures --> Base
WS --> RL
MD --> RL
Base --> RL
HM --> OBS
DIAG --> OBS
DR --> OBS
```

**Diagram sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:26-202](file://exchange/market_discovery.py#L26-L202)
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [observability.py:36-79](file://core/observability.py#L36-L79)
- [diagnostics.py:17-75](file://src_tauri/backend/api/routes/diagnostics.py#L17-L75)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:26-202](file://exchange/market_discovery.py#L26-L202)
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [observability.py:36-79](file://core/observability.py#L36-L79)
- [diagnostics.py:17-75](file://src_tauri/backend/api/routes/diagnostics.py#L17-L75)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)

## Core Components
- BasePublicClient: Shared REST client with bounded retries, exponential backoff with jitter, concurrency semaphore, session lifecycle, and optional exchange clock synchronization.
- SpotClient and FuturesClient: Public REST endpoints for spot and futures markets; they rely on BasePublicClient for resilience.
- WebSocketManager: Manages stream multiplexing, per-market freshness, handler dispatch, reconnection with exponential backoff, and status reporting.
- RateLimiter: Token-bucket implementation with multi-bucket support and dynamic throttling based on exchange weight headers.
- MarketDiscovery: Fetches public exchange metadata with retries, structured logging, and symbol filtering.
- HealthMonitor: Tracks component health transitions and overall system status.
- Observability: Structured JSON logging with sensitive field redaction and SQL write observation.
- Diagnostics: Frontend diagnostic ingestion endpoint with validation and redaction.
- DisasterRecovery: Database backup/restore, idempotent event processing, persistent queue, and position recovery.

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:26-202](file://exchange/market_discovery.py#L26-L202)
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [observability.py:36-79](file://core/observability.py#L36-L79)
- [diagnostics.py:17-75](file://src_tauri/backend/api/routes/diagnostics.py#L17-L75)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)

## Architecture Overview
The exchange layer implements layered resilience:
- REST requests are retried with exponential backoff and jitter, respecting exchange-provided Retry-After headers and weight-based throttling.
- WebSocket connections are multiplexed per market, with automatic reconnection and message freshness tracking to detect stale or offline states.
- Rate limiting adapts dynamically when exchange usage approaches limits.
- Health monitoring aggregates component statuses and emits structured events.
- Diagnostics allow frontend systems to report operational events securely.
- Disaster recovery ensures durable state via backups, idempotency, and recovery routines.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant Client as "BasePublicClient"
participant Limiter as "RateLimiter"
participant Exchange as "Binance REST"
Caller->>Client : GET /api/v3/klines
Client->>Limiter : acquire("spot_rest", tokens=1)
Limiter-->>Client : allowed
Client->>Exchange : HTTP GET
alt 429/418 or 5xx
Exchange-->>Client : Status + optional Retry-After
Client->>Client : compute delay (exponential backoff + jitter)
Client->>Exchange : retry after delay
else Success
Exchange-->>Client : JSON payload
Client-->>Caller : response
end
```

**Diagram sources**
- [base_client.py:84-127](file://exchange/base_client.py#L84-L127)
- [rate_limiter.py:24-58](file://exchange/rate_limiter.py#L24-L58)

**Section sources**
- [base_client.py:84-127](file://exchange/base_client.py#L84-L127)
- [rate_limiter.py:24-58](file://exchange/rate_limiter.py#L24-L58)

## Detailed Component Analysis

### REST Clients: BasePublicClient, SpotClient, FuturesClient
- Retry strategy:
  - Bounded retries up to three attempts beyond the initial request.
  - Exponential backoff with jitter capped at 8 seconds.
  - Respects exchange Retry-After header when present.
  - Treats 418, 429, and 5xx as transient; raises on final attempt.
- Concurrency control:
  - Semaphore limits concurrent requests to prevent overload.
- Session management:
  - Reuses aiohttp.ClientSession with connector limits and DNS TTL.
- Clock synchronization:
  - Optional periodic sync against exchange server time; retains previous offset on failure.
- Error propagation:
  - Network errors and timeouts are retried; exhausted retries raise RuntimeError.
  - HTTP errors propagate via aiohttp exceptions after retries.

```mermaid
flowchart TD
Start(["REST Request"]) --> Acquire["Acquire Rate Limit"]
Acquire --> Send["Send HTTP GET"]
Send --> Status{"Status 429/418 or 5xx?"}
Status --> |Yes| CheckRetry["Check max retries"]
CheckRetry --> |Exhausted| RaiseHTTP["Raise HTTP error"]
CheckRetry --> |Not Exhausted| Delay["Compute delay<br/>Retry-After or exponential+jitter"]
Delay --> Sleep["Sleep"]
Sleep --> Send
Status --> |No| Parse["Parse JSON"]
Parse --> Return(["Return Response"])
```

**Diagram sources**
- [base_client.py:84-127](file://exchange/base_client.py#L84-L127)

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)

### WebSocket Manager: Disconnection Recovery and Stale Data Handling
- Connection lifecycle:
  - Multiplexes streams per market (SPOT/FUTURES).
  - Tracks active connections and per-market last message timestamps.
  - On disconnect, logs warning and schedules reconnection with exponential backoff capped at 30 seconds.
- Message handling:
  - Parses JSON messages; ignores malformed payloads.
  - Dispatches to registered handlers asynchronously with task cap to avoid unbounded growth.
  - Drops messages if handler tasks exceed threshold; increments dropped counter.
- Freshness and status:
  - Computes message age per market; classifies state as LIVE, STALE, RECONNECTING, UNAVAILABLE, OFFLINE.
  - Aggregates overall status including PARTIAL when only some markets are live.
- Reconnection strategy:
  - Backoff doubles on each failure, capped at 30 seconds.
  - Maintains reconnect attempt count for diagnostics.

```mermaid
stateDiagram-v2
[*] --> OFFLINE : "start() not called"
OFFLINE --> RECONNECTING : "start() with streams"
RECONNECTING --> LIVE : "connected and recent messages"
LIVE --> STALE : "connected but no recent messages"
STALE --> RECONNECTING : "timeout exceeded"
LIVE --> RECONNECTING : "disconnect"
STALE --> RECONNECTING : "disconnect"
RECONNECTING --> LIVE : "reconnect success"
RECONNECTING --> RECONNECTING : "reconnect failure (backoff)"
```

**Diagram sources**
- [websocket_manager.py:68-124](file://exchange/websocket_manager.py#L68-L124)
- [websocket_manager.py:125-186](file://exchange/websocket_manager.py#L125-L186)

**Section sources**
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)

### Rate Limiter: Token Buckets and Weight-Based Throttling
- TokenBucket:
  - Implements token replenishment over time with capacity constraints.
  - Blocking acquire waits until tokens available or timeout.
- RateLimiter:
  - Multi-bucket map keyed by operation name.
  - Dynamic bucket creation with different default rates for spot/futures/websocket_conn.
  - update_used_weight reduces bucket tokens when exchange weight approaches limit, enforcing stricter throttling.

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
-dict _buckets
+bucket(name, rate) TokenBucket
+update_used_weight(name, used_weight, limit) void
+acquire(name, tokens, timeout) void
}
RateLimiter --> TokenBucket : "manages multiple"
```

**Diagram sources**
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

**Section sources**
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)

### Market Discovery: Metadata Retrieval and Failure Logging
- Retries:
  - Up to two additional attempts beyond initial request.
  - Exponential backoff with jitter capped at 8 seconds.
  - Raises HTTP error on final attempt.
- Structured logging:
  - Emits exchange_metadata_retrieved on success with duration and symbol counts.
  - Emits exchange_metadata_failed on errors with recommendation guidance.
- Symbol filtering:
  - Filters symbols by trading status and extracts filters like tick size and step size.

```mermaid
flowchart TD
Start(["Discover Markets"]) --> Fetch["Fetch exchangeInfo"]
Fetch --> Status{"Status 429/418 or 5xx?"}
Status --> |Yes| Retry["Retry with backoff"]
Retry --> Fetch
Status --> |No| Parse["Parse JSON and filter symbols"]
Parse --> LogSuccess["Log success event"]
LogSuccess --> End(["Return counts"])
Fetch --> |Timeout/Error| LogFailure["Log failure event"]
LogFailure --> End
```

**Diagram sources**
- [market_discovery.py:57-88](file://exchange/market_discovery.py#L57-L88)
- [market_discovery.py:90-202](file://exchange/market_discovery.py#L90-L202)

**Section sources**
- [market_discovery.py:26-202](file://exchange/market_discovery.py#L26-L202)

### Health Monitor: Component Health Tracking
- Tracks per-component health transitions and details.
- Emits structured events on healthy/degraded transitions.
- Aggregates overall status: UNKNOWN, OK, DEGRADED.
- Provides uptime metrics and snapshot accessors.

**Section sources**
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)

### Observability: Structured Logging and Redaction
- JsonLogFormatter outputs compact JSON records with redacted secrets.
- log_event writes structured events with safe fields.
- SQLWriteObserver aggregates successful writes and reports failures without exposing SQL values.

**Section sources**
- [observability.py:36-79](file://core/observability.py#L36-L79)
- [observability.py:90-216](file://core/observability.py#L90-L216)

### Diagnostics: Frontend Diagnostic Ingestion
- Validates incoming diagnostic events with strict schemas.
- Redacts sensitive text before logging.
- Emits structured frontend_diagnostic events with recommended actions.

**Section sources**
- [diagnostics.py:17-75](file://src_tauri/backend/api/routes/diagnostics.py#L17-L75)

### Disaster Recovery: Backups, Idempotency, Queues, Position Recovery
- DatabaseBackupManager:
  - Creates verified backups with integrity checks and metadata.
  - Supports compressed archives and settings inclusion.
  - Prunes old backups and validates checksums.
- IdempotentEventProcessor:
  - Ensures exactly-once processing using in-memory cache and database lookup.
- PersistentEventQueue:
  - Stores critical events persistently with priority ordering.
- PositionRecoveryManager:
  - Recovers open positions and orders from database; reconstructs balances and daily P&L.

**Section sources**
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)
- [disaster_recovery.py:378-511](file://core/disaster_recovery.py#L378-L511)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)

## Dependency Analysis
- BasePublicClient depends on RateLimiter for throttling and aiohttp for networking.
- SpotClient and FuturesClient extend BasePublicClient and configure base URLs and server time paths.
- WebSocketManager depends on RateLimiter for connection throttling and websockets library for streaming.
- MarketDiscovery depends on RateLimiter and aiohttp for metadata retrieval.
- HealthMonitor and Observability provide cross-cutting concerns for status and logging.
- Diagnostics integrates with Observability for secure event ingestion.
- DisasterRecovery interacts with database and filesystem for durability and recovery.

```mermaid
graph LR
Base["BasePublicClient"] --> RL["RateLimiter"]
Spot["SpotClient"] --> Base
Futures["FuturesClient"] --> Base
WS["WebSocketManager"] --> RL
MD["MarketDiscovery"] --> RL
HM["HealthMonitor"] --> OBS["Observability"]
DIAG["Diagnostics"] --> OBS
DR["DisasterRecovery"] --> OBS
```

**Diagram sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [spot_client.py:12-44](file://exchange/spot_client.py#L12-L44)
- [futures_client.py:13-60](file://exchange/futures_client.py#L13-L60)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:26-202](file://exchange/market_discovery.py#L26-L202)
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [observability.py:36-79](file://core/observability.py#L36-L79)
- [diagnostics.py:17-75](file://src_tauri/backend/api/routes/diagnostics.py#L17-L75)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)

**Section sources**
- [base_client.py:17-136](file://exchange/base_client.py#L17-L136)
- [websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market_discovery.py:26-202](file://exchange/market_discovery.py#L26-L202)
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [observability.py:36-79](file://core/observability.py#L36-L79)
- [diagnostics.py:17-75](file://src_tauri/backend/api/routes/diagnostics.py#L17-L75)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)

## Performance Considerations
- REST concurrency:
  - Semaphore limits concurrent requests to prevent overwhelming the exchange.
  - Connector limits and DNS TTL reduce resource churn.
- WebSocket throughput:
  - Handler task cap prevents unbounded memory growth during spikes.
  - Dropped messages are counted to signal overload conditions.
- Rate limiting:
  - Token buckets adapt to exchange weight headers to proactively throttle near limits.
- Clock synchronization:
  - Periodic sync avoids drift; large offsets trigger warnings.
- Observability overhead:
  - Structured logging and SQL write observation add minimal overhead while providing actionable insights.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
- Network errors and timeouts:
  - REST clients retry with exponential backoff; exhausted retries raise RuntimeError.
  - Inspect logs for connection failures and retry counts.
- API errors (418, 429, 5xx):
  - Respect Retry-After headers; check exchange weight usage via RateLimiter.update_used_weight.
  - Use structured events to correlate failures with endpoints and durations.
- Validation errors:
  - ConfigValidationError indicates invalid configuration; inspect config files and environment variables.
- WebSocket disconnections:
  - Monitor status_snapshot for state transitions (RECONNECTING, STALE, OFFLINE).
  - Check reconnect_attempts and dropped_messages counters.
- Rate limit exhaustion:
  - Observe token bucket behavior and weight updates; adjust workload or increase intervals.
- Partial data loss:
  - Use DisasterRecovery backups and validate checksums; restore verified backups atomically.
  - Use PersistentEventQueue to ensure critical events are not lost.
- Monitoring system health:
  - Query HealthMonitor.get_status for component health and overall status.
  - Review structured logs emitted by Observability and Diagnostics.

**Section sources**
- [base_client.py:84-127](file://exchange/base_client.py#L84-L127)
- [websocket_manager.py:125-186](file://exchange/websocket_manager.py#L125-L186)
- [rate_limiter.py:47-58](file://exchange/rate_limiter.py#L47-L58)
- [health_monitor.py:24-73](file://core/health_monitor.py#L24-L73)
- [observability.py:36-79](file://core/observability.py#L36-L79)
- [diagnostics.py:51-75](file://src_tauri/backend/api/routes/diagnostics.py#L51-L75)
- [disaster_recovery.py:139-166](file://core/disaster_recovery.py#L139-L166)
- [disaster_recovery.py:265-376](file://core/disaster_recovery.py#L265-L376)

## Conclusion
The exchange layer implements robust error handling and recovery across REST and WebSocket channels. REST clients use bounded retries with exponential backoff and jitter, while the WebSocket manager handles disconnections and staleness with clear state transitions. Rate limiting adapts to exchange feedback, and structured observability enables effective debugging. Health monitoring and diagnostics provide visibility into system state, and disaster recovery ensures durable state and consistent recovery procedures. Together, these mechanisms deliver graceful degradation, data consistency, and reliable operation under adverse conditions.

[No sources needed since this section summarizes without analyzing specific files]