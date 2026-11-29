# Deployment & Operations

<cite>
**Referenced Files in This Document**
- [README.md](file://README.md)
- [SECURITY.md](file://SECURITY.md)
- [docs/RELEASING_AND_HOSTING.md](file://docs/RELEASING_AND_HOSTING.md)
- [docs/TROUBLESHOOTING.md](file://docs/TROUBLESHOOTING.md)
- [docs/BACKUP_GUIDE.md](file://docs/BACKUP_GUIDE.md)
- [BUILD_WINDOWS_INSTALLER.bat](file://BUILD_WINDOWS_INSTALLER.bat)
- [scripts/build_windows_installer.ps1](file://scripts/build_windows_installer.ps1)
- [scripts/build_windows_backend.ps1](file://scripts/build_windows_backend.ps1)
- [scripts/write_release_manifest.ps1](file://scripts/write_release_manifest.ps1)
- [.github/workflows/desktop-release.yml](file://.github/workflows/desktop-release.yml)
- [blackmarket-desktop/src-tauri/tauri.conf.json](file://blackmarket-desktop/src-tauri/tauri.conf.json)
- [blackmarket-desktop/package.json](file://blackmarket-desktop/package.json)
- [config.py](file://config.py)
- [src_tauri/backend/main.py](file://src_tauri/backend/main.py)
- [START_BLACKMARKET.bat](file://START_BLACKMARKET.bat)
- [STOP_BLACKMARKET.bat](file://STOP_BLACKMARKET.bat)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure and Supported Targets](#project-structure-and-supported-targets)
3. [System Requirements](#system-requirements)
4. [Build Process for Windows Installer](#build-process-for-windows-installer)
5. [Dependency Bundling and Release Artifacts](#dependency-bundling-and-release-artifacts)
6. [Production Deployment Considerations](#production-deployment-considerations)
7. [Environment Setup for End-User Installations](#environment-setup-for-end-user-installations)
8. [Operational Procedures](#operational-procedures)
9. [Monitoring, Logging, and Diagnostics](#monitoring-logging-and-diagnostics)
10. [Security Hardening and Network Security](#security-hardening-and-network-security)
11. [Troubleshooting Guide](#troubleshooting-guide)
12. [Maintenance, Updates, Rollbacks, and Recovery](#maintenance-updates-rollbacks-and-recovery)
13. [Incident Response Runbooks](#incident-response-runbooks)
14. [Performance Optimization](#performance-optimization)
15. [Conclusion](#conclusion)

## Introduction
BlackMarket AI is a local-first cryptocurrency market analysis, strategy research, and paper-trading application. The supported production target is the Tauri desktop application with a supervised Python backend. It uses public Binance market data and simulates execution; it does not submit real exchange orders.

The operational model is:
- A Windows desktop installer packages the frontend, Tauri shell, and a frozen Python backend.
- The desktop process starts and supervises the local FastAPI backend.
- The backend binds to loopback by default, requires bearer authentication, and exposes health, diagnostics, backup, market, learning, risk, and paper-trading endpoints.
- Data is persisted locally using SQLite, with optional Telegram notifications and an optional OpenAI-compatible assistant provider.

This document focuses on building the Windows installer, bundling dependencies, generating release artifacts, deploying and operating the desktop application, monitoring runtime health, securing the local API, and handling incidents and recovery.

**Section sources**
- [README.md:1-46](file://README.md#L1-L46)
- [README.md:91-117](file://README.md#L91-L117)
- [SECURITY.md:6-10](file://SECURITY.md#L6-L10)

## Project Structure and Supported Targets
The repository contains multiple components, but only the Tauri desktop path is supported for production:
- `blackmarket-desktop/` — React/TypeScript dashboard and Tauri shell.
- `src_tauri/backend/` — FastAPI backend, orchestration bridge, API routes, and WebSocket manager.
- `core/`, `market/`, `exchange/`, `strategies/`, `paper_trading/`, `risk/`, `learning/` — Python engine modules.
- `.github/workflows/` — CI workflows including the Windows desktop release job.
- `scripts/` — Build, packaging, and release metadata scripts.
- `docs/` — Operational, security, backup, troubleshooting, and release documentation.

```mermaid
graph TB
User["End User"]
Desktop["Tauri Desktop App<br/>Windows NSIS Installer"]
Backend["FastAPI Backend<br/>Local Loopback API"]
Database["SQLite Database<br/>App Data Directory"]
Exchange["Binance Public Market Data"]
OptionalTelegram["Optional Telegram Notifications"]
OptionalAssistant["Optional Assistant Provider"]
User --> Desktop
Desktop --> Backend
Backend --> Database
Backend --> Exchange
Backend --> OptionalTelegram
Backend --> OptionalAssistant
```

**Diagram sources**
- [README.md:35-46](file://README.md#L35-L46)
- [SECURITY.md:6-10](file://SECURITY.md#L6-L10)
- [src_tauri/backend/main.py:213-218](file://src_tauri/backend/main.py#L213-L218)

**Section sources**
- [README.md:35-46](file://README.md#L35-L46)
- [blackmarket-desktop/package.json:1-15](file://blackmarket-desktop/package.json#L1-L15)
- [blackmarket-desktop/src-tauri/tauri.conf.json:1-51](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L51)

## System Requirements
### Build Machine Requirements
- Windows build environment.
- Python 3.12 available through the Windows Python Launcher or system Python.
- Node.js and npm installed on PATH.
- Rust/Cargo configured for an MSVC host.
- Microsoft C++ Build Tools with MSVC and Windows SDK.
- WebView2 installed for the desktop UI.

These requirements are enforced by the installer build script and documented in the release procedures.

### Runtime Requirements
- A supported Windows version that supports WebView2.
- No separate Python installation is required at runtime if the packaged installer is used.
- Internet access for public Binance REST and WebSocket endpoints.
- Optional outbound access to Telegram Bot API and an operator-configured assistant provider when those features are enabled.

**Section sources**
- [docs/RELEASING_AND_HOSTING.md:11-21](file://docs/RELEASING_AND_HOSTING.md#L11-L21)
- [BUILD_WINDOWS_INSTALLER.bat:10-41](file://BUILD_WINDOWS_INSTALLER.bat#L10-L41)
- [README.md:47-63](file://README.md#L47-L63)
- [SECURITY.md:64-73](file://SECURITY.md#L64-L73)

## Build Process for Windows Installer
The recommended one-command build from the repository root is `BUILD_WINDOWS_INSTALLER.bat`. It performs validation, tests, dependency installation, version verification, backend freezing, frontend build, Tauri packaging, and release artifact generation.

### High-Level Build Flow
```mermaid
flowchart TD
Start(["Start BUILD_WINDOWS_INSTALLER.bat"]) --> CheckEnv["Check .venv, Node.js, npm, Python 3.12, Cargo"]
CheckEnv --> CompileBackend["Compile Python backend modules"]
CompileBackend --> RunTests["Run non-live Python tests"]
RunTests --> InstallDesktopDeps["Install locked desktop dependencies"]
InstallDesktopDeps --> DesktopTests["Run desktop tests and lint"]
DesktopTests --> VerifyVersion["Verify product version metadata"]
VerifyVersion --> BuildInstaller["Call build_windows_installer.ps1"]
BuildInstaller --> FreezeBackend["Freeze Python backend with PyInstaller"]
FreezeBackend --> BuildFrontend["Build frontend and run Tauri build"]
BuildFrontend --> GenerateManifest["Generate SHA-256 and release manifest"]
GenerateManifest --> End(["Installer created under bundle/nsis/"])
```

**Diagram sources**
- [BUILD_WINDOWS_INSTALLER.bat:43-84](file://BUILD_WINDOWS_INSTALLER.bat#L43-L84)
- [scripts/build_windows_installer.ps1:1-21](file://scripts/build_windows_installer.ps1#L1-L21)
- [scripts/build_windows_backend.ps1:1-63](file://scripts/build_windows_backend.ps1#L1-L63)

### Step-by-Step Responsibilities
| Step | Script | Responsibility |
|---|---|---|
| Environment validation | `BUILD_WINDOWS_INSTALLER.bat` | Requires `.venv`, Node.js, npm, Python 3.12, and Cargo. |
| Python compilation | `BUILD_WINDOWS_INSTALLER.bat` | Compiles core backend directories. |
| Regression testing | `BUILD_WINDOWS_INSTALLER.bat` | Runs pytest excluding live exchange tests. |
| Frontend dependency install | `BUILD_WINDOWS_INSTALLER.bat` | Installs locked desktop dependencies via `npm ci`. |
| Frontend tests and lint | `BUILD_WINDOWS_INSTALLER.bat` | Runs desktop tests and linting. |
| Version alignment | `BUILD_WINDOWS_INSTALLER.bat` | Calls `scripts/verify_release_version.py`. |
| Installer packaging | `scripts/build_windows_installer.ps1` | Builds backend, frontend, and NSIS installer. |
| Artifact metadata | `scripts/write_release_manifest.ps1` | Generates `installer.sha256` and `release-manifest.json`. |

**Section sources**
- [BUILD_WINDOWS_INSTALLER.bat:10-84](file://BUILD_WINDOWS_INSTALLER.bat#L10-L84)
- [scripts/build_windows_installer.ps1:1-21](file://scripts/build_windows_installer.ps1#L1-L21)

## Dependency Bundling and Release Artifacts
### Backend Freezing
The backend is frozen into a self-contained executable using PyInstaller. The build script:
- Creates a temporary virtual environment.
- Installs backend requirements plus PyInstaller.
- Includes hidden imports for Uvicorn.
- Collects SciPy’s external array API compatibility module.
- Collects XGBoost binaries and package data.
- Runs the packaged backend with `--check-imports` before copying it into the Tauri resources directory.

```mermaid
flowchart TD
Entry(["build_windows_backend.ps1"]) --> FindPython["Find Python 3.12 or python"]
FindPython --> CreateVenv["Create temporary venv"]
CreateVenv --> InstallDeps["Install backend requirements and PyInstaller"]
InstallDeps --> PyInstallerArgs["Configure PyInstaller arguments"]
PyInstallerArgs --> Freeze["Run PyInstaller on backend main.py"]
Freeze --> SmokeTest["Run packaged backend with --check-imports"]
SmokeTest --> CopyResources["Copy bundled backend into Tauri resources"]
CopyResources --> Exit(["Packaged backend ready"])
```

**Diagram sources**
- [scripts/build_windows_backend.ps1:1-63](file://scripts/build_windows_backend.ps1#L1-L63)

### Tauri Packaging
Tauri builds the frontend and bundles the frozen backend as a resource. The configuration maps `resources/backend/` to the packaged backend directory and produces an NSIS installer for Windows.

Key configuration points:
- Product name: `BlackMarket AI`.
- Product version: `1.0.0`.
- Bundle targets: NSIS.
- Resources: bundled backend directory.
- Windows install mode: current user.

**Section sources**
- [scripts/build_windows_backend.ps1:20-63](file://scripts/build_windows_backend.ps1#L20-L63)
- [blackmarket-desktop/src-tauri/tauri.conf.json:1-51](file://blackmarket-desktop/src-tauri/tauri.conf.json#L1-L51)

### Release Manifest and Checksum
The manifest records:
- Product name and version.
- Installer filename and byte size.
- SHA-256 checksum.
- Source commit, branch, and workflow run identifier.
- Authenticode signature status and signer subject.

The checksum file contains the SHA-256 hash and installer filename.

**Section sources**
- [scripts/write_release_manifest.ps1:1-48](file://scripts/write_release_manifest.ps1#L1-L48)

## Production Deployment Considerations
### Supported Target
The Tauri desktop installer is the only supported production target. The legacy Next.js source is retained for reference but has no production build, CI, or deployment workflow.

### Installation Scope
The installer installs per-user by default. Application data is stored under the per-user application-data directory.

### Clean-Machine Validation
A clean-machine test must verify:
- Silent installation.
- Presence of the desktop executable.
- Backend startup without Python in PATH.
- Health endpoint readiness.
- WebSocket readiness.
- Graceful shutdown leaving no backend process.
- Upgrade behavior preserving app data.
- Uninstaller presence and cleanup.

### Signing
The repository does not automate Authenticode signing. An unsigned installer must be clearly identified. Signing after manifest generation invalidates its checksum.

**Section sources**
- [docs/RELEASING_AND_HOSTING.md:57-60](file://docs/RELEASING_AND_HOSTING.md#L57-L60)
- [docs/RELEASING_AND_HOSTING.md:37-55](file://docs/RELEASING_AND_HOSTING.md#L37-L55)
- [.github/workflows/desktop-release.yml:54-87](file://.github/workflows/desktop-release.yml#L54-L87)

## Environment Setup for End-User Installations
### Initial Setup
For end users, the supported path is installing the Windows installer and launching the desktop application. The installer includes the backend and required resources.

### Configuration
Runtime settings are loaded from environment variables. Important operational variables include:
- `BLACKMARKET_DATA_DIR` — overrides the default data directory.
- `BLACKMARKET_CONFIG_DIR` — used by the backend to locate `.env` and configuration context.
- `BLACKMARKET_API_TOKEN` — bearer token for local API authentication.
- `BLACKMARKET_REMOTE_API_ENABLED` — enables remote API mode (disabled by default).
- `BLACKMARKET_ALLOWED_ORIGINS` — allowed CORS origins when remote mode is enabled.
- `BLACKMARKET_API_HOST` — API bind host; must be loopback unless remote mode is explicitly enabled.
- `BLACKMARKET_API_PORT` — defaults to `8765`.
- `LOG_LEVEL` — backend log level.
- Feature toggles such as `SPOT_ENABLED`, `USDM_FUTURES_ENABLED`, `PAPER_TRADING_ENABLED`, `REAL_TRADING_ENABLED`, `ML_ENABLED`, `TELEGRAM_ENABLED`.

Paths created automatically include data, historical cache, backups, models, and logs directories.

**Section sources**
- [config.py:1-141](file://config.py#L1-L141)
- [src_tauri/backend/main.py:29-33](file://src_tauri/backend/main.py#L29-L33)
- [SECURITY.md:30-49](file://SECURITY.md#L30-L49)

## Operational Procedures
### Startup Sequence
The desktop launcher finds either a built desktop executable or falls back to Tauri development mode. When running the packaged desktop app, the desktop supervisor starts the bundled backend and manages its lifecycle.

```mermaid
sequenceDiagram
participant User as "End User"
participant Launcher as "START_BLACKMARKET.bat"
participant Desktop as "Tauri Desktop App"
participant Backend as "FastAPI Backend"
participant DB as "SQLite Database"
User->>Launcher : Launch desktop
Launcher->>Desktop : Start desktop executable or dev command
Desktop->>Backend : Start bundled backend process
Backend->>DB : Initialize database and run integrity check
Backend->>Backend : Initialize orchestrator, event bus, WebSocket manager
Backend-->>Desktop : Health endpoint becomes ready
Desktop-->>User : Dashboard available
```

**Diagram sources**
- [START_BLACKMARKET.bat:14-46](file://START_BLACKMARKET.bat#L14-L46)
- [src_tauri/backend/main.py:121-210](file://src_tauri/backend/main.py#L121-L210)

### Shutdown Sequence
Use the provided stop script to request graceful closure. The script closes the desktop window by title and waits for exit. The desktop supervisor stops the backend it owns.

```mermaid
sequenceDiagram
participant Operator as "Operator"
participant StopScript as "STOP_BLACKMARKET.bat"
participant Desktop as "BlackMarket AI Desktop"
participant Backend as "Managed Backend"
Operator->>StopScript : Run stop script
StopScript->>Desktop : CloseMainWindow()
Desktop->>Backend : Request graceful shutdown
Backend->>Backend : Stop orchestrator, event bus, WebSocket manager, database
Desktop-->>StopScript : Exit within timeout
StopScript-->>Operator : Success or error message
```

**Diagram sources**
- [STOP_BLACKMARKET.bat:1-11](file://STOP_BLACKMARKET.bat#L1-L11)
- [src_tauri/backend/main.py:514-534](file://src_tauri/backend/main.py#L514-L534)

### Service Monitoring
Monitor these operational signals:
- Desktop process existence.
- Backend process existence.
- HTTP health endpoint at `http://127.0.0.1:8765/health`.
- WebSocket connectivity.
- SQLite database connectivity.
- Market data freshness.
- Learning model availability.
- Paper trading state.

The health endpoint reports backend readiness, WebSocket connection, database connection, market activity, learning activity, paper trading activity, uptime, and version.

**Section sources**
- [src_tauri/backend/main.py:481-511](file://src_tauri/backend/main.py#L481-L511)
- [docs/TROUBLESHOOTING.md:17-26](file://docs/TROUBLESHOOTING.md#L17-L26)

## Monitoring, Logging, and Diagnostics
### Logs
- Desktop supervisor rotates `backend.log` at 10 MiB and retains up to three numbered backups.
- Logs contain structured events such as scanner results, signal analysis completion, learning training completion, paper trading decisions, database write summaries, and API requests.
- Diagnostic telemetry excludes query strings, authorization data, request/response bodies, SQL parameter values, and individual market ticks.
- In browser-only mode, native backend process logs are unavailable; frontend traces remain local until ingestion succeeds.

### Diagnostics Screen
The desktop diagnostics screen shows:
- Component health and subsystem metrics.
- Scanner batches and market eligibility.
- Learning state and model availability.
- Paper-only and autonomous-entry gates.
- WebSocket status and uptime.
- Database write counts.
- Frontend function and render trace.

### Health and System Status
- `/health` provides a concise readiness summary.
- `/api/system/status` returns component details, metrics, and uptime.

**Section sources**
- [docs/TROUBLESHOOTING.md:17-26](file://docs/TROUBLESHOOTING.md#L17-L26)
- [src_tauri/backend/main.py:537-550](file://src_tauri/backend/main.py#L537-L550)

## Security Hardening and Network Security
### Local API Defaults
- Binds to loopback by default.
- Requires bearer authentication.
- Rejects remote clients unless `BLACKMARKET_REMOTE_API_ENABLED=1`.
- WebSocket connections are authenticated and rate-limited.
- The desktop supervisor manages the backend lifecycle; do not expose the backend directly to the internet.

### Remote API Mode
Remote API mode is opt-in and requires additional hardening:
- Use a high-entropy `BLACKMARKET_API_TOKEN`.
- Bind only to the required interface.
- Place the backend behind HTTPS/TLS at ingress.
- Restrict backend ingress to required clients.
- Review `BLACKMARKET_ALLOWED_ORIGINS`.
- Do not put tokens in client-side code or logs.

### Rate Limiting
Rate limits are process-local and reset on restart. They are not shared across multiple backend instances. For multi-instance deployments, configure an upstream gateway or shared limiter.

### Data Protection
- SQLite databases and backups are not encrypted by the application.
- Protect data directories with OS-level encryption and restrictive filesystem permissions.
- Keep `.env` out of version control.
- Review logs before sharing because they may contain sensitive information.

**Section sources**
- [SECURITY.md:28-63](file://SECURITY.md#L28-L63)
- [SECURITY.md:51-54](file://SECURITY.md#L51-L54)
- [src_tauri/backend/main.py:75-118](file://src_tauri/backend/main.py#L75-L118)
- [src_tauri/backend/main.py:311-347](file://src_tauri/backend/main.py#L311-L347)

## Troubleshooting Guide
### Common Installation Issues
- Missing Python 3.12 on the build machine.
- Missing Node.js or npm on PATH.
- Missing Rust/Cargo or Windows desktop build prerequisites.
- Missing WebView2 on the runtime machine.
- Installer hash mismatch.
- Unsigned installer treated as signed.

### Startup Failures
- Another instance using `127.0.0.1:8765`.
- Missing bundled backend resources.
- Desktop open but `/health` unavailable.
- Watchdog stall indicates unhealthy process even if visible.

### Authentication Errors
- `401 Unauthorized`: missing or invalid bearer token.
- `403 Remote API access is disabled`: request outside permitted local interface while remote mode is disabled.

### Market Data Problems
- Check backend, database, and WebSocket readiness.
- Verify internet connectivity and Binance endpoint availability.
- Confirm symbol and timeframe selection.
- Historical analytics require sufficient candles.
- Stale or incomplete data must not be treated as valid.

### Database Issues
- Close the application normally.
- Preserve database and sidecar files.
- Validate backups with `PRAGMA integrity_check;`.
- Restore only from verified backups.

**Section sources**
- [docs/TROUBLESHOOTING.md:28-83](file://docs/TROUBLESHOOTING.md#L28-L83)
- [docs/TROUBLESHOOTING.md:84-105](file://docs/TROUBLESHOOTING.md#L84-L105)

## Maintenance, Updates, Rollbacks, and Recovery
### Backups
Backups include:
- SQLite database and sidecar files.
- Compressed application-created backups.
- Model artifacts and registry data.
- Settings and configuration.
- Relevant diagnostic logs.

Automatic backups use the configured schedule and graceful shutdown hooks. Manual backups can be triggered through the authenticated backup API or performed by stopping the application and copying the managed data.

### Backup Validation
Always validate backups before relying on them:
- Use SQLite integrity checks.
- Verify manifests where applicable.
- Test restore drills periodically.

### Restore Procedure
1. Stop the application and confirm backend shutdown.
2. Preserve current database and sidecar files.
3. Extract the selected backup to a temporary location.
4. Validate integrity.
5. Restore into the configured location.
6. Start the application and verify balances, positions, orders, trade history, risk settings, and logs.
7. Retain the original database until validation completes.

### Rollbacks
- Prefer restoring a known-good backup rather than manually editing the database.
- Do not promote candidate models outside the configured validation and promotion process.
- If a model causes incorrect behavior, retain its artifacts and logs and use the supported rollback or disablement mechanism.

### Update Process
1. Verify installer version and artifact hash.
2. Back up user data.
3. Install the new installer.
4. Verify backend readiness and data continuity.
5. Confirm upgrade preserved app data.
6. If issues occur, restore from backup and investigate the previous version.

**Section sources**
- [docs/BACKUP_GUIDE.md:1-55](file://docs/BACKUP_GUIDE.md#L1-L55)
- [docs/BACKUP_GUIDE.md:64-99](file://docs/BACKUP_GUIDE.md#L64-L99)
- [docs/BACKUP_GUIDE.md:102-105](file://docs/BACKUP_GUIDE.md#L102-L105)
- [docs/TROUBLESHOOTING.md:76-83](file://docs/TROUBLESHOOTING.md#L76-L83)

## Incident Response Runbooks
### Secret Exposure
1. Revoke or rotate the exposed secret immediately.
2. Remove the value from active configuration.
3. Restart affected services.
4. Review logs and deployment history for misuse.
5. Avoid posting replacement secrets publicly.

### Database Corruption or Unexpected Behavior
1. Stop the application.
2. Preserve database and sidecar files.
3. Preserve logs and version/commit information.
4. Test recovery using a backup copy.
5. Do not delete the only original database.

### Backend Not Ready
1. Check startup readiness state and application logs.
2. Verify app-data directory access.
3. Check port conflicts on `127.0.0.1:8765`.
4. Verify bundled backend resources.
5. Record application version and backend logs.

### Performance Degradation
1. Inspect diagnostics for stalled components.
2. Check market data freshness and exchange connectivity.
3. Review WebSocket connection count and stream limits.
4. Review learning and model training state.
5. Check disk I/O for SQLite and backup operations.
6. Reduce concurrent scans or streams if necessary.

**Section sources**
- [SECURITY.md:114-130](file://SECURITY.md#L114-L130)
- [docs/TROUBLESHOOTING.md:28-59](file://docs/TROUBLESHOOTING.md#L28-L59)
- [config.py:96-103](file://config.py#L96-L103)

## Performance Optimization
### Configuration Tuning
Adjustable operational parameters include:
- `MAX_WEBSOCKET_CONNECTIONS`
- `MAX_STREAMS_PER_CONNECTION`
- `MAX_CONCURRENT_SCANS`
- `SCANNER_ANALYSIS_BATCH_SIZE`
- `SCANNER_STREAM_SYMBOL_LIMIT`
- `MIN_NOTIONAL`
- `SIGNAL_DEDUP_WINDOW_SECONDS`
- `PREDICTION_HORIZON_MINUTES`
- `WALK_FORWARD_MIN_SAMPLES`
- `MODEL_RETRAIN_MIN_DAYS`

### Operational Recommendations
- Monitor WebSocket and scanner metrics through the diagnostics screen.
- Avoid increasing concurrency beyond what the host machine and exchange rate limits support.
- Ensure sufficient historical data before enabling analytics requiring candle history.
- Keep model validation thresholds intact; do not lower safeguards to force activation.
- Use backups and integrity checks to protect performance-critical SQLite data.

**Section sources**
- [config.py:96-117](file://config.py#L96-L117)
- [docs/TROUBLESHOOTING.md:47-59](file://docs/TROUBLESHOOTING.md#L47-L59)
- [docs/TROUBLESHOOTING.md:94-99](file://docs/TROUBLESHOOTING.md#L94-L99)

## Conclusion
BlackMarket AI’s production operation centers on the Windows Tauri desktop installer, which packages a frozen Python backend and a local FastAPI service. Reliable deployment depends on following the documented build steps, validating artifacts, configuring secure local API defaults, protecting SQLite data, and using the built-in diagnostics, logging, and backup mechanisms. Operational stability requires disciplined startup/shutdown procedures, health monitoring, incident response, and tested recovery practices. Security hardening should focus on loopback binding, bearer authentication, optional remote API controls, filesystem protections, and careful handling of secrets and logs.