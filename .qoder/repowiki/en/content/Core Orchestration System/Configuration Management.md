# Configuration Management

<cite>
**Referenced Files in This Document**
- [config.py](file://config.py)
- [core/config_validator.py](file://core/config_validator.py)
- [core/runtime_settings_store.py](file://core/runtime_settings_store.py)
- [core/orchestrator.py](file://core/orchestrator.py)
- [src_tauri/backend/api/routes/schemas.py](file://src_tauri/backend/api/routes/schemas.py)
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
9. [Security Considerations](#security-considerations)
10. [Configuration Migration Strategies](#configuration-migration-strategies)
11. [Conclusion](#conclusion)

## Introduction
This document explains the configuration management system for BlackMarket AI. It covers environment-driven startup configuration, runtime settings persistence, schema-based validation, type safety, hot-reload behavior, and security considerations. The system separates immutable process-wide configuration from mutable runtime settings so that trading controls can be updated without restarting the application.

## Project Structure
The configuration system is centered around four layers:

- Environment configuration loader: reads environment variables and provides typed helpers.
- Startup validation framework: enforces business rules and rejects invalid combinations.
- Runtime settings store: persists non-secret dynamic settings atomically.
- Orchestrator integration: applies validated runtime settings to live components.

```mermaid
graph TB
Env["Environment Variables<br/>OS Process"] --> Loader["config.py<br/>Typed Helpers"]
Loader --> Validator["core/config_validator.py<br/>Startup Validation"]
API["API Schemas<br/>src_tauri/.../schemas.py"] --> Orchestrator["core/orchestrator.py<br/>apply_runtime_settings"]
Orchestrator --> Store["core/runtime_settings_store.py<br/>Atomic Persistence"]
Store --> Disk["DATA_DIR/runtime_settings.json"]
Orchestrator --> Risk["AdaptiveRiskEngine"]
Orchestrator --> Scanner["Scanner"]
Orchestrator --> Simulator["Paper Trading Simulator"]
```

**Diagram sources**
- [config.py:14-37](file://config.py#L14-L37)
- [core/config_validator.py:14-219](file://core/config_validator.py#L14-L219)
- [core/runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)
- [core/orchestrator.py:143-257](file://core/orchestrator.py#L143-L257)
- [src_tauri/backend/api/routes/schemas.py:569-614](file://src_tauri/backend/api/routes/schemas.py#L569-L614)

**Section sources**
- [config.py:1-141](file://config.py#L1-L141)
- [core/config_validator.py:1-240](file://core/config_validator.py#L1-L240)
- [core/runtime_settings_store.py:1-48](file://core/runtime_settings_store.py#L1-L48)
- [core/orchestrator.py:143-257](file://core/orchestrator.py#L143-L257)
- [src_tauri/backend/api/routes/schemas.py:569-614](file://src_tauri/backend/api/routes/schemas.py#L569-L614)

## Core Components
- Environment configuration loader provides string, boolean, float, and integer helpers with defaults and strict boolean normalization.
- Startup validator checks environment values at process start and raises a dedicated exception when configuration is invalid.
- Runtime settings store writes and reads JSON under `DATA_DIR` using atomic file replacement and restrictive permissions.
- API schemas define the allowed runtime settings fields, ranges, relationships, and supported timeframes.
- Orchestrator merges saved runtime settings with effective live state, validates them through the same schema, persists before mutation, and updates risk, scanner, discovery, and Telegram components.

**Section sources**
- [config.py:14-37](file://config.py#L14-L37)
- [core/config_validator.py:10-219](file://core/config_validator.py#L10-L219)
- [core/runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)
- [src_tauri/backend/api/routes/schemas.py:569-614](file://src_tauri/backend/api/routes/schemas.py#L569-L614)
- [core/orchestrator.py:151-257](file://core/orchestrator.py#L151-L257)

## Architecture Overview
The configuration lifecycle has two phases:

1. **Startup phase**: environment variables are loaded, then validated. Invalid startup configuration stops the process.
2. **Runtime phase**: clients submit partial settings through the API; the orchestrator validates the complete effective configuration, persists it atomically, and mutates live components.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "Settings Request Schema"
participant Orchestrator as "Orchestrator.apply_runtime_settings"
participant Store as "runtime_settings_store"
participant Risk as "AdaptiveRiskEngine"
participant Scanner as "Scanner"
participant Simulator as "Simulator"
Client->>API : Submit partial SettingsRequest
API-->>Orchestrator : Validated fields
Orchestrator->>Orchestrator : Build effective config
Orchestrator->>API : Validate full effective config
Orchestrator->>Store : save_runtime_settings(next_settings)
Store-->>Orchestrator : Persisted or error
Orchestrator->>Risk : Update risk limits
Orchestrator->>Scanner : Update markets, timeframes, symbol limit
Orchestrator->>Simulator : Update balances if allowed
Orchestrator-->>Client : Success
```

**Diagram sources**
- [src_tauri/backend/api/routes/schemas.py:569-614](file://src_tauri/backend/api/routes/schemas.py#L569-L614)
- [core/orchestrator.py:151-257](file://core/orchestrator.py#L151-L257)
- [core/runtime_settings_store.py:28-47](file://core/runtime_settings_store.py#L28-L47)

## Detailed Component Analysis

### Environment Configuration Loader
The loader defines helpers for reading environment variables with defaults and type conversion. Boolean values are normalized to a small set of accepted strings; invalid booleans raise an error. Paths such as `DATA_DIR`, `MODELS_DIR`, and `LOG_DIR` are derived from environment overrides and created automatically.

Key responsibilities:
- Provide `_env_str`, `_env_bool`, `_env_float`, and `_env_int`.
- Define module-level constants used by other modules.
- Create required directories for data, historical files, cache, backups, models, and logs.

Example usage patterns:
- Market scanning toggles: `SPOT_ENABLED`, `USDM_FUTURES_ENABLED`, `SCAN_ALL_ELIGIBLE_SYMBOLS`.
- Paper capital: `SPOT_INITIAL_BALANCE`, `FUTURES_INITIAL_BALANCE`, `PAPER_TRADING_ENABLED`, `REAL_TRADING_ENABLED`.
- Risk parameters: `RISK_PER_TRADE_PCT`, `RISK_MAX_DAILY_LOSS_PCT`, `RISK_MAX_TOTAL_OPEN_PCT`, `RISK_MAX_LEVERAGE`, position limits.
- Learning and model validation thresholds.
- Database URL defaulting to SQLite under `DATA_DIR`.

**Section sources**
- [config.py:14-37](file://config.py#L14-L37)
- [config.py:40-141](file://config.py#L40-L141)

### Startup Configuration Validation Framework
The startup validator imports current environment-derived values and performs domain-specific checks. It collects errors and warnings, logs them, and raises `ConfigValidationError` on failure. It also returns a sanitized dictionary where sensitive fields like Telegram tokens are masked.

Validation categories include:
- Application environment and log level.
- Market scanning enablement.
- Supported timeframe catalog.
- Positive paper capital.
- Trading mode restrictions (real trading is rejected).
- Risk parameter ranges and position limits.
- Learning mode and ML-related constraints.
- Model validation thresholds and metric selection.
- River online learning rate and grace period.
- Telegram opt-in requirements.
- SQLite-only database URL.
- Scanner and WebSocket limits.
- Signal staleness and dedup windows.
- Dataset version prefix.

```mermaid
flowchart TD
Start(["validate_config"]) --> LoadEnv["Load environment-derived values"]
LoadEnv --> CheckApp["Validate APP_ENV and LOG_LEVEL"]
CheckApp --> CheckMarkets["Validate SPOT/FUTURES enablement"]
CheckMarkets --> CheckTimeframes["Validate TIMEFRAMES against SUPPORTED_TIMEFRAMES"]
CheckTimeframes --> CheckCapital["Validate positive initial balances"]
CheckCapital --> CheckTradingMode["Reject REAL_TRADING_ENABLED"]
CheckTradingMode --> CheckRisk["Validate risk ranges and position limits"]
CheckRisk --> CheckLearning["Validate learning mode and ML settings"]
CheckLearning --> CheckModelThresholds["Validate model validation thresholds"]
CheckModelThresholds --> CheckRiver["Validate River learning parameters"]
CheckRiver --> CheckTelegram["Validate Telegram opt-in requirements"]
CheckTelegram --> CheckDatabase["Enforce SQLite DATABASE_URL"]
CheckDatabase --> CheckLimits["Validate scanner/websocket limits"]
CheckLimits --> CheckSignals["Validate signal timing settings"]
CheckSignals --> CheckHorizons["Validate prediction horizons and samples"]
CheckHorizons --> CheckDataset["Validate dataset version prefix"]
CheckDataset --> Report["Log warnings and errors"]
Report --> Errors{"Errors found?"}
Errors --> |Yes| Raise["Raise ConfigValidationError"]
Errors --> |No| Return["Return sanitized validated dict"]
```

**Diagram sources**
- [core/config_validator.py:14-219](file://core/config_validator.py#L14-L219)

**Section sources**
- [core/config_validator.py:10-219](file://core/config_validator.py#L10-L219)
- [tests/test_config.py:57-88](file://tests/test_config.py#L57-L88)

### Runtime Settings Store
The runtime settings store provides atomic, private persistence for non-secret runtime settings. It uses a temporary file, explicit flush and sync, and `os.replace` to avoid partial writes. File permissions are set to restrict access where possible.

Responsibilities:
- Load persisted settings from `DATA_DIR/runtime_settings.json`.
- Reject corrupt JSON or non-dict payloads.
- Save settings atomically with safe permissions.

```mermaid
flowchart TD
LoadStart(["load_runtime_settings"]) --> Exists{"File exists?"}
Exists --> |No| Empty["Return empty dict"]
Exists --> |Yes| Read["Read JSON"]
Read --> ParseOK{"Parse OK and is dict?"}
ParseOK --> |No| Error["Raise RuntimeError"]
ParseOK --> |Yes| ReturnData["Return parsed settings"]
SaveStart(["save_runtime_settings"]) --> EnsureDir["Ensure parent directory exists"]
EnsureDir --> Temp["Create temp file with restricted permissions"]
Temp --> Write["Write JSON, flush, fsync"]
Write --> Replace["Replace target file atomically"]
Replace --> SetPerms["Set restrictive permissions"]
SetPerms --> Cleanup["Remove temp file if present"]
```

**Diagram sources**
- [core/runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)

**Section sources**
- [core/runtime_settings_store.py:1-48](file://core/runtime_settings_store.py#L1-L48)
- [tests/test_runtime_settings.py:37-52](file://tests/test_runtime_settings.py#L37-L52)

### API Schema and Type Safety
The `SettingsRequest` Pydantic model defines the allowed runtime settings fields. It forbids unknown fields, validates supported timeframes against `SUPPORTED_TIMEFRAMES`, enforces numeric ranges, prevents duplicates and empty lists, and validates cross-field relationships such as per-trade risk not exceeding total open risk.

Type safety mechanisms:
- `extra="forbid"` prevents secrets or unknown keys from being stored.
- `Field` constraints enforce positive values, upper bounds, minimum integers, and finite numbers.
- Custom validators check timeframe membership and uniqueness.
- Model-level validators enforce logical relationships between risk fields.

```mermaid
classDiagram
class SettingsRequest {
+bool spot_enabled
+bool futures_enabled
+bool scan_all_eligible_symbols
+str[] timeframes
+float spot_initial_balance
+float futures_initial_balance
+float risk_per_trade_pct
+float risk_max_daily_loss_pct
+float risk_max_total_open_pct
+float risk_max_leverage
+float risk_max_position_size_pct
+float risk_max_asset_exposure_pct
+int max_spot_positions
+int max_futures_positions
+bool telegram_enabled
+bool autonomous_enabled
+bool telegram_notify_decisions
+bool telegram_notify_executions
+bool telegram_notify_risk
+bool telegram_notify_learning
+validate_timeframes(value)
+validate_risk_relationships()
}
```

**Diagram sources**
- [src_tauri/backend/api/routes/schemas.py:569-614](file://src_tauri/backend/api/routes/schemas.py#L569-L614)

**Section sources**
- [src_tauri/backend/api/routes/schemas.py:569-614](file://src_tauri/backend/api/routes/schemas.py#L569-L614)
- [tests/test_runtime_settings.py:11-34](file://tests/test_runtime_settings.py#L11-L34)

### Orchestrator Integration and Hot Reload
The orchestrator loads saved runtime settings at initialization, validates them through `SettingsRequest`, and applies them to live components. When applying new settings:

1. It builds an effective configuration combining current live state, previously saved runtime settings, and the incoming patch.
2. It validates the complete effective configuration through the same schema.
3. If persistence is enabled, it persists the next state before mutating live components.
4. It updates risk engine limits, scanner market/timeframe/symbol-limit settings, discovery flags, and Telegram client presence.
5. It protects starting balances from changing after trading activity exists.

```mermaid
sequenceDiagram
participant Orchestrator as "Orchestrator"
participant Store as "runtime_settings_store"
participant Schema as "SettingsRequest"
participant Risk as "AdaptiveRiskEngine"
participant Scanner as "Scanner"
participant Discovery as "MarketDiscovery"
participant Telegram as "TelegramClient"
Orchestrator->>Store : load_runtime_settings()
Store-->>Orchestrator : Saved settings
Orchestrator->>Schema : model_validate(saved)
Schema-->>Orchestrator : Validated saved settings
Orchestrator->>Orchestrator : apply_runtime_settings(patch)
Orchestrator->>Schema : model_validate(effective + runtime + patch)
Orchestrator->>Store : save_runtime_settings(next_settings)
Orchestrator->>Risk : Update risk limits
Orchestrator->>Scanner : Update markets, timeframes, symbol limit
Orchestrator->>Discovery : Update spot/futures flags
Orchestrator->>Telegram : Enable/disable based on settings
```

**Diagram sources**
- [core/orchestrator.py:143-257](file://core/orchestrator.py#L143-L257)
- [core/runtime_settings_store.py:15-47](file://core/runtime_settings_store.py#L15-L47)
- [src_tauri/backend/api/routes/schemas.py:569-614](file://src_tauri/backend/api/routes/schemas.py#L569-L614)

**Section sources**
- [core/orchestrator.py:143-257](file://core/orchestrator.py#L143-L257)
- [tests/test_runtime_settings.py:79-118](file://tests/test_runtime_settings.py#L79-L118)

## Dependency Analysis
The configuration system has clear separation of concerns:

- `config.py` is imported by many modules for startup values.
- `core/config_validator.py` depends on `config.py` and raises startup failures.
- `core/runtime_settings_store.py` depends only on `config.DATA_DIR` and standard library modules.
- `src_tauri/backend/api/routes/schemas.py` depends on `config.SUPPORTED_TIMEFRAMES` for schema validation.
- `core/orchestrator.py` coordinates both startup configuration and runtime settings, integrating with risk, scanner, simulator, discovery, and Telegram.

```mermaid
graph LR
Config["config.py"] --> Validator["core/config_validator.py"]
Config --> Schemas["src_tauri/.../schemas.py"]
Config --> Store["core/runtime_settings_store.py"]
Schemas --> Orchestrator["core/orchestrator.py"]
Store --> Orchestrator
Orchestrator --> Risk["AdaptiveRiskEngine"]
Orchestrator --> Scanner["Scanner"]
Orchestrator --> Simulator["Simulator"]
```

**Diagram sources**
- [config.py:14-37](file://config.py#L14-L37)
- [core/config_validator.py:23-66](file://core/config_validator.py#L23-L66)
- [core/runtime_settings_store.py:10-12](file://core/runtime_settings_store.py#L10-L12)
- [src_tauri/backend/api/routes/schemas.py:9](file://src_tauri/backend/api/routes/schemas.py#L9)
- [core/orchestrator.py:143-257](file://core/orchestrator.py#L143-L257)

**Section sources**
- [config.py:14-37](file://config.py#L14-L37)
- [core/config_validator.py:23-66](file://core/config_validator.py#L23-L66)
- [core/runtime_settings_store.py:10-12](file://core/runtime_settings_store.py#L10-L12)
- [src_tauri/backend/api/routes/schemas.py:9](file://src_tauri/backend/api/routes/schemas.py#L9)
- [core/orchestrator.py:143-257](file://core/orchestrator.py#L143-L257)

## Performance Considerations
- Startup validation runs once during process initialization and should remain lightweight.
- Runtime settings persistence uses atomic file replacement to minimize corruption risk and reduce write contention.
- Effective configuration merging avoids repeated expensive operations by validating once and applying changes directly to live objects.
- Timeframe validation references the single source of truth `SUPPORTED_TIMEFRAMES`, preventing redundant parsing.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and how to diagnose them:

- Invalid boolean environment value: `_env_bool` raises a clear error indicating the expected format.
- Real trading enabled: startup validation rejects real trading because the system supports paper trading only.
- Non-SQLite database URL: startup validation enforces SQLite-only configuration.
- Unsupported or duplicate timeframes: `SettingsRequest` rejects unsupported, empty, or duplicate timeframes.
- Corrupt runtime settings file: loading raises a descriptive runtime error.
- Persistence failure during hot reload: the orchestrator persists before mutation, so a failed disk write leaves the running engine unchanged.

Recommended steps:
- Verify environment variables match expected types and ranges.
- Use startup validation to catch configuration problems early.
- Inspect `DATA_DIR/runtime_settings.json` for corruption or unexpected content.
- Review test cases for expected validation behavior.

**Section sources**
- [tests/test_config.py:10-38](file://tests/test_config.py#L10-L38)
- [tests/test_config.py:57-88](file://tests/test_config.py#L57-L88)
- [tests/test_runtime_settings.py:11-52](file://tests/test_runtime_settings.py#L11-L52)
- [tests/test_runtime_settings.py:106-118](file://tests/test_runtime_settings.py#L106-L118)

## Security Considerations
Sensitive configuration handling:

- Secrets do not live in `config.py`; they are expected to be provided via environment variables.
- Startup validation masks sensitive fields like Telegram bot token and chat ID in the returned validated configuration dictionary.
- Runtime settings explicitly forbid unknown fields, preventing accidental storage of secrets through malformed requests.
- Runtime settings file is written with restrictive permissions and atomic replacement to reduce exposure and corruption risk.
- Telegram enabling requires both bot token and chat ID to be configured in the private environment; otherwise, enabling Telegram at runtime raises an error.

Best practices:
- Never pass secrets through the settings API payload.
- Keep `.env` and environment variable stores outside version control.
- Restrict filesystem permissions on `DATA_DIR`.
- Audit runtime settings changes and monitor persistence failures.

**Section sources**
- [config.py:1-5](file://config.py#L1-L5)
- [core/config_validator.py:213-214](file://core/config_validator.py#L213-L214)
- [src_tauri/backend/api/routes/schemas.py:570](file://src_tauri/backend/api/routes/schemas.py#L570)
- [core/runtime_settings_store.py:30-42](file://core/runtime_settings_store.py#L30-L42)
- [core/orchestrator.py:206-210](file://core/orchestrator.py#L206-L210)

## Configuration Migration Strategies
Migration guidance for evolving configuration:

- Add new environment variables with sensible defaults in `config.py`.
- Extend `SettingsRequest` with optional fields for runtime settings.
- Add startup validation rules in `core/config_validator.py` for new critical parameters.
- Update effective configuration mapping in `orchestrator.apply_runtime_settings` to merge and apply new settings safely.
- Add tests covering validation, persistence, and live application behavior.
- For breaking changes, prefer deprecation paths: keep old fields temporarily, warn or reject them, and migrate clients to new fields.

Example migration pattern:
1. Define new environment variable with default.
2. Add schema field with validation constraints.
3. Add startup validation rule.
4. Wire into orchestrator effective configuration and live component update.
5. Add tests for invalid and valid inputs.
6. Document the change and update operational runbooks.

**Section sources**
- [config.py:40-141](file://config.py#L40-L141)
- [src_tauri/backend/api/routes/schemas.py:569-614](file://src_tauri/backend/api/routes/schemas.py#L569-L614)
- [core/config_validator.py:14-219](file://core/config_validator.py#L14-L219)
- [core/orchestrator.py:177-257](file://core/orchestrator.py#L177-L257)
- [tests/test_runtime_settings.py:79-118](file://tests/test_runtime_settings.py#L79-L118)

## Conclusion
BlackMarket AI’s configuration system separates immutable startup configuration from mutable runtime settings. Environment variables provide typed defaults, startup validation enforces business rules, and runtime settings use Pydantic schemas for type safety and range validation. The orchestrator applies validated settings atomically and updates live components without restart. Security is addressed through secret-free defaults, masked logging output, forbidden unknown fields, and restrictive file permissions. Tests validate environment helpers, startup rejection rules, schema constraints, and atomic persistence behavior.

[No sources needed since this section summarizes without analyzing specific files]