# Configuration Management

<cite>
**Referenced Files in This Document**   
- [config.py](file://config.py)
- [core/config_validator.py](file://core/config_validator.py)
- [core/runtime_settings_store.py](file://core/runtime_settings_store.py)
- [core/intelligence_config.py](file://core/intelligence_config.py)
- [src_tauri/backend/api/routes/settings.py](file://src_tauri/backend/api/routes/settings.py)
- [src_tauri/backend/api/routes/schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [core/orchestrator.py](file://core/orchestrator.py)
- [main.py](file://main.py)
- [tests/test_config.py](file://tests/test_config.py)
- [tests/test_runtime_settings.py](file://tests/test_runtime_settings.py)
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
This document explains the configuration management system for BlackMarket AI. It covers how environment variables are mapped to typed application settings, how startup validation enforces constraints and produces meaningful errors, how runtime settings are persisted and applied safely, and how intelligence-mode preferences are loaded with a clear precedence model. It also documents security considerations around secrets, sensitive data handling, and configuration auditing through logs and validated responses.

The system is intentionally layered:
- Environment-driven module-level configuration provides defaults and process-wide constants.
- A startup validator checks business rules and rejects unsafe or unsupported combinations.
- Runtime settings provide persistent, atomic, non-secret application preferences.
- Intelligence configuration adds a typed, frozen Pydantic model with mode presets and hot reload support.
- The API layer exposes safe read/write endpoints that validate requests before mutating live components.

## Project Structure
Configuration-related code is concentrated in a small set of modules:

```mermaid
graph TB
Main["main.py<br/>Process entry point"] --> ConfigModule["config.py<br/>Environment variables and defaults"]
Main --> Validator["core/config_validator.py<br/>Startup validation"]
Main --> Orchestrator["core/orchestrator.py<br/>Live engine integration"]
Orchestrator --> RuntimeStore["core/runtime_settings_store.py<br/>Atomic JSON persistence"]
Orchestrator --> Schemas["src_tauri/backend/api/routes/schemas.py<br/>Pydantic request/response models"]
SettingsAPI["src_tauri/backend/api/routes/settings.py<br/>Settings routes"] --> Orchestrator
SettingsAPI --> IntelligenceConfig["core/intelligence_config.py<br/>Typed intelligence profile"]
IntelligenceConfig --> RuntimeStore
```

**Diagram sources**
- [main.py:15-49](file://main.py#L15-L49)
- [config.py:1-141](file://config.py#L1-L141)
- [core/config_validator.py:14-232](file://core/config_validator.py#L14-L232)
- [core/orchestrator.py:106-257](file://core/orchestrator.py#L106-L257)
- [core/runtime_settings_store.py:1-48](file://core/runtime_settings_store.py#L1-L48)
- [src_tauri/backend/api/routes/settings.py:17-74](file://src_tauri/backend/api/routes/settings.py#L17-L74)
- [src_tauri/backend/api/routes/schemas.py:569-640](file://src_tauri/backend/api/routes/schemas.py#L569-L640)
- [core/intelligence_config.py:21-95](file://core/intelligence_config.py#L21-L95)

**Section sources**
- [main.py:15-49](file://main.py#L15-L49)
- [config.py:1-141](file://config.py#L1-L141)

## Core Components
- Central configuration module: loads environment variables, defines typed helpers, sets default values, creates required directories, and exposes module-level constants used across the application.
- Configuration validator: validates environment-derived settings at startup, collects errors and warnings, and raises a dedicated exception when configuration is invalid.
- Runtime settings store: persists non-secret runtime preferences atomically to a private JSON file under the configured data directory.
- Intelligence configuration: provides a frozen Pydantic model with mode presets, environment overrides, persisted overrides, and explicit call-site overrides.
- Settings API: FastAPI routes that validate incoming settings, apply them to the orchestrator, trigger market discovery when needed, and return sanitized responses.
- Orchestrator integration: applies validated runtime settings to live components such as risk controls, scanner behavior, market discovery flags, and Telegram notifications.

**Section sources**
- [config.py:14-141](file://config.py#L14-L141)
- [core/config_validator.py:10-232](file://core/config_validator.py#L10-L232)
- [core/runtime_settings_store.py:1-48](file://core/runtime_settings_store.py#L1-L48)
- [core/intelligence_config.py:14-95](file://core/intelligence_config.py#L14-L95)
- [src_tauri/backend/api/routes/settings.py:17-74](file://src_tauri/backend/api/routes/settings.py#L17-L74)
- [core/orchestrator.py:142-257](file://core/orchestrator.py#L142-L257)

## Architecture Overview
The configuration lifecycle has three phases:

1. Process startup
   - Environment variables are loaded from `.env` and the operating system.
   - Module-level configuration reads these variables and builds defaults.
   - Startup validation runs and exits on failure.

2. Runtime updates
   - Clients send settings through the `/settings` API.
   - Requests are validated by Pydantic schemas.
   - The orchestrator merges effective settings, persists them atomically, then mutates live components.

3. Intelligence preferences
   - Intelligence mode and profile are loaded with a strict precedence order.
   - Saved profiles are cached per process and can be reloaded after changes.

```mermaid
sequenceDiagram
participant CLI as "CLI / main.py"
participant Env as "Environment"
participant Config as "config.py"
participant Validator as "core/config_validator.py"
participant Orchestrator as "core/orchestrator.py"
participant Store as "core/runtime_settings_store.py"
participant API as "settings.py"
participant Schema as "schemas.py"
CLI->>Env : Load .env and OS variables
CLI->>Config : Import module-level settings
CLI->>Validator : validate_config_or_exit()
Validator-->>CLI : Validated dict or exit
CLI->>Orchestrator : Create and initialize
Orchestrator->>Store : load_runtime_settings()
Orchestrator->>Schema : Validate saved settings
Orchestrator->>Orchestrator : apply_runtime_settings()
API->>Schema : Validate SettingsRequest
API->>Orchestrator : update_settings(updates)
Orchestrator->>Store : save_runtime_settings(next_settings)
Orchestrator->>Orchestrator : mutate live components
Orchestrator-->>API : SettingsResponse
```

**Diagram sources**
- [main.py:15-49](file://main.py#L15-L49)
- [config.py:14-141](file://config.py#L14-L141)
- [core/config_validator.py:14-232](file://core/config_validator.py#L14-L232)
- [core/orchestrator.py:142-257](file://core/orchestrator.py#L142-L257)
- [core/runtime_settings_store.py:15-48](file://core/runtime_settings_store.py#L15-L48)
- [src_tauri/backend/api/routes/settings.py:20-44](file://src_tauri/backend/api/routes/settings.py#L20-L44)
- [src_tauri/backend/api/routes/schemas.py:569-640](file://src_tauri/backend/api/routes/schemas.py#L569-L640)

## Detailed Component Analysis

### Central Configuration Module
The central configuration module is responsible for:
- Reading environment variables using typed helpers for strings, booleans, floats, and integers.
- Providing sensible defaults for scanning, paper trading, risk limits, learning modes, database paths, scanner limits, and dataset metadata.
- Deriving derived paths such as historical data, cache, backups, models, and logs.
- Creating required directories automatically.

Key behaviors:
- Boolean parsing accepts common truthy/falsy string forms and raises an error for invalid boolean values.
- Numeric helpers raise conversion errors if environment values cannot be parsed.
- Data directory can be overridden via an environment variable; path helpers respect this override.
- Telegram credentials are optional and opt-in.

Security notes:
- Secrets should not be committed into source files.
- The module explicitly avoids embedding secrets and encourages environment-based configuration.

Example environment setup patterns:
- Set `APP_ENV`, `LOG_LEVEL`, and `BLACKMARKET_DATA_DIR`.
- Enable or disable spot and futures markets through boolean environment variables.
- Configure paper trading balances and risk percentages.
- Configure SQLite database URL or leave it to the default.

Programmatic access pattern:
- Other modules import constants directly from the configuration module rather than reading environment variables themselves.

**Section sources**
- [config.py:14-141](file://config.py#L14-L141)
- [tests/test_config.py:10-38](file://tests/test_config.py#L10-L38)

### Configuration Validator
The configuration validator performs startup-time validation of environment-derived settings. It:
- Imports only the configuration values it needs.
- Collects errors and warnings separately.
- Validates allowed environments, log levels, market enablement, timeframes, capital balances, trading modes, risk parameters, learning configuration, River online learning parameters, Telegram requirements, database dialect, scanner limits, signal timing, prediction horizon, walk-forward samples, and dataset prefix.
- Raises a dedicated `ConfigValidationError` when any hard constraint fails.
- Logs warnings for potentially risky but allowed configurations.
- Returns a sanitized dictionary suitable for diagnostics, masking secret fields.

Validation highlights:
- Real trading is rejected because the platform supports paper trading only.
- Database URL must use SQLite.
- Risk percentages and leverage have bounded ranges.
- Timeframes must belong to the supported catalog.
- Telegram requires both bot token and chat ID when enabled.

Error handling:
- Validation failures produce a structured error message listing all issues.
- A convenience function exits the process with a non-zero status when validation fails.

Auditing:
- Validation results are logged, including warnings and final pass/fail status.
- The returned dictionary masks sensitive fields like Telegram tokens and chat IDs.

**Section sources**
- [core/config_validator.py:10-232](file://core/config_validator.py#L10-L232)
- [tests/test_config.py:57-87](file://tests/test_config.py#L57-L87)

### Runtime Settings Store
The runtime settings store provides atomic, private persistence for non-secret runtime preferences:
- Loads settings from a JSON file under the configured data directory.
- Rejects corrupt JSON and non-dictionary payloads.
- Writes settings to a temporary file, syncs to disk, and atomically replaces the target file.
- Attempts to set restrictive file permissions where possible.
- Cleans up temporary files even on failure.

Design decisions:
- Atomic writes prevent partially written settings from being read by other processes.
- File permissions aim to restrict access to the current user.
- Errors during load are wrapped as runtime exceptions with context.

Usage:
- The orchestrator loads saved settings at initialization.
- The orchestrator saves merged settings before applying them to live components.
- Intelligence configuration uses the same store for persisted preference profiles.

**Section sources**
- [core/runtime_settings_store.py:1-48](file://core/runtime_settings_store.py#L1-L48)
- [tests/test_runtime_settings.py:37-53](file://tests/test_runtime_settings.py#L37-L53)

### Intelligence Configuration
Intelligence configuration introduces a typed, frozen Pydantic model representing an intelligence profile:
- Mode enum includes balanced, fast, research, and conservative profiles.
- Each mode maps to preset field values.
- The model forbids extra fields and freezes instances after creation.
- Response detail is validated against allowed values.

Precedence model:
1. Explicit call-site overrides.
2. Environment variable for intelligence mode.
3. Persisted runtime settings.
4. Preset defaults for the selected mode.

Hot reload:
- The loaded intelligence configuration is cached per process.
- Saving a new profile clears the cache so subsequent reads reflect the updated configuration.

Persistence:
- Saving stores the mode and non-mode fields under a nested key in the runtime settings file.
- Loading merges persisted values with presets and overrides before validating the final model.

**Section sources**
- [core/intelligence_config.py:14-95](file://core/intelligence_config.py#L14-L95)
- [core/runtime_settings_store.py:15-48](file://core/runtime_settings_store.py#L15-L48)

### Settings API and Request Validation
The settings API exposes:
- GET `/settings` to retrieve current settings.
- POST `/settings` to validate, persist, and apply runtime settings.
- GET `/settings/intelligence` to retrieve the current intelligence profile.
- PUT `/settings/intelligence` to update the intelligence profile.

Request validation:
- `SettingsRequest` forbids unknown fields.
- Timeframes are validated against the supported catalog, uniqueness, and length limits.
- Risk and capital fields enforce numeric ranges and forbid infinite or NaN values.
- Cross-field validators ensure logical relationships, such as risk per trade not exceeding maximum total open risk.

Response sanitization:
- Responses expose configuration state without leaking secrets.
- Telegram configuration presence is exposed as boolean flags rather than raw credentials.

Live component effects:
- Enabling spot or futures markets triggers symbol discovery.
- Updated symbols are persisted to the repository.
- Invalid requests return HTTP 422; persistence failures return HTTP 500.

**Section sources**
- [src_tauri/backend/api/routes/settings.py:17-74](file://src_tauri/backend/api/routes/settings.py#L17-L74)
- [src_tauri/backend/api/routes/schemas.py:569-640](file://src_tauri/backend/api/routes/schemas.py#L569-L640)

### Orchestrator Integration
The orchestrator bridges configuration and live application state:
- Loads saved runtime settings at initialization.
- Validates saved settings using the same schema as API requests.
- Merges effective settings from discovery state, saved runtime settings, and incoming updates.
- Persists the complete next state before mutating live components.
- Updates risk manager parameters, scanner behavior, market discovery flags, Telegram client state, and autonomous trading flags.
- Prevents changing starting balances after trading activity exists.
- Requires Telegram credentials in the environment when enabling Telegram notifications.

Safety guarantees:
- Persistence happens before mutation so a failed write leaves the running engine unchanged.
- Partial updates are validated as a complete effective configuration.
- Tests verify that persistence failures do not mutate live engine state.

**Section sources**
- [core/orchestrator.py:106-257](file://core/orchestrator.py#L106-L257)
- [tests/test_runtime_settings.py:79-118](file://tests/test_runtime_settings.py#L79-L118)

### Startup Flow and Entry Point
The application entry point:
- Loads environment variables from `.env`.
- Imports configuration and logging level.
- Runs configuration validation and exits on failure.
- Initializes the database.
- Creates and initializes the orchestrator.
- Starts event bus and background tasks.

This ensures that misconfiguration stops the process early, preventing unsafe runtime behavior.

**Section sources**
- [main.py:15-49](file://main.py#L15-L49)

## Dependency Analysis
The configuration system has clear boundaries and dependencies:

```mermaid
graph LR
Config["config.py"] --> Validator["core/config_validator.py"]
Config --> Orchestrator["core/orchestrator.py"]
Config --> Schemas["src_tauri/backend/api/routes/schemas.py"]
Validator --> Main["main.py"]
RuntimeStore["core/runtime_settings_store.py"] --> Orchestrator
RuntimeStore --> IntelligenceConfig["core/intelligence_config.py"]
Schemas --> Orchestrator
SettingsAPI["src_tauri/backend/api/routes/settings.py"] --> Orchestrator
SettingsAPI --> IntelligenceConfig
```

Coupling and cohesion:
- `config.py` is a leaf dependency providing constants.
- `core/config_validator.py` depends only on `config.py` and standard libraries.
- `core/runtime_settings_store.py` depends only on `config.py` and standard libraries.
- `core/intelligence_config.py` depends on `runtime_settings_store.py`.
- `src_tauri/backend/api/routes/settings.py` depends on schemas, orchestrator bridge, and intelligence configuration.
- `core/orchestrator.py` integrates multiple subsystems but isolates runtime setting logic behind a single method.

Potential circular dependencies:
- The validator imports configuration values inside the function to avoid eager import cycles.
- The orchestrator imports runtime settings and schemas lazily where appropriate.

External integration points:
- Environment variables and `.env` files.
- Filesystem for runtime settings JSON.
- FastAPI for settings API.
- Pydantic for request/response validation.

**Diagram sources**
- [config.py:1-141](file://config.py#L1-L141)
- [core/config_validator.py:14-232](file://core/config_validator.py#L14-L232)
- [core/runtime_settings_store.py:1-48](file://core/runtime_settings_store.py#L1-L48)
- [core/intelligence_config.py:14-95](file://core/intelligence_config.py#L14-L95)
- [src_tauri/backend/api/routes/settings.py:17-74](file://src_tauri/backend/api/routes/settings.py#L17-L74)
- [src_tauri/backend/api/routes/schemas.py:569-640](file://src_tauri/backend/api/routes/schemas.py#L569-L640)
- [core/orchestrator.py:142-257](file://core/orchestrator.py#L142-L257)

**Section sources**
- [core/config_validator.py:14-232](file://core/config_validator.py#L14-L232)
- [core/orchestrator.py:142-257](file://core/orchestrator.py#L142-L257)

## Performance Considerations
- Configuration loading is lightweight and occurs once at startup.
- Runtime settings persistence uses atomic file replacement, which is safe but involves disk I/O; it is called only when settings change.
- Intelligence configuration uses an LRU cache to avoid repeated filesystem reads within the same process.
- Schema validation is performed at API boundaries; keeping validation close to the boundary reduces downstream processing of invalid data.
- Avoid frequent calls to `reload_runtime_intelligence_config`; prefer batched updates when possible.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

Common configuration problems and resolutions:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| Application exits immediately at startup | Environment-derived configuration failed validation | Check `APP_ENV`, `LOG_LEVEL`, market enablement, risk parameters, database URL, and Telegram settings. Review validation logs. |
| Unsupported timeframe error | Timeframe not in supported catalog | Use one of the supported timeframes defined in the configuration module. |
| Non-SQLite database error | `DATABASE_URL` does not start with the expected SQLite prefix | Configure SQLite database URL or keep the default. |
| Telegram not working | Telegram enabled but missing bot token or chat ID | Set both required environment variables before enabling Telegram. |
| Settings update returns 422 | Request payload contains invalid or unsupported fields | Validate fields against `SettingsRequest`; remove unknown fields and ensure timeframes and numeric ranges are valid. |
| Settings update returns 500 | Runtime settings could not be persisted safely | Check filesystem permissions, available disk space, and integrity of `runtime_settings.json`. |
| Starting balance cannot be changed | Trading activity already exists | Do not modify initial balances after positions, orders, or trades exist. |
| Intelligence config reload not reflected | Process cache still holds old configuration | Call the reload function or restart the process after saving a new profile. |

Diagnostic tips:
- Run the validator standalone to inspect validated configuration output.
- Inspect logs for validation warnings and runtime setting application events.
- Verify that `runtime_settings.json` is readable and writable by the running process.
- Ensure secrets are provided through environment variables and not embedded in source files.

**Section sources**
- [core/config_validator.py:177-232](file://core/config_validator.py#L177-L232)
- [src_tauri/backend/api/routes/settings.py:27-44](file://src_tauri/backend/api/routes/settings.py#L27-L44)
- [core/orchestrator.py:151-257](file://core/orchestrator.py#L151-L257)
- [tests/test_runtime_settings.py:106-118](file://tests/test_runtime_settings.py#L106-L118)

## Conclusion
BlackMarket AI’s configuration management system separates concerns clearly:
- Environment variables define process-wide defaults and deployment-specific settings.
- Startup validation enforces safety and correctness before the engine starts.
- Runtime settings provide persistent, atomic, non-secret preferences with safe live application.
- Intelligence configuration adds typed, frozen profiles with predictable precedence and hot reload.
- The API layer enforces request contracts and protects live components from invalid mutations.

For secure deployments:
- Keep secrets out of source control.
- Use environment variables for credentials.
- Restrict filesystem permissions for runtime settings.
- Monitor validation logs and runtime setting application events.
- Treat real trading configuration as unsupported and rely on paper trading for development and testing.

[No sources needed since this section summarizes without analyzing specific files]