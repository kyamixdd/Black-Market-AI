# WebSocket Real-time Data

<cite>
**Referenced Files in This Document**   
- [exchange/websocket_manager.py](file://exchange/websocket_manager.py)
- [exchange/rate_limiter.py](file://exchange/rate_limiter.py)
- [market/scanner.py](file://market/scanner.py)
- [src_tauri/backend/api/websocket/manager.py](file://src_tauri/backend/api/websocket/manager.py)
- [src_tauri/backend/api/routes/schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [blackmarket-desktop/src/services/websocket.ts](file://blackmarket-desktop/src/services/websocket.ts)
- [blackmarket-desktop/src/services/marketData.ts](file://blackmarket-desktop/src/services/marketData.ts)
- [tests/test_exchange_websocket_urls.py](file://tests/test_exchange_websocket_urls.py)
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
This document explains the real-time data streaming system used to consume Binance market data and deliver it to the application’s frontend. The system has two distinct layers:

- **Backend exchange layer**: A Python-based WebSocket manager that connects to Binance Spot and Futures streams, multiplexes stream subscriptions, handles reconnection and rate limiting, and publishes validated events into an internal event bus.
- **Backend API/WebSocket layer**: A FastAPI-based WebSocket manager that receives authenticated client connections, manages per-client channels, and fans out system events from the event bus to subscribed clients.
- **Frontend layer**: A TypeScript service that either uses a native WebSocket (desktop runtime) or Server-Sent Events (website runtime), authenticates with the backend, subscribes to channels, and delivers typed market data to UI components.

The documentation focuses on connection lifecycle management, automatic reconnection, heartbeat mechanisms, health monitoring, subscription handling for order book updates, trade streams, and candlestick data, message queuing, buffer management, memory optimization, and error handling strategies.

## Project Structure
The WebSocket-related code spans several modules:

| Layer | Responsibility | Key Files |
|---|---|---|
| Exchange WebSocket manager | Connects to Binance Spot/Futures, multiplexes streams, reconnects, dispatches messages | `exchange/websocket_manager.py`, `exchange/rate_limiter.py` |
| Market scanner | Selects liquid symbols, builds stream subscriptions, validates incoming ticker/bookTicker events, publishes events | `market/scanner.py` |
| Backend WebSocket manager | Manages FastAPI WebSocket connections, channel subscriptions, outbound queues, and event fan-out | `src_tauri/backend/api/websocket/manager.py`, `src_tauri/backend/api/routes/schemas.py` |
| Frontend WebSocket service | Handles authentication, ping/pong, reconnect backoff, channel subscriptions, and event routing | `blackmarket-desktop/src/services/websocket.ts` |
| Market data utilities | Parses candles, merges candle history, assesses freshness and degraded state | `blackmarket-desktop/src/services/marketData.ts` |

```mermaid
graph TB
Binance["Binance Spot/Futures Streams"] --> ExchangeWS["Exchange WebSocket Manager<br/>Spot & Futures multiplexing"]
ExchangeWS --> Scanner["Market Scanner<br/>Symbol selection & validation"]
Scanner --> EventBus["Internal Event Bus"]
EventBus --> APIMgr["Backend WebSocket Manager<br/>Channel fan-out"]
APIMgr --> FrontendWS["Frontend WebSocket Service<br/>Desktop WebSocket or Website SSE"]
FrontendWS --> UI["Charts, Panels, Dashboard"]
```

**Diagram sources**
- [exchange/websocket_manager.py:32-49](file://exchange/websocket_manager.py#L32-L49)
- [market/scanner.py:24-48](file://market/scanner.py#L24-L48)
- [src_tauri/backend/api/websocket/manager.py:87-97](file://src_tauri/backend/api/websocket/manager.py#L87-L97)
- [blackmarket-desktop/src/services/websocket.ts:26-38](file://blackmarket-desktop/src/services/websocket.ts#L26-L38)

**Section sources**
- [exchange/websocket_manager.py:1-40](file://exchange/websocket_manager.py#L1-L40)
- [market/scanner.py:1-64](file://market/scanner.py#L1-L64)
- [src_tauri/backend/api/websocket/manager.py:1-22](file://src_tauri/backend/api/websocket/manager.py#L1-L22)
- [blackmarket-desktop/src/services/websocket.ts:1-42](file://blackmarket-desktop/src/services/websocket.ts#L1-L42)

## Core Components
The real-time system is composed of four primary components:

1. **Exchange WebSocket Manager**: Maintains live connections to Binance Spot and Futures endpoints, splits large stream lists into chunks, tracks connection health, and dispatches parsed messages to registered handlers.
2. **Rate Limiter**: Provides token-bucket throttling for REST and WebSocket operations, including adaptive throttling based on Binance weight headers.
3. **Market Scanner**: Determines which symbols should be streamed, constructs Binance stream names such as `symbol@ticker` and `symbol@bookTicker`, validates incoming payloads, updates shared market cache, and publishes structured events.
4. **Backend WebSocket Manager**: Manages authenticated frontend connections, maps internal event types to WebSocket channels, enqueues outgoing messages, and evicts stale high-frequency snapshot messages when needed.
5. **Frontend WebSocket Service**: Authenticates with the backend, maintains connection state, sends periodic pings, resubscribes after reconnect, and routes channel events to UI consumers.

**Section sources**
- [exchange/websocket_manager.py:32-49](file://exchange/websocket_manager.py#L32-L49)
- [exchange/rate_limiter.py:8-58](file://exchange/rate_limiter.py#L8-L58)
- [market/scanner.py:24-64](file://market/scanner.py#L24-L64)
- [src_tauri/backend/api/websocket/manager.py:87-97](file://src_tauri/backend/api/websocket/manager.py#L87-L97)
- [blackmarket-desktop/src/services/websocket.ts:26-42](file://blackmarket-desktop/src/services/websocket.ts#L26-L42)

## Architecture Overview
The end-to-end flow starts with Binance market data, passes through the exchange WebSocket manager, flows into the market scanner, enters the internal event bus, and finally reaches the frontend via the backend WebSocket manager.

```mermaid
sequenceDiagram
participant Binance as "Binance Stream"
participant ExchangeWS as "Exchange WebSocket Manager"
participant Scanner as "Market Scanner"
participant EventBus as "Event Bus"
participant APIMgr as "Backend WebSocket Manager"
participant Frontend as "Frontend WebSocket Service"
Binance->>ExchangeWS : Raw JSON stream
ExchangeWS->>Scanner : Dispatched message dict
Scanner->>Scanner : Validate price/volume/time
Scanner->>EventBus : Publish MARKET_DATA / MARKET_SNAPSHOT
EventBus->>APIMgr : SystemEventResponse
APIMgr->>APIMgr : Map EventType to WebSocketChannel
APIMgr->>Frontend : WebSocketEventMessage(channel, event)
Frontend->>Frontend : Route by channel
```

**Diagram sources**
- [exchange/websocket_manager.py:68-124](file://exchange/websocket_manager.py#L68-L124)
- [market/scanner.py:257-311](file://market/scanner.py#L257-L311)
- [src_tauri/backend/api/websocket/manager.py:243-300](file://src_tauri/backend/api/websocket/manager.py#L243-L300)
- [blackmarket-desktop/src/services/websocket.ts:320-332](file://blackmarket-desktop/src/services/websocket.ts#L320-L332)

## Detailed Component Analysis

### Exchange WebSocket Manager
The exchange WebSocket manager is responsible for connecting to Binance Spot and Futures, building raw or combined stream URLs, managing reconnection with exponential backoff, tracking last message timestamps, and distributing messages to handlers.

Key responsibilities:
- Stream URL construction for single and multiple streams.
- Per-market task management for SPOT and FUTURES.
- Connection counting and message age tracking.
- Handler dispatch with bounded concurrency.
- Graceful stop and restart behavior.

```mermaid
classDiagram
class RateLimiter {
+bucket(name, rate) TokenBucket
+update_used_weight(name, used_weight, limit) void
+acquire(name, tokens, timeout) void
}
class WebSocketManager {
-rate_limiter RateLimiter
-max_streams_per_conn int
-_handlers list
-_running bool
-_tasks list
-_tasks_by_market dict
-_handler_tasks set
-_spot_streams list
-_futures_streams list
-_connected_connections int
-_connected_by_market dict
-_last_message_ms int
-_last_message_by_market dict
-_reconnect_attempts int
-_dropped_messages int
-_lifecycle_lock Lock
+add_handler(handler) void
+remove_handler(handler) void
+start(spot_streams, futures_streams) void
+stop() void
+restart() void
+status_snapshot() dict
-_run_stream(base_url, streams) void
-_start_market_tasks(market, base_url, streams) void
-_stop_market_tasks(market) void
-_market_status(market) dict
}
WebSocketManager --> RateLimiter : "uses"
```

**Diagram sources**
- [exchange/websocket_manager.py:32-49](file://exchange/websocket_manager.py#L32-L49)
- [exchange/rate_limiter.py:36-58](file://exchange/rate_limiter.py#L36-L58)

Connection lifecycle and reconnection logic:
- `_run_stream` opens a WebSocket connection, increments connection counters, reads messages, parses JSON, attaches market metadata, and creates handler tasks.
- On disconnect or exception, it logs warnings, applies exponential backoff up to a maximum delay, and retries while running.
- Status snapshots report LIVE, STALE, RECONNECTING, PARTIAL, UNAVAILABLE, or OFFLINE states based on active connections and message age.

```mermaid
flowchart TD
Start(["Start _run_stream"]) --> CheckStreams["Check streams list"]
CheckStreams --> HasStreams{"Streams present?"}
HasStreams --> |No| EndExit["Return without connecting"]
HasStreams --> |Yes| BuildURL["Build raw or combined stream URL"]
BuildURL --> AcquireRate["Acquire rate limiter token"]
AcquireRate --> Connect["Connect to Binance WebSocket"]
Connect --> ReadLoop["Read messages in loop"]
ReadLoop --> ParseJSON["Parse JSON and validate dict"]
ParseJSON --> AttachMarket["Attach market metadata"]
AttachMarket --> DispatchHandlers["Dispatch to handlers"]
DispatchHandlers --> MessageOK{"Handler tasks under limit?"}
MessageOK --> |Yes| UpdateFreshness["Update last message time"]
MessageOK --> |No| DropMessage["Increment dropped messages"]
UpdateFreshness --> ReadLoop
DropMessage --> ReadLoop
ReadLoop --> Disconnect{"Disconnected or error?"}
Disconnect --> |Yes| Backoff["Apply exponential backoff"]
Backoff --> Retry{"Still running?"}
Retry --> |Yes| Connect
Retry --> |No| EndStop["Stop loop"]
Disconnect --> |No| ReadLoop
```

**Diagram sources**
- [exchange/websocket_manager.py:68-124](file://exchange/websocket_manager.py#L68-L124)

**Section sources**
- [exchange/websocket_manager.py:25-29](file://exchange/websocket_manager.py#L25-L29)
- [exchange/websocket_manager.py:68-124](file://exchange/websocket_manager.py#L68-L124)
- [exchange/websocket_manager.py:125-186](file://exchange/websocket_manager.py#L125-L186)
- [exchange/websocket_manager.py:188-266](file://exchange/websocket_manager.py#L188-L266)
- [tests/test_exchange_websocket_urls.py:5-13](file://tests/test_exchange_websocket_urls.py#L5-L13)

### Rate Limiter
The rate limiter provides token-bucket throttling for both REST and WebSocket operations. It supports named buckets, adaptive capacity reduction when Binance usage approaches limits, and configurable timeouts.

Key behaviors:
- `TokenBucket` tracks token refill over time and prevents burst overload.
- `RateLimiter.acquire` selects default rates based on bucket name prefixes such as spot or futures.
- `update_used_weight` reduces available tokens when exchange weight headers indicate near-limit usage.

**Section sources**
- [exchange/rate_limiter.py:8-34](file://exchange/rate_limiter.py#L8-L34)
- [exchange/rate_limiter.py:36-58](file://exchange/rate_limiter.py#L36-L58)

### Market Scanner
The scanner coordinates symbol discovery, stream subscription refresh, incoming message validation, and event publishing. It determines which symbols to stream based on liquidity and eligibility, then asks the exchange WebSocket manager to start or update stream subscriptions.

Key responsibilities:
- Build stream lists using `symbol@ticker` for SPOT and `symbol@bookTicker` for FUTURES.
- Validate incoming payloads for price, volume, change, and timestamp freshness.
- Update shared market cache with ticker or bookTicker data.
- Publish `MARKET_DATA` and `MARKET_SNAPSHOT` events through the event bus.

```mermaid
flowchart TD
ScanTickers["Scan market tickers"] --> Eligible["Filter eligible symbols"]
Eligible --> RankByVolume["Rank by 24h volume"]
RankByVolume --> SelectLimit["Select stream symbol limit"]
SelectLimit --> BuildStreams["Build @ticker/@bookTicker streams"]
BuildStreams --> RefreshSubscriptions["Refresh websocket manager subscriptions"]
RefreshSubscriptions --> HandleStream["Handle incoming stream message"]
HandleStream --> ValidatePayload["Validate price, volume, change, timestamp"]
ValidatePayload --> UpdateCache["Update market cache"]
UpdateCache --> PublishEvent["Publish event to event bus"]
```

**Diagram sources**
- [market/scanner.py:312-331](file://market/scanner.py#L312-L331)
- [market/scanner.py:257-311](file://market/scanner.py#L257-L311)

**Section sources**
- [market/scanner.py:24-64](file://market/scanner.py#L24-L64)
- [market/scanner.py:312-331](file://market/scanner.py#L312-L331)
- [market/scanner.py:257-311](file://market/scanner.py#L257-L311)

### Backend WebSocket Manager
The backend WebSocket manager manages authenticated FastAPI WebSocket connections, per-connection outbound queues, channel subscriptions, and event fan-out from the event bus.

Key responsibilities:
- Maintain connection registry, per-channel subscriber sets, per-connection channel sets, and per-connection async queues.
- Handle subscribe/unsubscribe/ping messages.
- Map internal `EventType` values to `WebSocketChannel` values.
- Enqueue events and send them via dedicated per-connection send loops.
- Evict stale `MARKET_UPDATES` messages when outbound queues are full.

```mermaid
classDiagram
class WebSocketManager {
-event_bus EventBus
-_connections dict
-_subscriptions dict
-_connection_channels dict
-_outboxes dict
-_send_tasks dict
-_running bool
+is_running bool
+start() void
+shutdown() void
+connect(websocket) string
+disconnect(websocket) void
+handle_message(websocket, message) void
-_handle_subscribe(websocket, channels) void
-_handle_unsubscribe(websocket, channels) void
-_get_connection_id(websocket) string
-_on_event(event) void
-_send_loop(connection_id, websocket, outbox) void
-_send(websocket, message) void
+get_stats() dict
}
class WebSocketConnection {
+websocket
+connection_id string
+connected_at datetime
+subscribed_channels set
}
WebSocketManager --> WebSocketConnection : "manages"
```

**Diagram sources**
- [src_tauri/backend/api/websocket/manager.py:87-97](file://src_tauri/backend/api/websocket/manager.py#L87-L97)
- [src_tauri/backend/api/websocket/manager.py:343-350](file://src_tauri/backend/api/websocket/manager.py#L343-L350)

Connection lifecycle and message queue behavior:
- `connect` assigns a connection ID, registers the WebSocket, creates an outbound queue with a fixed max size, and starts a send loop.
- `handle_message` validates incoming client messages and routes to subscribe/unsubscribe handlers.
- `_on_event` maps event types to channels, wraps events as `SystemEventResponse`, and enqueues `WebSocketEventMessage`.
- When the outbound queue is full, `MARKET_UPDATES` can drop older same-channel entries to keep the freshest snapshot; other channels log a warning and drop the message.

```mermaid
sequenceDiagram
participant Client as "Frontend Client"
participant WS as "Backend WebSocket Manager"
participant Bus as "Event Bus"
participant Queue as "Per-Connection Outbound Queue"
Client->>WS : connect()
WS-->>Client : connection_id
Client->>WS : subscribe(channels)
WS-->>Client : acknowledged subscribed channels
Bus->>WS : Event(EventType, payload)
WS->>Queue : enqueue WebSocketEventMessage
Queue-->>WS : next message
WS->>Client : send_text(JSON)
Note over Queue : If full and channel is market_updates,<br/>evict oldest same-channel entry
```

**Diagram sources**
- [src_tauri/backend/api/websocket/manager.py:133-144](file://src_tauri/backend/api/websocket/manager.py#L133-L144)
- [src_tauri/backend/api/websocket/manager.py:166-213](file://src_tauri/backend/api/websocket/manager.py#L166-L213)
- [src_tauri/backend/api/websocket/manager.py:243-300](file://src_tauri/backend/api/websocket/manager.py#L243-L300)
- [src_tauri/backend/api/websocket/manager.py:302-321](file://src_tauri/backend/api/websocket/manager.py#L302-L321)

**Section sources**
- [src_tauri/backend/api/websocket/manager.py:24-84](file://src_tauri/backend/api/websocket/manager.py#L24-L84)
- [src_tauri/backend/api/websocket/manager.py:133-164](file://src_tauri/backend/api/websocket/manager.py#L133-L164)
- [src_tauri/backend/api/websocket/manager.py:166-234](file://src_tauri/backend/api/websocket/manager.py#L166-L234)
- [src_tauri/backend/api/websocket/manager.py:243-332](file://src_tauri/backend/api/websocket/manager.py#L243-L332)
- [src_tauri/backend/api/routes/schemas.py:66-85](file://src_tauri/backend/api/routes/schemas.py#L66-L85)
- [src_tauri/backend/api/routes/schemas.py:437-458](file://src_tauri/backend/api/routes/schemas.py#L437-L458)

### Frontend WebSocket Service
The frontend WebSocket service abstracts the transport layer. In desktop runtime, it uses a native WebSocket; in website runtime, it falls back to Server-Sent Events. It handles authentication, connection state transitions, ping/pong heartbeats, exponential reconnect backoff, and channel-based event routing.

Key responsibilities:
- Choose between WebSocket and SSE based on runtime.
- Authenticate desktop WebSocket with a backend token.
- Send periodic pings every 30 seconds.
- Resubscribe to channels after successful authentication.
- Emit channel-specific events and generic event listeners.
- Record diagnostics for connection state changes, errors, and reconnect scheduling.

```mermaid
sequenceDiagram
participant UI as "UI Component"
participant Service as "Frontend WebSocket Service"
participant Backend as "Backend WebSocket/SSE"
UI->>Service : connect()
alt Desktop Runtime
Service->>Backend : WebSocket(url)
Backend-->>Service : open
Service->>Backend : authenticate(token)
Backend-->>Service : authenticated
Service->>Service : startPing()
Service->>Backend : subscribe(subscribed channels)
Backend-->>Service : subscribed
Service-->>UI : connected
else Website Runtime
Service->>Backend : EventSource(url)
Backend-->>Service : open
Service-->>UI : connected
end
Backend-->>Service : event(channel, payload)
Service->>UI : callback(channel, payload)
```

**Diagram sources**
- [blackmarket-desktop/src/services/websocket.ts:78-164](file://blackmarket-desktop/src/services/websocket.ts#L78-L164)
- [blackmarket-desktop/src/services/websocket.ts:185-281](file://blackmarket-desktop/src/services/websocket.ts#L185-L281)
- [blackmarket-desktop/src/services/websocket.ts:284-318](file://blackmarket-desktop/src/services/websocket.ts#L284-L318)
- [blackmarket-desktop/src/services/websocket.ts:320-350](file://blackmarket-desktop/src/services/websocket.ts#L320-L350)

**Section sources**
- [blackmarket-desktop/src/services/websocket.ts:6-42](file://blackmarket-desktop/src/services/websocket.ts#L6-L42)
- [blackmarket-desktop/src/services/websocket.ts:78-164](file://blackmarket-desktop/src/services/websocket.ts#L78-L164)
- [blackmarket-desktop/src/services/websocket.ts:185-281](file://blackmarket-desktop/src/services/websocket.ts#L185-L281)
- [blackmarket-desktop/src/services/websocket.ts:284-318](file://blackmarket-desktop/src/services/websocket.ts#L284-L318)
- [blackmarket-desktop/src/services/websocket.ts:320-389](file://blackmarket-desktop/src/services/websocket.ts#L320-L389)

### Candlestick Data Handling
Candlestick data is not delivered directly as a live WebSocket stream in the analyzed files. Instead, the frontend parses historical candle payloads, merges them into a bounded array, and assesses freshness against a recent market snapshot.

Key behaviors:
- `parseMarketCandles` validates candle records, normalizes timestamps, and returns sorted candles.
- `mergeMarketCandles` deduplicates by time and keeps at most a configured maximum number of candles.
- `assessMarketData` evaluates whether the snapshot and candles represent ready, degraded, or error states.

```mermaid
flowchart TD
Input["Candle payload"] --> Parse["parseMarketCandles"]
Parse --> ValidCandles{"Valid candles?"}
ValidCandles --> |No| ErrorState["Return error state"]
ValidCandles --> |Yes| Merge["mergeMarketCandles(current, incoming, maximum)"]
Merge --> Assess["assessMarketData(snapshot, candles, symbol, market, now)"]
Assess --> Fresh{"Snapshot fresh and valid?"}
Fresh --> |Yes| Ready["Ready state"]
Fresh --> |No| Degraded["Degraded state"]
```

**Diagram sources**
- [blackmarket-desktop/src/services/marketData.ts:47-100](file://blackmarket-desktop/src/services/marketData.ts#L47-L100)
- [blackmarket-desktop/src/services/marketData.ts:106-139](file://blackmarket-desktop/src/services/marketData.ts#L106-L139)

**Section sources**
- [blackmarket-desktop/src/services/marketData.ts:1-45](file://blackmarket-desktop/src/services/marketData.ts#L1-L45)
- [blackmarket-desktop/src/services/marketData.ts:47-100](file://blackmarket-desktop/src/services/marketData.ts#L47-L100)
- [blackmarket-desktop/src/services/marketData.ts:106-139](file://blackmarket-desktop/src/services/marketData.ts#L106-L139)

## Dependency Analysis
The WebSocket subsystem depends on several modules:

| Module | Depends On | Purpose |
|---|---|---|
| Exchange WebSocket Manager | `exchange.rate_limiter` | Throttle connection attempts and manage resource pressure |
| Market Scanner | `exchange.websocket_manager`, `core.event_bus`, `exchange.spot_client`, `exchange.futures_client`, `market.market_cache` | Select symbols, build streams, validate data, publish events |
| Backend WebSocket Manager | `core.event_bus`, `core.event_models`, `src_tauri.backend.api.routes.schemas` | Fan out system events to frontend channels |
| Frontend WebSocket Service | `localAuth`, `backendClient`, `frontendDiagnostics` | Authenticate, choose transport, handle reconnect, emit events |

```mermaid
graph LR
ExchangeWS["exchange/websocket_manager.py"] --> RateLimiter["exchange/rate_limiter.py"]
Scanner["market/scanner.py"] --> ExchangeWS
Scanner --> EventBus["core/event_bus.py"]
APIMgr["src_tauri/backend/api/websocket/manager.py"] --> EventBus
APIMgr --> Schemas["src_tauri/backend/api/routes/schemas.py"]
FrontendWS["blackmarket-desktop/src/services/websocket.ts"] --> LocalAuth["blackmarket-desktop/src/services/localAuth.js"]
FrontendWS --> BackendClient["blackmarket-desktop/src/services/backendClient.js"]
FrontendWS --> Diagnostics["blackmarket-desktop/src/services/frontendDiagnostics.ts"]
```

**Diagram sources**
- [exchange/websocket_manager.py:17-18](file://exchange/websocket_manager.py#L17-L18)
- [market/scanner.py:11-18](file://market/scanner.py#L11-L18)
- [src_tauri/backend/api/websocket/manager.py:12-20](file://src_tauri/backend/api/websocket/manager.py#L12-L20)
- [blackmarket-desktop/src/services/websocket.ts:1-3](file://blackmarket-desktop/src/services/websocket.ts#L1-L3)

**Section sources**
- [exchange/websocket_manager.py:17-18](file://exchange/websocket_manager.py#L17-L18)
- [market/scanner.py:11-18](file://market/scanner.py#L11-L18)
- [src_tauri/backend/api/websocket/manager.py:12-20](file://src_tauri/backend/api/websocket/manager.py#L12-L20)
- [blackmarket-desktop/src/services/websocket.ts:1-3](file://blackmarket-desktop/src/services/websocket.ts#L1-L3)

## Performance Considerations
The system includes several performance-oriented mechanisms:

- **Stream chunking**: The exchange WebSocket manager splits stream lists into chunks of `max_streams_per_conn` to avoid overwhelming a single connection.
- **Handler task cap**: Incoming messages are dispatched only if the number of handler tasks is below a threshold; otherwise, dropped message counters increase.
- **Outbound queue sizing**: Each frontend connection has an `asyncio.Queue` with a maximum size to prevent unbounded memory growth.
- **Stale snapshot eviction**: For high-frequency `MARKET_UPDATES`, the backend manager can remove older queued messages of the same channel to ensure the frontend receives the latest snapshot.
- **Candle limit**: The frontend merges candles and slices to a maximum length to control UI memory usage.
- **Heartbeat interval**: The frontend sends pings every 30 seconds to detect dead connections early.
- **Reconnect backoff**: Both backend exchange manager and frontend service use exponential backoff with maximum delays.

Recommendations:
- Monitor `active_connections`, `active_streams`, `message_age_ms`, and `dropped_messages` from the exchange WebSocket status snapshot.
- Track frontend connection state transitions and reconnect attempts through diagnostics.
- Tune `max_streams_per_conn`, outbound queue sizes, and candle maximums based on observed throughput and memory usage.
- Ensure slow consumers do not block fast producers by relying on the existing queue overflow and stale-eviction behavior.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| No market data in UI | Backend WebSocket not started, no event subscriptions, or frontend not subscribed | Verify backend WebSocket manager is running and frontend calls `subscribe` after authentication |
| Frequent reconnects | Network instability, backend unavailable, or authentication failure | Check backend readiness, API token availability, and network connectivity |
| Stale prices | Binance stream disconnected or handler backlog too large | Inspect exchange WebSocket status snapshot for STALE or RECONNECTING state |
| Missing order book updates | FUTURES streams may use `bookTicker`; ensure scanner selected FUTURES symbols | Confirm scanner built FUTURES `symbol@bookTicker` streams |
| High memory usage | Too many candles or slow frontend consumers | Reduce candle maximum, verify frontend processing speed, monitor outbound queue saturation |
| Authentication errors | Desktop token missing or backend session invalid | Wait for Tauri supervisor to provide token and retry connection |

Operational checks:
- Use exchange WebSocket `status_snapshot()` to inspect overall state, message age, reconnect attempts, and active streams.
- Use backend WebSocket `get_stats()` to inspect total connections and per-channel subscriber counts.
- Review frontend diagnostics for connection failures, reconnect scheduling, and state transitions.

**Section sources**
- [exchange/websocket_manager.py:125-186](file://exchange/websocket_manager.py#L125-L186)
- [src_tauri/backend/api/websocket/manager.py:334-340](file://src_tauri/backend/api/websocket/manager.py#L334-L340)
- [blackmarket-desktop/src/services/websocket.ts:62-76](file://blackmarket-desktop/src/services/websocket.ts#L62-L76)
- [blackmarket-desktop/src/services/websocket.ts:298-318](file://blackmarket-desktop/src/services/websocket.ts#L298-L318)

## Conclusion
The WebSocket real-time data system combines a robust exchange-layer connection manager with a channel-based backend WebSocket manager and a resilient frontend service. The exchange layer multiplexes Binance Spot and Futures streams, validates incoming data, and publishes structured events. The backend layer translates those events into frontend channels, manages per-connection queues, and protects against slow consumers. The frontend layer abstracts transport differences, handles authentication and heartbeats, and routes events to UI components.

For production reliability, operators should monitor exchange stream health, backend connection statistics, frontend diagnostics, and candle freshness. Tuning stream chunk sizes, handler concurrency, outbound queue capacity, and candle limits helps balance latency, throughput, and memory usage under high-frequency market conditions.

[No sources needed since this section summarizes without analyzing specific files]