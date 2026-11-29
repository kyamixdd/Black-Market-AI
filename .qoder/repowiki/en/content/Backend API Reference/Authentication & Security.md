# Authentication & Security

<cite>
**Referenced Files in This Document**   
- [main.py](file://src_tauri/backend/main.py)
- [SECURITY.md](file://SECURITY.md)
- [request_validation.py](file://src_tauri/backend/api/request_validation.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [evolution.py](file://src_tauri/backend/api/routes/evolution.py)
- [localAuth.ts](file://blackmarket-desktop/src/services/localAuth.ts)
- [route.ts](file://blackmarket-web/app/api/backend/[...path]/route.ts)
- [observability.py](file://core/observability.py)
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
This document explains the authentication and security model for the Black Market AI backend. It focuses on:
- Bearer token authentication for local and optional remote API access
- Request validation framework using Pydantic models and bounded JSON payload checks
- Process-local rate limiting for HTTP and WebSocket endpoints
- CORS configuration for Tauri desktop and development origins
- Security headers, structured logging, and sensitive data redaction
- The middleware chain that enforces authentication, rate limits, observability, and error handling
- Local desktop application context, session behavior, and data protection measures
- Examples of authenticated requests, token handling, and security best practices

The backend is a FastAPI service intended to run locally inside the Tauri desktop application. Remote API access is disabled by default and requires explicit configuration.

## Project Structure
The authentication and security logic is primarily implemented in the backend adapter, with supporting validation helpers and schemas in the API layer.

```mermaid
graph TB
Client["Desktop or Web Client"] --> Proxy["Next.js Backend Proxy<br/>blackmarket-web"]
Client --> DesktopClient["Tauri Frontend<br/>blackmarket-desktop"]
Proxy --> Backend["FastAPI Backend<br/>src_tauri/backend/main.py"]
DesktopClient --> Backend
Backend --> Validation["Request Validation<br/>api/request_validation.py"]
Backend --> Schemas["Pydantic Schemas<br/>api/routes/schemas.py"]
Backend --> Observability["Structured Logging<br/>core/observability.py"]
```

**Diagram sources**
- [main.py:213-218](file://src_tauri/backend/main.py#L213-L218)
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)
- [schemas.py:1-10](file://src_tauri/backend/api/routes/schemas.py#L1-L10)
- [observability.py:13-25](file://core/observability.py#L13-L25)

**Section sources**
- [main.py:213-218](file://src_tauri/backend/main.py#L213-L218)
- [SECURITY.md:28-49](file://SECURITY.md#L28-L49)

## Core Components
- **Bearer token authentication**: All `/api/*` routes require a valid `Authorization: Bearer <token>` header unless explicitly marked public. The token is compared using constant-time comparison to mitigate timing attacks.
- **Loopback enforcement**: By default, the API binds to loopback and rejects non-loopback clients unless remote API mode is enabled.
- **Rate limiting**: Process-local fixed-window sliding counters protect `/api/*` and WebSocket connections from abuse.
- **CORS**: Only configured Tauri origins are allowed; credentials are disabled.
- **Request validation**: Pydantic models enforce field types, ranges, enums, and length constraints. Some routes also apply bounded JSON payload validation.
- **Observability and redaction**: Requests are logged with request IDs and safe paths; sensitive values such as bearer tokens and secrets are redacted before logging.
- **Global exception handling**: Unhandled exceptions return a generic client-safe response while detailed diagnostics are logged server-side.

**Section sources**
- [main.py:94-118](file://src_tauri/backend/main.py#L94-L118)
- [main.py:227-262](file://src_tauri/backend/main.py#L227-L262)
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)
- [main.py:471-478](file://src_tauri/backend/main.py#L471-L478)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)
- [observability.py:13-25](file://core/observability.py#L13-L25)

## Architecture Overview
The backend uses FastAPI middleware to enforce security early in the request lifecycle. Routes are then registered under `/api`, and WebSocket/SSE endpoints provide real-time updates after authentication.

```mermaid
sequenceDiagram
participant Client as "Client"
participant FastAPI as "FastAPI Middleware"
participant Auth as "Authentication Middleware"
participant RateLimit as "Rate Limiter"
participant Router as "Route Handler"
participant Logger as "Observability Logger"
Client->>FastAPI : HTTP request to /api/*
FastAPI->>Logger : Attach request ID and start timing
FastAPI->>RateLimit : Check per-client rate limit
alt Exceeded
RateLimit-->>Client : 429 Too Many Requests
else Within limit
FastAPI->>Auth : Validate loopback and bearer token
alt Unauthorized or remote disabled
Auth-->>Client : 401 or 403
else Authorized
FastAPI->>Router : Call route handler
Router-->>Client : JSON response
FastAPI->>Logger : Log outcome without secrets
end
end
```

**Diagram sources**
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)
- [main.py:553-565](file://src_tauri/backend/main.py#L553-L565)
- [observability.py:13-25](file://core/observability.py#L13-L25)

## Detailed Component Analysis

### Bearer Token Authentication
The backend validates bearer tokens for all `/api/*` routes except explicitly public read endpoints. Public read includes community challenge listing and share links.

Key behaviors:
- Rejects requests without an `Authorization` header when required.
- Requires the scheme to be `Bearer`.
- Requires the token to be ASCII.
- Uses constant-time comparison against the configured API token.
- Sets an internal authenticated principal derived from the token hash.
- Allows OPTIONS preflight requests through CORS.

```mermaid
flowchart TD
Start(["HTTP Request"]) --> CheckPath["Is path under /api/?"]
CheckPath --> |No| SkipAuth["Skip API auth"]
CheckPath --> |Yes| PublicCheck{"Public read endpoint?"}
PublicCheck --> |Yes| Allow["Allow without token"]
PublicCheck --> |No| TokenPresent{"Authorization header present?"}
TokenPresent --> |No| MissingToken["Return 401 Unauthorized"]
TokenPresent --> |Yes| SchemeCheck{"Scheme is Bearer?"}
SchemeCheck --> |No| InvalidScheme["Return 401 Unauthorized"]
SchemeCheck --> |Yes| TokenASCII{"Token is ASCII?"}
TokenASCII --> |No| InvalidToken["Return 401 Unauthorized"]
TokenASCII --> |Yes| CompareToken{"Constant-time match?"}
CompareToken --> |No| WrongToken["Return 401 Unauthorized"]
CompareToken --> |Yes| Principal["Set authenticated principal"]
Principal --> Next["Call next middleware/route"]
```

**Diagram sources**
- [main.py:94-103](file://src_tauri/backend/main.py#L94-L103)
- [main.py:311-347](file://src_tauri/backend/main.py#L311-L347)

**Section sources**
- [main.py:94-103](file://src_tauri/backend/main.py#L94-L103)
- [main.py:311-347](file://src_tauri/backend/main.py#L311-L347)
- [SECURITY.md:30-39](file://SECURITY.md#L30-L39)

### Loopback and Remote API Controls
By default, the API binds to loopback and rejects non-loopback clients. Remote API mode can be enabled via environment variables, but it requires:
- A high-entropy API token
- Binding only to loopback or explicitly allowed hosts
- TLS at the ingress and network restrictions

```mermaid
flowchart TD
HostEnv["BLACKMARKET_API_HOST"] --> RemoteEnabled{"Remote API enabled?"}
RemoteEnabled --> |No| LoopbackOnly["Must be loopback host"]
RemoteEnabled --> |Yes| TokenRequired["Require BLACKMARKET_API_TOKEN"]
TokenRequired --> MinLength{"Token >= 32 bytes?"}
MinLength --> |No| Fail["Startup failure"]
MinLength --> |Yes| AllowedHost{"Host is loopback or 0.0.0.0/:: ?"}
AllowedHost --> |No| Fail
AllowedHost --> |Yes| BindHost["Bind configured host"]
```

**Diagram sources**
- [main.py:106-118](file://src_tauri/backend/main.py#L106-L118)
- [SECURITY.md:41-49](file://SECURITY.md#L41-L49)

**Section sources**
- [main.py:106-118](file://src_tauri/backend/main.py#L106-L118)
- [SECURITY.md:41-49](file://SECURITY.md#L41-L49)

### Rate Limiting Policies
Rate limiting is process-local and uses a fixed-window sliding counter with periodic cleanup.

- HTTP API limit: configurable via `BLACKMARKET_API_RATE_LIMIT`, default window is `BLACKMARKET_API_RATE_LIMIT_WINDOW_SECONDS`.
- WebSocket connection limit: separate key per client host.
- Bucket sweep: periodically removes expired timestamps to prevent unbounded growth.
- Limits reset on process restart and are not shared across processes.

```mermaid
flowchart TD
Entry(["Incoming Request"]) --> Key["Build rate-limit key"]
Key --> Sweep{"Sweep interval reached?"}
Sweep --> |Yes| Cleanup["Remove expired timestamps"]
Sweep --> |No| CheckBucket["Get or create bucket"]
Cleanup --> CheckBucket
CheckBucket --> Trim["Trim timestamps older than window"]
Trim --> Count{"Count >= limit?"}
Count --> |Yes| Reject["Return 429 Too Many Requests"]
Count --> |No| Record["Append current timestamp"]
Record --> Allow["Continue request"]
```

**Diagram sources**
- [main.py:227-262](file://src_tauri/backend/main.py#L227-L262)
- [main.py:311-315](file://src_tauri/backend/main.py#L311-L315)
- [main.py:417-425](file://src_tauri/backend/main.py#L417-L425)

**Section sources**
- [main.py:227-262](file://src_tauri/backend/main.py#L227-L262)
- [SECURITY.md:51-53](file://SECURITY.md#L51-L53)

### CORS Configuration
CORS is configured to allow only Tauri origins and selected development origins. Credentials are disabled, and only necessary headers are permitted.

- Allowed origins include Tauri protocol and HTTP origins plus any configured `BLACKMARKET_ALLOWED_ORIGINS`.
- Development mode adds Vite localhost origins.
- Allowed methods include GET, POST, PATCH, DELETE, and OPTIONS.
- Allowed headers include Authorization, Content-Type, and a community owner header used by the web proxy.

```mermaid
graph TB
Origins["Allowed Origins"] --> CORS["FastAPI CORSMiddleware"]
Methods["GET, POST, PATCH, DELETE, OPTIONS"] --> CORS
Headers["Authorization, Content-Type, X-BM-Community-Owner"] --> CORS
CORS --> Browser["Local Browser Dashboard"]
```

**Diagram sources**
- [main.py:78-83](file://src_tauri/backend/main.py#L78-L83)
- [main.py:471-478](file://src_tauri/backend/main.py#L471-L478)

**Section sources**
- [main.py:78-83](file://src_tauri/backend/main.py#L78-L83)
- [main.py:471-478](file://src_tauri/backend/main.py#L471-L478)

### Security Headers and Structured Logging
- Every successful request receives an `X-Request-ID` header.
- SSE streams include cache-control and buffering headers.
- Global exception handling returns a generic error response to clients while logging full diagnostics server-side.
- Sensitive values such as bearer tokens, API keys, passwords, and secrets are redacted in logs.

```mermaid
flowchart TD
Request["Request In"] --> Trace["Attach X-Request-ID"]
Trace --> Handle["Handle Route"]
Handle --> Response["Response Out"]
Response --> Header["Add X-Request-ID"]
Handle --> Log["Structured Log"]
Log --> Redact["Redact Secrets"]
Redact --> SafeLog["Safe Diagnostic Log"]
```

**Diagram sources**
- [main.py:265-308](file://src_tauri/backend/main.py#L265-L308)
- [main.py:410-414](file://src_tauri/backend/main.py#L410-L414)
- [main.py:553-565](file://src_tauri/backend/main.py#L553-L565)
- [observability.py:13-25](file://core/observability.py#L13-L25)

**Section sources**
- [main.py:265-308](file://src_tauri/backend/main.py#L265-L308)
- [main.py:410-414](file://src_tauri/backend/main.py#L410-L414)
- [main.py:553-565](file://src_tauri/backend/main.py#L553-L565)
- [observability.py:13-25](file://core/observability.py#L13-L25)

### Request Validation Framework
The backend uses Pydantic models for input validation and output formatting.

Validation patterns include:
- Enumerated fields for market type, signal direction, status, channels, and more.
- Numeric range constraints for balances, risk percentages, leverage, and quantities.
- String length and pattern constraints for symbols and identifiers.
- Forbidden extra fields for settings and manual order requests.
- Custom validators for timeframes and risk relationships.
- Bounded JSON payload size checks for complex payloads.

```mermaid
classDiagram
class SettingsRequest {
+bool spot_enabled
+bool futures_enabled
+string[] timeframes
+float risk_per_trade_pct
+float risk_max_daily_loss_pct
+float risk_max_total_open_pct
+float risk_max_leverage
+int max_spot_positions
+int max_futures_positions
}
class ManualOrderRequest {
+string symbol
+MarketType market
+string side
+string order_type
+float quantity
+float price
+float stop_loss
+float take_profit
+float leverage
}
class SignalRequest {
+string symbol
+MarketType market
+string strategy
+SignalDirection direction
+string timeframe
+float entry
+float stop_loss
+float[] take_profit
+float confidence
+string regime
+string[] reasons
}
class WebSocketClientMessage {
+string type
+WebSocketChannel[] channels
}
```

**Diagram sources**
- [schemas.py:555-614](file://src_tauri/backend/api/routes/schemas.py#L555-L614)
- [schemas.py:665-685](file://src_tauri/backend/api/routes/schemas.py#L665-L685)
- [schemas.py:77-84](file://src_tauri/backend/api/routes/schemas.py#L77-L84)

**Section sources**
- [schemas.py:1-10](file://src_tauri/backend/api/routes/schemas.py#L1-L10)
- [schemas.py:555-614](file://src_tauri/backend/api/routes/schemas.py#L555-L614)
- [schemas.py:665-685](file://src_tauri/backend/api/routes/schemas.py#L665-L685)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)

### Input Sanitization and Output Formatting
- Input sanitization is primarily performed through strict schema validation rather than ad hoc string cleaning.
- Some routes normalize values, such as trimming whitespace and uppercasing categories.
- Output responses are typed Pydantic models, ensuring consistent serialization and preventing accidental leakage of internal attributes.
- For large or complex payloads, bounded JSON validation prevents oversized bodies.

Examples of sanitization and normalization:
- Evolution and learning routes validate payload size before processing.
- Learning routes normalize category-like strings.
- Assistant routes trim query text before parsing commands.

**Section sources**
- [evolution.py:17-30](file://src_tauri/backend/api/routes/evolution.py#L17-L30)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)

### Middleware Chain
The middleware chain applies in this order:
1. **Observability middleware**: Adds request ID, tracks duration, and logs outcomes safely.
2. **Authentication middleware**: Enforces loopback policy, rate limits, public-read bypass, and bearer token validation.
3. **Route handlers**: Use Pydantic models and business logic.
4. **Global exception handler**: Catches unhandled exceptions and returns safe errors.

```mermaid
sequenceDiagram
participant MW1 as "Observability Middleware"
participant MW2 as "Authentication Middleware"
participant Handler as "Route Handler"
participant Exception as "Global Exception Handler"
MW1->>MW1 : Add request ID and timing
MW1->>MW2 : call_next(request)
MW2->>MW2 : Rate limit check
MW2->>MW2 : Loopback and bearer token validation
MW2->>Handler : call_next(request)
Handler-->>MW2 : Response or exception
MW2-->>MW1 : Response or exception
MW1-->>MW1 : Log outcome
Note over Exception : If unhandled exception occurs, return safe 500
```

**Diagram sources**
- [main.py:265-308](file://src_tauri/backend/main.py#L265-L308)
- [main.py:311-347](file://src_tauri/backend/main.py#L311-L347)
- [main.py:553-565](file://src_tauri/backend/main.py#L553-L565)

**Section sources**
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)
- [main.py:553-565](file://src_tauri/backend/main.py#L553-L565)

### Session Management and Local Desktop Context
- There is no traditional server-side session store. Authentication is stateless per request based on the bearer token.
- The desktop frontend stores the API token in memory and attaches it as an `Authorization: Bearer` header.
- The Next.js backend proxy injects the token into requests forwarded to the local backend during development.
- WebSocket connections require an initial authenticate message containing the same API token.

```mermaid
sequenceDiagram
participant UI as "Tauri UI"
participant LocalAuth as "localAuth.ts"
participant Backend as "FastAPI Backend"
participant WS as "WebSocket Endpoint"
UI->>LocalAuth : setApiToken(token)
UI->>LocalAuth : getApiAuthorization()
LocalAuth-->>UI : Authorization header
UI->>Backend : HTTP request with Authorization
Backend-->>UI : JSON response
UI->>WS : Connect /ws
WS->>WS : Loopback and rate limit checks
UI->>WS : Send {"type" : "authenticate","token" : ...}
WS-->>UI : {"type" : "authenticated"}
```

**Diagram sources**
- [localAuth.ts:1-13](file://blackmarket-desktop/src/services/localAuth.ts#L1-L13)
- [route.ts:68-85](file://blackmarket-web/app/api/backend/[...path]/route.ts#L68-L85)
- [main.py:417-455](file://src_tauri/backend/main.py#L417-L455)

**Section sources**
- [localAuth.ts:1-13](file://blackmarket-desktop/src/services/localAuth.ts#L1-L13)
- [route.ts:68-85](file://blackmarket-web/app/api/backend/[...path]/route.ts#L68-L85)
- [main.py:417-455](file://src_tauri/backend/main.py#L417-L455)
- [SECURITY.md:30-39](file://SECURITY.md#L30-L39)

### Data Protection Measures
- SQLite database files are not encrypted by the application.
- Backup archives are not application-encrypted.
- Operators must rely on OS-level encryption and restrictive filesystem permissions.
- `.env` and secrets must not be committed.
- Logs may contain sensitive information if misconfigured; redaction is applied to common secret patterns.

**Section sources**
- [SECURITY.md:55-62](file://SECURITY.md#L55-L62)
- [observability.py:13-25](file://core/observability.py#L13-L25)

## Dependency Analysis
The authentication and security components have clear dependencies:

```mermaid
graph LR
Main["main.py"] --> CORS["CORSMiddleware"]
Main --> RateLimit["Process-local Rate Limiter"]
Main --> Auth["Bearer Token Validator"]
Main --> Observability["Structured Logging"]
Main --> Schemas["Pydantic Schemas"]
Main --> Validation["JSON Payload Size Validator"]
Schemas --> Enums["MarketType, SignalDirection, etc."]
Validation --> EvolutionRoutes["Evolution Routes"]
```

**Diagram sources**
- [main.py:21-23](file://src_tauri/backend/main.py#L21-L23)
- [main.py:227-262](file://src_tauri/backend/main.py#L227-L262)
- [main.py:94-103](file://src_tauri/backend/main.py#L94-L103)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)
- [schemas.py:12-23](file://src_tauri/backend/api/routes/schemas.py#L12-L23)
- [evolution.py:17-30](file://src_tauri/backend/api/routes/evolution.py#L17-L30)

**Section sources**
- [main.py:21-23](file://src_tauri/backend/main.py#L21-L23)
- [main.py:227-262](file://src_tauri/backend/main.py#L227-L262)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)
- [schemas.py:12-23](file://src_tauri/backend/api/routes/schemas.py#L12-L23)
- [evolution.py:17-30](file://src_tauri/backend/api/routes/evolution.py#L17-L30)

## Performance Considerations
- Rate limiting uses in-memory structures; it is fast but not distributed.
- JWT-style token verification is replaced by constant-time comparison against a single configured token, which is efficient for a local desktop backend.
- Large JSON payloads are rejected early by bounded validation to reduce CPU and memory usage.
- SSE streaming buffers events and drops oldest entries when the queue is full to avoid blocking the event bus.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Authentication Issues
- **Missing Authorization header**: Requests to `/api/*` without a bearer token receive a 401 response.
- **Invalid bearer token**: Incorrect or non-ASCII tokens are rejected.
- **Remote API disabled**: Non-loopback clients are rejected unless remote API mode is enabled.
- **Development proxy issues**: Ensure the Next.js proxy injects the token only for expected loopback hosts and local browser origins.

**Section sources**
- [main.py:311-347](file://src_tauri/backend/main.py#L311-L347)
- [route.ts:68-85](file://blackmarket-web/app/api/backend/[...path]/route.ts#L68-L85)
- [SECURITY.md:30-39](file://SECURITY.md#L30-L39)

### Rate Limiting Problems
- **Frequent 429 responses**: Check client request frequency and adjust `BLACKMARKET_API_RATE_LIMIT` and window settings if appropriate.
- **Process restart resets limits**: Remember that counters are process-local and reset on restart.

**Section sources**
- [main.py:227-262](file://src_tauri/backend/main.py#L227-L262)
- [SECURITY.md:51-53](file://SECURITY.md#L51-L53)

### CORS and Origin Errors
- **Blocked browser requests**: Verify that the origin is included in Tauri origins or `BLACKMARKET_ALLOWED_ORIGINS`.
- **Development dashboard**: Confirm that Vite localhost origins are enabled only in development configuration.

**Section sources**
- [main.py:78-83](file://src_tauri/backend/main.py#L78-L83)
- [main.py:471-478](file://src_tauri/backend/main.py#L471-L478)

### Validation Errors
- **422 validation failures**: Inspect request body against Pydantic schemas.
- **Oversized payloads**: Ensure JSON payloads do not exceed the bounded limit enforced by validation helpers.

**Section sources**
- [schemas.py:555-614](file://src_tauri/backend/api/routes/schemas.py#L555-L614)
- [request_validation.py:8-15](file://src_tauri/backend/api/request_validation.py#L8-L15)

### Debugging Techniques
- Use the `X-Request-ID` header to correlate client requests with server logs.
- Review structured logs for redacted sensitive values and safe diagnostic details.
- For WebSocket authentication failures, inspect the initial authenticate message format and token value.

**Section sources**
- [main.py:265-308](file://src_tauri/backend/main.py#L265-L308)
- [main.py:417-455](file://src_tauri/backend/main.py#L417-L455)
- [observability.py:13-25](file://core/observability.py#L13-L25)

## Conclusion
Black Market AI’s backend security model centers on a simple but robust local-first design:
- Stateless bearer token authentication with constant-time comparison
- Loopback-only binding by default
- Process-local rate limiting for HTTP and WebSocket traffic
- Strict CORS configuration for Tauri and development origins
- Strong input validation through Pydantic models and bounded JSON payload checks
- Structured logging with sensitive data redaction
- Clear separation between local desktop usage and opt-in remote API deployment

For production hardening, operators should ensure remote API mode is disabled unless explicitly required, use TLS at the ingress, restrict network access, and back up data securely.

[No sources needed since this section summarizes without analyzing specific files]