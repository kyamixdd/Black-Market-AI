---
kind: configuration_system
name: Environment-Driven Configuration with Pydantic Runtime Profiles and Atomic Persistence
category: configuration_system
scope:
    - '**'
source_files:
    - config.py
    - core/config_validator.py
    - core/intelligence_config.py
    - core/runtime_settings_store.py
    - main.py
    - blackmarket-web/.env.example
    - blackmarket-desktop/src-tauri/tauri.conf.json
---

## Overview

BlackMarket AI uses a layered, environment-first configuration system. The Python backend loads all runtime settings from environment variables (with sensible defaults), validates them at startup, and persists only non-secret "runtime" preferences to an atomic JSON file. A separate Pydantic-based subsystem provides validated, mode-switchable intelligence profiles that can be overridden by environment variables and persisted atomically.

The desktop (Tauri) and web (Next.js) frontends each have their own `.env`-based configuration for app packaging and API connectivity.

## Layering and precedence

### 1. Environment variables — primary source
All application settings are read from `os.environ` via small helpers in `config.py`:

- `_env_str(name, default)` — string
- `_env_bool(name, default)` — accepts `1/true/yes/on` and `0/false/no/off`, raises `ValueError` on invalid values
- `_env_int(name, default)` — integer
- `_env_float(name, default)` — float

Key groups of env vars (all names are uppercase, underscore-separated):

| Group | Variables | Purpose |
|---|---|---|
| App identity | `APP_NAME`, `APP_ENV`, `LOG_LEVEL` | App name, deployment environment, log level |
| Market scanning | `SPOT_ENABLED`, `USDM_FUTURES_ENABLED`, `SCAN_ALL_ELIGIBLE_SYMBOLS`, `TIMEFRAMES` | Which exchanges/timeframes to scan |
| Paper capital | `SPOT_INITIAL_BALANCE`, `FUTURES_INITIAL_BALANCE`, `PAPER_TRADING_ENABLED`, `REAL_TRADING_ENABLED` | Initial balances and trading mode |
| Risk | `RISK_PER_TRADE_PCT`, `RISK_MAX_DAILY_LOSS_PCT`, `RISK_MAX_TOTAL_OPEN_PCT`, `RISK_MAX_LEVERAGE`, `RISK_MAX_POSITION_SIZE_PCT`, `RISK_MAX_ASSET_EXPOSURE_PCT`, `MAX_SPOT_POSITIONS`, `MAX_FUTURES_POSITIONS` | Position sizing and exposure limits |
| Learning / ML | `LEARNING_MODE`, `ML_ENABLED`, `ADAPTIVE_LEARNING_ENABLED`, `AUTO_MODEL_TRAINING`, `AUTO_PAPER_TRADING_ENABLED`, `MODEL_VALIDATION_REQUIRED`, `MIN_VALIDATION_ACCURACY`, `MIN_VALIDATION_F1`, `VALIDATION_METRIC`, `PREDICTION_HORIZON_MINUTES`, `WALK_FORWARD_MIN_SAMPLES`, `MODEL_RETRAIN_MIN_DAYS`, `DATASET_VERSION_PREFIX` | ML pipeline behavior |
| River online learning | `RIVER_LEARNING_RATE`, `RIVER_GRACE_PERIOD` | Online model parameters |
| Telegram | `TELEGRAM_ENABLED`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Notification channel |
| Database | `DATABASE_URL` | SQLAlchemy connection URL |
| System safety | `SIGNAL_STALE_SECONDS`, `AUTO_RECOVERY_ENABLED`, `MODEL_ROLLBACK_ENABLED` | Resilience flags |
| Scanner/websocket limits | `MAX_WEBSOCKET_CONNECTIONS`, `MAX_STREAMS_PER_CONNECTION`, `MAX_CONCURRENT_SCANS`, `SCANNER_ANALYSIS_BATCH_SIZE`, `SCANNER_STREAM_SYMBOL_LIMIT`, `MIN_NOTIONAL`, `SIGNAL_DEDUP_WINDOW_SECONDS` | Resource caps |
| Paths | `BLACKMARKET_DATA_DIR`, `BLACKMARKET_MODELS_DIR`, `BLACKMARKET_LOG_DIR` | Override data/models/logs directories |
| Intelligence profile | `BLACKMARKET_INTELLIGENCE_MODE` | Overrides persisted intelligence mode |

`.env` files are loaded via `python-dotenv` (`load_dotenv()`) before any config is imported, in both the main entry point (`main.py`) and the Tauri backend (`src_tauri/backend/main.py`).

### 2. Startup validation
`core/config_validator.validate_config_or_exit()` runs at process start (called from `main.py` line 49). It collects errors and warnings across every group above and raises `ConfigValidationError` (which causes `sys.exit(1)`). Validation rules include:

