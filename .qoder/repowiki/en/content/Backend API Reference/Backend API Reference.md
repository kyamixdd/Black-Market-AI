# Backend API Reference

<cite>
**Referenced Files in This Document**   
- [main.py](file://src_tauri/backend/main.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [markets.py](file://src_tauri/backend/api/routes/markets.py)
- [portfolio.py](file://src_tauri/backend/api/routes/portfolio.py)
- [settings.py](file://src_tauri/backend/api/routes/settings.py)
- [autonomous.py](file://src_tauri/backend/api/routes/autonomous.py)
- [intelligence.py](file://src_tauri/backend/api/routes/intelligence.py)
- [learning.py](file://src_tauri/backend/api/routes/learning.py)
- [diagnostics.py](file://src_tauri/backend/api/routes/diagnostics.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [manager.py](file://src_tauri/backend/api/websocket/manager.py)
- [event_models.py](file://core/event_models.py)
- [request_validation.py](file://src_tauri/backend/api/request_validation.py)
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
This document is the authoritative API reference for the Black Market AI FastAPI backend. It covers REST endpoints, WebSocket streaming, authentication, rate limiting, CORS, request validation, middleware behavior, error handling, and operational guidance. The backend exposes local-first market data, portfolio state, settings, autonomous controls, intelligence summaries, learning pipelines, diagnostics, and system health through a secure FastAPI application.

## Project Structure
The backend is organized around:
- A FastAPI application entry point that configures lifespan, middleware, routers, SSE, and WebSocket endpoints.
- Feature-based route modules under `src_tauri/backend/api/routes`.
- A shared Pydantic schema layer defining request/response contracts.
- An orchestrator bridge translating API calls into domain operations.
- A WebSocket manager routing internal events to frontend clients.
- Core event models used by both HTTP and real-time layers.

```mermaid
graph TB
Client["Client"] --> FastAPI["FastAPI Application<br/>main.py"]
FastAPI --> Routers["Route Modules<br/>markets, portfolio, settings,<br/>autonomous, intelligence, learning, diagnostics"]
FastAPI --> SSE["SSE Stream<br/>/api/events/stream"]
FastAPI --> WS["WebSocket Endpoint<br/>/ws"]
Routers --> Bridge["OrchestratorBridge<br/>orchestrator_bridge.py"]
Bridge --> Orchestrator["Domain Engine"]
WS --> WSMgr["WebSocketManager<br/>websocket/manager.py"]
WSMgr --> EventBus["Event Bus"]
EventBus --> Events["Event Models<br/>event_models.py"]
```

**Diagram sources**
- [main.py:213-370](file://src_tauri/backend/main.py#L213-L370)
- [manager.py:87-131](file://src_tauri/backend/api/websocket/manager.py#L87-L131)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

**Section sources**
- [main.py:213-370](file://src_tauri/backend/main.py#L213-L370)
- [schemas.py:12-75](file://src_tauri/backend/api/routes/schemas.py#L12-L75)

## Core Components
- FastAPI application lifecycle initializes database, orchestrator, WebSocket manager, and background tasks.
- HTTP middleware enforces observability, loopback checks, token authentication, and per-client rate limiting.
- Route modules expose functional areas with typed requests/responses.
- OrchestratorBridge centralizes access to market data, signals, portfolio, positions, trades, intelligence, and learning state.
- WebSocketManager maps internal event types to channels and delivers messages to subscribed clients.

Key responsibilities:
- Authentication: Bearer token required for `/api` routes; optional public read endpoints are whitelisted.
- Rate limiting: Fixed-window sliding counter per client host.
- CORS: Configured for Tauri origins and development origins.
- Validation: Pydantic schemas plus bounded payload helpers.
- Error handling: Global exception handler returns safe error responses while logging diagnostic details.

**Section sources**
- [main.py:94-118](file://src_tauri/backend/main.py#L94-L118)
- [main.py:227-347](file://src_tauri/backend/main.py#L227-L347)
- [main.py:472-478](file://src_tauri/backend/main.py#L472-L478)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)
- [main.py:553-565](file://src_tauri/backend/main.py#L553-L565)

## Architecture Overview
The API follows a layered architecture:
- Clients call FastAPI endpoints.
- Endpoints validate inputs via Pydantic.
- Route handlers delegate to OrchestratorBridge.
- Bridge reads/writes domain state and external services.
- Internal events flow through an event bus and are published over SSE and WebSocket channels.

```mermaid
sequenceDiagram
participant C as "Client"
participant F as "FastAPI"
participant M as "Middleware"
participant R as "Route Handler"
participant B as "OrchestratorBridge"
participant D as "Domain Engine"
C->>F : HTTP Request
F->>M : Observability + Auth + Rate Limit
M-->>F : Proceed or Reject
F->>R : Validate Schema
R->>B : Delegate Operation
B->>D : Execute Domain Logic
D-->>B : Result
B-->>R : Normalized Response
R-->>C : JSON Response
```

**Diagram sources**
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)
- [orchestrator_bridge.py:25-49](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L49)

## Detailed Component Analysis

### Markets API
Functional area: market snapshots, symbols, analytics, correlation, breadth, volume, long/short ratios, candles.

Endpoints:
- GET `/api/markets`
  - Response: list of market snapshots with totals and counts.
  - Schema: `MarketListResponse`.
- GET `/api/markets/symbols`
  - Response: eligible symbols with metadata.
  - Schema: list of `MarketSymbolResponse`.
- GET `/api/markets/heatmap`
  - Response: heatmap items.
  - Schema: `MarketHeatmapResponse`.
- GET `/api/markets/analytics/{symbol}`
  - Query: `market`, `timeframe`.
  - Response: interval changes and indicator completeness.
- GET `/api/markets/correlation`
  - Query: `symbol_a`, `symbol_b`, `market`, `timeframe`, `limit`.
  - Response: Pearson correlation result.
- GET `/api/markets/scanner-status`
  - Response: scanner coverage and last scan outcome.
- GET `/api/markets/breadth`
  - Response: breadth statistics.
  - Schema: `MarketBreadthResponse`.
- GET `/api/markets/volume`
  - Query: `symbol`, `market`.
  - Response: trade flow and ticker volume metrics.
  - Schema: `VolumeResponse`.
- GET `/api/markets/long-short`
  - Query: `symbol`.
  - Response: account ratio, open interest, funding.
  - Schema: `LongShortResponse`.
- GET `/api/markets/{symbol}/candles`
  - Query: `market`, `timeframe`, `limit`, `end_time`.
  - Response: candle list.
  - Schema: `CandleListResponse`.
- GET `/api/markets/{symbol}`
  - Query: `market`.
  - Response: latest snapshot.
  - Schema: `MarketSnapshotResponse`.

Authentication: Required bearer token unless explicitly public.
Rate limiting: Applies globally per client host.
Error responses:
- 401 Unauthorized when token missing or invalid.
- 404 Not Found when snapshot unavailable.
- 503 Service Unavailable for temporary data source failures.

Example usage patterns:
- Fetch all markets and filter SPOT vs FUTURES using response fields.
- Retrieve historical candles and compute custom indicators client-side.
- Use analytics endpoint to check data completeness before analysis.

**Section sources**
- [markets.py:25-141](file://src_tauri/backend/api/routes/markets.py#L25-L141)
- [schemas.py:88-148](file://src_tauri/backend/api/routes/schemas.py#L88-L148)
- [orchestrator_bridge.py:65-107](file://src_tauri/backend/bridge/orchestrator_bridge.py#L65-L107)

### Portfolio API
Functional area: portfolio balance summary.

Endpoints:
- GET `/api/portfolio`
- GET `/api/portfolio/balance`
- GET `/api/portfolio/summary`
  - Response: balances, PnL, returns, available capital, drawdown.
  - Schema: `PortfolioBalanceResponse`.

Authentication: Required bearer token.
Rate limiting: Applies globally per client host.
Error responses:
- 401 Unauthorized when token missing or invalid.

Example usage patterns:
- Poll portfolio summary at low frequency for dashboard updates.
- Combine with WebSocket `portfolio_updates` channel for real-time changes.

**Section sources**
- [portfolio.py:9-18](file://src_tauri/backend/api/routes/portfolio.py#L9-L18)
- [schemas.py:179-201](file://src_tauri/backend/api/routes/schemas.py#L179-L201)
- [orchestrator_bridge.py:376-468](file://src_tauri/backend/bridge/orchestrator_bridge.py#L376-L468)

### Settings API
Functional area: runtime configuration including spot/futures toggles, risk parameters, Telegram notifications, and intelligence configuration.

Endpoints:
- GET `/api/settings`
  - Response: current settings.
  - Schema: `SettingsResponse`.
- POST `/api/settings`
  - Request: partial update object.
  - Schema: `SettingsRequest`.
  - Behavior: validates, persists, applies settings; triggers discovery when enabled.
  - Errors: 422 for validation errors, 500 if persistence fails.
- GET `/api/settings/intelligence`
  - Response: intelligence configuration.
  - Schema: `IntelligenceConfig`.
- PUT `/api/settings/intelligence`
  - Request: intelligence mode and overrides.
  - Response: updated intelligence configuration.
  - Errors: 422 for invalid configuration.

Authentication: Required bearer token.
Rate limiting: Applies globally per client host.
Validation highlights:
- Timeframes validated against supported set.
- Risk relationships enforced (e.g., per-trade risk cannot exceed total open risk).

Example usage patterns:
- Toggle SPOT/FUTURES discovery and persist symbol registry.
- Adjust risk limits and verify relationship constraints before applying.

**Section sources**
- [settings.py:17-74](file://src_tauri/backend/api/routes/settings.py#L17-L74)
- [schemas.py:569-640](file://src_tauri/backend/api/routes/schemas.py#L569-L640)
- [config.py:49-51](file://config.py#L49-L51)

### Autonomous Trading API
Functional area: autonomous paper engine control and Telegram integration.

Endpoints:
- GET `/api/autonomous/status`
  - Response: readiness and status.
- GET `/api/autonomous/decisions`
  - Query: `limit`.
  - Response: recent decisions.
- POST `/api/autonomous/control`
  - Request: enable/disable flag.
  - Behavior: restricts execution to paper trading; checks readiness reasons.
  - Errors: 409 conflict if real trading enabled or not ready; 422 if persistence fails.
- GET `/api/telegram/status`
  - Response: Telegram configuration and connection status.
- POST `/api/telegram/test`
  - Response: test result or failure reason.
  - Errors: 409 disabled, 502 connection test failed.

Authentication: Required bearer token.
Rate limiting: Applies globally per client host.

Example usage patterns:
- Check readiness reasons before enabling autonomous mode.
- Test Telegram connectivity after updating notification settings.

**Section sources**
- [autonomous.py:12-69](file://src_tauri/backend/api/routes/autonomous.py#L12-L69)

### Intelligence API
Functional area: strategy metrics, weights, regime classification, and evidence-based market analysis.

Endpoints:
- GET `/api/intelligence`
  - Response: strategy evaluations and weights.
  - Schema: `IntelligenceSummaryResponse`.
- GET `/api/intelligence/strategies`
  - Response: strategy performance metrics.
  - Schema: `StrategyMetricsListResponse`.
- GET `/api/intelligence/weights`
  - Response: weights by regime.
  - Schema: dict of `StrategyWeightResponse`.
- GET `/api/intelligence/regime/{symbol}`
  - Query: `market`, `timeframe`, `limit`.
  - Response: rule-based regime with evidence and freshness.
- GET `/api/intelligence/market-analysis/{symbol}`
  - Query: `market`, `timeframe`.
  - Response: observed and calculated evidence, risks, and interpretation.

Authentication: Required bearer token.
Rate limiting: Applies globally per client host.

Example usage patterns:
- Use regime classification to interpret market context.
- Combine market analysis output with portfolio and risk dashboards.

**Section sources**
- [intelligence.py:15-142](file://src_tauri/backend/api/routes/intelligence.py#L15-L142)
- [schemas.py:306-338](file://src_tauri/backend/api/routes/schemas.py#L306-L338)
- [orchestrator_bridge.py:630-662](file://src_tauri/backend/bridge/orchestrator_bridge.py#L630-L662)

### Learning API
Functional area: model status, predictions, performance, strategy lab backtests, model registry.

Endpoints:
- GET `/api/learning`
- GET `/api/learning/status`
  - Response: learning engine status.
  - Schema: `LearningStatusResponse`.
- GET `/api/learning/predictions`
  - Query: `limit`.
  - Response: recent predictions with accuracy.
  - Schema: `PredictionListResponse`.
- GET `/api/learning/performance`
  - Response: classification metrics and closed-paper performance.
- GET `/api/learning/strategy-comparison`
  - Query: `symbol`, `market`, `timeframe`, `limit`.
  - Response: out-of-sample comparison across strategies.
- GET `/api/learning/strategy-dna`
  - Response: auditable strategy profiles from backtests and trades.
- GET `/api/learning/models`
  - Response: model registry.
  - Schema: `ModelRegistryListResponse`.
- POST `/api/learning/strategy-lab`
  - Request: deterministic backtest configuration.
  - Behavior: validates dates, fetches candles, runs simulation, saves report.
  - Errors: 422 for invalid configuration or unsupported strategy.
- POST `/api/learning/strategy-lab/compare`
  - Request: compare selected strategies on same window.
  - Behavior: runs multiple labs and aggregates results.

Authentication: Required bearer token.
Rate limiting: Applies globally per client host.
Payload size limit: Strategy Lab requests enforce bounded JSON payload size.

Example usage patterns:
- Run single-strategy lab and inspect regime-conditioned performance.
- Compare multiple strategies and persist reports for auditability.

**Section sources**
- [learning.py:24-374](file://src_tauri/backend/api/routes/learning.py#L24-L374)
- [schemas.py:340-409](file://src_tauri/backend/api/routes/schemas.py#L340-L409)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)
- [orchestrator_bridge.py:664-753](file://src_tauri/backend/bridge/orchestrator_bridge.py#L664-L753)

### Diagnostics API
Functional area: ingestion of frontend diagnostic events.

Endpoints:
- POST `/api/diagnostics/frontend`
  - Request: batch of diagnostic events.
  - Behavior: redacts sensitive text, logs structured events.
  - Response: accepted count.

Authentication: Required bearer token.
Rate limiting: Applies globally per client host.

Example usage patterns:
- Batch send frontend errors and performance metrics for backend correlation.

**Section sources**
- [diagnostics.py:14-75](file://src_tauri/backend/api/routes/diagnostics.py#L14-L75)

### System Management Endpoints
Functional area: health, shutdown, and system status.

Endpoints:
- GET `/health`
  - Response: health status including backend readiness, WebSocket connectivity, database, market data, learning, paper trading, uptime, version.
  - Schema: `HealthResponse`.
- POST `/_internal/shutdown`
  - Header: Authorization bearer token matching shutdown token.
  - Behavior: graceful shutdown initiated by owning desktop process.
  - Errors: 401/403 invalid token, 404 not configured, 503 server not ready.
- GET `/api/system/status`
  - Response: system status with components, metrics, uptime.
  - Schema: `SystemHealthResponse`.

Authentication:
- `/health`: no bearer requirement.
- `/_internal/shutdown`: requires specific shutdown token.
- `/api/system/status`: requires bearer token due to `/api` prefix.

**Section sources**
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [schemas.py:642-658](file://src_tauri/backend/api/routes/schemas.py#L642-L658)

### WebSocket API
Functional area: authenticated real-time event streaming.

Connection:
- URL: `ws://host/ws`
- Loopback restriction: remote connections blocked unless remote API mode is enabled.
- Rate limit: connection attempts limited per client host.
- Authentication handshake:
  - First message must be JSON: `{"type": "authenticate", "token": "<api_token>"}`.
  - On success: server sends `{"type": "authenticated"}`.
  - On failure: connection closes with appropriate code.

Message protocol:
- Client-to-server:
  - Subscribe: `{"type": "subscribe", "channels": [...]}`
  - Unsubscribe: `{"type": "unsubscribe", "channels": [...]}`
  - Ping: `{"type": "ping"}`
- Server-to-client:
  - Acknowledgements: `{"type": "authenticated|subscribed|unsubscribed|pong|error", ...}`
  - Events: `{"type": "event", "channel": "...", "event": {...}}`

Channels:
- `market_updates`
- `price_updates`
- `signal_updates`
- `portfolio_updates`
- `position_updates`
- `risk_updates`
- `system_events`
- `learning_updates`

Event mapping:
- Market data and snapshots map to price and market channels.
- Signals map to signal updates and sometimes system events.
- Trades and positions map to portfolio and position channels.
- Learning updates and model lifecycle events map to learning updates.
- Risk alerts and system health map to risk and system channels.

```mermaid
sequenceDiagram
participant C as "Client"
participant W as "WebSocket Endpoint"
participant M as "WebSocketManager"
participant E as "EventBus"
C->>W : Connect /ws
W->>W : Loopback + Rate Limit + Token Check
W->>W : Accept Connection
C->>W : {"type" : "authenticate","token" : "..."}
W->>M : connect()
W-->>C : {"type" : "authenticated"}
C->>W : {"type" : "subscribe","channels" : [...]}
W->>M : handle_message()
M-->>C : {"type" : "subscribed","channels" : [...]}
E-->>M : Event Published
M-->>C : {"type" : "event","channel" : "...","event" : {...}}
```

**Diagram sources**
- [main.py:417-469](file://src_tauri/backend/main.py#L417-L469)
- [manager.py:166-234](file://src_tauri/backend/api/websocket/manager.py#L166-L234)
- [manager.py:243-320](file://src_tauri/backend/api/websocket/manager.py#L243-L320)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

Subscription patterns:
- Subscribe to `system_events` for health and notifications.
- Subscribe to `portfolio_updates` and `position_updates` for trading activity.
- Subscribe to `signal_updates` for proposed/validated/rejected signals.
- Subscribe to `learning_updates` for model training and promotion events.
- Subscribe to `market_updates` and `price_updates` for real-time market data.

Error handling:
- Invalid messages return acknowledgement errors.
- Slow consumers may drop high-frequency events; market snapshot channel evicts stale entries to keep data fresh.

**Section sources**
- [manager.py:24-84](file://src_tauri/backend/api/websocket/manager.py#L24-L84)
- [manager.py:87-131](file://src_tauri/backend/api/websocket/manager.py#L87-L131)
- [manager.py:166-234](file://src_tauri/backend/api/websocket/manager.py#L166-L234)
- [manager.py:243-320](file://src_tauri/backend/api/websocket/manager.py#L243-L320)
- [schemas.py:66-86](file://src_tauri/backend/api/routes/schemas.py#L66-L86)

### Server-Sent Events (SSE)
Endpoint:
- GET `/api/events/stream`
- Purpose: authenticated stream of internal events for browser dashboards.
- Behavior: subscribes to all events, queues up to 512, drops oldest when full, keeps-alive every 15 seconds.
- Headers: `Cache-Control: no-cache, no-transform`, `X-Accel-Buffering: no`.

Authentication:
- Requires bearer token via standard API auth middleware.

**Section sources**
- [main.py:373-414](file://src_tauri/backend/main.py#L373-L414)

### Authentication and Security
Bearer tokens:
- All `/api` routes require `Authorization: Bearer <token>` unless explicitly public.
- Public read paths include community challenge endpoints and share links.
- Token validation uses constant-time comparison.

Remote API mode:
- Controlled by environment variables.
- When enabled, host must be loopback or `0.0.0.0`/`::`.
- Remote WebSocket connections are allowed only when remote API mode is enabled.

Security headers:
- `X-Request-ID` added by observability middleware.
- CORS allows specified origins and methods.

Rate limiting:
- Global fixed-window sliding counter per client host.
- Default API limit and login limit configurable via environment variables.
- Returns 429 with `Retry-After` header when exceeded.

CORS configuration:
- Allowed origins include Tauri origins and optionally dev origins.
- Methods: GET, POST, PATCH, DELETE, OPTIONS.
- Headers: Authorization, Content-Type, X-BM-Community-Owner.

**Section sources**
- [main.py:94-118](file://src_tauri/backend/main.py#L94-L118)
- [main.py:311-347](file://src_tauri/backend/main.py#L311-L347)
- [main.py:472-478](file://src_tauri/backend/main.py#L472-L478)

### Request Validation Framework
- Pydantic schemas define strict request/response contracts.
- Extra fields are forbidden where specified.
- Field validators normalize values and enforce ranges, patterns, and relationships.
- Payload size validator bounds JSON body size for large requests like Strategy Lab.

Common validations:
- Symbol patterns and normalization.
- Market enum enforcement.
- Timeframe enumeration against supported set.
- Risk parameter relationships.

**Section sources**
- [schemas.py:569-640](file://src_tauri/backend/api/routes/schemas.py#L569-L640)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)

### Middleware Chain
Order and responsibilities:
1. CORS middleware applied globally.
2. Observability middleware adds request ID, measures duration, and logs outcomes.
3. Local API auth middleware enforces loopback, token presence, public read exceptions, and rate limiting.
4. Route handlers execute business logic.

```mermaid
flowchart TD
Start(["HTTP Request"]) --> CORS["CORS Middleware"]
CORS --> OBS["Observability Middleware"]
OBS --> AUTH["Local API Auth + Rate Limit"]
AUTH --> ROUTE["Route Handler"]
ROUTE --> END(["HTTP Response"])
```

**Diagram sources**
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)
- [main.py:472-478](file://src_tauri/backend/main.py#L472-L478)

**Section sources**
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)

### Error Handling Strategies
- Global exception handler catches unhandled exceptions and returns safe 500 responses.
- Route handlers raise HTTPException with meaningful detail for validation and domain errors.
- WebSocket manager handles disconnects and slow consumers gracefully.
- SSE stream handles queue overflow and timeouts without crashing.

Common error responses:
- 401 Unauthorized: missing or invalid bearer token.
- 403 Forbidden: remote access disabled or invalid shutdown authorization.
- 404 Not Found: resource not found or internal endpoint not configured.
- 409 Conflict: operation restricted (e.g., autonomous control not allowed).
- 422 Unprocessable Entity: validation failure.
- 429 Too Many Requests: rate limit exceeded.
- 500 Internal Server Error: unexpected exception.
- 502 Bad Gateway: external service failure (e.g., Telegram test).
- 503 Service Unavailable: backend starting or data temporarily unavailable.

**Section sources**
- [main.py:553-565](file://src_tauri/backend/main.py#L553-L565)
- [markets.py:102-117](file://src_tauri/backend/api/routes/markets.py#L102-L117)
- [autonomous.py:34-48](file://src_tauri/backend/api/routes/autonomous.py#L34-L48)
- [manager.py:166-187](file://src_tauri/backend/api/websocket/manager.py#L166-L187)

## Dependency Analysis
High-level dependencies:
- Routes depend on OrchestratorBridge for domain operations.
- OrchestratorBridge depends on Orchestrator, Repository, CandleManager, and analytics utilities.
- WebSocketManager depends on EventBus and Event models.
- Schemas provide shared contracts for requests and responses.

```mermaid
graph LR
Markets["markets.py"] --> Bridge["orchestrator_bridge.py"]
Portfolio["portfolio.py"] --> Bridge
Settings["settings.py"] --> Bridge
Autonomous["autonomous.py"] --> Bridge
Intelligence["intelligence.py"] --> Bridge
Learning["learning.py"] --> Bridge
Bridge --> Orchestrator["Orchestrator"]
Bridge --> Repo["Repository"]
Bridge --> Candle["CandleManager"]
WS["websocket/manager.py"] --> EventBus["EventBus"]
WS --> Events["event_models.py"]
Schemas["schemas.py"] --> Markets
Schemas --> Portfolio
Schemas --> Settings
Schemas --> Intelligence
Schemas --> Learning
```

**Diagram sources**
- [markets.py:9-19](file://src_tauri/backend/api/routes/markets.py#L9-L19)
- [portfolio.py:4-8](file://src_tauri/backend/api/routes/portfolio.py#L4-L8)
- [settings.py:7-15](file://src_tauri/backend/api/routes/settings.py#L7-L15)
- [autonomous.py:9-10](file://src_tauri/backend/api/routes/autonomous.py#L9-L10)
- [intelligence.py:7-13](file://src_tauri/backend/api/routes/intelligence.py#L7-L13)
- [learning.py:12-22](file://src_tauri/backend/api/routes/learning.py#L12-L22)
- [manager.py:12-20](file://src_tauri/backend/api/websocket/manager.py#L12-L20)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

**Section sources**
- [orchestrator_bridge.py:25-49](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L49)

## Performance Considerations
- Caching:
  - OrchestratorBridge caches candle refresh timestamps and analytics results with LRU-style eviction.
  - Strategy comparison endpoint includes short-lived in-process cache keyed by parameters.
- Streaming:
  - SSE uses a bounded queue and keeps-alive pings to maintain connection stability.
  - WebSocket manager uses per-connection outboxes and send tasks; slow consumers may drop events.
- Data freshness:
  - Market snapshots and analyses include age and freshness indicators.
- Rate limiting:
  - Protects against excessive requests and WebSocket connection storms.

Recommendations:
- Prefer paginated queries and reasonable limits for heavy endpoints.
- Cache client-side where possible for stable data like symbols and settings.
- Monitor WebSocket channel backpressure and unsubscribe from unused channels.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- 401 Unauthorized:
  - Ensure bearer token is present and matches configured API token.
  - Verify token is ASCII and correctly formatted.
- 403 Forbidden:
  - Remote API mode may be disabled; ensure environment configuration permits remote access.
  - Shutdown endpoint requires specific shutdown token.
- 429 Too Many Requests:
  - Back off according to `Retry-After` header; reduce polling frequency.
- 422 Unprocessable Entity:
  - Validate request schema fields; check timeframes, risk relationships, and payload sizes.
- 503 Service Unavailable:
  - Backend may still be initializing; retry after health becomes ready.
  - External data sources may be temporarily unavailable.
- WebSocket authentication failures:
  - Send authenticate message immediately after connection with correct token.
  - Confirm loopback or remote API mode configuration.

Debugging techniques:
- Inspect `X-Request-ID` header for correlating logs.
- Use `/health` and `/api/system/status` to assess backend readiness.
- Subscribe to `system_events` channel for operational notifications.
- Review structured logs for request outcomes and recommendations.

**Section sources**
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [manager.py:166-187](file://src_tauri/backend/api/websocket/manager.py#L166-L187)

## Conclusion
The Black Market AI backend provides a comprehensive, secure, and well-structured API surface for market data, portfolio management, settings, autonomous controls, intelligence insights, learning pipelines, diagnostics, and system health. Authentication, rate limiting, CORS, and robust error handling ensure safe operation. Consumers should leverage typed schemas, respect rate limits, use WebSocket channels for real-time updates, and monitor health endpoints for operational awareness.

[No sources needed since this section summarizes without analyzing specific files]