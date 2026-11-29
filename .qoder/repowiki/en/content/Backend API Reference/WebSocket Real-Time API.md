# WebSocket Real-Time API

<cite>
**Referenced Files in This Document**
- [main.py](file://src_tauri/backend/main.py)
- [manager.py](file://src_tauri/backend/api/websocket/manager.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [event_bus.py](file://core/event_bus.py)
- [event_models.py](file://core/event_models.py)
- [websocket.ts](file://blackmarket-desktop/src/services/websocket.ts)
- [websocket_manager.py](file://exchange/websocket_manager.py)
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
This document describes the real-time WebSocket API used by the BlackMarket AI desktop and web clients to receive live market data, portfolio changes, system events, and notifications. It covers connection establishment, authentication, message protocols, event subscription patterns, backend event bus integration, performance characteristics, and troubleshooting guidance.

The backend exposes:
- An authenticated WebSocket endpoint at `/ws`.
- An authenticated Server-Sent Events stream at `/api/events/stream` for browser dashboards.
- A WebSocket manager that maps internal `EventType` values to client-facing channels such as market updates, signal updates, portfolio updates, position updates, risk updates, learning updates, and system events.

The frontend provides a TypeScript `WebSocketService` that handles connection lifecycle, authentication handshake, ping/pong keepalive, automatic reconnection with exponential backoff, channel subscriptions, and event routing.

## Project Structure
The WebSocket real-time stack spans three layers:

| Layer | Responsibility | Key Files |
|---|---|---|
| Frontend client | Connection management, authentication, ping/pong, reconnection, channel subscriptions, event routing | [websocket.ts](file://blackmarket-desktop/src/services/websocket.ts) |
| Backend API | FastAPI endpoints, authentication, SSE streaming, WebSocket route, rate limiting, CORS | [main.py](file://src_tauri/backend/main.py) |
| WebSocket manager | Connection registry, per-connection outboxes, event-to-channel mapping, subscriber dispatch | [manager.py](file://src_tauri/backend/api/websocket/manager.py) |
| Event bus | Internal async queue, persistence hook, handler dispatch, drop tracking | [event_bus.py](file://core/event_bus.py) |
| Event models | Canonical event types and structured event schema | [event_models.py](file://core/event_models.py) |
| Exchange WebSocket manager | External exchange WebSocket connections, market data ingestion, status reporting | [websocket_manager.py](file://exchange/websocket_manager.py) |

```mermaid
graph TB
Client["Frontend WebSocketClient<br/>TypeScript"]
FastAPI["FastAPI /ws Endpoint<br/>Authentication + Rate Limiting"]
WSManager["Backend WebSocketManager<br/>Connections + Outboxes"]
EventBus["EventBus<br/>Async Queue + Handlers"]
Models["Event Models<br/>EventType Enum"]
ExchangeWS["Exchange WebSocketManager<br/>Binance Streams"]
Client --> FastAPI
FastAPI --> WSManager
WSManager --> EventBus
EventBus --> Models
ExchangeWS --> EventBus
```

**Diagram sources**
- [main.py:417-469](file://src_tauri/backend/main.py#L417-L469)
- [manager.py:87-110](file://src_tauri/backend/api/websocket/manager.py#L87-L110)
- [event_bus.py:18-25](file://core/event_bus.py#L18-L25)
- [event_models.py:12-36](file://core/event_models.py#L12-L36)
- [websocket_manager.py:32-49](file://exchange/websocket_manager.py#L32-L49)

**Section sources**
- [websocket.ts:1-42](file://blackmarket-desktop/src/services/websocket.ts#L1-L42)
- [main.py:213-218](file://src_tauri/backend/main.py#L213-L218)
- [manager.py:1-21](file://src_tauri/backend/api/websocket/manager.py#L1-L21)
- [event_bus.py:1-25](file://core/event_bus.py#L1-L25)
- [event_models.py:1-36](file://core/event_models.py#L1-L36)
- [websocket_manager.py:1-49](file://exchange/websocket_manager.py#L1-L49)

## Core Components
This section summarizes the primary runtime components involved in real-time delivery.

### Frontend WebSocket Service
- Maintains either a native WebSocket or an SSE fallback depending on runtime.
- Sends an initial `authenticate` message containing the current API token.
- After receiving `authenticated`, starts ping/pong and resends any pending channel subscriptions.
- Supports channels: `market_updates`, `price_updates`, `signal_updates`, `portfolio_updates`, `position_updates`, `risk_updates`, `system_events`, `learning_updates`.
- Implements exponential backoff reconnection with maximum delay and diagnostic logging.

**Section sources**
- [websocket.ts:6-24](file://blackmarket-desktop/src/services/websocket.ts#L6-L24)
- [websocket.ts:78-183](file://blackmarket-desktop/src/services/websocket.ts#L78-L183)
- [websocket.ts:185-281](file://blackmarket-desktop/src/services/websocket.ts#L185-L281)
- [websocket.ts:284-318](file://blackmarket-desktop/src/services/websocket.ts#L284-L318)
- [websocket.ts:320-354](file://blackmarket-desktop/src/services/websocket.ts#L320-L354)

### Backend WebSocket Route
- Validates loopback access unless remote API is enabled.
- Applies per-client WebSocket rate limiting.
- Requires a configured API token.
- Accepts the connection, waits for an `authenticate` JSON message, validates the token, registers the connection, and sends `authenticated`.
- Reads subsequent messages and delegates them to the WebSocket manager.

**Section sources**
- [main.py:417-469](file://src_tauri/backend/main.py#L417-L469)

### Backend WebSocket Manager
- Subscribes to all mapped `EventType` values from the event bus.
- Tracks connections, per-connection subscribed channels, and per-connection outbound queues.
- Handles `subscribe`, `unsubscribe`, and ping-like messages.
- Maps internal events to WebSocket channels and enqueues messages for each subscribed connection.
- Uses a dedicated send task per connection to serialize network writes.

**Section sources**
- [manager.py:24-84](file://src_tauri/backend/api/websocket/manager.py#L24-L84)
- [manager.py:87-144](file://src_tauri/backend/api/websocket/manager.py#L87-L144)
- [manager.py:166-234](file://src_tauri/backend/api/websocket/manager.py#L166-L234)
- [manager.py:243-319](file://src_tauri/backend/api/websocket/manager.py#L243-L319)

### Event Bus
- Provides an async queue-backed publish/subscribe mechanism.
- Supports typed subscriptions and wildcard subscriptions.
- Persists events through an optional persistence callback.
- Drops events when the queue is full and logs dropped counts.
- Isolates handler failures so one failing handler does not block other handlers.

**Section sources**
- [event_bus.py:18-57](file://core/event_bus.py#L18-L57)
- [event_bus.py:63-115](file://core/event_bus.py#L63-L115)
- [event_bus.py:117-133](file://core/event_bus.py#L117-L133)

### Event Models
- Defines canonical event types including market data, signals, trades, positions, orders, learning/model events, risk alerts, system health, and notifications.
- Provides a structured `Event` model with identifier, timestamp, source, symbol, market, and payload.

**Section sources**
- [event_models.py:12-36](file://core/event_models.py#L12-L36)
- [event_models.py:39-56](file://core/event_models.py#L39-L56)

### Exchange WebSocket Manager
- Manages external Binance Spot and Futures WebSocket streams.
- Handles multiplexed streams, reconnection with exponential backoff, and handler dispatch.
- Tracks connection state, last message timestamps, reconnect attempts, and dropped messages.

**Section sources**
- [websocket_manager.py:32-49](file://exchange/websocket_manager.py#L32-L49)
- [websocket_manager.py:68-123](file://exchange/websocket_manager.py#L68-L123)
- [websocket_manager.py:150-186](file://exchange/websocket_manager.py#L150-L186)
- [websocket_manager.py:188-266](file://exchange/websocket_manager.py#L188-L266)

## Architecture Overview
The real-time architecture connects external market data into internal events, then fans those events out to frontend clients over WebSocket or SSE.

```mermaid
sequenceDiagram
participant Exchange as "Exchange WebSocket"
participant ExchangeMgr as "Exchange WebSocketManager"
participant Bus as "EventBus"
participant WSMgr as "Backend WebSocketManager"
participant Client as "Frontend WebSocketService"
Exchange->>ExchangeMgr : Market data frames
ExchangeMgr->>ExchangeMgr : Parse + validate
ExchangeMgr->>Bus : Publish internal Event
Bus->>WSMgr : Dispatch mapped EventType
WSMgr->>Client : WebSocket event message
Client->>Client : Route by channel
```

**Diagram sources**
- [websocket_manager.py:68-123](file://exchange/websocket_manager.py#L68-L123)
- [event_bus.py:44-57](file://core/event_bus.py#L44-L57)
- [manager.py:103-110](file://src_tauri/backend/api/websocket/manager.py#L103-L110)
- [manager.py:243-319](file://src_tauri/backend/api/websocket/manager.py#L243-L319)
- [websocket.ts:320-354](file://blackmarket-desktop/src/services/websocket.ts#L320-L354)

## Detailed Component Analysis

### WebSocket Connection Establishment and Authentication
The client establishes a WebSocket connection, immediately sends an authentication request, and waits for an `authenticated` response before considering itself connected. The backend validates the token using constant-time comparison and rejects invalid or missing tokens.

```mermaid
sequenceDiagram
participant Client as "Frontend WebSocketService"
participant API as "FastAPI /ws"
participant Manager as "WebSocketManager"
Client->>API : Connect /ws
API->>API : Validate loopback + rate limit + token configured
API->>Client : Accept connection
Client->>API : { type : "authenticate", token }
API->>API : Validate token
API-->>Client : { type : "authenticated" }
Client->>API : { type : "subscribe", channels }
API->>Manager : connect(websocket)
Manager-->>API : registered connection
```

**Diagram sources**
- [websocket.ts:185-253](file://blackmarket-desktop/src/services/websocket.ts#L185-L253)
- [main.py:417-455](file://src_tauri/backend/main.py#L417-L455)
- [manager.py:133-144](file://src_tauri/backend/api/websocket/manager.py#L133-L144)

**Section sources**
- [websocket.ts:185-253](file://blackmarket-desktop/src/services/websocket.ts#L185-L253)
- [main.py:417-455](file://src_tauri/backend/main.py#L417-L455)

### Message Protocols

#### Client-to-Server Messages
| Message Type | Fields | Purpose |
|---|---|---|
| `authenticate` | `type`, `token` | Proves ownership of the configured API token. |
| `subscribe` | `type`, `channels` | Subscribes to one or more WebSocket channels. |
| `unsubscribe` | `type`, `channels` | Unsubscribes from one or more WebSocket channels. |
| `ping` | `type` | Keepalive; backend responds with `pong`. |

**Section sources**
- [websocket.ts:18-24](file://blackmarket-desktop/src/services/websocket.ts#L18-L24)
- [websocket.ts:191-194](file://blackmarket-desktop/src/services/websocket.ts#L191-L194)
- [websocket.ts:284-288](file://blackmarket-desktop/src/services/websocket.ts#L284-L288)
- [manager.py:166-187](file://src_tauri/backend/api/websocket/manager.py#L166-L187)

#### Server-to-Client Messages
| Message Type | Fields | Purpose |
|---|---|---|
| `authenticated` | `type` | Confirms successful authentication. |
| `subscribed` | `type`, `channels` | Confirms active subscriptions. |
| `unsubscribed` | `type`, `channels` | Confirms removal of subscriptions. |
| `pong` | `type` | Keepalive acknowledgment. |
| `error` | `type`, `detail` | Reports validation or protocol errors. |
| `event` | `type`, `channel`, `event` | Delivers a mapped domain event. |

**Section sources**
- [manager.py:188-234](file://src_tauri/backend/api/websocket/manager.py#L188-L234)
- [manager.py:243-319](file://src_tauri/backend/api/websocket/manager.py#L243-L319)
- [websocket.ts:320-332](file://blackmarket-desktop/src/services/websocket.ts#L320-L332)

### Event Subscription Patterns
The backend maps internal event types to WebSocket channels. Clients subscribe to channels rather than raw event types.

| Internal Event Type | WebSocket Channel(s) |
|---|---|
| `MARKET_DATA` | `price_updates` |
| `MARKET_SNAPSHOT` | `market_updates` |
| `SIGNAL_PROPOSED` | `signal_updates` |
| `SIGNAL_VALIDATED` | `signal_updates` |
| `SIGNAL_REJECTED` | `signal_updates`, `system_events` |
| `SIGNAL_EXPIRED` | `signal_updates` |
| `PREDICTION` | `learning_updates` |
| `TRADE_PROPOSED` | `portfolio_updates`, `signal_updates` |
| `TRADE_EXECUTED` | `portfolio_updates`, `position_updates` |
| `TRADE_PARTIALLY_FILLED` | `portfolio_updates`, `position_updates` |
| `TRADE_CLOSED` | `portfolio_updates`, `position_updates` |
| `TRADE_CANCELLED` | `portfolio_updates`, `system_events` |
| `TRADE_REJECTED` | `portfolio_updates`, `system_events` |
| `POSITION_OPENED` | `position_updates`, `portfolio_updates` |
| `POSITION_CLOSED` | `position_updates`, `portfolio_updates` |
| `ORDER_PLACED` | `portfolio_updates` |
| `ORDER_FILLED` | `portfolio_updates`, `position_updates` |
| `LEARNING_UPDATE` | `learning_updates` |
| `MODEL_TRAINED` | `learning_updates` |
| `MODEL_PROMOTED` | `learning_updates` |
| `MODEL_ROLLED_BACK` | `learning_updates` |
| `RISK_ALERT` | `risk_updates`, `system_events` |
| `SYSTEM_HEALTH` | `system_events` |
| `NOTIFICATION` | `system_events` |

**Section sources**
- [manager.py:24-84](file://src_tauri/backend/api/websocket/manager.py#L24-L84)
- [event_models.py:12-36](file://core/event_models.py#L12-L36)

### Event Delivery Flow
When an internal event is published to the event bus, the WebSocket manager forwards it only to connections subscribed to the corresponding channel. Each connection has its own outbound queue and send task.

```mermaid
flowchart TD
Start(["Internal Event Published"]) --> MapChannels["Map EventType to WebSocket Channels"]
MapChannels --> HasChannels{"Mapped Channels?"}
HasChannels --> |No| EndIgnore["Ignore Event"]
HasChannels --> |Yes| IterateChannel["Iterate Mapped Channels"]
IterateChannel --> GetSubs["Get Subscribed Connections"]
GetSubs --> Enqueue["Enqueue WebSocketEventMessage"]
Enqueue --> SendLoop["Per-Connection Send Loop"]
SendLoop --> Deliver["Send JSON Over WebSocket"]
Deliver --> End(["Delivery Complete"])
```

**Diagram sources**
- [manager.py:243-319](file://src_tauri/backend/api/websocket/manager.py#L243-L319)

**Section sources**
- [manager.py:243-319](file://src_tauri/backend/api/websocket/manager.py#L243-L319)

### Client-Side Implementation Examples

#### Connecting and Authenticating
- Create the WebSocket service instance.
- Call `connect()`.
- In Tauri desktop mode, the client sends `authenticate` with the current API token.
- On receiving `authenticated`, the client starts ping/pong and resends subscriptions.

**Section sources**
- [websocket.ts:185-253](file://blackmarket-desktop/src/services/websocket.ts#L185-L253)

#### Subscribing to Channels
- Use `subscribe(channel, callback)` to register a handler.
- The first subscription for a channel triggers a `subscribe` message to the backend.
- When the last listener is removed, the client sends `unsubscribe`.

**Section sources**
- [websocket.ts:334-350](file://blackmarket-desktop/src/services/websocket.ts#L334-L350)
- [manager.py:188-234](file://src_tauri/backend/api/websocket/manager.py#L188-L234)

#### Handling Events
- Listen for channel-specific events or the generic `event` emitter.
- For SSE fallback, the client maps internal `event_type` values to channels and emits both channel events and a global event.

**Section sources**
- [websocket.ts:320-332](file://blackmarket-desktop/src/services/websocket.ts#L320-L332)
- [websocket.ts:109-144](file://blackmarket-desktop/src/services/websocket.ts#L109-L144)

#### Reconnection Logic
- On close or error, the client schedules a reconnect with exponential backoff.
- Special handling exists for rate-limit close code `4429`.
- Maximum reconnect delay is capped.
- Manual disconnect prevents automatic reconnection.

**Section sources**
- [websocket.ts:196-212](file://blackmarket-desktop/src/services/websocket.ts#L196-L212)
- [websocket.ts:298-318](file://blackmarket-desktop/src/services/websocket.ts#L298-L318)
- [websocket.ts:356-375](file://blackmarket-desktop/src/services/websocket.ts#L356-L375)

### Error Recovery
- Invalid WebSocket requests return an `error` acknowledgement.
- Authentication failure closes the connection with a specific reason.
- Slow clients may cause outbound queue overflow; the backend drops or evicts stale messages depending on channel behavior.
- The frontend records diagnostics for connection failures, authentication issues, and reconnect scheduling.

**Section sources**
- [manager.py:166-179](file://src_tauri/backend/api/websocket/manager.py#L166-L179)
- [main.py:437-450](file://src_tauri/backend/main.py#L437-L450)
- [manager.py:263-300](file://src_tauri/backend/api/websocket/manager.py#L263-L300)
- [websocket.ts:214-228](file://blackmarket-desktop/src/services/websocket.ts#L214-L228)

## Dependency Analysis
The WebSocket layer depends on several subsystems:

```mermaid
graph LR
WSRoute["FastAPI /ws Route"] --> WSManager["WebSocketManager"]
WSManager --> EventBus["EventBus"]
WSManager --> Schemas["Pydantic Schemas"]
EventBus --> EventModels["EventType + Event"]
ExchangeWS["Exchange WebSocketManager"] --> EventBus
Frontend["Frontend WebSocketService"] --> WSRoute
```

**Diagram sources**
- [main.py:417-469](file://src_tauri/backend/main.py#L417-L469)
- [manager.py:87-110](file://src_tauri/backend/api/websocket/manager.py#L87-L110)
- [event_bus.py:18-57](file://core/event_bus.py#L18-L57)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [websocket_manager.py:32-49](file://exchange/websocket_manager.py#L32-L49)
- [websocket.ts:1-42](file://blackmarket-desktop/src/services/websocket.ts#L1-L42)

**Section sources**
- [manager.py:1-21](file://src_tauri/backend/api/websocket/manager.py#L1-L21)
- [schemas.py:78-83](file://src_tauri/backend/api/routes/schemas.py#L78-L83)
- [schemas.py:455-455](file://src_tauri/backend/api/routes/schemas.py#L455-L455)

## Performance Considerations

### Real-Time Data Delivery
- The event bus uses a bounded `asyncio.Queue`; when full, events are dropped and logged.
- The SSE dashboard stream also uses a bounded queue and replaces the oldest event when full to keep dashboard state fresh.
- The WebSocket manager assigns each connection an outbound queue and a dedicated send task to serialize network writes.
- High-frequency market snapshot events can trigger queue eviction logic to preserve freshness.

**Section sources**
- [event_bus.py:44-57](file://core/event_bus.py#L44-L57)
- [main.py:373-414](file://src_tauri/backend/main.py#L373-L414)
- [manager.py:243-300](file://src_tauri/backend/api/websocket/manager.py#L243-L300)

### Connection Pooling and Multiplexing
- The exchange WebSocket manager groups streams per connection and splits large stream lists into chunks.
- It tracks active connections per market and reports overall status including `active_connections` and `active_streams`.
- Reconnection uses exponential backoff up to a maximum delay.

**Section sources**
- [websocket_manager.py:32-49](file://exchange/websocket_manager.py#L32-L49)
- [websocket_manager.py:222-229](file://exchange/websocket_manager.py#L222-L229)
- [websocket_manager.py:125-186](file://exchange/websocket_manager.py#L125-L186)

### Resource Management
- The WebSocket manager cancels and awaits send tasks during shutdown.
- The event bus supports graceful stop with timeout and tracks pending/dropped events.
- The frontend stops ping intervals, clears timers, and avoids reconnect after manual disconnect.

**Section sources**
- [manager.py:112-131](file://src_tauri/backend/api/websocket/manager.py#L112-L131)
- [event_bus.py:117-133](file://core/event_bus.py#L117-L133)
- [websocket.ts:284-318](file://blackmarket-desktop/src/services/websocket.ts#L284-L318)
- [websocket.ts:356-375](file://blackmarket-desktop/src/services/websocket.ts#L356-L375)

## Troubleshooting Guide

### WebSocket Connectivity Issues
| Symptom | Likely Cause | Recommended Action |
|---|---|---|
| Connection closed immediately with loopback restriction | Remote host not allowed and remote API disabled | Run locally or enable remote API configuration safely. |
| Connection closed with rate limit exceeded | Too many WebSocket connections from the same client | Reduce connection frequency and implement backoff. |
| Authentication required or token mismatch | Missing or incorrect API token | Ensure the frontend obtains the current API token and sends it in `authenticate`. |
| Backend starting | WebSocket manager not initialized yet | Retry after backend readiness. |

**Section sources**
- [main.py:417-433](file://src_tauri/backend/main.py#L417-L433)
- [main.py:437-450](file://src_tauri/backend/main.py#L437-L450)

### Message Delivery Problems
| Symptom | Likely Cause | Recommended Action |
|---|---|---|
| No events received | Client did not subscribe to relevant channels | Subscribe to appropriate channels such as `market_updates`, `portfolio_updates`, or `system_events`. |
| Stale market snapshots | Slow consumer or full outbound queue | Inspect frontend processing latency; consider debouncing UI updates. |
| Dropped events in event bus | Internal event queue overflow | Investigate slow subscribers and persistence latency. |
| Ping/pong not working | Connection closed or not authenticated | Verify `authenticated` received before sending pings. |

**Section sources**
- [manager.py:188-234](file://src_tauri/backend/api/websocket/manager.py#L188-L234)
- [manager.py:263-300](file://src_tauri/backend/api/websocket/manager.py#L263-L300)
- [event_bus.py:44-57](file://core/event_bus.py#L44-L57)
- [websocket.ts:284-318](file://blackmarket-desktop/src/services/websocket.ts#L284-L318)

### Diagnostic Signals
- Frontend diagnostics record connection state changes, authentication outcomes, connection failures, and reconnect scheduling.
- Backend logs include WebSocket connection/disconnection events, handler failures, and queue overflow warnings.
- Exchange WebSocket manager exposes status snapshots with connection counts, message age, reconnect attempts, and dropped messages.

**Section sources**
- [websocket.ts:62-76](file://blackmarket-desktop/src/services/websocket.ts#L62-L76)
- [websocket.ts:214-228](file://blackmarket-desktop/src/services/websocket.ts#L214-L228)
- [websocket.ts:298-318](file://blackmarket-desktop/src/services/websocket.ts#L298-L318)
- [websocket_manager.py:150-186](file://exchange/websocket_manager.py#L150-L186)

## Conclusion
The BlackMarket AI WebSocket API provides a secure, channel-based real-time interface backed by an internal event bus. Clients authenticate once, subscribe to semantic channels, and receive structured events for market data, trading activity, learning/model updates, risk alerts, and system notifications. The backend isolates connection management, serialization, and event routing behind a WebSocket manager, while the frontend implements robust connection lifecycle, ping/pong keepalive, and exponential-backoff reconnection. For high-throughput scenarios, monitor event bus queue pressure, outbound WebSocket queue saturation, and exchange stream freshness to maintain reliable real-time delivery.