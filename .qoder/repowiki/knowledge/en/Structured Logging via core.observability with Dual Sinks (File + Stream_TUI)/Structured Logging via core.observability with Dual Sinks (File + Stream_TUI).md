---
kind: logging_system
name: Structured Logging via core.observability with Dual Sinks (File + Stream/TUI)
category: logging_system
scope:
    - '**'
source_files:
    - core/observability.py
    - main.py
    - terminal/dashboard.py
    - database/connection.py
    - core/event_bus.py
    - core/orchestrator.py
    - core/health_monitor.py
    - config.py
---

## What system/approach is used

BlackMarket AI uses Python's stdlib `logging` module as the logging framework, layered with a small in-repo structured-logging helper (`core/observability.py`). There are two output paths:

1. **Headless / Tauri backend mode** — `main._configure_logging()` installs a `logging.FileHandler` writing to `logs/blackmarket.log` and optionally a `StreamHandler(sys.stdout)` when not running in TUI mode. The format is plain text: `%(asctime)s | %(levelname)-8s | %(name)s | %(message)s`. Log level comes from the `LOG_LEVEL` config value.
2. **TUI dashboard mode** — after the file handler is installed by `_configure_logging`, `terminal.dashboard.DashboardLogHandler` is attached to the root logger to render log lines into the terminal UI.
3. **Structured JSON events** — `core.observability.configure_structured_logging()` can install a `JsonLogFormatter` on the root logger that emits one compact JSON object per record. It also redacts sensitive strings via regex patterns for `authorization`, `api_key`, `access_token`, `refresh_token`, `password`, `secret`, `credential`, `token`. This path is available but is separate from the default `main._configure_logging()` setup; it does not replace the file/stream handlers unless explicitly called.

No third-party logging library (structlog, loguru, Sentry, etc.) is imported anywhere in the application code.

## Key files and packages

- `core/observability.py` — defines `JsonLogFormatter`, `configure_structured_logging()`, `log_event()`, `SQLWriteObserver`, and `instrument_sql_engine()`.
- `main.py` — entry point that calls `_configure_logging()` to set up the file + optional stdout sink and attaches `DashboardLogHandler` in TUI mode.
- `terminal/dashboard.py` — provides `DashboardLogHandler` which consumes `logging` records and renders them in the TUI.
- `database/connection.py` — wires `instrument_sql_engine()` onto the SQLAlchemy engine so write activity is observed and emitted as structured logs under the `database.write` logger.
- `core/event_bus.py`, `core/orchestrator.py`, `core/health_monitor.py` — consume `log_event` for domain events.
- `config.py` — supplies `LOG_LEVEL` consumed by `_configure_logging()`.
- `logs/blackmarket.log` — default log file path.

## Architecture and conventions

### Logger naming
Every module follows the standard pattern:
```python
import logging
logger = logging.getLogger(__name__)
```
This produces hierarchical names such as `core.event_bus`, `exchange.spot_client`, `database.connection`, etc.

### Structured event API
Domain code should prefer `core.observability.log_event(logger, level, event_name, **fields)` over raw `logger.info(...)` when emitting machine-parseable events. The function:
- Filters out keys whose lowercase name is in `{token, password, secret, authorization, api_key, access_token, refresh_token, credential}`.
- Redacts string values through `redact_sensitive_text()` before passing them to the underlying logger.
- Injects an `event` field into the `extra` dict so the formatter can surface it.

### SQL write observability
`instrument_sql_engine(engine)` attaches SQLAlchemy `before_cursor_execute` / `after_cursor_execute` / `handle_error` listeners. It parses only the operation type (`INSERT|UPDATE|DELETE|REPLACE`) and table name from the statement via regex — bound parameters and full SQL text are intentionally never logged. Successful writes are aggregated in a thread-safe `SQLWriteObserver` window (flushed every 10 seconds or on force) and emitted as a single `database_write_batch_summary` event under `logging.getLogger("database.write")`; failures emit `database_write_failed` immediately at ERROR level.

### Secret redaction
Two layers protect secrets:
- `JsonLogFormatter.redact_sensitive_text()` applies three compiled regexes against both the message and any string-valued extra fields.
- `log_event()` additionally drops entire fields whose key matches the sensitive-key whitelist.

### Log levels
The default runtime level is controlled by `config.LOG_LEVEL` and applied via `getattr(logging, LOG_LEVEL)`. The `configure_structured_logging(level="INFO")` helper accepts a string level and sets the root logger accordingly.

### Sinks
- File sink: `logs/blackmarket.log` (UTF-8), always present.
- Stdout sink: added when `tui=False`.
- TUI sink: `DashboardLogHandler` appended only in TUI mode.
- Optional JSON sink: installed by `configure_structured_logging()` if called; it reuses existing handlers and just replaces their formatter.

## Conventions and constraints

- **Convention**: Modules create a module-level `logger = logging.getLogger(__name__)` and use it for all log output. Observed across `core/*`, `database/*`, `exchange/*`, `intelligence/*`, `paper_trading/*`, `strategies/*`, `learning/*`, `monitoring/*`, `notifications/*`, `risk/*`, `market/*`, `src_tauri/backend/*`.
- **Convention**: Domain events go through `core.observability.log_event` rather than ad-hoc `logger.info` calls, carrying an `event` string plus bounded, non-sensitive keyword fields.
- **Constraint**: Sensitive field names (`token`, `password`, `secret`, `authorization`, `api_key`, `access_token`, `refresh_token`, `credential`) are stripped from structured event payloads by `log_event`.
- **Constraint**: String values in log messages and extra fields are passed through `redact_sensitive_text`, which masks bearer tokens and common secret assignments via regex.
- **Constraint**: SQL statements are never fully logged; only the parsed operation and table name are recorded by `SQLWriteObserver`.
- **Constraint**: The default process-wide logging configuration is established once in `main._configure_logging()` using `logging.basicConfig(..., force=True)`, which resets any prior handlers.
- **Constraint**: In TUI mode, `DashboardLogHandler` is attached to the root logger after the file/stdout handlers are already configured, and removed in the `finally` block of `main.main()`.
- **Constraint**: The structured JSON formatter is independent of the default file/stdout configuration; calling `configure_structured_logging()` does not add a new handler — it either adds a stream handler (if none exist) or re-formats existing handlers.