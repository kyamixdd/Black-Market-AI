# Service Layer & State Management

<cite>
**Referenced Files in This Document**
- [websocket.ts](file://blackmarket-desktop/src/services/websocket.ts)
- [api.ts](file://blackmarket-desktop/src/services/api.ts)
- [backendClient.ts](file://blackmarket-desktop/src/services/backendClient.ts)
- [localAuth.ts](file://blackmarket-desktop/src/services/localAuth.ts)
- [marketData.ts](file://blackmarket-desktop/src/services/marketData.ts)
- [marketStore.ts](file://blackmarket-desktop/src/stores/marketStore.ts)
- [frontendDiagnostics.ts](file://blackmarket-desktop/src/services/frontendDiagnostics.ts)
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
This document explains the service layer and state management architecture for the Black Market AI desktop application. It focuses on:
- Real-time data streaming through a WebSocket client with automatic fallback to server-sent events.
- REST API abstraction for backend endpoints, including authentication injection and retry logic.
- Local authentication and session token handling.
- Market data fetching, validation, caching, and offline-aware state assessment.
- Zustand-based state management and synchronization between services and UI.
- Connection management, error recovery, diagnostics, and performance considerations for high-frequency updates.
- Guidance for extending services and adding new data sources.

## Project Structure
The relevant frontend implementation lives under `blackmarket-desktop/src`. The key layers are:
- Services: `websocket.ts`, `api.ts`, `backendClient.ts`, `localAuth.ts`, `marketData.ts`, `frontendDiagnostics.ts`
- Store: `stores/marketStore.ts`
- UI components consume these services and subscribe to store changes.

```mermaid
graph TB
subgraph "Frontend Services"
WS["WebSocketService<br/>Real-time streaming"]
API["ApiService<br/>REST endpoints"]
Backend["BackendClient<br/>Fetch wrapper + retries"]
Auth["LocalAuth<br/>Token holder"]
Market["MarketData<br/>Parsing + validation"]
Diag["FrontendDiagnostics<br/>Observability"]
end
subgraph "State"
Store["Zustand MarketStore<br/>UI state"]
end
subgraph "Backend"
REST["/api/* REST endpoints"]
SSE["/api/events/stream<br/>SSE proxy"]
WSS["ws://127.0.0.1:8765/ws<br/>WebSocket"]
end
WS --> |Subscribe / Events| WSS
WS --> |Fallback SSE| SSE
API --> |Authenticated requests| REST
Backend --> |Retryable fetch| REST
Auth --> |Bearer token| API
Auth --> |Bearer token| WS
Market --> |Parse candles/snapshots| API
Store --> |Render charts/analytics| UI
WS --> |Update price/snapshots| Store
API --> |Load history/summary| Store
API --> Diag
WS --> Diag
```

**Diagram sources**
- [websocket.ts:26-389](file://blackmarket-desktop/src/services/websocket.ts#L26-L389)
- [api.ts:23-127](file://blackmarket-desktop/src/services/api.ts#L23-L127)
- [backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)
- [marketData.ts:47-139](file://blackmarket-desktop/src/services/marketData.ts#L47-L139)
- [marketStore.ts:42-72](file://blackmarket-desktop/src/stores/marketStore.ts#L42-L72)
- [frontendDiagnostics.ts:42-70](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L42-L70)

**Section sources**
- [websocket.ts:1-389](file://blackmarket-desktop/src/services/websocket.ts#L1-L389)
- [api.ts:1-128](file://blackmarket-desktop/src/services/api.ts#L1-L128)
- [backendClient.ts:1-242](file://blackmarket-desktop/src/services/backendClient.ts#L1-L242)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)
- [marketData.ts:1-140](file://blackmarket-desktop/src/services/marketData.ts#L1-L140)
- [marketStore.ts:1-72](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L72)
- [frontendDiagnostics.ts:1-122](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L1-L122)

## Core Components
- WebSocketService: Manages authenticated WebSocket connections, channel subscriptions, ping/pong keepalive, SSE fallback, connection state, and exponential backoff reconnection.
- ApiService: Axios-based REST client that injects authorization headers, records diagnostics, and exposes typed methods for markets, signals, portfolio, learning, risk, and system endpoints.
- BackendClient: Low-level fetch wrapper with timeout, cancellation, retry for specific HTTP statuses, metrics collection, and environment-aware base URLs.
- LocalAuth: In-memory token storage used by both REST and WebSocket transports.
- MarketData: Parsing, validation, merging, and health assessment for candle and snapshot payloads.
- MarketStore: Zustand store holding market selection, chart data, analytics, loading, and error states.
- FrontendDiagnostics: Centralized event logging with redaction, limits, and subscription support.

**Section sources**
- [websocket.ts:26-389](file://blackmarket-desktop/src/services/websocket.ts#L26-L389)
- [api.ts:23-127](file://blackmarket-desktop/src/services/api.ts#L23-L127)
- [backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)
- [marketData.ts:25-139](file://blackmarket-desktop/src/services/marketData.ts#L25-L139)
- [marketStore.ts:42-72](file://blackmarket-desktop/src/stores/marketStore.ts#L42-L72)
- [frontendDiagnostics.ts:42-70](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L42-L70)

## Architecture Overview
The frontend communicates with the backend via two transports:
- REST over HTTP using an Axios client (`ApiService`) backed by a robust fetch wrapper (`BackendClient`).
- Real-time streaming via WebSocket in the desktop runtime or Server-Sent Events (SSE) in hosted browsers.

Authentication is provided as a per-launch Bearer token managed by `LocalAuth`. Both REST and WebSocket paths attach this token. Diagnostics are recorded for all network activity.

```mermaid
sequenceDiagram
participant UI as "UI Components"
participant Store as "MarketStore"
participant WS as "WebSocketService"
participant API as "ApiService"
participant BE as "BackendClient"
participant Auth as "LocalAuth"
participant Backend as "Backend"
UI->>WS : connect()
WS->>Auth : getApiToken()
WS->>Backend : ws : //127.0.0.1 : 8765/ws
Backend-->>WS : authenticated message
WS->>Backend : subscribe(channels)
Backend-->>WS : event messages
WS->>Store : update price/snapshot
UI->>API : getMarkets()/getCandles(...)
API->>Auth : getApiAuthorization()
API->>BE : GET /markets*
BE-->>API : JSON response
API-->>UI : parsed data
UI->>Store : setCandles()/setHeatmap()
```

**Diagram sources**
- [websocket.ts:78-282](file://blackmarket-desktop/src/services/websocket.ts#L78-L282)
- [api.ts:34-76](file://blackmarket-desktop/src/services/api.ts#L34-L76)
- [backendClient.ts:114-176](file://blackmarket-desktop/src/services/backendClient.ts#L114-L176)
- [localAuth.ts:11-13](file://blackmarket-desktop/src/services/localAuth.ts#L11-L13)

## Detailed Component Analysis

### WebSocket Client and Real-Time Streaming
Responsibilities:
- Connect to the desktop WebSocket endpoint or fall back to SSE when not in the Tauri runtime.
- Authenticate using the current API token.
- Manage channels such as `price_updates`, `market_updates`, `signal_updates`, `portfolio_updates`, `position_updates`, `risk_updates`, `system_events`, and `learning_updates`.
- Maintain connection state, ping/pong keepalive, and exponential backoff reconnection.
- Emit generic events and channel-specific callbacks.

Key behaviors:
- Desktop runtime uses `ws://127.0.0.1:8765/ws`; hosted browser uses `/api/backend/events/stream` via `EventSource`.
- On successful authentication, it subscribes to active channels and starts periodic pings.
- Reconnection uses exponential delay capped at a maximum, with diagnostic recording for failures and reconnect scheduling.
- Manual disconnect clears timers, listeners, and subscriptions.

```mermaid
flowchart TD
Start(["connect()"]) --> CheckRuntime{"Desktop runtime?"}
CheckRuntime --> |No| UseSSE["Create EventSource<br/>to /api/backend/events/stream"]
CheckRuntime --> |Yes| CreateWS["Create WebSocket<br/>to ws://127.0.0.1:8765/ws"]
UseSSE --> SSEOpen{"onopen?"}
SSEOpen --> |Yes| SetConnected["setState('connected')"]
SSEOpen --> |No| SSEError["onerror -> scheduleReconnect()"]
CreateWS --> AuthCheck{"Has API token?"}
AuthCheck --> |No| RejectMissing["Reject + scheduleReconnect()"]
AuthCheck --> |Yes| SendAuth["Send authenticate(token)"]
SendAuth --> WSOpen{"onopen?"}
WSOpen --> |Yes| Subscribe["send subscribe(channels)"]
Subscribe --> PingStart["startPing()"]
PingStart --> Connected["setState('connected')"]
WSOpen --> |No| WSError["onerror/onclose -> scheduleReconnect()"]
SSEError --> End(["Exit"])
WSError --> End
Connected --> End
```

**Diagram sources**
- [websocket.ts:78-282](file://blackmarket-desktop/src/services/websocket.ts#L78-L282)
- [backendClient.ts:188-204](file://blackmarket-desktop/src/services/backendClient.ts#L188-L204)

**Section sources**
- [websocket.ts:26-389](file://blackmarket-desktop/src/services/websocket.ts#L26-L389)

### REST API Client Abstraction
Responsibilities:
- Provide a typed interface for backend endpoints covering markets, signals, portfolio, positions, trades, intelligence settings, learning, risk, activity, and system status.
- Inject Authorization headers from `LocalAuth`.
- Record request duration and outcome via diagnostics.
- Expose a convenience health check endpoint.

Error handling:
- Interceptors record success/failure diagnostics, including status codes and recommended actions.
- Errors are wrapped and returned as rejected promises.

```mermaid
classDiagram
class ApiService {
-client : AxiosInstance
-requestStartedAt : WeakMap
+getMarkets()
+getCandles(symbol, market, timeframe, limit)
+getSignals(market?, strategy?)
+getIntelligenceConfig()
+updateIntelligenceConfig(config)
+getHealth()
+getSystemStatus()
}
```

**Diagram sources**
- [api.ts:23-127](file://blackmarket-desktop/src/services/api.ts#L23-L127)

**Section sources**
- [api.ts:1-128](file://blackmarket-desktop/src/services/api.ts#L1-L128)

### Backend Communication Patterns and Retry Logic
Responsibilities:
- Provide a low-level fetch wrapper with configurable timeouts, cancellation, and retry for safe methods.
- Normalize errors into `BackendRequestError` with typed codes (`timeout`, `network`, `http`).
- Collect recent request metrics (count, failure count, average duration, p95).
- Determine environment-specific base URLs for REST and event transports.

Retry behavior:
- Retries only safe methods (GET/HEAD) and only for specific server errors (e.g., 502/503/504).
- Uses fixed incremental delays between attempts.
- Honors caller-provided abort signals and enforces internal timeouts.

```mermaid
flowchart TD
Enter(["performRequest(path, init)"]) --> BuildURL["Build URL from baseUrl + path"]
BuildURL --> SafeMethod{"Safe method (GET/HEAD)?"}
SafeMethod --> |Yes| Attempts["attempts = retries + 1"]
SafeMethod --> |No| Attempts["attempts = 1"]
Attempts --> Loop["for attempt in attempts"]
Loop --> AbortCheck{"Caller aborted?"}
AbortCheck --> |Yes| ThrowAbort["Throw abort error"]
AbortCheck --> |No| Fetch["fetch(url, signal, headers, no-store)"]
Fetch --> Ok{"response.ok?"}
Ok --> |No| Retryable{"Retryable status and attempt < max?"}
Retryable --> |Yes| Backoff["Delay before next attempt"]
Retryable --> |No| ThrowHTTP["Throw BackendRequestError('http', status)"]
Ok --> |Yes| ReturnJSON["Return JSON payload"]
Backoff --> Loop
ThrowAbort --> Exit(["Exit"])
ThrowHTTP --> Exit
ReturnJSON --> Exit
```

**Diagram sources**
- [backendClient.ts:114-176](file://blackmarket-desktop/src/services/backendClient.ts#L114-L176)

**Section sources**
- [backendClient.ts:1-242](file://blackmarket-desktop/src/services/backendClient.ts#L1-L242)

### Local Authentication and Session Management
Responsibilities:
- Hold the per-launch API token in memory.
- Provide helpers to set/get the token and build an Authorization header object.

Security considerations:
- Token is not persisted across page reloads; it must be supplied by the host process (Tauri supervisor).
- Headers are attached only when available; missing tokens cause connection/authentication failures.

```mermaid
stateDiagram-v2
[*] --> NoToken
NoToken --> HasToken : "setApiToken(token)"
HasToken --> NoToken : "setApiToken(null)"
```

**Diagram sources**
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)

**Section sources**
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)

### Market Data Service: Fetching, Validation, Caching, and Offline Support
Responsibilities:
- Parse and validate candle payloads, normalizing timestamps and ensuring numeric integrity.
- Merge incoming candles into existing arrays while enforcing a maximum size.
- Assess combined snapshot and candle data to determine readiness, degradation, or error states.
- Provide stable keys for chart datasets.

Offline and resilience:
- `assessMarketData` returns explicit states based on payload validity and freshness, enabling UI to show degraded or disconnected indicators even when the backend is unavailable.
- Merging supports incremental updates without losing historical context.

```mermaid
flowchart TD
Start(["assessMarketData(snapshot, candleResponse, symbol, market, now)"]) --> ParseCandles["parseMarketCandles(candleResponse)"]
ParseCandles --> ValidCandles{"Candles valid and non-empty?"}
ValidCandles --> |No| ErrorState["Return state='error'"]
ValidCandles --> |Yes| ValidateSnapshot["Validate snapshot fields and match symbol/market"]
ValidateSnapshot --> SnapshotValid{"Snapshot valid?"}
SnapshotValid --> |No| DegradedNoSnapshot["Return state='degraded', snapshot=null"]
SnapshotValid --> |Yes| Freshness["Compute snapshotTime and compare to now"]
Freshness --> Fresh{"Within acceptable window?"}
Fresh --> |No| DegradedOld["Return state='degraded', dataLoaded=true"]
Fresh --> |Yes| Ready["Return state='ready', dataLoaded=true"]
```

**Diagram sources**
- [marketData.ts:47-139](file://blackmarket-desktop/src/services/marketData.ts#L47-L139)

**Section sources**
- [marketData.ts:1-140](file://blackmarket-desktop/src/services/marketData.ts#L1-L140)

### State Management with Zustand and UI Synchronization
Responsibilities:
- Centralize selected symbol, market, timeframe, chart data, analytics, loading, and error states.
- Provide simple setters for UI components to update state reactively.

Synchronization patterns:
- Services parse and validate data, then call store actions to update slices like `candles`, `currentPrice`, `heatmap`, etc.
- UI components subscribe to the store and render accordingly.

```mermaid
classDiagram
class MarketState {
+markets
+symbols
+selectedSymbol
+selectedMarket
+selectedTimeframe
+candles
+currentPrice
+heatmap
+breadth
+volumeStats
+longShortStats
+loading
+error
+setMarkets(markets)
+setSymbols(symbols)
+setSelectedSymbol(symbol, market)
+setSelectedMarket(market)
+setSelectedTimeframe(timeframe)
+setCandles(key, candles)
+setCurrentPrice(price)
+setHeatmap(heatmap)
+setBreadth(breadth)
+setVolumeStats(stats)
+setLongShortStats(stats)
+setLoading(loading)
+setError(error)
}
```

**Diagram sources**
- [marketStore.ts:4-72](file://blackmarket-desktop/src/stores/marketStore.ts#L4-L72)

**Section sources**
- [marketStore.ts:1-72](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L72)

### Diagnostics and Observability
Responsibilities:
- Record structured diagnostic events with redacted sensitive information.
- Track pending and historical events, expose them for debugging, and provide operation tracing utilities.

Integration points:
- Used by REST interceptors and WebSocket lifecycle to log connection states, failures, and recommendations.

**Section sources**
- [frontendDiagnostics.ts:1-122](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L1-L122)

## Dependency Analysis
High-level dependencies:
- `websocket.ts` depends on `localAuth.ts` for tokens and `backendClient.ts` for transport URLs and runtime detection.
- `api.ts` depends on `backendClient.ts` for base URL/runtime detection and `localAuth.ts` for Authorization headers.
- `marketData.ts` is independent but consumed by services that call REST endpoints.
- `marketStore.ts` is consumed by UI components and updated by services.
- All network-related code emits diagnostics via `frontendDiagnostics.ts`.

```mermaid
graph LR
WS["websocket.ts"] --> Auth["localAuth.ts"]
WS --> BC["backendClient.ts"]
API["api.ts"] --> Auth
API --> BC
MD["marketData.ts"] --> API
MS["marketStore.ts"] --> UI["UI Components"]
API --> FD["frontendDiagnostics.ts"]
WS --> FD
```

**Diagram sources**
- [websocket.ts:1-3](file://blackmarket-desktop/src/services/websocket.ts#L1-L3)
- [api.ts:3-5](file://blackmarket-desktop/src/services/api.ts#L3-L5)
- [backendClient.ts:206-207](file://blackmarket-desktop/src/services/backendClient.ts#L206-L207)
- [frontendDiagnostics.ts:42-70](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L42-L70)

**Section sources**
- [websocket.ts:1-389](file://blackmarket-desktop/src/services/websocket.ts#L1-L389)
- [api.ts:1-128](file://blackmarket-desktop/src/services/api.ts#L1-L128)
- [backendClient.ts:1-242](file://blackmarket-desktop/src/services/backendClient.ts#L1-L242)
- [marketData.ts:1-140](file://blackmarket-desktop/src/services/marketData.ts#L1-L140)
- [marketStore.ts:1-72](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L72)
- [frontendDiagnostics.ts:1-122](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L1-L122)

## Performance Considerations
- High-frequency updates:
  - WebSocketService uses channel-based subscriptions and emits only necessary events.
  - Market candle merging caps array sizes to avoid unbounded growth.
  - SSE fallback avoids unnecessary WebSocket overhead in hosted browsers.
- Network efficiency:
  - BackendClient sets cache-control to no-store for fresh data and uses timeouts/cancellation to prevent resource leaks.
  - Axios client records durations and centralizes diagnostics.
- UI rendering:
  - Zustand store provides granular setters to minimize re-renders.
  - Consumers should batch updates where possible and avoid frequent full-state replacements.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and remedies:
- Missing authentication token:
  - WebSocket connection rejects if no token is present; ensure the Tauri supervisor supplies the per-launch token before connecting.
- Backend unreachable or intermittent:
  - BackendClient retries safe requests for specific server errors; verify backend availability and reduce concurrent refresh load.
- SSE/WebSocket disconnections:
  - WebSocketService schedules reconnection with exponential backoff; check backend readiness and event-stream logs.
- Invalid or stale market data:
  - `assessMarketData` returns degraded or error states; inspect payload structure and timestamp freshness.
- Diagnostics:
  - Use `recordFrontendDiagnostic` events to identify failed operations, status codes, and recommended actions.

**Section sources**
- [websocket.ts:171-183](file://blackmarket-desktop/src/services/websocket.ts#L171-L183)
- [websocket.ts:298-318](file://blackmarket-desktop/src/services/websocket.ts#L298-L318)
- [api.ts:55-75](file://blackmarket-desktop/src/services/api.ts#L55-L75)
- [backendClient.ts:148-176](file://blackmarket-desktop/src/services/backendClient.ts#L148-L176)
- [marketData.ts:118-139](file://blackmarket-desktop/src/services/marketData.ts#L118-L139)
- [frontendDiagnostics.ts:42-70](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L42-L70)

## Conclusion
The service layer combines a resilient WebSocket/SSE client, a typed REST API abstraction, and a robust fetch wrapper with retries and diagnostics. Local authentication ensures secure per-launch sessions. Market data parsing and validation enable reliable UI rendering even under degraded conditions. Zustand provides a clear state model for UI synchronization. Together, these components deliver real-time streaming, robust error handling, and performance-conscious design suitable for high-frequency trading dashboards.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Extending Services and Adding New Data Sources
- Add a new REST endpoint:
  - Extend `ApiService` with a new method that calls the appropriate axios route and returns typed data.
  - Ensure diagnostics capture the operation and status automatically via interceptors.
- Add a new real-time channel:
  - Define the channel type in `WebSocketChannel`.
  - Map backend event types to channels in the SSE parser or handle new message types in the WebSocket handler.
  - Subscribe consumers to the new channel and update the store accordingly.
- Integrate new market data:
  - Implement parsing/validation functions similar to `parseMarketCandles`.
  - Use `mergeMarketCandles` to combine incremental updates.
  - Update `assessMarketData` to include new fields and freshness checks.
- Observe and debug:
  - Use `recordFrontendDiagnostic` to log connection states, failures, and recommendations.
  - Inspect pending diagnostics for recent failures and correlate with backend logs.

**Section sources**
- [api.ts:79-127](file://blackmarket-desktop/src/services/api.ts#L79-L127)
- [websocket.ts:8-16](file://blackmarket-desktop/src/services/websocket.ts#L8-L16)
- [websocket.ts:114-143](file://blackmarket-desktop/src/services/websocket.ts#L114-L143)
- [marketData.ts:47-100](file://blackmarket-desktop/src/services/marketData.ts#L47-L100)
- [frontendDiagnostics.ts:42-70](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L42-L70)