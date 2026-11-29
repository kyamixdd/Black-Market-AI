# Developer Guidelines

<cite>
**Referenced Files in This Document**
- [README.md](file://README.md)
- [SECURITY.md](file://SECURITY.md)
- [pyproject.toml](file://pyproject.toml)
- [.github/workflows/desktop-ui-checks.yml](file://.github/workflows/desktop-ui-checks.yml)
- [.github/workflows/desktop-release.yml](file://.github/workflows/desktop-release.yml)
- [blackmarket-desktop/package.json](file://blackmarket-desktop/package.json)
- [blackmarket-desktop/.oxlintrc.json](file://blackmarket-desktop/.oxlintrc.json)
- [blackmarket-desktop/src-tauri/Cargo.toml](file://blackmarket-desktop/src-tauri/Cargo.toml)
- [src_tauri/backend/requirements.txt](file://src_tauri/backend/requirements.txt)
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
This document provides developer guidelines for contributing to Black Market AI. It covers code standards, naming conventions, architectural principles, contribution workflow, debugging and performance analysis, feature extension practices, CI/CD quality gates, security requirements, and common development tasks. The project is a local-first Python/Rust/React desktop application that performs market research, strategy evaluation, and paper trading simulation without submitting real exchange orders.

The supported production target is the Tauri desktop application with a supervised FastAPI backend. The legacy Next.js web source is retained for reference only and is not a supported production target.

**Section sources**
- [README.md:1-45](file://README.md#L1-L45)
- [SECURITY.md:1-26](file://SECURITY.md#L1-L26)

## Project Structure
Black Market AI is organized by product layer and capability:

- `blackmarket-desktop/` — React/TypeScript dashboard and Tauri shell.
- `blackmarket-web/` — Legacy Next.js source; not supported for production builds or deployment.
- `src_tauri/backend/` — FastAPI backend, API routes, WebSocket manager, orchestration bridge, assistant tools, and runtime components.
- `core/`, `exchange/`, `market/`, `intelligence/`, `strategies/`, `paper_trading/`, `risk/`, `learning/`, `monitoring/`, `notifications/`, `database/`, `terminal/` — Python engine modules.
- `tests/` — Backend, frontend-service, and subsystem tests.
- `.github/workflows/` — CI checks, dependency audits, Windows installer smoke tests, and tagged release workflow.
- `docs/` — Product, architecture, audit, backup, troubleshooting, and release documentation.
- `scripts/` — Build, installer, version verification, and utility scripts.

```mermaid
graph TB
subgraph "Desktop"
UI["React Dashboard<br/>Vite + TypeScript"]
Tauri["Tauri Shell<br/>Rust"]
end
subgraph "Backend"
FastAPI["FastAPI Server<br/>Python"]
Engine["Market & Strategy Engine<br/>Python"]
DB["SQLite Persistence<br/>aiosqlite"]
end
subgraph "External"
Binance["Binance Public Data"]
Telegram["Telegram Notifications<br/>(Optional)"]
end
UI --> Tauri
Tauri --> FastAPI
FastAPI --> Engine
Engine --> DB
Engine --> Binance
Engine --> Telegram
```

**Diagram sources**
- [README.md:35-43](file://README.md#L35-L43)
- [SECURITY.md:28-39](file://SECURITY.md#L28-L39)

**Section sources**
- [README.md:35-45](file://README.md#L35-L45)

## Core Components
The system is composed of layered components with clear responsibilities:

| Layer | Responsibility | Key Implementation Areas |
|---|---|---|
| Desktop UI | Charts, panels, dashboards, diagnostics, and user interactions | `blackmarket-desktop/src/components`, `blackmarket-desktop/src/screens`, `blackmarket-desktop/src/services` |
| Tauri Shell | App lifecycle, single-instance control, logging, and backend supervision | `blackmarket-desktop/src-tauri` Rust crate |
| Backend API | REST endpoints, request validation, authentication, and WebSocket broadcasting | `src_tauri/backend/api/routes`, `src_tauri/backend/api/websocket` |
| Orchestration Bridge | Coordinates engine, learning, assistant, and persistence flows | `src_tauri/backend/bridge/orchestrator_bridge.py` |
| Market Engine | Symbol discovery, candle management, regime detection, analytics, and scanning | `market/`, `exchange/`, `strategies/` |
| Learning & Intelligence | Model training, validation, promotion, confidence gating, and decision support | `learning/`, `intelligence/` |
| Paper Trading | Simulated execution, fees, funding, liquidation, risk limits, and PnL | `paper_trading/`, `risk/` |
| Persistence | SQLite models, repositories, integrity checks, backups, and daily equity state | `database/`, `core/daily_equity_state.py`, `core/disaster_recovery.py` |
| Observability | Health monitoring, drift monitoring, activity logs, and diagnostics | `core/health_monitor.py`, `monitoring/drift_monitor.py`, `src_tauri/backend/api/routes/diagnostics.py` |

Development and packaging rules:

- Python runtime requirement is 3.12 or newer.
- The wheel contains backend modules and dependencies but does not include a Python interpreter.
- The desktop installer bundles the backend; treat installers as non-self-contained until verified on a clean machine.
- Tests should exclude live exchange calls unless explicitly required.

**Section sources**
- [README.md:47-68](file://README.md#L47-L68)
- [pyproject.toml:5-33](file://pyproject.toml#L5-L33)

## Architecture Overview
The hybrid architecture separates concerns across three technology stacks:

- React/TypeScript dashboard for visualization and user interaction.
- Rust/Tauri shell for native app behavior and process supervision.
- Python/FastAPI backend for business logic, data processing, and persistence.

```mermaid
sequenceDiagram
participant User as "User"
participant UI as "React Dashboard"
participant Tauri as "Tauri Shell"
participant API as "FastAPI Backend"
participant Engine as "Engine Modules"
participant Store as "SQLite Database"
User->>UI : Open dashboard and select market view
UI->>Tauri : Request market data through Tauri API
Tauri->>API : Forward authenticated HTTP/WebSocket request
API->>Engine : Execute market analysis or strategy evaluation
Engine->>Store : Read/write persisted state
Store-->>Engine : Return results
Engine-->>API : Return structured response
API-->>Tauri : JSON payload or event stream
Tauri-->>UI : Render charts, panels, and diagnostics
```

**Diagram sources**
- [README.md:35-43](file://README.md#L35-L43)
- [SECURITY.md:28-39](file://SECURITY.md#L28-L39)

## Detailed Component Analysis

### Code Standards and Naming Conventions

#### Python Backend
- Use Python 3.12+ and follow standard module layout under `src_tauri/backend`.
- Prefer Pydantic models for request/response validation where applicable.
- Keep FastAPI route handlers small and delegate business logic to engine modules.
- Use async I/O for network-bound operations such as market data and external services.
- Name modules using lowercase with underscores; classes use PascalCase; constants use UPPER_SNAKE_CASE.
- Avoid global mutable state; prefer dependency injection or service objects.
- Log actionable context without secrets; keep log sizes bounded.

#### Rust/Tauri Shell
- Follow Rust idiomatic style and enable `rustfmt` in CI.
- Keep Tauri plugins minimal and focused on app lifecycle, logging, and IPC boundaries.
- Do not embed secrets in the Rust crate; read configuration from secure runtime sources.

#### React/TypeScript Frontend
- Use TypeScript with strict mode enabled through the Vite build pipeline.
- Organize components by feature: `components/charts`, `components/panels`, `components/ui`, `screens`, `services`, `stores`.
- Use Tailwind CSS and design tokens consistently.
- Lint with Oxlint and enforce React hooks rules.
- Keep service-layer logic separate from UI components.

**Section sources**
- [pyproject.toml:35-51](file://pyproject.toml#L35-L51)
- [blackmarket-desktop/package.json:6-14](file://blackmarket-desktop/package.json#L6-L14)
- [blackmarket-desktop/.oxlintrc.json:1-9](file://blackmarket-desktop/.oxlintrc.json#L1-L9)
- [blackmarket-desktop/src-tauri/Cargo.toml:1-29](file://blackmarket-desktop/src-tauri/Cargo.toml#L1-L29)

### Contribution Workflow

#### Branching Strategy
- Feature work should be developed on a dedicated branch derived from the active beta branch.
- The repository’s CI targets `black-market-ai-beta`, `Black-Market-AI-Beta-1.0.1`, and `main`.
- Release artifacts are produced from tagged commits starting with `v`.

#### Pull Request Requirements
- All changes must pass CI jobs for Python backend regression tests, desktop TypeScript build/lint/tests, responsive browser smoke tests, Rust/Tauri compile checks, and dependency vulnerability audits.
- Changes affecting the Windows installer must also pass the bundled backend and NSIS installer smoke test.
- Version metadata must remain consistent across Python package metadata, Tauri configuration, and release tags.

#### Code Review Requirements
- Reviews should verify correctness, security posture, backward compatibility, observability, and test coverage.
- Security-sensitive changes require explicit review against the threat model and security checklist.
- Performance-sensitive changes should include profiling evidence or regression tests where feasible.

```mermaid
flowchart TD
Start["Developer creates feature branch"] --> PR["Open pull request"]
PR --> CIBackend["Run Python backend tests"]
PR --> CIDesktop["Build, lint, and test desktop UI"]
PR --> CIRust["Compile Rust/Tauri"]
PR --> CISecurity["Audit Python and npm dependencies"]
CIBackend --> Gate{"All checks pass?"}
CIDesktop --> Gate
CIRust --> Gate
CISecurity --> Gate
Gate --> |No| Fix["Fix failures and update PR"]
Fix --> PR
Gate --> |Yes| Review["Code review and security check"]
Review --> Merge["Merge to target branch"]
Merge --> Tag["Create version tag for release"]
Tag --> Release["Build and publish Windows installer"]
```

**Diagram sources**
- [.github/workflows/desktop-ui-checks.yml:3-21](file://.github/workflows/desktop-ui-checks.yml#L3-L21)
- [.github/workflows/desktop-release.yml:1-10](file://.github/workflows/desktop-release.yml#L1-L10)

**Section sources**
- [.github/workflows/desktop-ui-checks.yml:3-21](file://.github/workflows/desktop-ui-checks.yml#L3-L21)
- [.github/workflows/desktop-release.yml:1-10](file://.github/workflows/desktop-release.yml#L1-L10)

### Adding New Features
Follow these steps when adding features:

1. Identify the responsible layer: UI component, backend route, engine module, persistence model, or Tauri integration.
2. Define input/output contracts using typed models and documented schemas.
3. Add unit or integration tests covering normal paths, edge cases, and error conditions.
4. Add observability: health status, metrics, structured logs, or diagnostics where appropriate.
5. Update configuration or settings if the feature introduces new options.
6. Ensure backward compatibility by avoiding breaking schema changes unless explicitly versioned.
7. Run local tests and CI checks before opening a pull request.

Example patterns:

- New backend endpoint: add a route file under `src_tauri/backend/api/routes`, validate requests, call engine logic, and return typed responses.
- New market analysis: extend `market/` or `intelligence/` modules and expose results through existing APIs.
- New dashboard panel: create a React component under `blackmarket-desktop/src/components/panels`, connect it to the store or API service, and add tests.

**Section sources**
- [README.md:35-43](file://README.md#L35-L43)
- [pyproject.toml:43-51](file://pyproject.toml#L43-L51)

### Extending Existing Components
When extending components:

- Prefer composition over inheritance for strategies and analyzers.
- Keep engine modules stateless where possible; pass configuration explicitly.
- Use repositories and models for database access rather than ad hoc queries.
- Wrap third-party integrations behind interfaces to simplify testing.
- Preserve existing API contracts; introduce new versions or fields only when necessary.

**Section sources**
- [pyproject.toml:43-51](file://pyproject.toml#L43-L51)

### Maintaining Backward Compatibility
- Treat API payloads, WebSocket messages, and persisted models as public contracts.
- Validate incoming data defensively and reject unknown or malformed fields.
- Deprecate old fields gradually with migration helpers.
- Test both old and new client behaviors during transition periods.
- Record breaking changes in release notes and coordinate with desktop and web consumers.

**Section sources**
- [SECURITY.md:55-63](file://SECURITY.md#L55-L63)

## Dependency Analysis

### Python Dependencies
- Runtime dependencies include FastAPI, Starlette, Uvicorn, aiohttp, websockets, Pydantic, SQLAlchemy, aiosqlite, NumPy, pandas, SciPy, scikit-learn, XGBoost, River, joblib, technical analysis libraries, Rich, and Textual.
- Development dependencies include pytest and pytest-asyncio.
- The backend requirements file pins FastAPI, Starlette, Uvicorn, and httpx for the packaged backend.

```mermaid
graph LR
App["BlackMarket AI"] --> FastAPI["FastAPI"]
App --> WebSockets["websockets"]
App --> AIOHTTP["aiohttp"]
App --> Pydantic["Pydantic"]
App --> SQLALchemy["SQLAlchemy"]
App --> AioSQLite["aiosqlite"]
App --> ML["NumPy / pandas / SciPy / scikit-learn / XGBoost / River"]
App --> CLI["Rich / Textual"]
```

**Diagram sources**
- [pyproject.toml:10-30](file://pyproject.toml#L10-L30)
- [src_tauri/backend/requirements.txt:1-6](file://src_tauri/backend/requirements.txt#L1-L6)

**Section sources**
- [pyproject.toml:10-33](file://pyproject.toml#L10-L33)
- [src_tauri/backend/requirements.txt:1-6](file://src_tauri/backend/requirements.txt#L1-L6)

### Frontend and Rust Dependencies
- The desktop uses React, TypeScript, Vite, Tailwind CSS, Oxlint, Zustand, TanStack Query, Axios, lightweight-charts, and Lucide icons.
- The Tauri shell uses Rust stable toolchain, Tauri 2.x, logging, single-instance plugin, serde, UUID, and filesystem utilities.

```mermaid
graph LR
Dashboard["React Dashboard"] --> Vite["Vite"]
Dashboard --> TypeScript["TypeScript"]
Dashboard --> Tailwind["Tailwind CSS"]
Dashboard --> Oxlint["Oxlint"]
Dashboard --> State["Zustand / TanStack Query"]
TauriShell["Tauri Shell"] --> Rust["Rust Stable"]
TauriShell --> TauriLib["Tauri 2.x"]
TauriShell --> Plugins["Logging / Single Instance"]
```

**Diagram sources**
- [blackmarket-desktop/package.json:16-38](file://blackmarket-desktop/package.json#L16-L38)
- [blackmarket-desktop/src-tauri/Cargo.toml:1-29](file://blackmarket-desktop/src-tauri/Cargo.toml#L1-L29)

**Section sources**
- [blackmarket-desktop/package.json:1-39](file://blackmarket-desktop/package.json#L1-L39)
- [blackmarket-desktop/src-tauri/Cargo.toml:1-29](file://blackmarket-desktop/src-tauri/Cargo.toml#L1-L29)

## Performance Considerations

### Profiling and Diagnostics
- Use backend health endpoints and diagnostics routes to inspect subsystem readiness, database connectivity, and WebSocket status.
- Monitor logs for startup errors, connection failures, and resource exhaustion.
- For Python-heavy computations, profile CPU and memory usage locally before committing performance-critical changes.
- For Rust/Tauri, use `cargo bench` and profiling tools available in your environment to identify hot paths.
- For React UI, measure render performance and bundle size through Vite build output and browser developer tools.

### Optimization Guidelines
- Avoid blocking synchronous I/O in FastAPI handlers.
- Cache expensive market calculations where safe and bounded.
- Limit log verbosity in production and rotate logs appropriately.
- Keep WebSocket message payloads small and structured.
- Avoid unnecessary re-renders in React components by memoizing derived data.
- Pin dependencies and lockfiles to reduce rebuild variance and supply-chain risk.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Issues
- Backend does not become healthy: verify loopback binding, bearer token configuration, and port availability.
- Installer fails to start: confirm Windows prerequisites, WebView2, and bundled backend startup.
- Reinstall removes user data: ensure user data directory preservation is configured correctly.
- Uninstall leaves backend processes: verify cleanup logic and process termination.
- Remote API exposure: confirm remote mode is disabled unless explicitly secured with TLS and origin controls.

### Debugging Steps
1. Check the desktop health endpoint and backend logs.
2. Reproduce the issue with minimal configuration and isolated data.
3. Capture relevant logs, version information, and commit hash.
4. Run the failing CI job locally if possible.
5. Isolate whether the failure is in Python backend, Rust/Tauri shell, or React frontend.
6. Apply targeted fix and add a regression test.

**Section sources**
- [SECURITY.md:28-53](file://SECURITY.md#L28-L53)
- [.github/workflows/desktop-release.yml:54-87](file://.github/workflows/desktop-release.yml#L54-L87)
- [.github/workflows/desktop-ui-checks.yml:208-262](file://.github/workflows/desktop-ui-checks.yml#L208-L262)

## Conclusion
Contributing to Black Market AI requires disciplined separation of concerns across Python, Rust, and React layers, strong attention to security and data protection, and rigorous CI-driven quality gates. Developers should follow the established branching and pull request workflow, maintain backward compatibility, document new features, and validate performance and security implications before merging. Releases should be built from known commits, tested on clean machines, and accompanied by provenance artifacts and release notes.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### CI/CD Pipeline Summary

| Job | Purpose | Platforms | Key Checks |
|---|---|---|---|
| Python backend | Regression tests and wheel verification | Ubuntu | Install dependencies, build wheel, compile packages, run tests excluding live exchanges |
| Desktop | TypeScript build, lint, and service tests | Ubuntu | Install locked dependencies, build, lint, test |
| Responsive browser | Layout smoke tests | Ubuntu | Build production frontend, run Playwright-based responsive checks |
| Rust/Tauri | Compile checks | Ubuntu | Install Tauri dependencies, compile Rust/Tauri |
| Dependency audit | Vulnerability scanning | Ubuntu | Audit Python and npm dependencies |
| Windows installer smoke | End-to-end installer validation | Windows | Build installer, silent install, health check, uninstall, user-data preservation |
| Tagged release | Draft release creation | Windows | Verify tag/version, build installer, generate manifest, upload artifacts |

**Section sources**
- [.github/workflows/desktop-ui-checks.yml:22-181](file://.github/workflows/desktop-ui-checks.yml#L22-L181)
- [.github/workflows/desktop-ui-checks.yml:182-279](file://.github/workflows/desktop-ui-checks.yml#L182-L279)
- [.github/workflows/desktop-release.yml:11-114](file://.github/workflows/desktop-release.yml#L11-L114)

### Security Checklist for Contributors
- No real exchange order endpoints or private trading credentials.
- No secrets committed; rotate any exposed secret immediately.
- Local API is loopback-only by default and rejects unauthenticated requests.
- Remote API mode is off unless explicitly required and secured.
- Origin checks and proxy throttling are validated by tests.
- Dependency and secret scans are reviewed.
- Database integrity, backup creation, and restore are tested.
- Windows installer starts, shuts down, preserves user data, and uninstalls cleanly.
- Artifact version, hash, release notes, signing status, and upgrade/uninstall behavior are verified.

**Section sources**
- [SECURITY.md:101-113](file://SECURITY.md#L101-L113)