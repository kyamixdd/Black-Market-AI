# Desktop Application

<cite>
**Referenced Files in This Document**
- [App.tsx](file://blackmarket-desktop/src/App.tsx)
- [main.tsx](file://blackmarket-desktop/src/main.tsx)
- [DashboardScreens.tsx](file://blackmarket-desktop/src/screens/DashboardScreens.tsx)
- [LiveMarketChart.tsx](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx)
- [backendClient.ts](file://blackmarket-desktop/src/services/backendClient.ts)
- [websocket.ts](file://blackmarket-desktop/src/services/websocket.ts)
- [localAuth.ts](file://blackmarket-desktop/src/services/localAuth.ts)
- [frontendDiagnostics.ts](file://blackmarket-desktop/src/services/frontendDiagnostics.ts)
- [package.json](file://blackmarket-desktop/package.json)
- [README.md](file://blackmarket-desktop/README.md)
- [tauri.conf.json](file://blackmarket-desktop/src-tauri/tauri.conf.json)
- [main.rs](file://blackmarket-desktop/src-tauri/src/main.rs)
- [lib.rs](file://blackmarket-desktop/src-tauri/src/lib.rs)
- [backend.rs](file://blackmarket-desktop/src-tauri/src/backend.rs)
- [autonomous.py](file://src_tauri/backend/api/routes/autonomous.py)
- [config.py](file://config.py)
- [orchestrator.py](file://core/orchestrator.py)
- [simulator.py](file://paper_trading/simulator.py)
- [risk_manager.py](file://paper_trading/risk_manager.py)
- [2026-11-28-desktop-autonomous-beta-design.md](file://docs/superpowers/specs/2026-11-28-desktop-autonomous-beta-design.md)
- [2026-11-28-desktop-autonomous-beta.md](file://docs/superpowers/plans/2026-11-28-desktop-autonomous-beta.md)
</cite>

## Update Summary
**Changes Made**
- Updated the introduction and architecture overview to reflect the desktop autonomous beta implementation with paper-trading-only execution.
- Added documentation for the new Autonomous panel, backend routes, and safety constraints.
- Updated the service layer and API endpoint sections to include autonomous status, decisions, control, and Telegram endpoints.
- Added model validation requirements, readiness reasons, and fail-closed behavior.
- Enhanced troubleshooting guidance for autonomous entry blocks and model validation failures.
- Updated diagrams to show the autonomous control flow and safety gates.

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
Black Market AI Desktop is a Tauri-based desktop application with a React and TypeScript dashboard. The frontend renders a panel-based trading analytics interface, while the Rust Tauri shell manages a local Python backend process, window lifecycle, system tray behavior, and native OS integration. The application implements a desktop autonomous beta that enforces paper-trading-only execution, comprehensive safety constraints, model validation requirements, and enhanced Tauri backend API routes. It communicates with a local FastAPI backend over loopback and exposes authenticated REST endpoints plus an authenticated WebSocket event stream for live market, portfolio, risk, signal, learning, activity, diagnostics, settings, and autonomous engine updates.

The documentation explains:
- Tauri shell architecture, Rust backend supervisor, process management, and native capabilities.
- React component hierarchy, state flow, and UI structure.
- Service layer for API requests, WebSocket connection handling, and local authentication.
- Panel-based dashboard screens including market charts, portfolio, risk, signals, learning, activity, diagnostics, settings, and the new Autonomous panel.
- Styling approach using TailwindCSS, responsive layout patterns, and accessibility considerations.
- Desktop-specific features such as window controls, system tray, single-instance behavior, and log access.
- Autonomous paper-trading enforcement, model validation gates, readiness checks, and fail-closed behavior.
- Guidelines for extending the UI with new panels or components.

## Project Structure
The desktop project lives under `blackmarket-desktop`. It contains:
- A Vite + React frontend under `src`.
- A Tauri configuration and Rust source under `src-tauri`.
- Build scripts and package metadata at the directory root.

```mermaid
graph TB
subgraph "Frontend"
FE_Main["React entry<br/>main.tsx"]
FE_App["Application shell<br/>App.tsx"]
FE_Screens["Dashboard screens<br/>DashboardScreens.tsx"]
FE_Chart["Candlestick chart<br/>LiveMarketChart.tsx"]
FE_Services["Services<br/>backendClient.ts, websocket.ts,<br/>localAuth.ts, frontendDiagnostics.ts"]
end
subgraph "Tauri Shell"
RS_Main["Rust entry<br/>main.rs"]
RS_Lib["Tauri builder, commands, tray<br/>lib.rs"]
RS_Backend["Backend supervisor<br/>backend.rs"]
end
FE_Main --> FE_App
FE_App --> FE_Screens
FE_App --> FE_Chart
FE_App --> FE_Services
FE_Services --> RS_Lib
RS_Main --> RS_Lib
RS_Lib --> RS_Backend
```

**Diagram sources**
- [main.tsx:1-33](file://blackmarket-desktop/src/main.tsx#L1-L33)
- [App.tsx:1-120](file://blackmarket-desktop/src/App.tsx#L1-L120)
- [DashboardScreens.tsx:1-40](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1-L40)
- [LiveMarketChart.tsx:1-30](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L1-L30)
- [backendClient.ts:1-40](file://blackmarket-desktop/src/services/backendClient.ts#L1-L40)
- [websocket.ts:1-40](file://blackmarket-desktop/src/services/websocket.ts#L1-L40)
- [main.rs:1-7](file://blackmarket-desktop/src-tauri/src/main.rs#L1-L7)
- [lib.rs:1-26](file://blackmarket-desktop/src-tauri/src/lib.rs#L1-L26)
- [backend.rs:1-35](file://blackmarket-desktop/src-tauri/src/backend.rs#L1-L35)

**Section sources**
- [README.md:1-11](file://blackmarket-desktop/README.md#L1-L11)
- [package.json:1-15](file://blackmarket-desktop/package.json#L1-L15)
- [tauri.conf.json:1-11](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L11)

## Core Components
The application has two major layers:

- Frontend layer:
  - Entry point wraps the app in React Strict Mode and a Profiler that records render durations into the frontend diagnostic buffer.
  - `App.tsx` owns global dashboard state, startup checks, WebSocket lifecycle, screen navigation, data refresh scheduling, assistant interaction, and desktop window actions.
  - `DashboardScreens.tsx` defines workspace types and renders feature screens such as Markets, Signals, Portfolio, Positions, Trade History, Intelligence, Learning, Autonomous, Strategy Lab, Community Library, Risk Management, Activity, Diagnostics, and Settings.
  - `LiveMarketChart.tsx` renders candlesticks, volume, and optional SMA/EMA indicators using Lightweight Charts.
  - Services provide HTTP client behavior, WebSocket/SSE transport selection, local token management, and diagnostic recording.

- Tauri shell layer:
  - `main.rs` is the Rust entry point that delegates to the Tauri library runner.
  - `lib.rs` builds the Tauri app, registers commands, creates the main window, sets up the system tray, handles close-to-tray behavior, starts the backend supervisor, and shuts it down on exit.
  - `backend.rs` implements `BackendSupervisor`, which probes the local backend, launches or waits for the Python engine, rotates logs, generates and persists an API token, and reports startup status.

Key responsibilities:
- Startup orchestration: health probing, database readiness, authenticated API check, and WebSocket initialization.
- Real-time updates: channel subscriptions for market, price, signal, portfolio, position, risk, system events, and learning updates.
- Data fetching: REST calls for markets, candles, portfolio, risk, signals, learning, activity, intelligence, settings, and autonomous status.
- Diagnostics: request metrics, frontend trace buffer, backend log tail, and React render profiling.

**Section sources**
- [main.tsx:9-32](file://blackmarket-desktop/src/main.tsx#L9-L32)
- [App.tsx:305-347](file://blackmarket-desktop/src/App.tsx#L305-L347)
- [DashboardScreens.tsx:7-24](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L7-L24)
- [LiveMarketChart.tsx:19-30](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L19-L30)
- [backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [websocket.ts:26-42](file://blackmarket-desktop/src/services/websocket.ts#L26-L42)
- [main.rs:4-6](file://blackmarket-desktop/src-tauri/src/main.rs#L4-L6)
- [lib.rs:28-100](file://blackmarket-desktop/src-tauri/src/lib.rs#L28-L100)
- [backend.rs:68-137](file://blackmarket-desktop/src-tauri/src/backend.rs#L68-L137)

## Architecture Overview
The runtime architecture connects the React dashboard to a local Python backend through Tauri-managed processes and authenticated transports. The autonomous beta enforces paper-trading-only execution, validates models before allowing entries, and surfaces readiness reasons when autonomous trading is blocked.

```mermaid
sequenceDiagram
participant User as "User"
participant React as "React App<br/>App.tsx"
participant Client as "HTTP Client<br/>backendClient.ts"
participant WS as "WebSocket Service<br/>websocket.ts"
participant Tauri as "Tauri Commands<br/>lib.rs"
participant Supervisor as "Backend Supervisor<br/>backend.rs"
participant Backend as "Local Python Backend<br/>127.0.0.1 : 8765"
participant Autonomous as "Autonomous Routes<br/>autonomous.py"
participant Orchestrator as "Orchestrator<br/>orchestrator.py"
User->>React : Open Black Market AI Desktop
React->>Tauri : Invoke backend_startup_status()
Tauri->>Supervisor : status()
Supervisor->>Backend : Probe /health
Backend-->>Supervisor : Health response
Supervisor-->>Tauri : StartupStatus
Tauri-->>React : StartupStatus
React->>Client : GET /health, GET /system/status
Client-->>React : API ready or error
React->>WS : connect()
WS->>Backend : WebSocket authenticate + subscribe
Backend-->>WS : Authenticated events
WS-->>React : Channel updates
React->>Client : Poll markets, portfolio, risk, signals, learning
Client-->>React : Dashboard data
React->>Client : GET /autonomous/status
Client->>Autonomous : /autonomous/status
Autonomous->>Orchestrator : get_autonomous_status
Orchestrator-->>Autonomous : mode, enabled, readiness_reasons
Autonomous-->>Client : AutonomousStatus
Client-->>React : AutonomousStatus
React->>Client : POST /autonomous/control
Client->>Autonomous : /autonomous/control
Autonomous->>Orchestrator : update_settings + get_autonomous_status
Orchestrator-->>Autonomous : updated status
Autonomous-->>Client : AutonomousStatus
Client-->>React : Control result
```

**Diagram sources**
- [App.tsx:447-681](file://blackmarket-desktop/src/App.tsx#L447-L681)
- [backendClient.ts:188-241](file://blackmarket-desktop/src/services/backendClient.ts#L188-L241)
- [websocket.ts:78-282](file://blackmarket-desktop/src/services/websocket.ts#L78-L282)
- [lib.rs:8-26](file://blackmarket-desktop/src-tauri/src/lib.rs#L8-L26)
- [backend.rs:171-370](file://blackmarket-desktop/src-tauri/src/backend.rs#L171-L370)
- [autonomous.py:20-48](file://src_tauri/backend/api/routes/autonomous.py#L20-L48)
- [orchestrator.py:608-617](file://core/orchestrator.py#L608-L617)

## Detailed Component Analysis

### Tauri Shell and Rust Backend Integration
The Rust shell provides:
- A single Tauri application instance with a main Webview window.
- System tray menu with Show and Quit actions.
- Close-to-tray behavior so the app stays running in the background.
- Single-instance plugin that restores the existing window instead of launching another copy.
- Tauri commands exposing backend startup status, API token retrieval, log tail reading, and retry triggers.
- Backend supervisor lifecycle management, including graceful shutdown and process monitoring.

```mermaid
flowchart TD
Start(["Tauri app.run"]) --> Setup["Builder setup<br/>window, tray, commands"]
Setup --> Tray["System tray menu<br/>Show / Quit"]
Setup --> Window["Main window<br/>visible, focused"]
Setup --> Supervisor["BackendSupervisor.new"]
Supervisor --> StartProc["supervisor.start()"]
StartProc --> Probe["Probe port 8765 /health"]
Probe --> |Ready| ReadyState["Set status ready"]
Probe --> |Starting| WaitExisting["Wait for existing backend"]
Probe --> |Unavailable| Launch["Find launcher and spawn Python backend"]
Launch --> Monitor["Monitor child process and logs"]
Monitor --> ReadyState
ReadyState --> Exit(["Exit event"])
Exit --> Shutdown["supervisor.shutdown()"]
```

**Diagram sources**
- [lib.rs:28-110](file://blackmarket-desktop/src-tauri/src/lib.rs#L28-L110)
- [backend.rs:91-137](file://blackmarket-desktop/src-tauri/src/backend.rs#L91-L137)
- [backend.rs:158-370](file://blackmarket-desktop/src-tauri/src/backend.rs#L158-L370)

Process management highlights:
- Port probe determines whether the backend is ready, starting, unavailable, or occupied by another service.
- Process lock prevents multiple backend instances from launching simultaneously.
- API token is generated, validated, persisted, and passed to the backend via environment variables.
- Logs are rotated with bounded size and backups; sensitive entries are redacted before display.
- Graceful shutdown sends a raw HTTP request to the backend’s internal endpoint, then falls back to process kill if needed.

**Section sources**
- [lib.rs:28-110](file://blackmarket-desktop/src-tauri/src/lib.rs#L28-L110)
- [backend.rs:17-35](file://blackmarket-desktop/src-tauri/src/backend.rs#L17-L35)
- [backend.rs:462-516](file://blackmarket-desktop/src-tauri/src/backend.rs#L462-L516)
- [backend.rs:558-644](file://blackmarket-desktop/src-tauri/src/backend.rs#L558-L644)
- [backend.rs:683-755](file://blackmarket-desktop/src-tauri/src/backend.rs#L683-L755)
- [backend.rs:776-827](file://blackmarket-desktop/src-tauri/src/backend.rs#L776-L827)
- [backend.rs:829-982](file://blackmarket-desktop/src-tauri/src/backend.rs#L829-L982)
- [backend.rs:992-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L992-L1050)

### React Application Shell and State Flow
`App.tsx` is the central orchestrator:
- Detects Tauri runtime versus hosted browser development.
- Probes backend health and authenticated system status.
- Initializes WebSocket channels and schedules periodic market and analytics refreshes.
- Maintains dashboard state including market snapshot, candles, portfolio, heatmap, breadth, volume, long-short analytics, risk, signals, learning, activity, and health.
- Renders either the overview dashboard or a delegated `DashboardScreen` for other tabs.
- Provides assistant chat interactions backed by `/assistant/query`.
- Exposes desktop window controls when running inside Tauri.

```mermaid
flowchart TD
Init["App initialization"] --> CheckStartup["Check backend health and auth"]
CheckStartup --> ApiReady{"API ready?"}
ApiReady --> |No| StartupToast["Show startup toast"]
ApiReady --> |Yes| InitWS["Initialize WebSocket"]
InitWS --> Subscribe["Subscribe to update channels"]
Subscribe --> RefreshMarket["Refresh market snapshot + candles"]
Subscribe --> RefreshAnalytics["Refresh portfolio, risk, signals, learning, activity"]
RefreshMarket --> UpdateData["Update dashboard state"]
RefreshAnalytics --> UpdateData
UpdateData --> Render["Render Overview or DashboardScreen"]
```

**Diagram sources**
- [App.tsx:447-681](file://blackmarket-desktop/src/App.tsx#L447-L681)
- [App.tsx:691-850](file://blackmarket-desktop/src/App.tsx#L691-L850)
- [App.tsx:1341-1448](file://blackmarket-desktop/src/App.tsx#L1341-L1448)

**Section sources**
- [App.tsx:305-347](file://blackmarket-desktop/src/App.tsx#L305-L347)
- [App.tsx:447-681](file://blackmarket-desktop/src/App.tsx#L447-L681)
- [App.tsx:691-850](file://blackmarket-desktop/src/App.tsx#L691-L850)
- [App.tsx:1191-1229](file://blackmarket-desktop/src/App.tsx#L1191-L1229)
- [App.tsx:1341-1448](file://blackmarket-desktop/src/App.tsx#L1341-L1448)
- [App.tsx:1696-1767](file://blackmarket-desktop/src/App.tsx#L1696-L1767)

### Service Layer: API Client, WebSocket, and Local Authentication
The service layer separates concerns:

- HTTP client:
  - Creates a configurable client with base URL, authorization header provider, timeout, retries, and request metrics.
  - Wraps fetch with AbortController timeouts, retryable status handling, and diagnostic recording.
  - Selects desktop vs hosted URLs and attaches the Bearer token from local authentication.

- WebSocket service:
  - Supports both WebSocket (desktop) and Server-Sent Events (hosted).
  - Authenticates by sending a token after opening the connection.
  - Subscribes to typed channels and maps backend event types to channels.
  - Implements reconnect with exponential backoff and ping/pong keepalive.

- Local authentication:
  - Holds an in-memory API token provided by the Tauri supervisor.
  - Produces Authorization headers for authenticated requests.

- Frontend diagnostics:
  - Records bounded diagnostic events with safe text and endpoint sanitization.
  - Tracks pending events for upload and supports operation tracing.

```mermaid
classDiagram
class BackendClient {
+baseUrl
+authorization()
+requestJson(path)
+get(path)
+post(path, body)
+getMetrics()
}
class WebSocketService {
+connect()
+subscribe(channel, callback)
+unsubscribe(channel, callback)
+disconnect()
+destroy()
+connectionState
}
class LocalAuth {
+setApiToken(token)
+getApiToken()
+getApiAuthorization()
}
class FrontendDiagnostics {
+recordFrontendDiagnostic(event)
+getFrontendDiagnostics()
+getPendingFrontendDiagnostics(limit)
+acknowledgeFrontendDiagnostics(ids)
+traceFrontendOperation(operation, action)
}
BackendClient --> LocalAuth : "uses Authorization"
WebSocketService --> LocalAuth : "uses token"
BackendClient --> FrontendDiagnostics : "records errors/success"
WebSocketService --> FrontendDiagnostics : "records connection state"
```

**Diagram sources**
- [backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [backendClient.ts:188-241](file://blackmarket-desktop/src/services/backendClient.ts#L188-L241)
- [websocket.ts:26-389](file://blackmarket-desktop/src/services/websocket.ts#L26-L389)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)
- [frontendDiagnostics.ts:18-122](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L18-L122)

**Section sources**
- [backendClient.ts:1-40](file://blackmarket-desktop/src/services/backendClient.ts#L1-L40)
- [backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [backendClient.ts:188-241](file://blackmarket-desktop/src/services/backendClient.ts#L188-L241)
- [websocket.ts:1-40](file://blackmarket-desktop/src/services/websocket.ts#L1-L40)
- [websocket.ts:78-282](file://blackmarket-desktop/src/services/websocket.ts#L78-L282)
- [websocket.ts:284-389](file://blackmarket-desktop/src/services/websocket.ts#L284-L389)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)
- [frontendDiagnostics.ts:18-122](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L18-L122)

### Panel-Based Dashboard Architecture
The dashboard consists of:
- Overview panel with market chart, heatmap, breadth, volume, long-short analytics, portfolio summary, risk analytics, and assistant chat.
- Dedicated screens for Markets, AI Signals, Market Analysis, Portfolio, Positions, Trade History, Intelligence, Learning, Autonomous, Strategy Lab, Community Library, Risk Management, Activity, Diagnostics, and Settings.

State ownership:
- `App.tsx` holds global dashboard data and coordinates refresh cycles.
- `DashboardScreens.tsx` renders per-screen views and performs screen-specific data loading.
- `LiveMarketChart.tsx` renders candlesticks and volume series and computes moving averages.

```mermaid
graph LR
App["App.tsx<br/>Global state + refresh"] --> Overview["Overview panels<br/>Chart, Heatmap, Breadth, Volume, Long/Short, Portfolio, Risk, Assistant"]
App --> Screens["DashboardScreens.tsx<br/>Markets, Signals, Analysis, Portfolio, Positions, Trades, Intelligence, Learning, Autonomous, Strategy Lab, Community Library, Risk, Activity, Diagnostics, Settings"]
Overview --> Chart["LiveMarketChart.tsx<br/>Candles + Volume + Indicators"]
```

**Diagram sources**
- [App.tsx:1450-1767](file://blackmarket-desktop/src/App.tsx#L1450-L1767)
- [DashboardScreens.tsx:588-638](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L588-L638)
- [DashboardScreens.tsx:700-754](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L700-L754)
- [DashboardScreens.tsx:756-828](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L756-L828)
- [DashboardScreens.tsx:830-904](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L830-L904)
- [DashboardScreens.tsx:906-986](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L906-L986)
- [DashboardScreens.tsx:994-1155](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L994-L1155)
- [DashboardScreens.tsx:1157-1177](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1157-L1177)
- [DashboardScreens.tsx:1179-1238](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1179-L1238)
- [DashboardScreens.tsx:1260-1459](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1260-L1459)
- [DashboardScreens.tsx:1514-1600](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1514-L1600)
- [LiveMarketChart.tsx:54-315](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L54-L315)

**Section sources**
- [App.tsx:1450-1767](file://blackmarket-desktop/src/App.tsx#L1450-L1767)
- [DashboardScreens.tsx:1-40](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1-L40)
- [DashboardScreens.tsx:588-638](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L588-L638)
- [DashboardScreens.tsx:700-754](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L700-L754)
- [DashboardScreens.tsx:756-828](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L756-L828)
- [DashboardScreens.tsx:830-904](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L830-L904)
- [DashboardScreens.tsx:906-986](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L906-L986)
- [DashboardScreens.tsx:994-1155](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L994-L1155)
- [DashboardScreens.tsx:1157-1177](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1157-L1177)
- [DashboardScreens.tsx:1179-1238](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1179-L1238)
- [DashboardScreens.tsx:1260-1459](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1260-L1459)
- [DashboardScreens.tsx:1514-1600](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1514-L1600)
- [LiveMarketChart.tsx:54-315](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L54-L315)

### Autonomous Panel and Paper-Trading-Only Enforcement
The Autonomous panel is a dedicated dashboard screen that displays live backend autonomous engine status, recent decision records, entry controls, and Telegram connectivity testing. All execution is explicitly documented as simulated paper trading.

Key behaviors:
- The frontend polls `/autonomous/status` and `/autonomous/decisions` every five seconds.
- The user can pause or resume new autonomous entries through `/autonomous/control`.
- The backend rejects autonomous control when real trading is enabled or paper trading is disabled.
- Resuming entries requires no unresolved readiness reasons.
- The orchestrator records BLOCKED or PAUSED decisions when paper trading is disabled or autonomous entries are paused.
- The simulator serializes balance validation and collateral reservation and logs execution outcomes without submitting real exchange orders.

```mermaid
flowchart TD
UI["AutonomousScreen<br/>DashboardScreens.tsx"] --> Status["GET /autonomous/status"]
UI --> Decisions["GET /autonomous/decisions"]
UI --> Control["POST /autonomous/control"]
Status --> Backend["autonomous.py"]
Decisions --> Backend
Control --> Backend
Backend --> Orchestrator["orchestrator.py"]
Orchestrator --> Simulator["paper_trading/simulator.py"]
Simulator --> DecisionRecord["Decision record<br/>BLOCKED / PAUSED / EXECUTED"]
```

**Diagram sources**
- [DashboardScreens.tsx:2070-2135](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L2070-L2135)
- [autonomous.py:20-48](file://src_tauri/backend/api/routes/autonomous.py#L20-L48)
- [orchestrator.py:608-617](file://core/orchestrator.py#L608-L617)
- [simulator.py:356-381](file://paper_trading/simulator.py#L356-L381)

**Updated** Added autonomous panel behavior, backend route enforcement, orchestrator readiness checks, and simulator execution logging.

**Section sources**
- [DashboardScreens.tsx:2070-2135](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L2070-L2135)
- [autonomous.py:1-69](file://src_tauri/backend/api/routes/autonomous.py#L1-L69)
- [orchestrator.py:608-617](file://core/orchestrator.py#L608-L617)
- [orchestrator.py:812-833](file://core/orchestrator.py#L812-L833)
- [simulator.py:356-381](file://paper_trading/simulator.py#L356-L381)

### Model Validation Requirements and Safety Constraints
The desktop autonomous beta design specification establishes release-blocking invariants:
- Paper trading only; no code path submits a real exchange order.
- No unvalidated model becomes active or influences autonomous execution.
- Stale, incomplete, malformed, or temporally invalid market data cannot open or close positions.
- Effective position size, leverage, daily loss, and aggregate exposure limits are enforced at every entry and position mutation.
- Duplicate signals, orders, and position creation are prevented by durable idempotency.
- Autonomous execution stops immediately when paused, emergency-stopped, risk-limited, or shut down.
- Every decision records model identity, feature snapshot, reasoning evidence, risk decision, order identity, execution, and outcome.
- Account state and trade history survive restart and restore coherently.
- Failed tests or validation gates are never bypassed to meet a deadline.
- The existing desktop UI theme and layout remain visually unchanged except for behavior or accessibility corrections.

Configuration-level safety includes:
- `PAPER_TRADING_ENABLED` defaults to true.
- `REAL_TRADING_ENABLED` defaults to false.
- `AUTO_PAPER_TRADING_ENABLED` defaults to true.
- `MODEL_VALIDATION_REQUIRED` defaults to true.
- Validation thresholds include minimum accuracy, F1 score, and supported metric names.

**Updated** Added explicit model governance, validation gates, and configuration constraints.

**Section sources**
- [2026-11-28-desktop-autonomous-beta-design.md:8-51](file://docs/superpowers/specs/2026-11-28-desktop-autonomous-beta-design.md#L8-L51)
- [2026-11-28-desktop-autonomous-beta-design.md:116-200](file://docs/superpowers/specs/2026-11-28-desktop-autonomous-beta-design.md#L116-L200)
- [config.py:54-75](file://config.py#L54-L75)
- [config.py:110-113](file://config.py#L110-L113)

### Enhanced Tauri Backend API Routes
The autonomous backend routes expose:
- `GET /autonomous/status`: returns autonomous engine status, including mode, enabled flag, running state, entry readiness, readiness reasons, model availability, markets, open positions, open orders, learning state, and Telegram status.
- `GET /autonomous/decisions`: returns recent autonomous decisions with a limit parameter constrained between 1 and 200.
- `POST /autonomous/control`: toggles autonomous entries after validating paper-trading-only policy and persistence safety.
- `GET /telegram/status`: returns Telegram configuration and connection state.
- `POST /telegram/test`: tests Telegram connectivity and returns success or failure details.

These routes enforce:
- Paper-trading-only execution.
- Readiness validation before resuming entries.
- Safe persistence of autonomous settings.
- Asynchronous execution off the event loop for synchronous SQLite reads.

**Updated** Added autonomous and Telegram API route documentation.

**Section sources**
- [autonomous.py:1-69](file://src_tauri/backend/api/routes/autonomous.py#L1-L69)

### Styling Approach, Responsive Design, and Accessibility
Styling:
- TailwindCSS is configured as a dependency.
- CSS files include design tokens, global styles, and application styles.
- The chart uses explicit monospace fonts and a dark terminal-like theme.

Responsive design:
- Mobile navigation toggle and collapsible menus are present.
- Panels use grid layouts for heatmap, breadth, volume, ratio, portfolio, and risk sections.
- Chart resizing is handled via ResizeObserver.

Accessibility:
- Navigation buttons use `aria-current`, `aria-expanded`, and `aria-controls`.
- Search inputs have labels, descriptions, and invalid states.
- Status regions use `role="status"` and `aria-live="polite"`.
- Chart container uses `role="img"` with an accessible label.
- Diagnostics and activity screens expose semantic headings, summaries, and alert roles.
- The Autonomous panel uses `aria-label` for its control section and `role="status"` for feedback messages.

**Section sources**
- [package.json:25-38](file://blackmarket-desktop/package.json#L25-L38)
- [main.tsx:3-7](file://blackmarket-desktop/src/main.tsx#L3-L7)
- [App.tsx:1357-1448](file://blackmarket-desktop/src/App.tsx#L1357-L1448)
- [App.tsx:1493-1517](file://blackmarket-desktop/src/App.tsx#L1493-L1517)
- [LiveMarketChart.tsx:183-205](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L183-L205)
- [LiveMarketChart.tsx:313-314](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L313-L314)
- [DashboardScreens.tsx:2116-2122](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L2116-L2122)

### Desktop-Specific Features
Window management:
- Tauri window configuration defines title, dimensions, minimum size, and resizable behavior.
- App-level window actions call Tauri window APIs to minimize, toggle maximize, or close.
- Close requested event hides the window instead of exiting.

System tray:
- Tray icon shows tooltip and menu items.
- Double-click restores the window.
- Show and Quit actions control visibility and process exit.

Single instance:
- Existing window is restored and focused rather than creating duplicate windows.

File system access:
- Backend supervisor writes and rotates backend logs.
- API token is persisted in the application data directory.
- Log tail is exposed through a Tauri command.

**Section sources**
- [tauri.conf.json:12-49](file://blackmarket-desktop/src-tauri/tauri.conf.json#L12-L49)
- [lib.rs:47-85](file://blackmarket-desktop/src-tauri/src/lib.rs#L47-L85)
- [lib.rs:86-110](file://blackmarket-desktop/src-tauri/src/lib.rs#L86-L110)
- [App.tsx:1242-1245](file://blackmarket-desktop/src/App.tsx#L1242-L1245)
- [backend.rs:462-516](file://blackmarket-desktop/src-tauri/src/backend.rs#L462-L516)
- [backend.rs:558-644](file://blackmarket-desktop/src-tauri/src/backend.rs#L558-L644)
- [backend.rs:992-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L992-L1050)

### Guidelines for Extending the UI with New Panels or Components
To add a new panel or screen:
1. Define a new screen name in the workspace type union.
2. Add navigation item in the application navigation array.
3. Implement a screen component under `screens/DashboardScreens.tsx` or a dedicated file.
4. Add data loading logic in `App.tsx` screen refresh effect or delegate to the screen component.
5. If the screen needs real-time updates, subscribe to appropriate WebSocket channels.
6. Use shared primitives like `ScreenHeader`, `Table`, `SummaryCard`, and `EmptyState` for consistent UX.
7. Persist user preferences locally if needed, following the dashboard preferences pattern.
8. Add diagnostics traces around expensive operations using `traceFrontendOperation`.
9. Ensure accessibility attributes for new interactive elements.
10. Test responsiveness and keyboard navigation.

**Section sources**
- [DashboardScreens.tsx:7-24](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L7-L24)
- [App.tsx:164-181](file://blackmarket-desktop/src/App.tsx#L164-L181)
- [App.tsx:926-1054](file://blackmarket-desktop/src/App.tsx#L926-L1054)
- [App.tsx:227-243](file://blackmarket-desktop/src/App.tsx#L227-L243)
- [frontendDiagnostics.ts:94-122](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L94-L122)

## Dependency Analysis
The frontend depends on React, TypeScript, Vite, TailwindCSS, Lightweight Charts, Zustand, TanStack React Query, Axios, and Tauri APIs. The Tauri shell depends on Rust, Tauri plugins, logging, filesystem utilities, and UUID generation.

```mermaid
graph TB
FE_Package["package.json dependencies"]
FE_React["React + ReactDOM"]
FE_Charts["Lightweight Charts"]
FE_State["Zustand"]
FE_Query["TanStack React Query"]
FE_Tauri["@tauri-apps/api"]
FE_Tailwind["TailwindCSS"]
RS_Cargo["Cargo dependencies"]
RS_Tauri["Tauri runtime"]
RS_Plugins["Tauri plugins"]
RS_Log["Logging"]
RS_FS["Filesystem + process"]
RS_UUID["UUID"]
FE_Package --> FE_React
FE_Package --> FE_Charts
FE_Package --> FE_State
FE_Package --> FE_Query
FE_Package --> FE_Tauri
FE_Package --> FE_Tailwind
RS_Cargo --> RS_Tauri
RS_Cargo --> RS_Plugins
RS_Cargo --> RS_Log
RS_Cargo --> RS_FS
RS_Cargo --> RS_UUID
```

**Diagram sources**
- [package.json:16-38](file://blackmarket-desktop/package.json#L16-L38)
- [tauri.conf.json:1-11](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L11)
- [lib.rs:1-10](file://blackmarket-desktop/src-tauri/src/lib.rs#L1-L10)
- [backend.rs:1-15](file://blackmarket-desktop/src-tauri/src/backend.rs#L1-L15)

**Section sources**
- [package.json:16-38](file://blackmarket-desktop/package.json#L16-L38)
- [lib.rs:1-10](file://blackmarket-desktop/src-tauri/src/lib.rs#L1-L10)
- [backend.rs:1-15](file://blackmarket-desktop/src-tauri/src/backend.rs#L1-L15)

## Performance Considerations
- React render profiling records slow commits and surfaces them in diagnostics.
- HTTP requests use timeouts, bounded retries, and rolling metrics for average and p95 latency.
- WebSocket reconnection uses exponential backoff with a maximum delay.
- Market data refresh and analytics refresh are scheduled separately to avoid contention.
- Candle history loading is rate-limited and deduplicated per market key.
- Backend logs are rotated and bounded to prevent disk growth.
- Frontend diagnostic buffers are bounded and uploaded periodically without blocking UI.
- Autonomous status polling runs every five seconds and should not be increased without considering backend load.

Recommendations:
- Keep WebSocket channel subscriptions minimal and unsubscribe on cleanup.
- Avoid unnecessary re-renders by memoizing derived values where possible.
- Batch related API calls when feasible.
- Monitor diagnostics for repeated failures or high latency.
- Limit chart data updates to incremental changes when possible.
- Treat autonomous readiness reasons as actionable diagnostics rather than transient noise.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Backend unavailable:
  - Check startup toast and Diagnostics screen.
  - Verify Tauri supervisor status and backend health.
  - Inspect backend log path and recent logs.
  - Retry backend startup if needed.

- Authentication failure:
  - Clear stored API token and retry startup.
  - Confirm Tauri command returns a valid token.
  - Ensure backend is ready before WebSocket authentication.

- WebSocket disconnected:
  - Check realtime connection state and reconnect attempts.
  - Verify backend WebSocket endpoint availability.
  - Review frontend diagnostics for connection failure details.

- Market data unavailable:
  - Confirm market snapshot and candle endpoints respond.
  - Check symbol, market type, and timeframe.
  - Review market data status and connection state.

- Autonomous entries paused or blocked:
  - Open the Autonomous panel and inspect MODE, ENGINE, NEW ENTRIES, MODEL, OPEN POSITIONS, LEARNING, and TELEGRAM cards.
  - Review readiness reasons when NEW ENTRIES is not ENABLED.
  - Confirm paper trading is enabled and real trading is disabled.
  - Check whether a validated model is available and whether the orchestrator recorded BLOCKED or PAUSED decisions.
  - Do not force autonomous trading to appear active when validation or safety checks are failing.

- Telegram test failed:
  - Confirm Telegram is configured and enabled.
  - Review the error message returned by `/telegram/test`.
  - Recheck bot token and chat configuration.

- Installer or release caveats:
  - Follow Windows installer build instructions.
  - Note unsigned artifacts and signing requirements.
  - Validate release readiness beyond frontend tests.

**Updated** Added autonomous-specific troubleshooting for readiness reasons, model availability, and paper-trading-only enforcement.

**Section sources**
- [App.tsx:447-681](file://blackmarket-desktop/src/App.tsx#L447-L681)
- [App.tsx:851-924](file://blackmarket-desktop/src/App.tsx#L851-L924)
- [App.tsx:1264-1282](file://blackmarket-desktop/src/App.tsx#L1264-L1282)
- [websocket.ts:78-282](file://blackmarket-desktop/src/services/websocket.ts#L78-L282)
- [backend.rs:171-370](file://blackmarket-desktop/src-tauri/src/backend.rs#L171-L370)
- [DashboardScreens.tsx:2070-2135](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L2070-L2135)
- [autonomous.py:34-48](file://src_tauri/backend/api/routes/autonomous.py#L34-L48)
- [orchestrator.py:608-617](file://core/orchestrator.py#L608-L617)
- [README.md:35-49](file://blackmarket-desktop/README.md#L35-L49)

## Conclusion
Black Market AI Desktop combines a robust Tauri shell with a comprehensive React dashboard. The Rust backend supervisor ensures reliable local backend lifecycle management, while the frontend provides rich market visualization, portfolio and risk analytics, signal inspection, learning observability, diagnostics, settings, and the new Autonomous panel. The service layer abstracts HTTP and WebSocket communication, enforces authentication, and records operational diagnostics. The panel-based architecture scales well for additional screens, and the styling and accessibility patterns support a professional terminal-style trading interface.

The desktop autonomous beta adds critical safety boundaries: paper-trading-only execution, model validation requirements, readiness checks, fail-closed behavior, and clear user-facing reasons when autonomous entries are blocked. These constraints make the first public beta safer and more auditable while preserving the existing product architecture.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Key Runtime Endpoints and Channels
- REST base URL:
  - Desktop: `http://127.0.0.1:8765/api`
  - Hosted: `/api/backend`
- Event stream URL:
  - Desktop: `ws://127.0.0.1:8765/ws`
  - Hosted: `/api/backend/events/stream`
- WebSocket channels:
  - `market_updates`, `price_updates`, `signal_updates`, `portfolio_updates`, `position_updates`, `risk_updates`, `system_events`, `learning_updates`
- Autonomous endpoints:
  - `GET /autonomous/status`
  - `GET /autonomous/decisions?limit=...`
  - `POST /autonomous/control`
  - `GET /telegram/status`
  - `POST /telegram/test`

**Section sources**
- [backendClient.ts:188-204](file://blackmarket-desktop/src/services/backendClient.ts#L188-L204)
- [websocket.ts:8-16](file://blackmarket-desktop/src/services/websocket.ts#L8-L16)
- [autonomous.py:20-68](file://src_tauri/backend/api/routes/autonomous.py#L20-L68)