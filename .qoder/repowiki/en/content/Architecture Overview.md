# Architecture Overview

<cite>
**Referenced Files in This Document**   
- [README.md](file://README.md)
- [main.py](file://main.py)
- [config.py](file://config.py)
- [core/orchestrator.py](file://core/orchestrator.py)
- [core/event_bus.py](file://core/event_bus.py)
- [core/event_models.py](file://core/event_models.py)
- [src_tauri/backend/main.py](file://src_tauri/backend/main.py)
- [src_tauri/backend/bridge/orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [exchange/websocket_manager.py](file://exchange/websocket_manager.py)
- [database/connection.py](file://database/connection.py)
- [blackmarket-desktop/src-tauri/src/main.rs](file://blackmarket-desktop/src-tauri/src/main.rs)
- [blackmarket-desktop/package.json](file://blackmarket-desktop/package.json)
- [blackmarket-desktop/src/services/backendClient.ts](file://blackmarket-desktop/src/services/backendClient.ts)
- [blackmarket-desktop/src/services/websocket.ts](file://blackmarket-desktop/src/services/websocket.ts)
- [src_tauri/backend/api/websocket/manager.py](file://src_tauri/backend/api/websocket/manager.py)
- [docs/diagrams/current-state-architecture.dot](file://docs/diagrams/current-state-architecture.dot)
- [docs/diagrams/deployment-release-topology.dot](file://docs/diagrams/deployment-release-topology.dot)
- [docs/diagrams/market-to-paper-trade-flow.dot](file://docs/diagrams/market-to-paper-trade-flow.dot)
- [docs/diagrams/risk-priority-map.dot](file://docs/diagrams/risk-priority-map.dot)
</cite>

## Update Summary
**Changes Made**   
- Updated architecture diagrams to reflect current-state audit findings and defects
- Added comprehensive deployment and release topology documentation
- Enhanced market-to-paper-trade flow visualization with blocked branches
- Integrated risk-priority mapping for security and reliability concerns
- Updated system boundaries and technology stack decisions based on audit evidence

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
BlackMarket AI is a local-first Windows desktop application for cryptocurrency market analysis, strategy research, and paper trading. It combines public Binance market data with technical analysis, simulated execution, risk controls, and local learning tools. The supported product ships as a Tauri desktop shell that runs a React frontend and supervises a Python FastAPI backend. Trading is simulated; the application does not submit real exchange orders.

The system follows a layered architecture:
- Presentation layer: React dashboard inside a Tauri webview.
- API layer: FastAPI routes exposing REST endpoints and an authenticated WebSocket endpoint.
- Orchestration layer: A central orchestrator coordinating subsystems through an event bus.
- Business logic layer: Market analysis, intelligence, learning, paper trading, and risk modules.
- Data access layer: SQLite persistence via SQLAlchemy.
- External boundaries: Public Binance REST and WebSocket streams, optional Telegram notifications, and local user data.

This document explains the high-level design, component interactions, event-driven communication, lifecycle management, data flow from exchanges to dashboards, technology decisions, deployment topology, and cross-cutting concerns such as security, monitoring, and disaster recovery.

**Section sources**
- [README.md:1-31](file://README.md#L1-L31)

## Project Structure
The repository separates the desktop UI, backend adapter, core engine modules, and supporting infrastructure:

- `blackmarket-desktop/`: React/TypeScript dashboard and Tauri desktop shell.
- `src_tauri/backend/`: FastAPI backend, orchestration bridge, API routes, and WebSocket manager.
- `core/`, `market/`, `exchange/`, `intelligence/`, `learning/`, `paper_trading/`, `risk/`, `monitoring/`: Python business logic.
- `database/`: SQLite connection, models, and repositories.
- `docs/diagrams/`: Comprehensive audit-based architecture diagrams showing current state, deployment topology, data flows, and risk priorities.

```mermaid
graph TB
subgraph "Desktop Shell"
Tauri["Tauri Rust entry<br/>blackmarket-desktop/src-tauri/src/main.rs"]
React["React Dashboard<br/>blackmarket-desktop/package.json"]
end
subgraph "Backend Adapter"
FastAPI["FastAPI Server<br/>src_tauri/backend/main.py"]
Bridge["OrchestratorBridge<br/>src_tauri/backend/bridge/orchestrator_bridge.py"]
WSManager["Frontend WebSocket Manager<br/>src_tauri/backend/api/websocket/manager.py"]
end
subgraph "Engine"
Orchestrator["Orchestrator<br/>core/orchestrator.py"]
EventBus["EventBus<br/>core/event_bus.py"]
ExchangeWS["Binance WebSocket Manager<br/>exchange/websocket_manager.py"]
DB["SQLite Database<br/>database/connection.py"]
end
Tauri --> React
React --> FastAPI
FastAPI --> Bridge
Bridge --> Orchestrator
Orchestrator --> EventBus
Orchestrator --> ExchangeWS
Orchestrator --> DB
```

**Diagram sources**
- [blackmarket-desktop/src-tauri/src/main.rs:1-7](file://blackmarket-desktop/src-tauri/src/main.rs#L1-L7)
- [blackmarket-desktop/package.json:1-40](file://blackmarket-desktop/package.json#L1-L40)
- [src_tauri/backend/main.py:213-218](file://src_tauri/backend/main.py#L213-L218)
- [src_tauri/backend/bridge/orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [src_tauri/backend/api/websocket/manager.py:87-110](file://src_tauri/backend/api/websocket/manager.py#L87-L110)
- [core/orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [core/event_bus.py:18-44](file://core/event_bus.py#L18-L44)
- [exchange/websocket_manager.py:32-50](file://exchange/websocket_manager.py#L32-L50)
- [database/connection.py:18-57](file://database/connection.py#L18-L57)

**Section sources**
- [README.md:35-44](file://README.md#L35-L44)

## Core Components
The system is centered around four architectural components:

| Component | Responsibility | Key Implementation |
|---|---|---|
| Tauri Desktop Shell | Launches the React dashboard and supervises the backend process on Windows. | `blackmarket-desktop/src-tauri/src/main.rs` |
| React Frontend | Renders charts, panels, and diagnostics; communicates via REST and real-time channels. | `blackmarket-desktop/package.json`, `backendClient.ts`, `websocket.ts` |
| FastAPI Backend | Exposes REST APIs, SSE event stream, and authenticated WebSocket endpoint; initializes lifecycle. | `src_tauri/backend/main.py` |
| Orchestrator | Coordinates exchange clients, market scanner, intelligence, learning, paper trading, risk, and disaster recovery. | `core/orchestrator.py` |
| EventBus | Async queue-based pub/sub with optional persistence and structured logging. | `core/event_bus.py`, `core/event_models.py` |
| Exchange WebSocket Manager | Connects to Binance Spot/Futures streams, handles reconnection, rate limiting, and message dispatch. | `exchange/websocket_manager.py` |
| Database Layer | Manages SQLite engine, sessions, migrations, integrity checks, and write diagnostics. | `database/connection.py` |
| API Bridge | Maps FastAPI requests to orchestrator state and domain services. | `src_tauri/backend/bridge/orchestrator_bridge.py` |

**Section sources**
- [blackmarket-desktop/src-tauri/src/main.rs:1-7](file://blackmarket-desktop/src-tauri/src/main.rs#L1-L7)
- [blackmarket-desktop/package.json:1-40](file://blackmarket-desktop/package.json#L1-L40)
- [src_tauri/backend/main.py:121-218](file://src_tauri/backend/main.py#L121-L218)
- [core/orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [core/event_bus.py:18-44](file://core/event_bus.py#L18-L44)
- [core/event_models.py:12-56](file://core/event_models.py#L12-L56)
- [exchange/websocket_manager.py:32-50](file://exchange/websocket_manager.py#L32-L50)
- [database/connection.py:18-57](file://database/connection.py#L18-L57)
- [src_tauri/backend/bridge/orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)

## Architecture Overview
The BlackMarket AI architecture separates presentation, API, orchestration, business logic, and data layers while using an event bus for internal coordination. The current system includes documented defects and audit findings that affect production readiness.

```mermaid
graph TB
User["User"]
WebView["Tauri Webview<br/>React Dashboard"]
REST["FastAPI REST Routes"]
SSE["SSE Event Stream"]
WS["Authenticated WebSocket"]
Bridge["OrchestratorBridge"]
Orchestrator["Orchestrator"]
EventBus["EventBus"]
Scanner["Market Scanner & Intelligence"]
Simulator["Paper Trading Simulator"]
Risk["Risk Engine"]
Learning["Learning Service"]
Exchange["Binance REST + WebSocket"]
SQLite["SQLite Database"]
User --> WebView
WebView --> REST
WebView --> SSE
WebView --> WS
REST --> Bridge
WS --> Bridge
Bridge --> Orchestrator
Orchestrator --> EventBus
Orchestrator --> Scanner
Orchestrator --> Simulator
Orchestrator --> Risk
Orchestrator --> Learning
Scanner --> Exchange
Simulator --> SQLite
Learning --> SQLite
Risk --> SQLite
EventBus --> SQLite
```

**Diagram sources**
- [src_tauri/backend/main.py:350-370](file://src_tauri/backend/main.py#L350-L370)
- [src_tauri/backend/main.py:373-414](file://src_tauri/backend/main.py#L373-L414)
- [src_tauri/backend/main.py:417-470](file://src_tauri/backend/main.py#L417-L470)
- [src_tauri/backend/bridge/orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [core/orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [core/event_bus.py:44-110](file://core/event_bus.py#L44-L110)
- [exchange/websocket_manager.py:68-124](file://exchange/websocket_manager.py#L68-L124)
- [database/connection.py:18-57](file://database/connection.py#L18-L57)

### System Boundaries
- Local trust boundary: Loopback-only API by default; remote API requires explicit configuration and a strong bearer token.
- Outbound network boundary: Public Binance REST and WebSocket streams for market data; optional Telegram Bot API for notifications.
- Persistence boundary: SQLite database, model artifacts, backups, and logs stored under local user data directories.

**Updated** Based on audit findings, the system has several critical security and reliability boundaries that need attention before production deployment.

**Section sources**
- [src_tauri/backend/main.py:70-118](file://src_tauri/backend/main.py#L70-L118)
- [docs/diagrams/deployment-release-topology.dot:60-84](file://docs/diagrams/deployment-release-topology.dot#L60-L84)

### Technology Stack Decisions
- Desktop runtime: Tauri with a Rust entry point and a bundled Python backend.
- Frontend: React, TypeScript, Vite, Zustand, and lightweight charting libraries.
- Backend: FastAPI with Uvicorn, structured logging, CORS, and request observability.
- Real-time: SSE for browser-compatible streaming; authenticated WebSocket for desktop clients.
- Data: SQLite with WAL mode, foreign keys, busy timeout, and schema migrations.
- External systems: Binance public markets and optional Telegram notifications.

**Section sources**
- [blackmarket-desktop/package.json:16-38](file://blackmarket-desktop/package.json#L16-L38)
- [src_tauri/backend/main.py:568-592](file://src_tauri/backend/main.py#L568-L592)
- [database/connection.py:29-50](file://database/connection.py#L29-L50)
- [config.py:82-84](file://config.py#L82-L84)

## Detailed Component Analysis

### Current-State Architecture with Audit Findings
The current architecture includes documented defects and audit findings that impact production readiness. The system shows clear separation between desktop shell, backend services, and external dependencies, but contains several critical issues.

```mermaid
graph TB
subgraph "Desktop Process Boundary"
Tauri["Tauri 2 / Rust shell"]
Supervisor["Backend supervisor<br/>startup health + shutdown"]
Backend["Bundled Python backend<br/>PyInstaller process"]
API["FastAPI application<br/>loopback HTTP + WS + SSE"]
end
subgraph "Python Orchestration Engine"
Orchestrator["Orchestrator"]
EventBus["In-process EventBus<br/>overflow drops"]
Scanner["Market scanner"]
WSManager["WebSocket manager"]
Intelligence["Intelligence core"]
Decision["Decision engine"]
Predictor["Predictor ensemble"]
Simulator["Paper simulator"]
Risk["Static + adaptive risk"]
Learning["Live learning + trainer"]
Monitoring["Drift + health + recovery"]
Assistant["Local assistant"]
Notifications["Telegram client"]
end
subgraph "Local Durable State"
SQLite["SQLite<br/>25 tables, WAL, FULL sync"]
Settings["Runtime + intelligence settings"]
Equity["Daily equity baseline"]
Models["Model artifacts + validation reports"]
Logs["Logs + diagnostics + backups"]
end
subgraph "External Network Dependencies"
BinanceREST["Binance public REST"]
BinanceWS["Binance public WebSocket"]
Telegram["Telegram Bot API"]
end
```

**Diagram sources**
- [docs/diagrams/current-state-architecture.dot:16-109](file://docs/diagrams/current-state-architecture.dot#L16-L109)

**Section sources**
- [docs/diagrams/current-state-architecture.dot:1-126](file://docs/diagrams/current-state-architecture.dot#L1-L126)

### Orchestrator Pattern and Lifecycle Management
The orchestrator is the single source of truth for subsystem initialization, event subscriptions, runtime settings, autonomous decision gating, health reporting, and graceful shutdown. It constructs exchange clients, market cache, candle manager, intelligence core, simulator, risk engine, scanner, learning service, drift monitor, and disaster recovery coordinator.

```mermaid
classDiagram
class Orchestrator {
+Database db
+Repository repo
+EventBus event_bus
+RateLimiter rate_limiter
+SymbolRegistry registry
+MarketCache cache
+SpotClient spot_client
+FuturesClient futures_client
+WebSocketManager ws_manager
+CandleManager candle_manager
+IntelligenceCore intelligence
+Simulator simulator
+AdaptiveRiskEngine adaptive_risk
+Scanner scanner
+TelegramClient telegram
+LiveLearningService learning_service
+OutcomeLabeler outcome_labeler
+PerformanceAnalyzer performance_analyzer
+DriftMonitor drift_monitor
+HealthMonitor health_monitor
+initialize()
+run()
+stop()
+refresh_health_status()
+apply_runtime_settings(settings, persist)
}
class EventBus {
+subscribe(event_type, handler)
+publish(event)
+run()
+stop()
}
class Database {
+init_db()
+session_maker()
+integrity_check()
+close()
}
Orchestrator --> EventBus : "coordinates"
Orchestrator --> Database : "uses"
```

**Diagram sources**
- [core/orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [core/event_bus.py:18-44](file://core/event_bus.py#L18-L44)
- [database/connection.py:18-57](file://database/connection.py#L18-L57)

#### Initialization Sequence
1. Configuration validation.
2. Database initialization and integrity check.
3. Orchestrator construction and initialization.
4. Event bus start task creation.
5. WebSocket manager and realtime intelligence startup.
6. Health and lifecycle events published.

```mermaid
sequenceDiagram
participant Main as "Application Entry"
participant Backend as "FastAPI Lifespan"
participant DB as "Database"
participant Orchestrator as "Orchestrator"
participant EventBus as "EventBus"
participant WSManager as "Frontend WebSocket Manager"
Main->>Backend : Start server
Backend->>DB : Initialize and integrity check
DB-->>Backend : Ready
Backend->>Orchestrator : Construct and initialize
Orchestrator->>EventBus : Subscribe handlers
Backend->>WSManager : Start and subscribe to EventBus
Backend->>EventBus : Run background task
Backend-->>Main : Application ready
```

**Diagram sources**
- [src_tauri/backend/main.py:121-210](file://src_tauri/backend/main.py#L121-L210)
- [core/orchestrator.py:257-326](file://core/orchestrator.py#L257-L326)
- [core/event_bus.py:63-110](file://core/event_bus.py#L63-L110)

**Section sources**
- [core/orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [core/orchestrator.py:257-326](file://core/orchestrator.py#L257-L326)

### Event-Driven Communication Through the EventBus
The EventBus provides an async queue-based publish-subscribe mechanism. Events are typed, timestamped, optionally persisted, and dispatched to subscribers. Handlers can fail independently without stopping other event processing. Critical events are persisted so they can be replayed or inspected after restart.

```mermaid
flowchart TD
Start(["Component publishes Event"]) --> Queue["AsyncQueue.put_nowait"]
Queue --> Full{"Queue full?"}
Full --> |Yes| Drop["Log overflow and increment dropped counter"]
Full --> |No| Persist["Persist event if configured"]
Persist --> Dispatch["Dispatch to matching and wildcard handlers"]
Dispatch --> HandlerOK{"Handler succeeded?"}
HandlerOK --> |No| LogError["Log handler failure and continue"]
HandlerOK --> |Yes| Done(["Event processed"])
Drop --> Done
```

**Diagram sources**
- [core/event_bus.py:44-110](file://core/event_bus.py#L44-L110)

**Section sources**
- [core/event_bus.py:1-133](file://core/event_bus.py#L1-L133)
- [core/event_models.py:12-56](file://core/event_models.py#L12-L56)

### Frontend-to-Backend Communication
The React frontend uses two transport paths:
- REST API: JSON requests with retry, timeout, metrics, and diagnostic recording.
- Realtime updates: SSE for hosted browsers and authenticated WebSocket for desktop clients.

```mermaid
sequenceDiagram
participant React as "React Frontend"
participant Client as "BackendClient"
participant FastAPI as "FastAPI REST"
participant Bridge as "OrchestratorBridge"
participant Orchestrator as "Orchestrator"
React->>Client : GET /api/portfolio
Client->>FastAPI : HTTP request with Authorization
FastAPI->>Bridge : Route handler calls bridge method
Bridge->>Orchestrator : Read portfolio state
Orchestrator-->>Bridge : Portfolio summary
Bridge-->>FastAPI : JSON response
FastAPI-->>Client : HTTP 200
Client-->>React : Parsed portfolio data
```

**Diagram sources**
- [blackmarket-desktop/src/services/backendClient.ts:43-185](file://blackmarket-desktop/src/services/backendClient.ts#L43-L185)
- [src_tauri/backend/main.py:350-370](file://src_tauri/backend/main.py#L350-L370)
- [src_tauri/backend/bridge/orchestrator_bridge.py:376-468](file://src_tauri/backend/bridge/orchestrator_bridge.py#L376-L468)

**Section sources**
- [blackmarket-desktop/src/services/backendClient.ts:1-242](file://blackmarket-desktop/src/services/backendClient.ts#L1-L242)

### WebSocket and SSE Realtime Channels
The backend exposes:
- `/api/events/stream`: Authenticated SSE stream for browser clients.
- `/ws`: Authenticated WebSocket for desktop clients.

The frontend selects the appropriate transport based on runtime detection. Desktop clients authenticate over WebSocket and subscribe to channels such as market updates, signal updates, portfolio updates, position updates, risk updates, system events, and learning updates.

```mermaid
sequenceDiagram
participant Browser as "Browser or Desktop Webview"
participant SSE as "SSE Endpoint"
participant WS as "WebSocket Endpoint"
participant BusWS as "Frontend WebSocket Manager"
participant Bus as "EventBus"
Browser->>SSE : Connect to /api/events/stream
SSE->>Bus : Subscribe all events
Bus-->>SSE : Stream serialized events
SSE-->>Browser : text/event-stream frames
Browser->>WS : Connect to /ws
WS->>WS : Authenticate token
WS->>BusWS : Register connection
BusWS->>Bus : Subscribe mapped event types
Bus-->>BusWS : Forward events by channel
BusWS-->>Browser : Channel-scoped messages
```

**Diagram sources**
- [src_tauri/backend/main.py:373-470](file://src_tauri/backend/main.py#L373-L470)
- [blackmarket-desktop/src/services/websocket.ts:78-282](file://blackmarket-desktop/src/services/websocket.ts#L78-L282)
- [src_tauri/backend/api/websocket/manager.py:103-144](file://src_tauri/backend/api/websocket/manager.py#L103-L144)
- [src_tauri/backend/api/websocket/manager.py:243-301](file://src_tauri/backend/api/websocket/manager.py#L243-L301)

**Section sources**
- [blackmarket-desktop/src/services/websocket.ts:1-389](file://blackmarket-desktop/src/services/websocket.ts#L1-L389)
- [src_tauri/backend/api/websocket/manager.py:1-350](file://src_tauri/backend/api/websocket/manager.py#L1-L350)

### Data Flow From Exchange Clients to User Interfaces
Data flows from Binance through exchange clients and WebSocket streams into the market scanner, candle manager, cache, intelligence pipeline, and finally into the frontend via REST and realtime channels.

```mermaid
flowchart TD
Binance["Binance Public Streams"]
ExchangeWS["Exchange WebSocket Manager"]
Scanner["Market Scanner"]
Candle["Candle Manager"]
Cache["Market Cache"]
Intelligence["Intelligence Pipeline"]
Simulator["Paper Trading Simulator"]
EventBus["EventBus"]
API["FastAPI Routes"]
Frontend["React Dashboard"]
Binance --> ExchangeWS
ExchangeWS --> Scanner
Scanner --> Candle
Scanner --> Cache
Scanner --> Intelligence
Intelligence --> EventBus
Simulator --> EventBus
EventBus --> API
API --> Frontend
```

**Diagram sources**
- [exchange/websocket_manager.py:68-124](file://exchange/websocket_manager.py#L68-L124)
- [core/orchestrator.py:85-90](file://core/orchestrator.py#L85-L90)
- [core/orchestrator.py:434-458](file://core/orchestrator.py#L434-L458)
- [src_tauri/backend/main.py:350-370](file://src_tauri/backend/main.py#L350-L370)

**Section sources**
- [exchange/websocket_manager.py:32-266](file://exchange/websocket_manager.py#L32-L266)
- [core/orchestrator.py:434-458](file://core/orchestrator.py#L434-L458)

### Autonomous Decision Gate and Paper Trading Flow
Autonomous paper trading is gated by configuration, model availability, historical calibration, market data freshness, feature completeness, model prediction agreement, confidence thresholds, and risk limits. The current runtime is blocked at the model confidence gate due to lack of active validated RF/XGB champion or calibrated threshold.

```mermaid
flowchart TD
Signal["Strategy Signal Proposed"]
ConfigCheck["Paper Trading Enabled?"]
AutoCheck["Autonomous Entries Enabled?"]
ModelGate["Active Trained Model Available?"]
Calibration["Historical Calibration Selected?"]
Freshness["Market Snapshot Fresh?"]
Features["Feature Vector Valid?"]
Prediction["Model Predicts Directional Class?"]
Agreement["Prediction Matches Strategy Direction?"]
Confidence["Confidence Threshold Passed?"]
RiskCheck["Risk Limits Allow Position?"]
Execute["Execute Simulated Position"]
Block["Record Blocked Decision"]
Signal --> ConfigCheck
ConfigCheck --> |No| Block
ConfigCheck --> |Yes| AutoCheck
AutoCheck --> |No| Block
AutoCheck --> |Yes| ModelGate
ModelGate --> |No| Block
ModelGate --> |Yes| Calibration
Calibration --> |No| Block
Calibration --> |Yes| Freshness
Freshness --> |No| Block
Freshness --> |Yes| Features
Features --> |No| Block
Features --> |Yes| Prediction
Prediction --> |No| Block
Prediction --> |Yes| Agreement
Agreement --> |No| Block
Agreement --> |Yes| Confidence
Confidence --> |No| Block
Confidence --> |Yes| RiskCheck
RiskCheck --> |No| Block
RiskCheck --> |Yes| Execute
```

**Diagram sources**
- [core/orchestrator.py:481-597](file://core/orchestrator.py#L481-L597)
- [core/orchestrator.py:604-647](file://core/orchestrator.py#L604-L647)

**Section sources**
- [core/orchestrator.py:481-597](file://core/orchestrator.py#L481-L597)
- [core/orchestrator.py:604-647](file://core/orchestrator.py#L604-L647)

### Deployment Topology for the Windows Desktop Application
The supported production target is a Windows desktop application distributed through an NSIS installer. The Tauri executable launches a Rust backend supervisor, which spawns the bundled Python backend. The webview communicates with the loopback API over HTTP, WebSocket, and SSE. Local user data includes SQLite, settings, equity state, and model artifacts.

**Updated** The deployment topology now includes comprehensive CI/CD pipeline documentation and evidence gaps identified during the audit.

```mermaid
graph TB
Installer["Windows NSIS Installer"]
App["Tauri Desktop Executable"]
Supervisor["Rust Backend Supervisor"]
Python["Bundled Python Backend"]
Loopback["Loopback Trust Boundary<br/>127.0.0.1:8765"]
Data["Local User Data<br/>SQLite + Settings + Models"]
Binance["Binance Public REST + WebSocket"]
Telegram["Optional Telegram Bot API"]
CI["GitHub Actions CI/CD"]
Tag["Push v* Tag"]
Verify["Verify tag/version"]
Build["Build Backend + Frontend + Rust"]
NSIS["Windows NSIS Installer"]
Smoke["Clean install smoke test"]
Manifest["Checksum + provenance manifest"]
Draft["Draft GitHub release"]
CI --> Tag --> Verify --> Build --> NSIS --> Smoke --> Manifest --> Draft
Installer --> App
App --> Supervisor
Supervisor --> Python
App --> Loopback
Loopback --> Python
Python --> Data
Python --> Binance
Python --> Telegram
```

**Diagram sources**
- [docs/diagrams/deployment-release-topology.dot:60-84](file://docs/diagrams/deployment-release-topology.dot#L60-L84)
- [docs/diagrams/deployment-release-topology.dot:26-48](file://docs/diagrams/deployment-release-topology.dot#L26-L48)

**Section sources**
- [docs/diagrams/deployment-release-topology.dot:1-102](file://docs/diagrams/deployment-release-topology.dot#L1-L102)

### Market-to-Paper-Trade Flow with Blocked Branches
The market-to-paper-trade flow shows the complete path from public market ingestion through signal generation, validation, execution gates, persistent lifecycle, and learning. The current runtime is blocked at the model confidence gate, preventing any paper trades from executing.

```mermaid
flowchart TD
Market["Public Market Ingestion"]
Signals["Signal Generation & Validation"]
Execution["Paper-Entry Gate (Currently Blocked)"]
Lifecycle["Persistent Paper Lifecycle"]
Learning["Learning & Model Governance"]
Market --> Signals --> Execution --> Lifecycle --> Learning
Execution -.-> Blocked["BLOCKED: No active validated RF/XGB champion"]
```

**Diagram sources**
- [docs/diagrams/market-to-paper-trade-flow.dot:16-104](file://docs/diagrams/market-to-paper-trade-flow.dot#L16-L104)

**Section sources**
- [docs/diagrams/market-to-paper-trade-flow.dot:1-125](file://docs/diagrams/market-to-paper-trade-flow.dot#L1-L125)

### Risk Priority Mapping and Security Concerns
The risk priority map categorizes findings by severity level, from immediate release blockers (P0) to hardening improvements (P3). Critical issues include settings schema collisions, stale data handling, adaptive risk cap overwrites, inactive River candidates in live inference, and unsigned release artifacts.

```mermaid
flowchart TD
P0["P0 - Immediate Release & Safety Blockers"]
P1["P1 - Correctness & Reliability"]
P2["P2 - Feature Completion & User Correctness"]
P3["P3 - Hardening & Verification"]
ReleaseGates["Release Gates"]
P0 --> ReleaseGates
P1 --> ReleaseGates
P2 --> ReleaseGates
P3 --> ReleaseGates
```

**Diagram sources**
- [docs/diagrams/risk-priority-map.dot:16-112](file://docs/diagrams/risk-priority-map.dot#L16-L112)

**Section sources**
- [docs/diagrams/risk-priority-map.dot:1-124](file://docs/diagrams/risk-priority-map.dot#L1-L124)

## Dependency Analysis
The backend depends on the orchestrator, database, event models, and route modules. The orchestrator depends on exchange clients, market analytics, intelligence, learning, paper trading, risk, monitoring, and disaster recovery. The frontend depends on the backend client and websocket service.

```mermaid
graph LR
Frontend["React Frontend"]
BackendClient["BackendClient"]
WSClient["WebSocketService"]
FastAPI["FastAPI"]
Bridge["OrchestratorBridge"]
Orchestrator["Orchestrator"]
EventBus["EventBus"]
ExchangeWS["Exchange WebSocket Manager"]
DB["Database"]
Frontend --> BackendClient
Frontend --> WSClient
BackendClient --> FastAPI
WSClient --> FastAPI
FastAPI --> Bridge
Bridge --> Orchestrator
Orchestrator --> EventBus
Orchestrator --> ExchangeWS
Orchestrator --> DB
```

**Diagram sources**
- [blackmarket-desktop/src/services/backendClient.ts:188-242](file://blackmarket-desktop/src/services/backendClient.ts#L188-L242)
- [blackmarket-desktop/src/services/websocket.ts:1-42](file://blackmarket-desktop/src/services/websocket.ts#L1-L42)
- [src_tauri/backend/main.py:350-370](file://src_tauri/backend/main.py#L350-L370)
- [src_tauri/backend/bridge/orchestrator_bridge.py:25-38](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L38)
- [core/orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [core/event_bus.py:18-44](file://core/event_bus.py#L18-L44)
- [exchange/websocket_manager.py:32-50](file://exchange/websocket_manager.py#L32-L50)
- [database/connection.py:18-57](file://database/connection.py#L18-L57)

**Section sources**
- [src_tauri/backend/main.py:350-370](file://src_tauri/backend/main.py#L350-L370)
- [core/orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)

## Performance Considerations
- Event bus capacity: The EventBus has a bounded queue; overflow is logged and tracked. Increasing capacity should follow identification of slow subscribers or persistence bottlenecks.
- WebSocket backpressure: The frontend WebSocket manager drops oldest stale messages for high-frequency market snapshots when per-connection outboxes fill up.
- Candle refresh cadence: The bridge caches candle refresh timestamps and refreshes historical candles at bounded intervals.
- Request retries: The frontend retries only safe methods against transient HTTP status codes with exponential backoff.
- Database concurrency: SQLite uses WAL mode, foreign key enforcement, busy timeout, and full synchronous journaling for durability.

Recommendations:
- Monitor event bus dropped counts and WebSocket queue saturation.
- Tune candle refresh limits and analysis symbol/timeframe configurations based on available CPU and exchange rate limits.
- Keep frontend retry counts conservative to avoid amplifying load during backend degradation.
- Use health and system status endpoints to detect scanner, WebSocket, model, and paper trading readiness before enabling autonomous features.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common operational issues and their architectural context:

| Symptom | Likely Area | Diagnostic Action |
|---|---|---|
| Backend starts but no market data | Exchange WebSocket manager or scanner configuration | Check WebSocket manager status snapshot and enabled markets. |
| Frontend cannot connect | Loopback authentication, CORS, or token configuration | Verify bearer token, loopback binding, and allowed origins. |
| Realtime updates stop | SSE or WebSocket disconnect, rate limit, or slow consumer | Inspect frontend diagnostics and backend WebSocket stats. |
| Autonomous signals blocked | Model calibration, data freshness, or risk limits | Review autonomous decision records and confidence gate reasons. |
| Database errors on startup | SQLite integrity or file lock | Run integrity check and restore from backup if corrupted. |

Key endpoints and utilities:
- `/health`: Backend readiness and component health.
- `/api/system/status`: Detailed component status and metrics.
- `/api/events/stream`: SSE stream for browser clients.
- `/ws`: Authenticated WebSocket for desktop clients.
- `Database.integrity_check()`: SQLite integrity verification.
- `Database.write_diagnostics()`: Write success/failure and affected tables.

**Section sources**
- [src_tauri/backend/main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [database/connection.py:146-174](file://database/connection.py#L146-L174)
- [exchange/websocket_manager.py:150-186](file://exchange/websocket_manager.py#L150-L186)
- [core/orchestrator.py:328-432](file://core/orchestrator.py#L328-L432)

## Conclusion
BlackMarket AI implements a clear separation between the Tauri desktop shell, React frontend, FastAPI backend, and Python business logic. The orchestrator coordinates subsystems through a structured EventBus, ensuring resilient event processing, persistence, and recovery. Data flows from Binance exchange streams through market analysis and intelligence into simulated paper trading, then into the user interface via REST and realtime channels. Security is enforced through loopback binding, bearer tokens, CORS, and rate limiting. Monitoring and observability are built into the backend middleware, event bus, health monitor, and database diagnostics. Disaster recovery integrates with the orchestrator to protect positions, reconnect streams, and persist critical state.

**Updated** The comprehensive architecture diagrams provide detailed visibility into the current system state, including documented defects, deployment topology, data flows, and prioritized security concerns. Before production deployment, address the P0 release blockers including settings schema collisions, stale data handling, adaptive risk cap overwrites, and unsigned release artifacts. Validate the Windows installer on a clean machine, verify signing and provenance, confirm sustained exchange stream quality, and ensure backups and recovery procedures are tested.

For production readiness, validate the Windows installer on a clean machine, verify signing and provenance, confirm sustained exchange stream quality, and ensure backups and recovery procedures are tested.

[No sources needed since this section summarizes without analyzing specific files]