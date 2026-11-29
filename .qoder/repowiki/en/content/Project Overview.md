# Project Overview

<cite>
**Referenced Files in This Document**   
- [README.md](file://README.md)
- [PROJECT_STATUS.md](file://docs/PROJECT_STATUS.md)
- [RELEASE_READINESS.md](file://docs/RELEASE_READINESS.md)
- [AUDIT_REPORT.txt](file://docs/AUDIT_REPORT.txt)
- [main.py](file://main.py)
- [tauri.conf.json](file://blackmarket-desktop/src-tauri/tauri.conf.json)
- [desktop README.md](file://blackmarket-desktop/README.md)
- [backend main.py](file://src_tauri/backend/main.py)
- [orchestrator.py](file://core/orchestrator.py)
- [symbol_registry.py](file://exchange/symbol_registry.py)
- [simulator.py](file://paper_trading/simulator.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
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
BlackMarket AI is a local-first cryptocurrency market analysis, strategy research, and paper-trading application. It combines public Binance Spot and USDⓈ-M Futures market data with technical analysis, strategy evaluation, simulated execution, risk controls, SQLite persistence, optional Telegram notifications, and local learning tools. Trading is simulated; the application does not submit real exchange orders.

The supported desktop product runs a Tauri shell with a supervised Python backend. The current audit state classifies the product as version 1.0.0, a Windows desktop beta candidate. Public release remains blocked by open release-readiness items such as clean-machine installer acceptance, source provenance, signing status disclosure, security review, and artifact verification.

Target audience:
- Quantitative researchers evaluating strategies and market regimes.
- Algorithmic traders researching signals, backtests, and paper-trading behavior.
- Developers building local trading systems, ML pipelines, and research tooling.

Key capabilities include:
- Symbol discovery and market scanning across Spot and Futures.
- Multi-timeframe candle history, technical indicators, market breadth, relative strength, volatility, and data-freshness reporting.
- Strategy signals, family evaluation, and Strategy Lab backtesting with persisted reports.
- Paper Spot and Futures accounts with simulated fees, spread, slippage, funding, leverage, liquidation, and order lifecycle controls.
- Runtime risk limits and adaptive risk assessment where evidence is available.
- Local learning pipeline with prediction outcomes, model registry, calibration, walk-forward validation, promotion gates, drift monitoring, and trade review.
- Disaster recovery through SQLite integrity checks, backups, restore, event persistence, and position recovery.
- Live diagnostics for subsystem health, persisted activity, bounded backend logs, frontend API/render traces, database-write summaries, and actionable error guidance.
- Textual terminal interface and Tauri desktop interface.

System requirements and platforms:
- Supported platform: Windows desktop.
- Desktop development requires Python 3.12 or newer, Node.js/npm, Tauri prerequisites, Rust/Cargo, MSVC host, Microsoft C++ Build Tools with MSVC, Windows SDK, and WebView2 on Windows.
- The packaged backend is intended to run without requiring a host Python interpreter after installation, but this must be verified against the exact accepted installer.
- The legacy Next.js web source is retained for reference only and is not part of the supported production build or deployment path.

Security and data notes:
- The desktop API binds to loopback by default and requires bearer authentication. Remote API mode is disabled by default.
- SQLite databases, model artifacts, and backup archives are not application-encrypted; protect them with OS-level encryption and access controls.
- Market data, signals, backtests, simulated fills, and model outputs are for research and educational use and do not constitute financial advice.

**Section sources**
- [README.md:1-31](file://README.md#L1-L31)
- [README.md:47-95](file://README.md#L47-L95)
- [README.md:119-122](file://README.md#L119-L122)
- [PROJECT_STATUS.md:1-24](file://docs/PROJECT_STATUS.md#L1-L24)
- [PROJECT_STATUS.md:77-84](file://docs/PROJECT_STATUS.md#L77-L84)
- [RELEASE_READINESS.md:10-14](file://docs/RELEASE_READINESS.md#L10-L14)
- [AUDIT_REPORT.txt:10-45](file://docs/AUDIT_REPORT.txt#L10-L45)

## Project Structure
At a high level, BlackMarket AI separates the user interface, desktop supervisor, local backend, engine modules, and supporting infrastructure:

- `blackmarket-desktop/` — React/TypeScript dashboard and Tauri desktop shell.
- `blackmarket-web/` — Legacy Next.js source retained for reference; no production build or deployment support.
- `src_tauri/backend/` — FastAPI backend, orchestration bridge, API routes, WebSocket manager, and assistant intelligence components.
- `core/`, `market/`, `exchange/`, `strategies/`, `paper_trading/`, `risk/`, `learning/`, `monitoring/`, `notifications/` — Python engine components for orchestration, market data, exchange clients, strategies, simulation, risk, learning, drift monitoring, and optional Telegram notifications.
- `database/` — SQLite connection, models, and repositories.
- `tests/` — Backend, frontend-service, and subsystem regression tests.
- `.github/workflows/` — Desktop release workflow and UI checks.
- `docs/` — Product-specific technical, operating, audit, and release documentation.

```mermaid
graph TB
User["User"]
Desktop["Tauri Desktop Shell<br/>React Dashboard"]
Supervisor["Rust Supervisor"]
Backend["FastAPI Backend<br/>Local Loopback API"]
Orchestrator["Orchestrator<br/>Service Coordinator"]
Exchange["Binance Public Data<br/>REST and Streams"]
Engine["Engine Modules<br/>Market, Strategies, Learning, Risk"]
Database["SQLite Database<br/>Persistence and Recovery"]
Diagnostics["Diagnostics and Logs"]
User --> Desktop
Desktop --> Supervisor
Supervisor --> Backend
Backend --> Orchestrator
Orchestrator --> Engine
Engine --> Exchange
Engine --> Database
Backend --> Diagnostics
Engine --> Diagnostics
```

**Diagram sources**
- [desktop README.md:5-11](file://blackmarket-desktop/README.md#L5-L11)
- [backend main.py:213-218](file://src_tauri/backend/main.py#L213-L218)
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)

**Section sources**
- [README.md:35-45](file://README.md#L35-L45)
- [desktop README.md:5-15](file://blackmarket-desktop/README.md#L5-L15)

## Core Components
This section summarizes the core runtime components that define BlackMarket AI’s purpose and behavior.

- Application entry point: initializes logging, validates configuration, starts the database, creates the orchestrator, runs the event bus, handles shutdown signals, and supports both headless and terminal modes.
- FastAPI backend: loads environment configuration, validates configuration, initializes the database, creates the orchestrator, registers API routers, manages authenticated SSE and WebSocket streams, enforces loopback binding and bearer authentication, and exposes health and system status endpoints.
- Orchestrator: coordinates market discovery, symbol registry, scanner, candle management, intelligence, simulator, risk engine, learning service, Telegram notifications, drift monitoring, health monitoring, and disaster recovery.
- Simulator: implements virtual Spot and Futures accounts, order lifecycle, fees, slippage, funding, leverage, liquidation, daily P&L, account equity breakdown, and multiple risk checks.
- Disaster recovery: provides database backups, integrity verification, restore, idempotent event processing, persistent queues, position recovery, and model checkpoint utilities.
- Symbol registry: tracks eligible instruments, eligibility, trading status, precision rules, and counts per market.

These components together implement the stated capabilities: symbol discovery, multi-timeframe analysis, strategy evaluation, paper trading simulation, machine learning pipeline, and disaster recovery.

**Section sources**
- [main.py:1-119](file://main.py#L1-L119)
- [backend main.py:121-218](file://src_tauri/backend/main.py#L121-L218)
- [backend main.py:311-370](file://src_tauri/backend/main.py#L311-L370)
- [backend main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [disaster_recovery.py:45-129](file://core/disaster_recovery.py#L45-L129)
- [symbol_registry.py:9-38](file://exchange/symbol_registry.py#L9-L38)

## Architecture Overview
BlackMarket AI uses a hybrid architecture:

- Tauri desktop shell hosts the React/TypeScript dashboard.
- A Rust supervisor launches and supervises the local Python backend.
- The FastAPI backend runs on loopback by default and authenticates requests.
- The orchestrator wires together market data, exchange clients, strategy engines, paper trading, risk controls, learning, and persistence.
- SQLite stores positions, trades, events, settings, and model metadata.
- Optional Telegram notifications provide operational alerts.
- Diagnostics expose bounded logs, health metrics, and actionable guidance.

```mermaid
sequenceDiagram
participant User as "User"
participant Desktop as "Tauri Desktop"
participant Backend as "FastAPI Backend"
participant Orchestrator as "Orchestrator"
participant Exchange as "Binance Public Data"
participant Simulator as "Paper Trading Simulator"
participant DB as "SQLite Database"
User->>Desktop : Open BlackMarket AI
Desktop->>Backend : Start supervised backend
Backend->>Backend : Validate configuration
Backend->>DB : Initialize and check integrity
Backend->>Orchestrator : Create and initialize
Orchestrator->>Exchange : Discover symbols and market universe
Orchestrator->>DB : Persist symbol registry
Orchestrator->>Simulator : Attach persistence callbacks
Orchestrator->>DB : Start disaster recovery
Backend-->>Desktop : Health and system status ready
Note over Desktop,Backend : Trading is simulated; no real exchange orders are submitted.
```

**Diagram sources**
- [desktop README.md:5-11](file://blackmarket-desktop/README.md#L5-L11)
- [backend main.py:121-189](file://src_tauri/backend/main.py#L121-L189)
- [orchestrator.py:257-326](file://core/orchestrator.py#L257-L326)
- [README.md:3-5](file://README.md#L3-L5)

## Detailed Component Analysis

### Purpose, Audit State, and Product Classification
BlackMarket AI is explicitly described as a local-first cryptocurrency market analysis, strategy research, and paper-trading application. It combines public Binance market data, technical analysis, strategy evaluation, simulated execution, risk controls, and local learning tools. The supported desktop product runs a Tauri shell with a supervised Python backend, and trading is simulated without real exchange orders.

Audit state summary:
- Version: 1.0.0.
- Classification: Windows desktop beta candidate; web production unsupported.
- Source identity: baseline commit recorded; working tree may contain uncommitted changes.
- Installer and CI acceptance: current-source NSIS installer was built locally, but clean-machine acceptance, signature verification, and production stream testing were not completed.
- Security: a non-placeholder Telegram token was present in example configuration during the audit and has been removed; it should be treated as compromised and revoked.
- Public release: blocked by open release-readiness items including accurate risk-assessment metrics, clean source provenance, signed artifact verification, and full desktop acceptance.

**Section sources**
- [README.md:3-14](file://README.md#L3-L14)
- [PROJECT_STATUS.md:1-24](file://docs/PROJECT_STATUS.md#L1-L24)
- [PROJECT_STATUS.md:57-75](file://docs/PROJECT_STATUS.md#L57-L75)
- [AUDIT_REPORT.txt:10-45](file://docs/AUDIT_REPORT.txt#L10-L45)
- [RELEASE_READINESS.md:10-14](file://docs/RELEASE_READINESS.md#L10-L14)

### Target Audience and Capabilities
The application targets quantitative researchers, algorithmic traders, and developers building trading systems. Its capability set includes:

- Public Binance Spot and USDⓈ-M Futures market data.
- Symbol discovery, market scanning, candle history, and multi-timeframe analysis.
- Technical indicators, market breadth, relative strength, volatility, and data-freshness reporting.
- Strategy signals and strategy-family evaluation.
- Strategy Lab backtesting and comparison with persisted reports.
- Paper Spot and Futures accounts with simulated fees, spread, slippage, funding, leverage, liquidation, and order lifecycle controls.
- Risk limits and runtime risk settings.
- Local learning, prediction outcomes, model registry, calibration, and promotion gates.
- Market regime analysis, evidence-linked research, strategy evolution, drift monitoring, trade review, saved workspaces, shareable analysis, and community strategy library.
- SQLite persistence, integrity checks, backup/restore, and model artifacts.
- Optional Telegram notifications and a deterministic market-intelligence assistant.
- Live desktop diagnostics for subsystem health, persisted activity, bounded backend logs, frontend API/render traces, database-write summaries, and actionable error guidance.
- Textual terminal interface and Tauri desktop interface.

Feature availability depends on configured runtime mode and the data available for the selected asset/timeframe. The application reports unavailable or insufficient data rather than treating it as a valid measurement.

**Section sources**
- [README.md:16-33](file://README.md#L16-L33)
- [PROJECT_STATUS.md:40-53](file://docs/PROJECT_STATUS.md#L40-L53)

### System Requirements and Supported Platforms
Supported platform: Windows desktop.

Development requirements:
- Python 3.12 or newer.
- Node.js/npm.
- Tauri platform prerequisites.
- On Windows: Rust/Cargo, MSVC host, Microsoft C++ Build Tools with MSVC, Windows SDK, and WebView2.

Installation/build notes:
- Create a Python virtual environment and install backend dependencies from the locked requirements file.
- Desktop frontend checks require npm ci, build, lint, test, and Tauri development mode.
- The supported Python wheel contains backend modules and their runtime dependencies but does not include a Python interpreter or replace the desktop installer.
- The desktop backend build is configured to create a PyInstaller bundle; treat any installer as not self-contained until it passes a clean-machine test with Python removed from PATH.

**Section sources**
- [README.md:47-63](file://README.md#L47-L63)
- [desktop README.md:17-31](file://blackmarket-desktop/README.md#L17-L31)
- [desktop README.md:35-45](file://blackmarket-desktop/README.md#L35-L45)

### Hybrid Architecture: Tauri, React, FastAPI, and Rust Native Components
The desktop package contains:
- A React/TypeScript dashboard under `blackmarket-desktop/src`.
- A Tauri desktop shell and Rust supervisor.
- A local FastAPI/Python market engine.
- A local authenticated API at `127.0.0.1:8765` by default.
- Paper trading only, with no real exchange order execution.

Tauri configuration defines the product name, version, window defaults, security policy, and NSIS bundling. The backend binds to loopback by default, rejects remote API access unless explicitly enabled, and enforces bearer authentication for REST and WebSocket connections.

```mermaid
flowchart TD
Start["Application Startup"] --> Tauri["Tauri Desktop Shell"]
Tauri --> Supervisor["Rust Supervisor"]
Supervisor --> Backend["FastAPI Backend"]
Backend --> Auth["Bearer Authentication<br/>Loopback Enforcement"]
Backend --> Routes["API Routers"]
Backend --> Events["SSE and WebSocket Streams"]
Backend --> Orchestrator["Orchestrator"]
Orchestrator --> Markets["Market Discovery and Scanner"]
Orchestrator --> Simulation["Paper Trading Simulator"]
Orchestrator --> Persistence["SQLite Persistence"]
Orchestrator --> Recovery["Disaster Recovery"]
```

**Diagram sources**
- [tauri.conf.json:1-51](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L51)
- [desktop README.md:5-11](file://blackmarket-desktop/README.md#L5-L11)
- [backend main.py:85-118](file://src_tauri/backend/main.py#L85-L118)
- [backend main.py:311-370](file://src_tauri/backend/main.py#L311-L370)
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)

**Section sources**
- [desktop README.md:5-15](file://blackmarket-desktop/README.md#L5-L15)
- [tauri.conf.json:1-51](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L51)
- [backend main.py:85-118](file://src_tauri/backend/main.py#L85-L118)

### Symbol Discovery and Multi-Timeframe Analysis
Symbol discovery loads eligible symbols from the database, discovers fresh market universes through Spot and Futures clients, persists the registry, and exposes lists and eligibility checks. The scanner integrates market clients, candle management, intelligence, and optional WebSocket streaming.

```mermaid
flowchart TD
Registry["Symbol Registry"] --> Load["Load Eligible Symbols"]
Load --> Discovery["Discover Spot and Futures Universe"]
Discovery --> Persist["Persist Registry"]
Persist --> Scanner["Scanner and Multi-Timeframe Analysis"]
Scanner --> Cache["Market Cache and Candle Manager"]
Scanner --> Intelligence["Strategy Signals and Regime Detection"]
```

**Diagram sources**
- [orchestrator.py:257-301](file://core/orchestrator.py#L257-L301)
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)

**Section sources**
- [orchestrator.py:257-301](file://core/orchestrator.py#L257-L301)
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)

### Strategy Evaluation and Paper Trading Simulation
The orchestrator evaluates proposed signals, applies confidence gates, checks risk limits, and executes simulated paper orders. The simulator validates new positions, calculates quantities and leverage, simulates fees and slippage, reserves capital or margin, persists orders and positions, publishes events, updates prices, checks stop-loss/take-profit, applies funding, and handles futures liquidation.

```mermaid
sequenceDiagram
participant Scanner as "Scanner"
participant Orchestrator as "Orchestrator"
participant Confidence as "Confidence Gate"
participant Risk as "Risk Manager"
participant Simulator as "Simulator"
participant DB as "SQLite"
Scanner->>Orchestrator : Signal proposed
Orchestrator->>Confidence : Evaluate model and data freshness
Confidence-->>Orchestrator : Allowed or blocked
Orchestrator->>Risk : Validate new position
Risk-->>Orchestrator : Approved or rejected
Orchestrator->>Simulator : Execute signal
Simulator->>DB : Persist order and position
Simulator-->>Orchestrator : Position ID or rejection
```

**Diagram sources**
- [orchestrator.py:460-647](file://core/orchestrator.py#L460-L647)
- [simulator.py:260-356](file://paper_trading/simulator.py#L260-L356)
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)

**Section sources**
- [orchestrator.py:460-733](file://core/orchestrator.py#L460-L733)
- [simulator.py:207-356](file://paper_trading/simulator.py#L207-L356)
- [simulator.py:358-621](file://paper_trading/simulator.py#L358-L621)

### Machine Learning Pipeline and Research Tools
The orchestrator integrates an intelligence core containing decision logic, feature engineering, strategy selection, and prediction. The learning pipeline includes dataset building, training, chronological/walk-forward validation, outcome labeling, performance analysis, model registry, calibration, promotion gates, drift monitoring, trade review, and strategy comparison.

```mermaid
flowchart TD
Features["Feature Engine"] --> Predictor["Predictor"]
Predictor --> Validation["Walkforward and Calibration"]
Validation --> Registry["Model Registry"]
Registry --> Promotion["Promotion and Rollback Gates"]
Promotion --> LiveInference["Live Inference and Confidence Gate"]
LiveInference --> Research["Research, Trade Review, Drift Monitoring"]
```

**Diagram sources**
- [orchestrator.py:69-99](file://core/orchestrator.py#L69-L99)
- [orchestrator.py:481-597](file://core/orchestrator.py#L481-L597)

**Section sources**
- [orchestrator.py:69-99](file://core/orchestrator.py#L69-L99)
- [orchestrator.py:481-597](file://core/orchestrator.py#L481-L597)

### Disaster Recovery and Data Safety
Disaster recovery covers automated backups, integrity verification, restore, idempotent event processing, persistent queues, position recovery, and model checkpoint utilities. Backups can be compressed, validated, pruned, and restored atomically, with optional runtime settings inclusion. Position recovery reconstructs open positions, pending orders, balances, and daily P&L from durable records.

```mermaid
flowchart TD
Backup["DatabaseBackupManager"] --> Verify["Integrity Verification"]
Verify --> Restore["Atomic Restore"]
Restore --> Reopen["Reopen Database"]
Recovery["PositionRecoveryManager"] --> Rebuild["Rebuild Positions and Balances"]
Rebuild --> DailyPnL["Reconstruct Daily P&L Baseline"]
Idempotency["IdempotentEventProcessor"] --> Queue["PersistentEventQueue"]
```

**Diagram sources**
- [disaster_recovery.py:45-129](file://core/disaster_recovery.py#L45-L129)
- [disaster_recovery.py:265-368](file://core/disaster_recovery.py#L265-L368)
- [disaster_recovery.py:378-503](file://core/disaster_recovery.py#L378-L503)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)

**Section sources**
- [disaster_recovery.py:45-129](file://core/disaster_recovery.py#L45-L129)
- [disaster_recovery.py:265-368](file://core/disaster_recovery.py#L265-L368)
- [disaster_recovery.py:378-503](file://core/disaster_recovery.py#L378-L503)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)

## Dependency Analysis
High-level component relationships:

- The FastAPI backend depends on configuration validation, database initialization, orchestrator creation, router registration, and WebSocket/SSE management.
- The orchestrator depends on exchange clients, market cache, scanner, intelligence, simulator, risk engine, learning service, Telegram client, drift monitor, health monitor, and disaster recovery.
- The simulator depends on fee, funding, liquidation, PnL, and risk calculators, plus the event bus and market cache.
- The symbol registry is used by discovery and scanner flows to track eligible instruments.

```mermaid
graph LR
Backend["FastAPI Backend"] --> Orchestrator["Orchestrator"]
Orchestrator --> ExchangeClients["Spot/Futures Clients"]
Orchestrator --> Scanner["Scanner"]
Orchestrator --> Intelligence["Intelligence Core"]
Orchestrator --> Simulator["Simulator"]
Orchestrator --> Risk["Adaptive Risk Engine"]
Orchestrator --> Learning["Learning Service"]
Orchestrator --> Recovery["Disaster Recovery"]
Simulator --> Calculators["Fee/Funding/Liquidation/PnL/Risk"]
Scanner --> Registry["Symbol Registry"]
```

**Diagram sources**
- [backend main.py:121-189](file://src_tauri/backend/main.py#L121-L189)
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [symbol_registry.py:9-38](file://exchange/symbol_registry.py#L9-L38)

**Section sources**
- [backend main.py:121-189](file://src_tauri/backend/main.py#L121-L189)
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [simulator.py:37-73](file://paper_trading/simulator.py#L37-L73)
- [symbol_registry.py:9-38](file://exchange/symbol_registry.py#L9-L38)

## Performance Considerations
- The backend uses process-local rate limiting for REST and WebSocket endpoints.
- Event streaming buffers dashboard events in a bounded queue and drops oldest events when necessary to avoid blocking the trading event bus.
- Diagnostics log meaningful workflow stages and operational boundaries without logging every private helper function, market tick, DOM mutation, SQL value, or API payload.
- High-frequency successful SQL mutations are summarized in time windows, while write failures are logged immediately.
- The frontend build emits a large main chunk warning; further bundle splitting could improve startup and load performance.
- Production exchange stream continuity and automatic self-healing are not fully verified; users should not assume live feed readiness solely from local API/WebSocket readiness.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common operational issues and guidance:

- Backend not reachable or unhealthy: verify the Tauri supervisor is running, the local API token is configured, and the health endpoint returns readiness fields.
- Authentication failures: ensure the bearer token matches the configured API token and that requests originate from loopback unless remote API mode is explicitly enabled.
- WebSocket authentication timeout: the WebSocket endpoint requires an initial authenticate message with the API token within a short timeout.
- Market data unavailable: scanner state, WebSocket state, and data freshness determine whether signals can be evaluated; insufficient candles or stale snapshots block autonomous decisions.
- Paper trading blocked: check whether paper trading is enabled, autonomous entries are paused, model evidence is unavailable, or risk limits reject the signal.
- Installer behavior: unsigned builds are not trusted by default; clean-machine acceptance, upgrade/data-retention, uninstall, and signature checks remain open for the current release candidate.
- Data safety: SQLite files, model artifacts, and backups are not application-encrypted; protect them using OS-level encryption and access controls.

**Section sources**
- [desktop README.md:13-33](file://blackmarket-desktop/README.md#L13-L33)
- [backend main.py:311-370](file://src_tauri/backend/main.py#L311-L370)
- [backend main.py:417-470](file://src_tauri/backend/main.py#L417-L470)
- [backend main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [README.md:91-95](file://README.md#L91-L95)
- [PROJECT_STATUS.md:57-75](file://docs/PROJECT_STATUS.md#L57-L75)

## Conclusion
BlackMarket AI is a comprehensive local-first research and paper-trading platform. It combines public Binance market data, technical analysis, strategy evaluation, simulated execution, risk controls, and local learning tools inside a Windows desktop application. The current classification is a Windows desktop beta candidate, and public release remains blocked by open audit and release-readiness items.

For users, the most important distinction is that trading is simulated. The application does not submit real exchange orders, and its results are for research and educational use. For operators, the priority is completing clean-machine installer acceptance, source provenance, signing status disclosure, security review, artifact verification, and full desktop acceptance before considering broader distribution.

[No sources needed since this section summarizes without analyzing specific files]