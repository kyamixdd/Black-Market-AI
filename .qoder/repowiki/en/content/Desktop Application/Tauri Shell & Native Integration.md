# Tauri Shell & Native Integration

<cite>
**Referenced Files in This Document**   
- [main.rs](file://blackmarket-desktop/src-tauri/src/main.rs)
- [lib.rs](file://blackmarket-desktop/src-tauri/src/lib.rs)
- [backend.rs](file://blackmarket-desktop/src-tauri/src/backend.rs)
- [Cargo.toml](file://blackmarket-desktop/src-tauri/Cargo.toml)
- [tauri.conf.json](file://blackmarket-desktop/src-tauri/tauri.conf.json)
- [tauri.dev.conf.json](file://blackmarket-desktop/src-tauri/tauri.dev.conf.json)
- [build.rs](file://blackmarket-desktop/src-tauri/build.rs)
- [default.json](file://blackmarket-desktop/src-tauri/capabilities/default.json)
- [main.py](file://src_tauri/backend/main.py)
- [backendClient.ts](file://blackmarket-desktop/src/services/backendClient.ts)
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
This document explains the Tauri shell and native integration layer for BlackMarket AI. It covers the Rust backend architecture, process management for the embedded Python FastAPI service, IPC between the frontend and backend, security model with Tauri capabilities, configuration structure, build system setup, and desktop-specific features such as window management, tray integration, logging, and platform optimizations. It also documents command definitions, event handling patterns, error propagation, and how the Rust supervisor manages the Python service lifecycle.

## Project Structure
The desktop application is split into three main layers:

- **Tauri Rust shell**: Entry point, app initialization, window/tray management, IPC commands, and backend supervision.
- **Python FastAPI backend**: Local API, WebSocket events, health checks, authentication, and business logic orchestration.
- **Frontend client**: TypeScript HTTP/WebSocket client that detects the desktop runtime and calls local endpoints or proxies.

```mermaid
graph TB
subgraph "Desktop App"
TauriMain["Rust entry<br/>main.rs"]
TauriLib["Tauri builder + IPC<br/>lib.rs"]
Supervisor["Backend supervisor<br/>backend.rs"]
Window["Window + Tray<br/>lib.rs"]
end
subgraph "Local Backend"
FastAPI["FastAPI server<br/>main.py"]
Health["Health + Auth + Routes<br/>main.py"]
end
subgraph "Frontend"
TSClient["TypeScript backend client<br/>backendClient.ts"]
end
TSClient --> |"HTTP / WS to 127.0.0.1:8765"| FastAPI
TSClient --> |"Tauri IPC commands"| TauriLib
TauriLib --> Supervisor
Supervisor --> |"Spawn + env vars"| FastAPI
Supervisor --> |"TCP health probe"| FastAPI
Supervisor --> |"Graceful shutdown"| FastAPI
Window --> |"Show/Hide/Quit"| TauriMain
```

**Diagram sources**
- [main.rs:1-7](file://blackmarket-desktop/src-tauri/src/main.rs#L1-L7)
- [lib.rs:28-110](file://blackmarket-desktop/src-tauri/src/lib.rs#L28-L110)
- [backend.rs:171-370](file://blackmarket-desktop/src-tauri/src/backend.rs#L171-L370)
- [main.py:213-218](file://src_tauri/backend/main.py#L213-L218)
- [backendClient.ts:188-204](file://blackmarket-desktop/src/services/backendClient.ts#L188-L204)

**Section sources**
- [main.rs:1-7](file://blackmarket-desktop/src-tauri/src/main.rs#L1-L7)
- [lib.rs:28-110](file://blackmarket-desktop/src-tauri/src/lib.rs#L28-L110)
- [backend.rs:171-370](file://blackmarket-desktop/src-tauri/src/backend.rs#L171-L370)
- [main.py:213-218](file://src_tauri/backend/main.py#L213-L218)
- [backendClient.ts:188-204](file://blackmarket-desktop/src/services/backendClient.ts#L188-L204)

## Core Components
- **Rust entry point**: Disables console window on Windows release and delegates to the library runner.
- **Tauri application builder**: Registers single-instance behavior, IPC handlers, window creation, tray menu, close-to-tray behavior, logging plugin in debug builds, and backend supervisor lifecycle.
- **Backend supervisor**: Finds project root and Python interpreter, probes port 8765, acquires a file lock, spawns the Python backend, streams logs, waits for readiness, exposes status/token/log tail via IPC, and performs graceful shutdown.
- **Python FastAPI adapter**: Initializes database, orchestrator, WebSocket manager, registers routes, enforces loopback-only access by default, authenticates requests using a per-launch token, exposes `/health`, SSE stream, WebSocket endpoint, and a protected shutdown endpoint.
- **Frontend client**: Detects desktop runtime, selects local backend URL, adds authorization headers, retries transient errors, and exposes metrics and diagnostics.

**Section sources**
- [main.rs:1-7](file://blackmarket-desktop/src-tauri/src/main.rs#L1-L7)
- [lib.rs:28-110](file://blackmarket-desktop/src-tauri/src/lib.rs#L28-L110)
- [backend.rs:68-156](file://blackmarket-desktop/src-tauri/src/backend.rs#L68-L156)
- [main.py:121-218](file://src_tauri/backend/main.py#L121-L218)
- [backendClient.ts:43-186](file://blackmarket-desktop/src/services/backendClient.ts#L43-L186)

## Architecture Overview
The desktop app runs a Rust Tauri shell that owns the UI window and a background supervisor process. The supervisor launches the Python FastAPI backend locally on `127.0.0.1:8765`. The frontend communicates directly with the backend over HTTP and WebSocket when running inside Tauri, while Tauri IPC commands are used to manage backend lifecycle and inspect logs.

```mermaid
sequenceDiagram
participant FE as "Frontend (TS)"
participant IPC as "Tauri IPC<br/>lib.rs"
participant SUP as "BackendSupervisor<br/>backend.rs"
participant PY as "FastAPI<br/>main.py"
FE->>IPC : "backend_startup_status()"
IPC->>SUP : "status()"
SUP-->>IPC : "StartupStatus"
IPC-->>FE : "Status JSON"
FE->>IPC : "backend_api_token()"
IPC->>SUP : "api_token()"
SUP-->>IPC : "Token or error"
IPC-->>FE : "Token"
FE->>IPC : "retry_backend_startup()"
IPC->>SUP : "retry()"
SUP->>SUP : "stop_owned_backend()"
SUP->>PY : "Graceful shutdown request"
SUP->>SUP : "spawn_startup()"
SUP->>PY : "Spawn Python process"
SUP->>PY : "Probe /health until ready"
SUP-->>IPC : "Ready status"
IPC-->>FE : "Updated status"
```

**Diagram sources**
- [lib.rs:8-26](file://blackmarket-desktop/src-tauri/src/lib.rs#L8-L26)
- [backend.rs:91-118](file://blackmarket-desktop/src-tauri/src/backend.rs#L91-L118)
- [backend.rs:683-755](file://blackmarket-desktop/src-tauri/src/backend.rs#L683-L755)
- [main.py:514-534](file://src_tauri/backend/main.py#L514-L534)

## Detailed Component Analysis

### Tauri Rust Shell and IPC
The Rust shell initializes the Tauri app, configures a single-instance policy, creates the main window, sets up a tray menu, handles window close-to-tray behavior, and starts the backend supervisor. It exposes four IPC commands:

- `backend_startup_status`: Returns current startup state, message, optional details, and log path.
- `backend_api_token`: Returns the per-launch API token if the backend is ready.
- `backend_log_tail`: Returns recent redacted backend log lines.
- `retry_backend_startup`: Stops any owned backend and restarts it.

```mermaid
classDiagram
class TauriApp {
+run()
+Builder()
+invoke_handler()
+setup()
}
class BackendSupervisor {
+start()
+retry()
+status()
+log_tail()
+api_token()
+shutdown()
-spawn_startup()
-start_backend()
-wait_for_owned_backend()
-stop_owned_backend()
}
TauriApp --> BackendSupervisor : "manages lifecycle"
```

**Diagram sources**
- [lib.rs:28-110](file://blackmarket-desktop/src-tauri/src/lib.rs#L28-L110)
- [backend.rs:68-156](file://blackmarket-desktop/src-tauri/src/backend.rs#L68-L156)

Key behaviors:
- Single instance restores and focuses the existing window instead of launching another.
- Closing the window hides it rather than exiting; tray menu provides Show and Quit actions.
- Debug builds enable structured logging through the Tauri log plugin.
- The supervisor is stored in Tauri state and shut down on app exit.

**Section sources**
- [lib.rs:28-110](file://blackmarket-desktop/src-tauri/src/lib.rs#L28-L110)

### Backend Supervisor and Process Management
The supervisor coordinates environment discovery, process locking, backend spawning, log rotation, readiness polling, and graceful shutdown.

```mermaid
flowchart TD
Start(["Start"]) --> CheckState["Check shutting_down / checking / starting"]
CheckState --> |Blocked| EndBlock["Return without action"]
CheckState --> FindRoot["Find project root"]
FindRoot --> LoadToken["Load or generate API token"]
LoadToken --> ProbePort["Probe TCP 127.0.0.1:8765 /health"]
ProbePort --> |Ready| Connected["Mark ready and return"]
ProbePort --> |Starting| WaitExisting["Wait for existing backend"]
ProbePort --> |Occupied| FailOccupied["Fail with occupied details"]
ProbePort --> |Unavailable| AcquireLock["Acquire exclusive file lock"]
AcquireLock --> |Locked| Launch["Find launcher and spawn process"]
AcquireLock --> |Not locked| WaitExisting
Launch --> StreamLogs["Stream stdout/stderr to rotated log"]
StreamLogs --> PollReady["Poll /health until ready"]
PollReady --> Ready["Set ready status"]
PollReady --> ChildExit["Child exited before ready"]
ChildExit --> FailExit["Fail with log tail"]
PollReady --> Timeout["Timeout reached"]
Timeout --> FailTimeout["Fail with timeout and log tail"]
```

**Diagram sources**
- [backend.rs:91-118](file://blackmarket-desktop/src-tauri/src/backend.rs#L91-L118)
- [backend.rs:171-370](file://blackmarket-desktop/src-tauri/src/backend.rs#L171-L370)
- [backend.rs:405-460](file://blackmarket-desktop/src-tauri/src/backend.rs#L405-L460)
- [backend.rs:462-516](file://blackmarket-desktop/src-tauri/src/backend.rs#L462-L516)
- [backend.rs:558-634](file://blackmarket-desktop/src-tauri/src/backend.rs#L558-L634)

Important implementation details:
- **Process discovery**: In packaged Windows releases, it prefers a bundled PyInstaller executable; otherwise it finds a Python interpreter from `BLACKMARKET_PYTHON`, virtual environments, or system PATH, requiring Python 3.10+.
- **Environment variables**: Sets host, port, shutdown token, API token, data/config directories, and dev mode flags.
- **Single-backend lock**: Uses an exclusive file lock under the app data directory to avoid multiple instances.
- **Log rotation**: Rotates `backend.log` with a configurable maximum size and backup count, redacting sensitive entries.
- **Readiness check**: Requires HTTP 200 with valid JSON indicating backend, database, and WebSocket readiness.
- **Graceful shutdown**: Sends a Bearer-authenticated HTTP request to `/_internal/shutdown`; falls back to process kill if needed.

**Section sources**
- [backend.rs:171-370](file://blackmarket-desktop/src-tauri/src/backend.rs#L171-L370)
- [backend.rs:405-460](file://blackmarket-desktop/src-tauri/src/backend.rs#L405-L460)
- [backend.rs:462-516](file://blackmarket-desktop/src-tauri/src/backend.rs#L462-L516)
- [backend.rs:558-634](file://blackmarket-desktop/src-tauri/src/backend.rs#L558-L634)
- [backend.rs:683-755](file://blackmarket-desktop/src-tauri/src/backend.rs#L683-L755)
- [backend.rs:829-917](file://blackmarket-desktop/src-tauri/src/backend.rs#L829-L917)
- [backend.rs:950-982](file://blackmarket-desktop/src-tauri/src/backend.rs#L950-L982)

### Python FastAPI Service Lifecycle
The Python adapter initializes core services, registers routers, protects endpoints, and exposes health and control endpoints.

Lifecycle phases:
1. **Configuration validation**: Loads `.env`, validates configuration, and exits early on failure.
2. **Database initialization**: Creates and verifies SQLite integrity.
3. **Orchestrator and bridge**: Starts the trading/orchestration engine and bridges it to the API.
4. **WebSocket manager and event bus**: Starts real-time event streaming and intelligence services.
5. **Server run**: Starts Uvicorn on the configured host/port.

Security and access controls:
- Loopback-only by default unless remote API mode is explicitly enabled.
- Per-launch Bearer token required for `/api/*` routes.
- Rate limiting for API and WebSocket connections.
- CORS restricted to Tauri origins and optionally configured allowed origins.

Control endpoints:
- `GET /health`: Reports backend, database, WebSocket, scanner, learning, paper trading, uptime, and version.
- `POST /_internal/shutdown`: Gracefully shuts down the server when called with the correct shutdown token.

```mermaid
sequenceDiagram
participant RUST as "Rust Supervisor"
participant API as "FastAPI /health"
participant SHUT as "FastAPI /_internal/shutdown"
RUST->>API : "GET /health"
API-->>RUST : "JSON with backend_ready, database_connected, websocket_connected"
Note over RUST,API : "Rust polls until all fields indicate readiness"
RUST->>SHUT : "POST /_internal/shutdown with Authorization : Bearer <token>"
SHUT-->>RUST : "200 shutting_down or error"
Note over RUST,SHUT : "Rust waits for child process exit after successful shutdown"
```

**Diagram sources**
- [main.py:481-511](file://src_tauri/backend/main.py#L481-L511)
- [main.py:514-534](file://src_tauri/backend/main.py#L514-L534)
- [backend.rs:728-755](file://blackmarket-desktop/src-tauri/src/backend.rs#L728-L755)

**Section sources**
- [main.py:121-218](file://src_tauri/backend/main.py#L121-L218)
- [main.py:265-347](file://src_tauri/backend/main.py#L265-L347)
- [main.py:373-478](file://src_tauri/backend/main.py#L373-L478)
- [main.py:481-534](file://src_tauri/backend/main.py#L481-L534)
- [main.py:568-592](file://src_tauri/backend/main.py#L568-L592)

### Frontend IPC and Local Backend Client
The frontend client abstracts HTTP requests, retries, timeouts, and diagnostics. It detects whether it runs inside Tauri and switches between direct local backend URLs and web proxy paths.

Key behaviors:
- Desktop runtime detection uses `__TAURI_INTERNALS__`.
- Base URL for REST and event streams points to `http://127.0.0.1:8765` in desktop mode.
- Authorization headers come from `localAuth`, including community owner metadata when available.
- Retries only safe GET/HEAD requests against 502/503/504 responses.
- Metrics track recent request counts, failures, average duration, and p95 latency.

```mermaid
flowchart TD
Init["Create client"] --> Detect["Detect desktop runtime"]
Detect --> |Desktop| UseLocal["Use http://127.0.0.1:8765"]
Detect --> |Web| UseProxy["Use /api/backend proxy"]
UseLocal --> Request["Perform fetch with auth headers"]
UseProxy --> Request
Request --> Success{"Response ok?"}
Success --> |Yes| Return["Return JSON payload"]
Success --> |No| Retryable{"Retryable status and safe method?"}
Retryable --> |Yes| Backoff["Backoff delay"]
Backoff --> Request
Retryable --> |No| Throw["Throw BackendRequestError"]
```

**Diagram sources**
- [backendClient.ts:43-186](file://blackmarket-desktop/src/services/backendClient.ts#L43-L186)
- [backendClient.ts:188-204](file://blackmarket-desktop/src/services/backendClient.ts#L188-L204)

**Section sources**
- [backendClient.ts:43-186](file://blackmarket-desktop/src/services/backendClient.ts#L43-L186)
- [backendClient.ts:188-242](file://blackmarket-desktop/src/services/backendClient.ts#L188-L242)

### Tauri Configuration, Security Model, and Capabilities
- **Application metadata**: Product name, version, identifier, and build/dev settings.
- **Window configuration**: Main window defaults, minimum size, resizable flag, and fullscreen disabled.
- **Content Security Policy**: Restricts default sources, allows IPC, local backend HTTP and WebSocket, asset domains, inline styles/fonts where necessary, and blocks objects and frame ancestors.
- **Bundle resources**: Copies the Python backend into the app bundle and configures NSIS installer options.
- **Capabilities**: Grants `core:default` permissions to the main window.
- **Development overrides**: Adds Vite development WebSocket origins to CSP.

```mermaid
graph LR
Conf["tauri.conf.json"] --> Build["frontendDist / devUrl / scripts"]
Conf --> App["windows + security.csp"]
Conf --> Bundle["bundle.resources + icons + nsis"]
Caps["capabilities/default.json"] --> Perm["permissions: core:default"]
```

**Diagram sources**
- [tauri.conf.json:1-51](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L51)
- [default.json:1-12](file://blackmarket-desktop/src-tauri/capabilities/default.json#L1-L12)
- [tauri.dev.conf.json:1-8](file://blackmarket-desktop/src-tauri/tauri.dev.conf.json#L1-L8)

**Section sources**
- [tauri.conf.json:1-51](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L51)
- [default.json:1-12](file://blackmarket-desktop/src-tauri/capabilities/default.json#L1-L12)
- [tauri.dev.conf.json:1-8](file://blackmarket-desktop/src-tauri/tauri.dev.conf.json#L1-L8)

### Build System Setup
- **Cargo manifest**: Defines crate type, dependencies, and Tauri plugins.
- **Build script**: Invokes `tauri_build::build()` to generate schemas and context.
- **Dependencies**: Includes Tauri core, logging plugin, single-instance plugin, serialization, filesystem utilities, UUID generation, and logging.

```mermaid
graph TB
Cargo["Cargo.toml"] --> Deps["tauri, tauri-plugin-log,<br/>tauri-plugin-single-instance,<br/>serde, fs2, uuid"]
Build["build.rs"] --> TauriBuild["tauri_build::build()"]
```

**Diagram sources**
- [Cargo.toml:1-29](file://blackmarket-desktop/src-tauri/Cargo.toml#L1-L29)
- [build.rs:1-4](file://blackmarket-desktop/src-tauri/build.rs#L1-L4)

**Section sources**
- [Cargo.toml:1-29](file://blackmarket-desktop/src-tauri/Cargo.toml#L1-L29)
- [build.rs:1-4](file://blackmarket-desktop/src-tauri/build.rs#L1-L4)

### Command Definitions and Error Propagation
IPC commands are defined in the Rust shell and expose backend lifecycle and diagnostics to the frontend. Errors propagate as typed results:

- `backend_startup_status`: Always returns a serialized status object.
- `backend_api_token`: Returns `Result<String, String>`; fails if backend is not ready or token is missing.
- `backend_log_tail`: Returns `Result<Vec<String>, String>`; fails if log cannot be read.
- `retry_backend_startup`: Triggers restart; errors during startup are surfaced through status updates and log tail.

```mermaid
sequenceDiagram
participant FE as "Frontend"
participant IPC as "Tauri IPC"
participant SUP as "BackendSupervisor"
FE->>IPC : "backend_api_token()"
IPC->>SUP : "api_token()"
alt Backend not ready
SUP-->>IPC : "Err('not ready')"
IPC-->>FE : "Error response"
else Token available
SUP-->>IPC : "Ok(token)"
IPC-->>FE : "Token"
end
```

**Diagram sources**
- [lib.rs:8-26](file://blackmarket-desktop/src-tauri/src/lib.rs#L8-L26)
- [backend.rs:120-137](file://blackmarket-desktop/src-tauri/src/backend.rs#L120-L137)

**Section sources**
- [lib.rs:8-26](file://blackmarket-desktop/src-tauri/src/lib.rs#L8-L26)
- [backend.rs:120-137](file://blackmarket-desktop/src-tauri/src/backend.rs#L120-L137)

### Desktop-Specific Features
- **Window management**: Creates main window, prevents close-to-exit, hides window on close, and supports show/focus via tray.
- **Tray integration**: Tooltip, menu items, double-click restore, and quit action.
- **Single instance**: Restores existing window and focuses it.
- **Logging**: Enables structured logging in debug builds; rotates backend logs with bounded backups and redacts sensitive content.
- **Platform optimizations**: Hides console window on Windows for spawned backend processes; uses Windows-specific process creation flags.

**Section sources**
- [lib.rs:47-92](file://blackmarket-desktop/src-tauri/src/lib.rs#L47-L92)
- [backend.rs:1052-1059](file://blackmarket-desktop/src-tauri/src/backend.rs#L1052-L1059)
- [backend.rs:992-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L992-L1050)

## Dependency Analysis
The Rust shell depends on Tauri core and plugins, while the Python backend depends on FastAPI, Uvicorn, and internal modules. The frontend client depends on browser APIs and Tauri internals for runtime detection.

```mermaid
graph TB
RustShell["Rust shell<br/>main.rs, lib.rs"] --> TauriCore["tauri crate"]
RustShell --> Plugins["tauri-plugin-log<br/>tauri-plugin-single-instance"]
RustShell --> Supervisor["backend.rs"]
Supervisor --> FS["fs2, std::process, std::net"]
Supervisor --> UUID["uuid"]
Supervisor --> Serde["serde_json"]
PythonBackend["FastAPI backend<br/>main.py"] --> FastAPI["fastapi + uvicorn"]
PythonBackend --> Internal["core, database, orchestrator,<br/>routes, websocket manager"]
Frontend["backendClient.ts"] --> Browser["fetch, AbortController"]
Frontend --> TauriInternals["__TAURI_INTERNALS__"]
```

**Diagram sources**
- [Cargo.toml:13-29](file://blackmarket-desktop/src-tauri/Cargo.toml#L13-L29)
- [backend.rs:1-15](file://blackmarket-desktop/src-tauri/src/backend.rs#L1-L15)
- [main.py:20-67](file://src_tauri/backend/main.py#L20-L67)
- [backendClient.ts:1-29](file://blackmarket-desktop/src/services/backendClient.ts#L1-L29)

**Section sources**
- [Cargo.toml:13-29](file://blackmarket-desktop/src-tauri/Cargo.toml#L13-L29)
- [backend.rs:1-15](file://blackmarket-desktop/src-tauri/src/backend.rs#L1-L15)
- [main.py:20-67](file://src_tauri/backend/main.py#L20-L67)
- [backendClient.ts:1-29](file://blackmarket-desktop/src/services/backendClient.ts#L1-L29)

## Performance Considerations
- **Startup timeout**: The supervisor waits up to 180 seconds for the backend to become ready; tune this based on expected initialization time.
- **Graceful shutdown timeout**: Up to 30 seconds for the backend to stop gracefully before forced termination.
- **Health probe intervals**: Polling sleeps every 500ms; adjust if backend startup is slower or faster.
- **Log rotation**: Limits backend log size and number of backups to prevent disk growth.
- **Frontend retries**: Only safe methods retry transient 5xx statuses; increase timeout or reduce concurrent refreshes if backend is slow.
- **Rate limiting**: Backend enforces per-client rate limits for API and WebSocket; monitor for throttling under heavy load.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- **Backend not found**: Ensure the project root contains `config.py` and `src_tauri/backend/main.py`, or that the packaged backend binary exists under the resource directory.
- **Port 8765 occupied**: Another service may be listening; stop the conflicting process or change the backend port configuration.
- **Backend started but not ready**: Check backend logs for database or WebSocket initialization failures; verify SQLite integrity and configuration.
- **Authentication failures**: Verify the per-launch API token is present and matches the request Authorization header; ensure CORS and origin policies allow the frontend.
- **Shutdown failures**: Confirm the shutdown token is valid and the backend’s `/health` indicates readiness; check network connectivity to loopback address.
- **Log tail empty or redacted**: Sensitive entries are redacted; review raw backend logs in the app data directory if permitted.

Operational references:
- Backend supervisor startup flow and error states.
- Health endpoint requirements and readiness fields.
- Graceful shutdown endpoint and token validation.
- Frontend error codes and diagnostic recording.

**Section sources**
- [backend.rs:171-370](file://blackmarket-desktop/src-tauri/src/backend.rs#L171-L370)
- [backend.rs:405-460](file://blackmarket-desktop/src-tauri/src/backend.rs#L405-L460)
- [backend.rs:776-827](file://blackmarket-desktop/src-tauri/src/backend.rs#L776-L827)
- [main.py:481-534](file://src_tauri/backend/main.py#L481-L534)
- [backendClient.ts:65-176](file://blackmarket-desktop/src/services/backendClient.ts#L65-L176)

## Conclusion
The Tauri shell provides a robust, secure, and user-friendly desktop wrapper around the BlackMarket AI Python backend. It manages process lifecycle, enforces security boundaries, exposes clear IPC commands, and integrates desktop features like window and tray management. The Python FastAPI backend implements strict local-only access, per-launch authentication, health monitoring, and graceful shutdown. Together, they form a cohesive system suitable for desktop deployment, with clear error propagation, observability, and operational controls.

[No sources needed since this section summarizes without analyzing specific files]