- `APP_ENV` must be one of `{development, staging, production, test}`
- `LOG_LEVEL` must be one of `{DEBUG, INFO, WARNING, ERROR, CRITICAL}`
- At least one of `SPOT_ENABLED` or `USDM_FUTURES_ENABLED` must be true
- `TIMEFRAMES` entries must be members of `SUPPORTED_TIMEFRAMES`
- `SPOT_INITIAL_BALANCE` and `FUTURES_INITIAL_BALANCE` must be positive
- `REAL_TRADING_ENABLED` is rejected outright (paper-trading only)
- Risk percentages are bounded: per-trade ≤ 10%, daily loss ≤ 20%, total open ≤ 50%; leverage between 1–20
- `LEARNING_MODE` must be one of `{hybrid, ml_only, rule_only}`
- When `MODEL_VALIDATION_REQUIRED` is set, accuracy ∈ [0.5, 1.0], F1 ∈ [0.0, 1.0], metric ∈ {f1, accuracy, precision, recall}
- River learning rate ∈ [0.001, 1.0], grace period ≥ 1
- If `TELEGRAM_ENABLED=true`, both token and chat ID are required
- `DATABASE_URL` must use the `sqlite:///` scheme
- Scanner/websocket minimums ≥ 1
- Several thresholds emit warnings when too low (e.g., `SIGNAL_STALE_SECONDS < 5`, `WALK_FORWARD_MIN_SAMPLES < 100`)

### 3. Runtime persistence (non-secret settings)
`core/runtime_settings_store.py` provides `load_runtime_settings()` and `save_runtime_settings()` backed by `data/runtime_settings.json`.

Persistence is atomic and secure:
- Writes go through `tempfile.mkstemp` into a `.runtime-settings-*.tmp` file
- File permissions are set to `0o600` (owner-only read/write)
- `os.fsync` is called before `os.replace` for durability
- On completion, the temp file is atomically renamed over the target
- Corrupt or non-dict payloads raise `RuntimeError`

Only non-secret fields are persisted; secrets stay in environment variables.

### 4. Intelligence profile configuration
`core/intelligence_config.py` defines a Pydantic `IntelligenceConfig(BaseModel)` with `extra="forbid"` and `frozen=True`:

```python
class IntelligenceMode(str, Enum):
    BALANCED = "balanced"
    FAST = "fast"
    RESEARCH = "research"
    CONSERVATIVE = "conservative"
```

Each mode has preset defaults in `_MODE_DEFAULTS` (e.g., `FAST` sets `max_tool_calls=1`, `memory_enabled=False`, `provider_enabled=False`, `response_detail="brief"`).

Precedence in `load_intelligence_config()` is explicit (documented in docstring):

> explicit overrides > environment > persisted values > preset

The function resolves the effective mode as: `overrides.get("mode")` → `os.environ["BLACKMARKET_INTELLIGENCE_MODE"]` → persisted value → preset. It then merges persisted config dict and overrides onto the preset, validates via `IntelligenceConfig.model_validate(values)`, and caches the result with `@lru_cache(maxsize=1)` under `get_runtime_intelligence_config()`. `reload_runtime_intelligence_config()` clears the cache.

## Frontend configuration

### Desktop (Tauri)
`blackmarket-desktop/src-tauri/tauri.conf.json` configures the packaged app: product name, version, window dimensions, CSP policy, bundle targets (`nsis`), and embedded backend resources. This is build-time configuration, not runtime user configuration.

### Web (Next.js)
`blackmarket-web/.env.example` documents three server-side env vars:
- `BLACKMARKET_BACKEND_URL` — HTTPS base URL of the backend
- `BLACKMARKET_SESSION_SECRET` — anonymous browser identity signing key
- `BLACKMARKET_API_TOKEN` — bearer token for authenticating to the backend

These are consumed by Next.js API routes and the frontend's backend client.

## Boot sequence

1. `main.py` calls `load_dotenv()` (loads `.env` if present)
2. Imports `config.py` (reads env vars, creates directories)
3. Calls `validate_config_or_exit()` (validates and exits on failure)
4. Initializes database, orchestrator, event bus, signal handlers

## Conventions and constraints

- **All Python application settings come from environment variables** — `config.py` contains no mutable state beyond module-level constants derived from `os.environ`.
- **Boolean env vars accept normalized strings**: `1/true/yes/on` → True, `0/false/no/off` → False; anything else raises `ValueError`.
- **Secrets never live in code or persisted files** — Telegram tokens, chat IDs, and DB URLs are env-only; persisted runtime settings explicitly exclude secrets.
- **Persisted settings are atomic** — write via temp file + `os.replace` + `fsync` + `0o600` permissions.
- **Configuration is validated at process start** and failures abort the process via `sys.exit(1)`.
- **Intelligence profiles follow a strict precedence chain**: explicit override > `BLACKMARKET_INTELLIGENCE_MODE` env var > persisted JSON > built-in preset.
- **Pydantic models enforce schema integrity** for intelligence config (`extra="forbid"`, `frozen=True`, field validators).
- **Paths are created lazily at import time** — `config.py` ensures `DATA_DIR`, `HISTORICAL_DIR`, `CACHE_DIR`, `BACKUP_DIR`, `MODELS_DIR`, `LOG_DIR` exist.
- **Frontend configs are separate from backend configs** — Tauri uses `tauri.conf.json`; Next.js uses `.env*` files documented in `.env.example`.