# Getting Started

<cite>
**Referenced Files in This Document**
- [README.md](file://README.md)
- [install_windows.ps1](file://install_windows.ps1)
- [install_unix.sh](file://install_unix.sh)
- [START_BLACKMARKET_DEV.bat](file://START_BLACKMARKET_DEV.bat)
- [START_BLACKMARKET.bat](file://START_BLACKMARKET.bat)
- [START_TERMINAL.bat](file://START_TERMINAL.bat)
- [run_windows.ps1](file://run_windows.ps1)
- [run_unix.sh](file://run_unix.sh)
- [blackmarket-desktop/vite.config.ts](file://blackmarket-desktop/vite.config.ts)
- [blackmarket-desktop/package.json](file://blackmarket-desktop/package.json)
- [blackmarket-desktop/src-tauri/tauri.conf.json](file://blackmarket-desktop/src-tauri/tauri.conf.json)
- [config.py](file://config.py)
- [src_tauri/backend/requirements.txt](file://src_tauri/backend/requirements.txt)
- [main.py](file://main.py)
- [terminal/dashboard.py](file://terminal/dashboard.py)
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
BlackMarket AI is a local-first cryptocurrency market analysis, strategy research, and paper-trading application. It uses public Binance data, technical analysis, simulated execution, risk controls, and local learning tools. The supported desktop product runs a Tauri shell with a supervised Python backend. Trading is simulated; the application does not submit real exchange orders.

You can use:
- The Windows desktop installer or development Tauri app for the primary graphical interface.
- A terminal dashboard for headless or console-based operation.
- A browser-only Vite preview for frontend development while the backend runs locally.

This guide covers installation, environment setup, first-run configuration, development workflows, quick starts, verification, and common troubleshooting.

**Section sources**
- [README.md:1-31](file://README.md#L1-L31)

## Project Structure
The repository separates the desktop UI, backend, engines, tests, scripts, and documentation:

- `blackmarket-desktop/` — React/TypeScript dashboard and Tauri desktop shell.
- `src_tauri/backend/` — FastAPI backend, orchestration bridge, API routes, and WebSocket manager.
- `core/`, `market/`, `exchange/`, `strategies/`, `paper_trading/`, `risk/`, `learning/` — Python engine components.
- `terminal/` — Textual-based terminal dashboard.
- `scripts/` — Build and release helpers.
- `tests/` — Backend, frontend-service, and subsystem regression tests.
- `docs/` — Product-specific technical and operating documentation.

```mermaid
graph TB
User["User"]
Desktop["Tauri Desktop App"]
Browser["Vite Frontend Preview"]
Backend["Python FastAPI Backend"]
Engine["Orchestrator & Engines"]
Database["SQLite Data Directory"]
Exchange["Public Binance Market Data"]
User --> Desktop
User --> Browser
Desktop --> Backend
Browser --> Backend
Backend --> Engine
Engine --> Database
Engine --> Exchange
```

**Diagram sources**
- [blackmarket-desktop/src-tauri/tauri.conf.json:6-10](file://blackmarket-desktop/src-tauri/tauri.conf.json#L6-L10)
- [blackmarket-desktop/vite.config.ts:88-111](file://blackmarket-desktop/vite.config.ts#L88-L111)
- [main.py:45-61](file://main.py#L45-L61)

**Section sources**
- [README.md:35-43](file://README.md#L35-L43)

## Core Components
- **Desktop shell**: Tauri configures the window, security policy, frontend build commands, and bundled resources.
- **Frontend**: Vite serves the React/TypeScript dashboard and proxies backend API and WebSocket traffic during development.
- **Backend**: Python FastAPI server managed by Tauri in development mode.
- **Engine**: Orchestrator initializes database access, event bus, scanner, simulator, intelligence, and lifecycle management.
- **Terminal dashboard**: Textual-based console UI that connects to the running orchestrator for live telemetry.

Key responsibilities:
- Environment loading and configuration validation occur at startup.
- SQLite persistence is created under the configured data directory.
- Paper trading simulation is enabled by default; real trading is disabled by default.
- Public Binance streams are used for market data; no exchange API keys are required for public data.

**Section sources**
- [blackmarket-desktop/src-tauri/tauri.conf.json:1-51](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L51)
- [blackmarket-desktop/vite.config.ts:13-28](file://blackmarket-desktop/vite.config.ts#L13-L28)
- [blackmarket-desktop/vite.config.ts:88-111](file://blackmarket-desktop/vite.config.ts#L88-L111)
- [main.py:15-23](file://main.py#L15-L23)
- [main.py:45-61](file://main.py#L45-L61)
- [terminal/dashboard.py:80-179](file://terminal/dashboard.py#L80-L179)

## Architecture Overview
The desktop and terminal modes share the same Python engine. The main entry point loads environment variables, validates configuration, initializes the database, creates the orchestrator, and starts background tasks. The terminal dashboard attaches to the orchestrator when launched with the terminal flag.

```mermaid
sequenceDiagram
participant CLI as "CLI / Launcher"
participant Main as "main.py"
participant Config as "config.py"
participant DB as "Database"
participant Orchestrator as "Orchestrator"
participant Terminal as "Terminal Dashboard"
CLI->>Main : Start application
Main->>Config : Load environment and settings
Main->>DB : Initialize connection and schema
Main->>Orchestrator : Create and initialize
Orchestrator-->>Main : Ready
alt Terminal mode
Main->>Terminal : Launch dashboard
Terminal->>Orchestrator : Read telemetry
else Desktop mode
Main->>Orchestrator : Run engine loop
end
```

**Diagram sources**
- [main.py:45-86](file://main.py#L45-L86)
- [config.py:1-11](file://config.py#L1-L11)
- [terminal/dashboard.py:185-193](file://terminal/dashboard.py#L185-L193)

**Section sources**
- [main.py:45-101](file://main.py#L45-L101)

## Detailed Component Analysis

### Installation on Windows
Use the provided PowerShell installer to set up Python, virtual environment, dependencies, directories, environment file, and database initialization.

Steps:
1. Open PowerShell in the repository root.
2. Run the Windows installer script.
3. Follow prompts to create a desktop shortcut if desired.
4. After installation, launch the desktop executable or use the launcher scripts.

What the installer does:
- Checks Python version (requires Python 3.10 or newer).
- Creates and activates a virtual environment named `venv`.
- Installs backend requirements from `src_tauri/backend/requirements.txt`.
- Creates required directories such as `data`, `models`, `logs`, `backups`, `historical`, and `cache`.
- Copies `.env.example` to `.env` if missing and explains Telegram setup.
- Initializes the SQLite database.
- Creates helper scripts for testing and launching.

Verification:
- Confirm `venv` exists.
- Confirm `.env` exists.
- Confirm `data/blackmarket.db` exists after first run.
- Launch the desktop app through the installed shortcut or launcher.

**Section sources**
- [install_windows.ps1:16-40](file://install_windows.ps1#L16-L40)
- [install_windows.ps1:42-66](file://install_windows.ps1#L42-L66)
- [install_windows.ps1:68-91](file://install_windows.ps1#L68-L91)
- [install_windows.ps1:109-147](file://install_windows.ps1#L109-L147)

### Installation on Unix Systems
Use the provided Bash installer to set up Python, virtual environment, dependencies, directories, environment file, and database initialization.

Steps:
1. Open a terminal in the repository root.
2. Make the installer executable if needed.
3. Run the Unix installer script.
4. Edit `.env` with your configuration.
5. Use the generated `run_unix.sh` or activate the virtual environment manually.

What the installer does:
- Detects `python3` or `python`.
- Validates Python version (requires Python 3.10 or newer).
- Creates and activates a virtual environment named `venv`.
- Installs backend requirements from `src_tauri/backend/requirements.txt`.
- Creates required directories.
- Copies `.env.example` to `.env` if missing and explains Telegram setup.
- Initializes the SQLite database.
- Generates `run_unix.sh` and `test_unix.sh`.

Verification:
- Confirm `venv/bin/activate` exists.
- Confirm `.env` exists.
- Confirm `data/blackmarket.db` exists after first run.
- Run `./run_unix.sh` to start the application.

**Section sources**
- [install_unix.sh:11-34](file://install_unix.sh#L11-L34)
- [install_unix.sh:36-52](file://install_unix.sh#L36-L52)
- [install_unix.sh:54-72](file://install_unix.sh#L54-L72)
- [install_unix.sh:74-106](file://install_unix.sh#L74-L106)

### Python Environment and Dependencies
The backend requires Python 3.10 or newer. The README recommends creating a virtual environment and installing dependencies from `src_tauri/backend/requirements.txt`. The backend requirements extend the project-wide requirements and add FastAPI, Starlette, Uvicorn, and HTTPX.

Recommended workflow:
1. Create a virtual environment.
2. Activate it.
3. Install backend requirements.
4. Optionally run backend tests excluding live tests.

Notes:
- The supported Python wheel contains backend modules and runtime dependencies but does not include a Python interpreter.
- Treat any installer as not self-contained until it passes a clean-machine test without Python in `PATH`.

**Section sources**
- [README.md:47-68](file://README.md#L47-L68)
- [src_tauri/backend/requirements.txt:1-6](file://src_tauri/backend/requirements.txt#L1-L6)

### Desktop Application Launch
There are two primary ways to launch the desktop experience:

- **Production-style desktop executable**: If built, launch the Tauri-produced executable.
- **Development Tauri app**: Use the development launcher, which installs locked dependencies, runs linting and tests, builds the frontend, and starts Tauri development mode.

Windows launcher behavior:
- `START_BLACKMARKET.bat` tries to find a built desktop executable.
- If none is found, it falls back to starting Tauri development mode.
- You can override the executable path with `BLACKMARKET_DESKTOP_EXE`.

Development launcher behavior:
- `START_BLACKMARKET_DEV.bat` checks for Node.js/npm.
- It installs dependencies using `npm ci`.
- It runs linting and tests.
- It builds the frontend.
- It starts Tauri development mode and exposes the frontend at `http://localhost:3000`.

Verification:
- Ensure Node.js and npm are available.
- Ensure `package-lock.json` exists.
- Ensure port 3000 is available for Vite.
- Ensure port 8765 is available for the local backend.

**Section sources**
- [START_BLACKMARKET.bat:8-37](file://START_BLACKMARKET.bat#L8-L37)
- [START_BLACKMARKET.bat:39-46](file://START_BLACKMARKET.bat#L39-L46)
- [START_BLACKMARKET_DEV.bat:14-70](file://START_BLACKMARKET_DEV.bat#L14-L70)

### Frontend Development with Vite
Vite serves the frontend at `http://localhost:3000` and proxies backend requests:
- `/api/backend` is proxied to the local backend origin.
- `/api/health` is proxied to the backend health endpoint.
- `/ws` is proxied as a WebSocket to the backend WebSocket origin.

Security considerations:
- The proxy adds a bearer token read from a platform-specific API token file.
- The token must be a 32-character hexadecimal string.
- The backend target must be a loopback HTTP origin with no path, query, credentials, or fragment.

Environment variable:
- `VITE_BACKEND_PROXY_TARGET` sets the backend target; default is `http://127.0.0.1:8765`.

Verification:
- Start the backend first.
- Start Vite or Tauri development mode.
- Open `http://localhost:3000`.
- Confirm API and WebSocket requests reach the backend.

**Section sources**
- [blackmarket-desktop/vite.config.ts:13-28](file://blackmarket-desktop/vite.config.ts#L13-L28)
- [blackmarket-desktop/vite.config.ts:33-60](file://blackmarket-desktop/vite.config.ts#L33-L60)
- [blackmarket-desktop/vite.config.ts:63-77](file://blackmarket-desktop/vite.config.ts#L63-L77)
- [blackmarket-desktop/vite.config.ts:88-111](file://blackmarket-desktop/vite.config.ts#L88-L111)

### Tauri Development Server
Tauri development mode:
- Runs the frontend development server.
- Builds the frontend before packaging.
- Uses a development configuration file.
- Binds the desktop window to the local frontend URL.

Package scripts:
- `npm run dev` starts Vite.
- `npm run build` compiles TypeScript and builds the frontend.
- `npm run tauri:dev` starts Tauri development mode.
- `npm run tauri:build` builds the NSIS installer on Windows.

Verification:
- Run `npm run lint`.
- Run `npm test`.
- Run `npm run build`.
- Run `npm run tauri:dev`.

**Section sources**
- [blackmarket-desktop/package.json:6-15](file://blackmarket-desktop/package.json#L6-L15)
- [blackmarket-desktop/src-tauri/tauri.conf.json:6-10](file://blackmarket-desktop/src-tauri/tauri.conf.json#L6-L10)

### Quick Start: Terminal Dashboard
The terminal dashboard provides a rich console interface for monitoring scanners, signals, positions, balances, P&L, strategies, learning, health, and logs.

Quick steps:
1. Install dependencies and initialize the database.
2. Start the terminal dashboard using the Windows batch file or Python directly.
3. Use keyboard shortcuts to switch views and control refresh.

Behavior:
- `START_TERMINAL.bat` selects an activated virtual environment if present.
- It runs `main.py --tui`.
- The dashboard connects to the orchestrator and displays live telemetry.

Verification:
- Confirm the terminal shows status, tabs, and log output.
- Confirm the orchestrator is connected.
- Confirm market snapshots and signals appear as data becomes available.

**Section sources**
- [START_TERMINAL.bat:5-11](file://START_TERMINAL.bat#L5-L11)
- [main.py:105-119](file://main.py#L105-L119)
- [terminal/dashboard.py:80-179](file://terminal/dashboard.py#L80-L179)

### Initial Configuration and Environment Variables
Configuration is loaded from environment variables with sensible defaults. Important areas include:
- Application name, environment, and log level.
- Market scanning and supported timeframes.
- Paper trading balances and mode flags.
- Risk limits and position caps.
- Learning and model training flags.
- Telegram notification settings.
- Database URL and paths.
- Scanner and websocket limits.

First-run configuration:
- Copy `.env.example` to `.env`.
- Set Telegram bot token and chat ID only if you want notifications.
- Adjust risk parameters, learning mode, and logging level as needed.
- Keep `REAL_TRADING_ENABLED` disabled unless you fully understand the risks.

Data directories:
- Default data directory is `data`.
- Subdirectories include `historical`, `cache`, `backups`, `models`, and `logs`.
- The database file is `data/blackmarket.db` by default.

**Section sources**
- [config.py:1-11](file://config.py#L1-L11)
- [config.py:40-97](file://config.py#L40-L97)
- [config.py:116-135](file://config.py#L116-L135)
- [install_windows.ps1:77-87](file://install_windows.ps1#L77-L87)
- [install_unix.sh:58-68](file://install_unix.sh#L58-L68)

### First-Run Troubleshooting
Common issues and resolutions:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| Python version error | Python below 3.10 | Install Python 3.10 or newer and ensure it is in PATH. |
| Virtual environment missing | Installer did not complete or wrong working directory | Re-run the appropriate installer script from the repository root. |
| Missing backend dependencies | Requirements not installed | Install `src_tauri/backend/requirements.txt`. |
| Node.js or npm missing | Desktop development prerequisites not installed | Install Node.js and npm, then restart the terminal. |
| Tauri development fails | Missing Tauri CLI or locked dependencies | Run `npm ci` in `blackmarket-desktop`. |
| Port 3000 unavailable | Another process uses the Vite port | Close the conflicting process or change the port. |
| Port 8765 returns HTTP 500 | Old backend instance still running | Quit the previous BlackMarket AI instance and retry. |
| Local API token invalid | Token file missing or malformed | Start the app with `START_BLACKMARKET_DEV.bat` so the token is created correctly. |
| No desktop executable found | Not built yet | Build the desktop or use the Tauri development fallback. |
| Telegram notifications not working | Missing or invalid `.env` values | Configure `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. |

**Section sources**
- [install_windows.ps1:16-40](file://install_windows.ps1#L16-L40)
- [install_unix.sh:11-34](file://install_unix.sh#L11-L34)
- [START_BLACKMARKET_DEV.bat:14-70](file://START_BLACKMARKET_DEV.bat#L14-L70)
- [blackmarket-desktop/vite.config.ts:47-58](file://blackmarket-desktop/vite.config.ts#L47-L58)
- [START_BLACKMARKET.bat:25-37](file://START_BLACKMARKET.bat#L25-L37)

### Production Installer vs Development Setup
| Aspect | Development Setup | Production Installer |
|---|---|---|
| Purpose | Local frontend and backend iteration | End-user distribution |
| Frontend source | Vite development server with HMR | Built frontend bundle |
| Backend | Supervised by Tauri in development mode | Bundled into the desktop application |
| Security policy | Development CSP override for HMR | Restrictive production CSP |
| Prerequisites | Python, Node.js/npm, Tauri toolchain | Installed desktop application |
| Verification | Lint, tests, build, Tauri dev | Clean-machine acceptance and artifact verification |
| Self-contained claim | Not self-contained until verified | Installer should be tested without Python in PATH |

Important notes:
- The README states the current branch is a Windows desktop beta candidate.
- The installer output location is under `blackmarket-desktop/src-tauri/target/release/bundle/nsis/`.
- The installer is not automatically self-contained; verify it works on a machine without Python in PATH.

**Section sources**
- [README.md:7-14](file://README.md#L7-L14)
- [README.md:47-62](file://README.md#L47-L62)
- [README.md:83-89](file://README.md#L83-L89)
- [blackmarket-desktop/src-tauri/tauri.conf.json:26-28](file://blackmarket-desktop/src-tauri/tauri.conf.json#L26-L28)

### Verification Steps
Use these checks to confirm proper installation and basic functionality:

1. **Python environment**
   - Confirm Python 3.10+ is available.
   - Confirm virtual environment exists.
   - Confirm backend dependencies are installed.

2. **Configuration**
   - Confirm `.env` exists.
   - Confirm required directories exist.
   - Confirm `data/blackmarket.db` exists after first run.

3. **Backend readiness**
   - Start the backend through Tauri development mode or the desktop executable.
   - Check that port 8765 responds to health requests.

4. **Frontend connectivity**
   - Open `http://localhost:3000`.
   - Confirm API proxy and WebSocket proxy work.
   - Confirm the dashboard renders without authentication errors.

5. **Terminal dashboard**
   - Run the terminal dashboard.
   - Confirm the orchestrator is connected.
   - Confirm telemetry updates over time.

6. **Tests**
   - Run backend tests excluding live tests.
   - Run frontend service tests.
   - Run linters and build checks.

**Section sources**
- [README.md:64-79](file://README.md#L64-L79)
- [blackmarket-desktop/vite.config.ts:88-111](file://blackmarket-desktop/vite.config.ts#L88-L111)
- [main.py:45-61](file://main.py#L45-L61)
- [terminal/dashboard.py:252-273](file://terminal/dashboard.py#L252-L273)

## Dependency Analysis
The desktop frontend depends on Vite, React, TypeScript, Tailwind, and Tauri CLI. The backend depends on FastAPI, Starlette, Uvicorn, and HTTPX, extending the project-wide requirements.

```mermaid
graph LR
Vite["Vite"]
React["React + TypeScript"]
TauriCLI["@tauri-apps/cli"]
FastAPI["FastAPI"]
Starlette["Starlette"]
Uvicorn["Uvicorn"]
HTTPX["HTTPX"]
ProjectRequirements["Project Requirements"]
Vite --> React
TauriCLI --> Vite
FastAPI --> Starlette
FastAPI --> Uvicorn
FastAPI --> HTTPX
ProjectRequirements --> FastAPI
```

**Diagram sources**
- [blackmarket-desktop/package.json:16-38](file://blackmarket-desktop/package.json#L16-L38)
- [src_tauri/backend/requirements.txt:1-6](file://src_tauri/backend/requirements.txt#L1-L6)

**Section sources**
- [blackmarket-desktop/package.json:1-39](file://blackmarket-desktop/package.json#L1-L39)
- [src_tauri/backend/requirements.txt:1-6](file://src_tauri/backend/requirements.txt#L1-L6)

## Performance Considerations
- Prefer the desktop installer for production use because it bundles the frontend and backend appropriately.
- Use the terminal dashboard for low-resource environments where a full GUI is unnecessary.
- Avoid exposing the backend directly to the internet; the desktop API binds to loopback by default and requires bearer authentication.
- Protect SQLite databases, model artifacts, and backups using OS-level encryption and access controls.
- Limit scanner concurrency, websocket connections, and stream sizes through environment variables if resource usage is high.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
This guide focuses on installation and startup issues covered by the scripts and configuration.

- **Missing build tools**: On Windows, Tauri builds require Rust/Cargo, MSVC host, Microsoft C++ Build Tools, Windows SDK, and WebView2.
- **Python version compatibility**: Both installers require Python 3.10 or newer.
- **Tauri prerequisites**: Node.js, npm, and Tauri CLI must be available for development.
- **Local API token**: Vite reads a saved local API token; start the app with the development launcher so the token is created.
- **Port conflicts**: Close older instances before restarting.
- **Telegram setup**: Configure bot token and chat ID in `.env`.

For deeper diagnostics, consult the project’s troubleshooting documentation and security policy.

**Section sources**
- [README.md:47-50](file://README.md#L47-L50)
- [README.md:91-95](file://README.md#L91-L95)
- [blackmarket-desktop/vite.config.ts:47-58](file://blackmarket-desktop/vite.config.ts#L47-L58)
- [install_windows.ps1:77-87](file://install_windows.ps1#L77-L87)
- [install_unix.sh:58-68](file://install_unix.sh#L58-L68)

## Conclusion
You now have the information needed to install BlackMarket AI on Windows and Unix systems, configure the environment, launch the desktop or terminal interface, and begin development with Vite and Tauri. Use the production installer for end users and the development scripts for contributors. Always verify Python, Node.js, Tauri prerequisites, environment variables, and basic connectivity before relying on the application for research or operational workflows.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Quick Command Reference

| Task | Windows | Unix |
|---|---|---|
| Install dependencies | `.\install_windows.ps1` | `bash install_unix.sh` |
| Run application | `.\run_windows.ps1` | `./run_unix.sh` |
| Run terminal dashboard | `START_TERMINAL.bat` | `source venv/bin/activate && python main.py --tui` |
| Start desktop development | `START_BLACKMARKET_DEV.bat` | `cd blackmarket-desktop && npm run tauri:dev` |
| Start desktop fallback | `START_BLACKMARKET.bat` | Use installed desktop shortcut or Tauri dev command |
| Run backend tests | `python -m pytest -q -m "not live"` | `python -m pytest -q -m "not live"` |
| Run frontend tests | `cd blackmarket-desktop && npm test` | `cd blackmarket-desktop && npm test` |

**Section sources**
- [README.md:51-79](file://README.md#L51-L79)
- [START_TERMINAL.bat:5-11](file://START_TERMINAL.bat#L5-L11)
- [run_windows.ps1:16-47](file://run_windows.ps1#L16-L47)
- [run_unix.sh:11-42](file://run_unix.sh#L11-L42)