# React Frontend Architecture

<cite>
**Referenced Files in This Document**   
- [main.tsx](file://blackmarket-desktop/src/main.tsx)
- [App.tsx](file://blackmarket-desktop/src/App.tsx)
- [DashboardScreens.tsx](file://blackmarket-desktop/src/screens/DashboardScreens.tsx)
- [marketStore.ts](file://blackmarket-desktop/src/stores/marketStore.ts)
- [backendClient.ts](file://blackmarket-desktop/src/services/backendClient.ts)
- [websocket.ts](file://blackmarket-desktop/src/services/websocket.ts)
- [localAuth.ts](file://blackmarket-desktop/src/services/localAuth.ts)
- [frontendDiagnostics.ts](file://blackmarket-desktop/src/services/frontendDiagnostics.ts)
- [marketData.ts](file://blackmarket-desktop/src/services/marketData.ts)
- [vite.config.ts](file://blackmarket-desktop/vite.config.ts)
- [package.json](file://blackmarket-desktop/package.json)
- [tsconfig.json](file://blackmarket-desktop/tsconfig.json)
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
9. [Guidelines for Adding New Components](#guidelines-for-adding-new-components)
10. [Conclusion](#conclusion)

## Introduction
This document explains the React frontend architecture used by the Black Market AI desktop application. It covers the application bootstrap, component hierarchy, routing strategy, state management with Zustand, data flow between REST and WebSocket transports, Vite build configuration, TypeScript setup, development environment, dependency injection patterns, performance optimizations, code splitting considerations, and guidelines for maintaining architectural consistency when adding new features.

The frontend is a React 19 application built with Vite and TypeScript. It runs inside Tauri as a desktop app and can also be served through a hosted backend proxy during local browser development. The UI orchestrates market charts, portfolio and risk dashboards, signals, learning status, activity logs, diagnostics, and settings.

## Project Structure
The relevant frontend source lives under `blackmarket-desktop/src`. The most important directories are:

- `src`: Application entry point, root component, styles, services, stores, screens, and shared components.
- `src/components`: Reusable UI primitives and chart components.
- `src/screens`: Feature-oriented screen components such as dashboard panels and workspace views.
- `src/services`: Backend transport, authentication, diagnostics, market data normalization, and WebSocket handling.
- `src/stores`: Zustand-based global store for market-related UI state.

```mermaid
graph TB
Entry["Application Entry<br/>main.tsx"] --> Root["Root App Shell<br/>App.tsx"]
Root --> Screens["Screen Router<br/>DashboardScreens.tsx"]
Root --> Services["Services Layer"]
Services --> REST["REST Client<br/>backendClient.ts"]
Services --> WS["WebSocket Service<br/>websocket.ts"]
Services --> Auth["Local Auth<br/>localAuth.ts"]
Services --> Diagnostics["Frontend Diagnostics<br/>frontendDiagnostics.ts"]
Services --> MarketData["Market Data Normalization<br/>marketData.ts"]
Root --> Store["Zustand Store<br/>marketStore.ts"]
Build["Build & Dev Config<br/>vite.config.ts"] --> Entry
TSConfig["TypeScript Config<br/>tsconfig.json"] --> Entry
Package["Package Scripts & Dependencies<br/>package.json"] --> Build
```

**Diagram sources**
- [main.tsx:1-33](file://blackmarket-desktop/src/main.tsx#L1-L33)
- [App.tsx:1-180](file://blackmarket-desktop/src/App.tsx#L1-L180)
- [DashboardScreens.tsx:1-24](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1-L24)
- [backendClient.ts:1-40](file://blackmarket-desktop/src/services/backendClient.ts#L1-L40)
- [websocket.ts:1-42](file://blackmarket-desktop/src/services/websocket.ts#L1-L42)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)
- [frontendDiagnostics.ts:1-24](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L1-L24)
- [marketData.ts:1-24](file://blackmarket-desktop/src/services/marketData.ts#L1-L24)
- [marketStore.ts:1-42](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L42)
- [vite.config.ts:1-15](file://blackmarket-desktop/vite.config.ts#L1-L15)
- [tsconfig.json:1-8](file://blackmarket-desktop/tsconfig.json#L1-L8)
- [package.json:1-15](file://blackmarket-desktop/package.json#L1-L15)

**Section sources**
- [main.tsx:1-33](file://blackmarket-desktop/src/main.tsx#L1-L33)
- [App.tsx:1-180](file://blackmarket-desktop/src/App.tsx#L1-L180)
- [vite.config.ts:1-115](file://blackmarket-desktop/vite.config.ts#L1-L115)
- [package.json:1-40](file://blackmarket-desktop/package.json#L1-L40)
- [tsconfig.json:1-8](file://blackmarket-desktop/tsconfig.json#L1-L8)

## Core Components
The core frontend runtime consists of:

| Area | Responsibility | Key Files |
|---|---|---|
| Bootstrap | Creates the React root, enables Strict Mode, wraps rendering with a Profiler, and records render durations. | [main.tsx](file://blackmarket-desktop/src/main.tsx) |
| Application Shell | Manages startup health checks, API readiness, WebSocket lifecycle, market data refresh, diagnostics upload, preferences, active screen, and UI state. | [App.tsx](file://blackmarket-desktop/src/App.tsx) |
| Screen Routing | Defines supported screen names and renders feature-specific workspace screens such as Markets, Signals, Portfolio, Positions, Analysis, Learning, Risk, Activity, Diagnostics, and Settings. | [DashboardScreens.tsx](file://blackmarket-desktop/src/screens/DashboardScreens.tsx) |
| REST Transport | Provides typed JSON requests, retries, timeouts, metrics, error classification, and environment-aware base URLs. | [backendClient.ts](file://blackmarket-desktop/src/services/backendClient.ts) |
| Realtime Transport | Handles WebSocket or Server-Sent Events connection, authentication, channel subscriptions, ping/pong, reconnect backoff, and event dispatching. | [websocket.ts](file://blackmarket-desktop/src/services/websocket.ts) |
| Authentication | Stores and exposes the per-launch API token and Authorization header helper. | [localAuth.ts](file://blackmarket-desktop/src/services/localAuth.ts) |
| Diagnostics | Records frontend events, redacts sensitive values, tracks pending uploads, and exposes diagnostic APIs. | [frontendDiagnostics.ts](file://blackmarket-desktop/src/services/frontendDiagnostics.ts) |
| Market Data Utilities | Parses, validates, merges, and assesses candle and snapshot payloads. | [marketData.ts](file://blackmarket-desktop/src/services/marketData.ts) |
| Global Store | Holds selected symbol, market type, timeframe, candles, analytics, loading, and error state via Zustand. | [marketStore.ts](file://blackmarket-desktop/src/stores/marketStore.ts) |

**Section sources**
- [main.tsx:1-33](file://blackmarket-desktop/src/main.tsx#L1-L33)
- [App.tsx:305-347](file://blackmarket-desktop/src/App.tsx#L305-L347)
- [DashboardScreens.tsx:7-24](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L7-L24)
- [backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [websocket.ts:26-42](file://blackmarket-desktop/src/services/websocket.ts#L26-L42)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)
- [frontendDiagnostics.ts:42-70](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L42-L70)
- [marketData.ts:47-139](file://blackmarket-desktop/src/services/marketData.ts#L47-L139)
- [marketStore.ts:42-72](file://blackmarket-desktop/src/stores/marketStore.ts#L42-L72)

## Architecture Overview
The frontend follows a layered architecture:

1. **Bootstrap layer**: `main.tsx` mounts React, applies global CSS, and wraps the app in `StrictMode` plus a `Profiler`. Render durations above a threshold are recorded as frontend diagnostics.
2. **Application shell**: `App.tsx` owns high-level state, performs backend startup probing, manages WebSocket lifecycle, schedules periodic market and analytics refreshes, persists dashboard preferences, and routes to the current screen.
3. **Service layer**: `backendClient.ts` handles HTTP requests; `websocket.ts` handles realtime events; `localAuth.ts` provides authentication context; `frontendDiagnostics.ts` centralizes observability; `marketData.ts` normalizes exchange-like payloads.
4. **State layer**: `marketStore.ts` is a Zustand store for market selection and related UI state. The root component also maintains substantial local state for startup, connection, and screen data.
5. **Presentation layer**: `DashboardScreens.tsx` defines screen types and renders feature panels using shared terminal-style UI primitives.

```mermaid
sequenceDiagram
participant Browser as "Browser / Tauri"
participant Main as "main.tsx"
participant App as "App.tsx"
participant REST as "backendClient.ts"
participant WS as "websocket.ts"
participant Backend as "Black Market Backend"
Browser->>Main : Load entry bundle
Main->>App : Render <App />
App->>REST : Health check and system status
REST-->>App : Backend readiness result
App->>WS : Connect and subscribe channels
WS-->>App : Connection state changes
App->>Backend : Poll markets, candles, portfolio, signals, risk
Backend-->>App : Dashboard data
WS-->>App : Realtime updates
App->>App : Update local state and screens
```

**Diagram sources**
- [main.tsx:26-32](file://blackmarket-desktop/src/main.tsx#L26-L32)
- [App.tsx:447-615](file://blackmarket-desktop/src/App.tsx#L447-L615)
- [App.tsx:617-681](file://blackmarket-desktop/src/App.tsx#L617-L681)
- [backendClient.ts:188-204](file://blackmarket-desktop/src/services/backendClient.ts#L188-L204)
- [websocket.ts:78-164](file://blackmarket-desktop/src/services/websocket.ts#L78-L164)

## Detailed Component Analysis

### Application Bootstrap
The bootstrap process initializes React, applies design tokens and layout styles, and measures render performance.

- React DOM creates the root node.
- `StrictMode` enables additional development checks.
- `Profiler` wraps the app and calls a diagnostic recorder on each render phase.
- Slow renders are logged with a warning recommendation.

```mermaid
flowchart TD
Start["Process start"] --> ImportStyles["Import global CSS and design tokens"]
ImportStyles --> CreateRoot["Create React root"]
CreateRoot --> WrapApp["Wrap App in StrictMode + Profiler"]
WrapApp --> RecordRender["Record render duration"]
RecordRender --> Ready["React tree mounted"]
```

**Diagram sources**
- [main.tsx:1-33](file://blackmarket-desktop/src/main.tsx#L1-L33)

**Section sources**
- [main.tsx:1-33](file://blackmarket-desktop/src/main.tsx#L1-L33)

### Application Shell and Startup Flow
`App.tsx` is the central orchestrator. It determines whether it runs in Tauri or a hosted browser, probes backend health, sets up diagnostics uploading, connects to the realtime transport, and schedules data refreshes.

Key responsibilities:
- Detect runtime environment and API context.
- Probe `/health` and authenticated `/system/status`.
- Retrieve and cache the desktop API token.
- Upload buffered frontend diagnostics periodically.
- Subscribe to multiple WebSocket channels.
- Refresh market snapshots and candles.
- Refresh portfolio, heatmap, breadth, volume, long-short, risk, signals, learning, activity, and health data.
- Persist dashboard preferences in `localStorage`.
- Manage active screen navigation.

```mermaid
sequenceDiagram
participant App as "App.tsx"
participant Health as "Health Check"
participant Token as "Desktop Token"
participant Diag as "Diagnostics Uploader"
participant WS as "WebSocketService"
participant Data as "Market & Analytics Refresh"
App->>Health : Check backend and database readiness
alt Desktop runtime
App->>Token : Fetch per-launch API token
Token-->>App : Authorization header
end
App->>Diag : Upload pending frontend events
App->>WS : Connect and subscribe channels
WS-->>App : Connected state
App->>Data : Schedule market and analytics refresh
Data-->>App : Updated dashboard state
```

**Diagram sources**
- [App.tsx:305-347](file://blackmarket-desktop/src/App.tsx#L305-L347)
- [App.tsx:376-445](file://blackmarket-desktop/src/App.tsx#L376-L445)
- [App.tsx:447-615](file://blackmarket-desktop/src/App.tsx#L447-L615)
- [App.tsx:617-681](file://blackmarket-desktop/src/App.tsx#L617-L681)

**Section sources**
- [App.tsx:305-347](file://blackmarket-desktop/src/App.tsx#L305-L347)
- [App.tsx:376-445](file://blackmarket-desktop/src/App.tsx#L376-L445)
- [App.tsx:447-615](file://blackmarket-desktop/src/App.tsx#L447-L615)
- [App.tsx:617-681](file://blackmarket-desktop/src/App.tsx#L617-L681)

### Screen Routing Strategy
Routing is implemented as an in-memory active screen selector rather than a URL-based router. The supported screen names are defined centrally, and the root component switches the rendered workspace view based on `activeScreen`.

- `ScreenName` is a union of supported dashboard sections.
- Navigation items map labels to screen names and icons.
- Each screen receives props such as symbol, market type, workspace data, load states, diagnostics, and callbacks for actions like selecting markets, updating positions, placing manual trades, saving settings, and running strategy lab operations.

```mermaid
classDiagram
class DashboardScreens {
+ScreenName
+WorkspaceData
+Props
+MarketScreen()
+SignalsScreen()
+AnalysisScreen()
+PortfolioScreen()
+PositionsScreen()
}
class AppShell {
+activeScreen : ScreenName
+onSelectMarket()
+onPositionAction()
+onManualTrade()
+onSettingsSave()
+onStrategyLabRun()
+onStrategyLabCompare()
}
AppShell --> DashboardScreens : "renders selected screen"
```

**Diagram sources**
- [DashboardScreens.tsx:7-24](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L7-L24)
- [DashboardScreens.tsx:382-417](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L382-L417)
- [App.tsx:164-181](file://blackmarket-desktop/src/App.tsx#L164-L181)

**Section sources**
- [DashboardScreens.tsx:7-24](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L7-L24)
- [DashboardScreens.tsx:382-417](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L382-L417)
- [App.tsx:164-181](file://blackmarket-desktop/src/App.tsx#L164-L181)

### State Management with Zustand
The project includes a Zustand store named `useMarketStore`. It models market selection, candle storage, current price, analytics, loading, and error state, and exposes setter actions.

Important observations:
- The store currently uses generic `any` types for many fields, which reduces type safety compared to the strongly typed workspace data in `DashboardScreens.tsx`.
- The root component maintains its own large local state object for dashboard data, while the store appears designed for reusable market selection and chart state.
- For consistency, new features should prefer typed state shapes and consider moving frequently accessed UI state into the store only if it needs cross-component sharing.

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
+setMarkets()
+setSymbols()
+setSelectedSymbol()
+setSelectedMarket()
+setSelectedTimeframe()
+setCandles()
+setCurrentPrice()
+setHeatmap()
+setBreadth()
+setVolumeStats()
+setLongShortStats()
+setLoading()
+setError()
}
class useMarketStore {
+create(MarketState)
}
useMarketStore --> MarketState : "manages"
```

**Diagram sources**
- [marketStore.ts:4-72](file://blackmarket-desktop/src/stores/marketStore.ts#L4-L72)

**Section sources**
- [marketStore.ts:1-72](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L72)

### Data Flow Patterns
The frontend uses two primary data flows:

1. **REST polling flow**:
   - `App.tsx` schedules periodic refreshes.
   - `requestJson` from `backendClient.ts` fetches market snapshots, candles, portfolio, signals, risk, learning, activity, and health data.
   - Market data is normalized and assessed before being applied to state.

2. **Realtime event flow**:
   - `websocket.ts` connects via WebSocket in Tauri or SSE in hosted mode.
   - Channels include market updates, price updates, signal updates, portfolio updates, position updates, risk updates, system events, and learning updates.
   - Incoming events trigger scheduled refreshes for market or analytics data.

```mermaid
flowchart TD
Event["Realtime Event"] --> Channel["Channel Router"]
Channel --> PriceOrMarket["price_updates / market_updates"]
Channel --> Analytics["signal_updates / portfolio_updates / position_updates / risk_updates / learning_updates"]
PriceOrMarket --> ScheduleMarket["Schedule market refresh"]
Analytics --> ScheduleAnalytics["Schedule analytics refresh"]
ScheduleMarket --> REST["Fetch snapshot + candles"]
ScheduleAnalytics --> REST2["Fetch portfolio, signals, risk, learning, activity"]
REST --> Normalize["Normalize and assess market data"]
REST2 --> ApplyState["Apply dashboard state"]
Normalize --> ApplyState
```

**Diagram sources**
- [App.tsx:617-681](file://blackmarket-desktop/src/App.tsx#L617-L681)
- [App.tsx:691-776](file://blackmarket-desktop/src/App.tsx#L691-L776)
- [websocket.ts:109-144](file://blackmarket-desktop/src/services/websocket.ts#L109-L144)
- [marketData.ts:106-139](file://blackmarket-desktop/src/services/marketData.ts#L106-L139)

**Section sources**
- [App.tsx:617-681](file://blackmarket-desktop/src/App.tsx#L617-L681)
- [App.tsx:691-776](file://blackmarket-desktop/src/App.tsx#L691-L776)
- [websocket.ts:109-144](file://blackmarket-desktop/src/services/websocket.ts#L109-L144)
- [marketData.ts:106-139](file://blackmarket-desktop/src/services/marketData.ts#L106-L139)

### Reactivity Principles
Reactivity is driven by React state and Zustand:

- Local component state holds UI flags, form inputs, active screen, popup visibility, and temporary loading indicators.
- Workspace data is held in the root component’s state and passed down to screens.
- The Zustand store provides a centralized place for market selection and related UI state.
- Realtime events cause state updates that trigger re-renders.
- Preferences are persisted to `localStorage` and restored on mount.

Best practices observed:
- Use refs for mutable timers, request generations, and subscription cleanup to avoid stale closures.
- Debounce or schedule refreshes instead of reacting to every event immediately.
- Keep diagnostic recording lightweight and resilient to errors.

**Section sources**
- [App.tsx:305-347](file://blackmarket-desktop/src/App.tsx#L305-L347)
- [App.tsx:683-689](file://blackmarket-desktop/src/App.tsx#L683-L689)
- [marketStore.ts:42-72](file://blackmarket-desktop/src/stores/marketStore.ts#L42-L72)

### Dependency Injection Patterns
The frontend uses lightweight dependency injection through service factories and module-scoped singletons:

- `createBackendClient` accepts options such as base URL, authorization function, custom fetcher, timeout, and retry count.
- A default client instance is created with environment-aware base URL and authorization headers.
- `getWebSocket` returns a singleton `WebSocketService`, ensuring one connection lifecycle.
- `localAuth` exposes a simple token store without requiring a DI container.
- `frontendDiagnostics` provides a global event bus for frontend observability.

```mermaid
graph LR
Options["BackendClientOptions"] --> Factory["createBackendClient"]
Factory --> Client["Default REST Client"]
Runtime["isDesktopRuntime"] --> BaseURL["backendBaseUrl"]
BaseURL --> Client
Auth["localAuth"] --> Client
Client --> AppShell["App.tsx"]
Singleton["getWebSocket"] --> WSInstance["WebSocketService"]
WSInstance --> AppShell
```

**Diagram sources**
- [backendClient.ts:3-9](file://blackmarket-desktop/src/services/backendClient.ts#L3-L9)
- [backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [backendClient.ts:188-229](file://blackmarket-desktop/src/services/backendClient.ts#L188-L229)
- [websocket.ts:378-388](file://blackmarket-desktop/src/services/websocket.ts#L378-L388)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)

**Section sources**
- [backendClient.ts:3-9](file://blackmarket-desktop/src/services/backendClient.ts#L3-L9)
- [backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [backendClient.ts:188-229](file://blackmarket-desktop/src/services/backendClient.ts#L188-L229)
- [websocket.ts:378-388](file://blackmarket-desktop/src/services/websocket.ts#L378-L388)
- [localAuth.ts:1-14](file://blackmarket-desktop/src/services/localAuth.ts#L1-L14)

### Vite Build Configuration
Vite configures the development server, proxy rules, environment variables, aliases, and plugin setup.

Key behaviors:
- Uses `@vitejs/plugin-react`.
- Defines `__BLACKMARKET_LOCAL_BROWSER_DEV__` for development-only behavior.
- Adds an `@` alias pointing to `src`.
- Serves the dev server on `localhost:3000`.
- Proxies `/api/backend` to the configured backend target, rewriting paths and injecting a local API token for allowed browser origins.
- Proxies `/api/health` to the backend health endpoint.
- Proxies `/ws` to the backend WebSocket origin.
- Validates that `VITE_BACKEND_PROXY_TARGET` is a loopback HTTP origin without path, query, credentials, or hash.

```mermaid
flowchart TD
Env["Load env"] --> Target["Resolve VITE_BACKEND_PROXY_TARGET"]
Target --> Validate["Validate loopback HTTP origin"]
Validate --> ProxyAPI["Proxy /api/backend"]
Validate --> ProxyHealth["Proxy /api/health"]
Validate --> ProxyWS["Proxy /ws"]
ProxyAPI --> InjectToken["Inject local API token for allowed origins"]
```

**Diagram sources**
- [vite.config.ts:63-114](file://blackmarket-desktop/vite.config.ts#L63-L114)

**Section sources**
- [vite.config.ts:1-115](file://blackmarket-desktop/vite.config.ts#L1-L115)

### TypeScript Setup
TypeScript is configured as a multi-project setup:

- Root `tsconfig.json` references app and Node configs.
- The package script runs `tsc -b` before building, enabling incremental builds across projects.
- Development scripts use Vite directly, while tests run with Node’s experimental strip-types test runner.
- Types for React, ReactDOM, and Node are included as dev dependencies.

```mermaid
graph TB
RootTS["tsconfig.json"] --> AppTS["tsconfig.app.json"]
RootTS --> NodeTS["tsconfig.node.json"]
Package["package.json scripts"] --> Build["tsc -b && vite build"]
Package --> Test["node --experimental-strip-types --test"]
```

**Diagram sources**
- [tsconfig.json:1-8](file://blackmarket-desktop/tsconfig.json#L1-L8)
- [package.json:6-14](file://blackmarket-desktop/package.json#L6-L14)

**Section sources**
- [tsconfig.json:1-8](file://blackmarket-desktop/tsconfig.json#L1-L8)
- [package.json:6-14](file://blackmarket-desktop/package.json#L6-L14)

## Dependency Analysis
The frontend depends on React, ReactDOM, Zustand, Axios, TanStack React Query, Lightweight Charts, Lucide icons, and Tauri APIs. The build toolchain uses Vite, TypeScript, Oxlint, PostCSS, Autoprefixer, and Tailwind CSS.

```mermaid
graph TB
React["react / react-dom"] --> App["App.tsx"]
Zustand["zustand"] --> Store["marketStore.ts"]
Tauri["@tauri-apps/api"] --> App
Axios["axios"] --> Services["services/*"]
TanStack["@tanstack/react-query"] --> Services
Charts["lightweight-charts"] --> ChartsComponent["components/charts/*"]
Icons["lucide-react"] --> App
Vite["vite"] --> Build["vite.config.ts"]
TS["typescript"] --> Build
```

**Diagram sources**
- [package.json:16-38](file://blackmarket-desktop/package.json#L16-L38)
- [App.tsx:1-30](file://blackmarket-desktop/src/App.tsx#L1-L30)
- [marketStore.ts:1-3](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L3)

**Section sources**
- [package.json:16-38](file://blackmarket-desktop/package.json#L16-L38)

## Performance Considerations
The frontend implements several performance and reliability techniques:

- **Render profiling**: `Profiler` measures commit phases and records slow renders.
- **Request metrics**: The REST client tracks recent request durations, failure counts, averages, and p95 latency.
- **Retry and timeout logic**: GET/HEAD requests retry transient server errors with exponential backoff delays.
- **Connection resilience**: WebSocket/SSE connections reconnect with capped backoff and emit diagnostic events.
- **Stale request guards**: Market refresh uses generation counters to ignore outdated responses.
- **Candle merging and limits**: Candles are merged and trimmed to a maximum size to prevent unbounded growth.
- **Debounced refresh scheduling**: Realtime events schedule delayed refreshes instead of immediate network bursts.
- **Diagnostic buffering**: Frontend diagnostics are buffered locally and uploaded in batches.

Recommendations:
- Prefer memoized selectors or derived state for expensive computations in screens.
- Avoid unnecessary re-renders by keeping state close to where it is used.
- Use code splitting for heavy screens or charts if they are not needed at startup.
- Monitor the p95 request duration and adjust polling intervals accordingly.
- Ensure WebSocket subscriptions are cleaned up on route or component unmount.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

| Symptom | Likely Cause | Diagnostic Signal | Recommended Action |
|---|---|---|---|
| Backend shows unavailable | Health endpoint not ready or database not connected | Startup probe fails repeatedly | Verify backend supervisor and `/health` response |
| Authentication failures | Missing or invalid API token | 401 or token-related error message | Restart desktop session or reinitialize token |
| WebSocket disconnected | Backend socket unavailable or auth failed | Realtime connection failed diagnostic | Check backend WebSocket endpoint and token |
| Market chart offline | Snapshot or candles missing or stale | Market data assessment returns degraded or error | Inspect symbol, market type, and candle availability |
| Diagnostics not uploaded | Backend diagnostics endpoint unavailable | Pending diagnostics remain buffered | Restore backend connectivity and retry upload |
| Dev proxy fails | Invalid `VITE_BACKEND_PROXY_TARGET` or missing token file | Vite config validation or token read error | Use loopback HTTP origin and run development launcher first |

**Section sources**
- [App.tsx:447-615](file://blackmarket-desktop/src/App.tsx#L447-L615)
- [App.tsx:691-776](file://blackmarket-desktop/src/App.tsx#L691-L776)
- [websocket.ts:146-164](file://blackmarket-desktop/src/services/websocket.ts#L146-L164)
- [websocket.ts:214-228](file://blackmarket-desktop/src/services/websocket.ts#L214-L228)
- [marketData.ts:106-139](file://blackmarket-desktop/src/services/marketData.ts#L106-L139)
- [frontendDiagnostics.ts:83-92](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L83-L92)
- [vite.config.ts:63-76](file://blackmarket-desktop/vite.config.ts#L63-L76)

## Guidelines for Adding New Components
Follow these guidelines to maintain architectural consistency:

1. **Place feature code in the right directory**:
   - Shared UI primitives go under `src/components/ui`.
   - Chart-specific components go under `src/components/charts`.
   - Feature screens go under `src/screens`.
   - Cross-cutting services go under `src/services`.
   - Global UI state goes under `src/stores` only when shared across multiple screens.

2. **Use typed data contracts**:
   - Define TypeScript interfaces for incoming backend payloads.
   - Prefer explicit types over `any`, especially in stores and services.
   - Reuse existing workspace types from `DashboardScreens.tsx` where appropriate.

3. **Centralize data access**:
   - Use `backendClient.ts` for REST requests.
   - Use `websocket.ts` for realtime subscriptions.
   - Normalize and validate payloads with helpers similar to `marketData.ts`.

4. **Keep state minimal and localized**:
   - Prefer component-local state for UI-only flags.
   - Move shared state to Zustand only when multiple components need it.
   - Persist user preferences to `localStorage` with safe parsing and defaults.

5. **Add observability**:
   - Record important user interactions and failures with `frontendDiagnostics.ts`.
   - Include operation names, endpoints, status codes, and actionable recommendations.

6. **Handle errors gracefully**:
   - Distinguish network, timeout, and HTTP errors.
   - Show user-friendly messages without leaking sensitive details.
   - Clean up timers, subscriptions, and WebSocket connections.

7. **Consider performance**:
   - Avoid heavy work in render functions.
   - Use `useMemo` and `useCallback` where justified.
   - Limit chart data size and debounce frequent updates.

8. **Test services independently**:
   - Use the existing test script pattern for service files.
   - Mock fetch or WebSocket behavior where possible.

**Section sources**
- [DashboardScreens.tsx:382-417](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L382-L417)
- [marketData.ts:25-45](file://blackmarket-desktop/src/services/marketData.ts#L25-L45)
- [frontendDiagnostics.ts:42-70](file://blackmarket-desktop/src/services/frontendDiagnostics.ts#L42-L70)
- [backendClient.ts:19-29](file://blackmarket-desktop/src/services/backendClient.ts#L19-L29)
- [package.json:10-10](file://blackmarket-desktop/package.json#L10-L10)

## Conclusion
The Black Market AI React frontend is a well-structured desktop application that combines React state, Zustand, a typed service layer, and robust realtime communication. The bootstrap process ensures safe rendering and performance measurement. The application shell coordinates backend readiness, authentication, diagnostics, and data refresh. Services encapsulate REST and WebSocket concerns, while screens provide feature-focused dashboards. With careful attention to typing, error handling, observability, and performance, the architecture supports ongoing development of trading analytics, portfolio simulation, and intelligence workflows.

[No sources needed since this section summarizes without analyzing specific files]