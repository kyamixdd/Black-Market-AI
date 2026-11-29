---
kind: error_handling
name: Error Handling in BlackMarket AI — FastAPI HTTPException + Domain Exceptions
category: error_handling
scope:
    - '**'
source_files:
    - src_tauri/backend/main.py
    - core/config_validator.py
    - core/controlled_evolution.py
    - src_tauri/backend/api/routes/evolution.py
    - src_tauri/backend/api/routes/community.py
    - src_tauri/backend/api/routes/assistant.py
    - src_tauri/backend/api/routes/backup.py
    - exchange/websocket_manager.py
    - tests/test_backend_error_handling.py
---

# Error Handling in BlackMarket AI

## Approach Overview

BlackMarket AI uses a layered error-handling strategy across its Python backend (FastAPI/Starlette) and Rust Tauri frontend:

1. **Domain-layer exceptions** — custom `Exception` subclasses raised by business logic (e.g. `ConfigValidationError`).
2. **Standard-library sentinel exceptions** — `ValueError`, `KeyError`, `PermissionError`, `RuntimeError` raised directly from domain code.
3. **FastAPI `HTTPException`** — the sole transport-layer error type used by every API route to map domain failures to HTTP status codes.
4. **Global exception handler** — a single `@app.exception_handler(Exception)` that logs full tracebacks locally and returns a sanitized `{"error": "Internal server error"}` JSON body, never leaking internal details.
5. **Structured logging via `log_event` / `logger.exception`** — every request is wrapped in an observability middleware that records method, path, status code, duration, and exception type; unhandled exceptions are logged with full traceback before being converted to 500.
6. **Rust side** — no `panic!`-based error handling observed; Tauri Rust code (`src_tauri/src/*.rs`) is thin glue that delegates to the embedded Python process.

## Key Files and Packages

| File | Role |
|---|---|
| `src_tauri/backend/main.py` | FastAPI app, global exception handler, HTTP middleware (auth, rate-limit, observability), SSE/WebSocket error paths |
| `core/config_validator.py` | Defines `ConfigValidationError`; central startup validation that raises on invalid config |
| `core/orchestrator.py` | Orchestrator lifecycle; converts lower-level failures into `RuntimeError` during startup |
| `core/controlled_evolution.py` | Raises `ValueError`, `PermissionError`, `KeyError`, `RuntimeError` as domain invariants |
| `src_tauri/backend/api/routes/*.py` | Route handlers that translate domain exceptions into `HTTPException(status_code=...)` |
| `tests/test_backend_error_handling.py` | Regression test asserting the global handler does not leak secrets or stack traces |
| `exchange/websocket_manager.py` | Swallows low-level WebSocket errors with bare `except Exception:` |

## Architecture and Conventions

### Startup-phase failures
Startup is defensive: `validate_config_or_exit()` wraps `validate_config()` and calls `sys.exit(1)` on `ConfigValidationError`. Database integrity checks raise `RuntimeError` if SQLite reports corruption. The orchestrator's `initialize()` path raises `RuntimeError` for unreadable evolution state or invalid schemas. These are all fatal — they prevent the server from starting rather than returning a response.

### Request-phase failures
Route handlers follow a consistent pattern:

- Validate inputs → raise `ValueError` (domain).
- Catch domain exceptions → wrap in `HTTPException(status_code=422, detail=str(exc))`.
- Missing resources → raise `HTTPException(status_code=404, detail="...")`.
- Authorization failures → raise `HTTPException(status_code=401, detail="Authentication required")` or `403`.
- Capacity limits → raise `HTTPException(status_code=429, detail="...")`.
- Internal failures → raise `HTTPException(status_code=500, detail="...inspect backend logs.")`.

The `evolution.py` routes demonstrate the canonical mapping:

```
ValueError          → 422 (validation)
PermissionError     → 403 (forbidden)
KeyError            → 404 (not found)
ValueError (conflict) → 409 (already exists)
RuntimeError        → 422 (business rule)
```

### Global safety net
`global_exception_handler` in `main.py` is registered with `@app.exception_handler(Exception)`. It:

1. Logs the full exception via `logger.exception(...)` including traceback.
2. Returns `JSONResponse(status_code=500, content={"error": "Internal server error"})`.
3. Never includes `exc.__traceback__`, `str(exc)`, or any internal state in the response body.

A dedicated regression test (`tests/test_backend_error_handling.py`) asserts that a `RuntimeError("private database path C:\\Users\\example\\secret.db")` produces exactly `b'{"error":"Internal server error"}'` and does not contain `secret.db`.

### Observability middleware
Two HTTP middlewares sit around every request:

- `request_observability`: assigns a per-request `x-request-id`, measures latency, logs outcome at INFO/WARNING/ERROR based on status code, and re-raises exceptions so the global handler can log them.
- `require_local_api_auth`: enforces loopback-only access, Bearer-token auth, and per-client rate limiting (fixed-window sliding counter). Rate-limited requests return `429` with `Retry-After`; unauthorized requests return `401`; disabled remote API returns `403`.

### WebSocket and SSE error handling
WebSocket connections enforce authentication within a 5-second timeout. Errors are handled by closing with specific close codes:

- `4401` — Authentication required
- `4408` — Authentication timed out
- `4403` — Loopback clients only
- `4429` — Connection rate limit exceeded
- `1011` — Auth not configured
- `1013` — Backend starting

SSE streaming drops events when the queue is full rather than blocking the event bus, and sends keep-alive pings on timeout.

### Domain exception taxonomy
No unified base error class exists beyond the standard `Exception`. Domain code raises:

- `ConfigValidationError` — configuration validation failure (custom, in `core/config_validator.py`).
- `ValueError` — invalid input, out-of-range values, schema mismatches.
- `KeyError` — missing resource (proposal, version, memory entry).
- `PermissionError` — explicit human approval required (evolution gates).
- `RuntimeError` — unexpected runtime conditions (unsupported mode, unreadable state, startup failures).

These are intentionally Python built-ins rather than a custom hierarchy, making them easy to catch and map to HTTP codes in routes.

### Frontend (Tauri/Rust)
The Rust Tauri layer (`blackmarket-desktop/src-tauri/src/`) is minimal glue. No `panic!` usage or custom error types were observed in the scanned files; errors propagate through the Python subprocess boundary and surface to the React UI via the FastAPI error responses described above.

## Conventions and Constraints

- **Transport errors go through `HTTPException`** — route handlers do not return raw tuples or `JSONResponse` for error cases; they raise `HTTPException` with explicit status codes and human-readable `detail` strings.
- **Domain code raises standard exceptions** — `ValueError`, `KeyError`, `PermissionError`, `RuntimeError` are the canonical domain error signals; routes translate them to HTTP codes.
- **Custom exception classes are rare** — only `ConfigValidationError` exists as a domain-specific exception subclass.
- **Unhandled exceptions are never leaked** — the global exception handler strips all diagnostic data from the response body; only structured logs retain tracebacks.
- **Rate limiting returns 429 with `Retry-After`** — both HTTP and WebSocket endpoints use this convention.
- **Startup failures exit the process** — `validate_config_or_exit` calls `sys.exit(1)` on config errors; database integrity and orchestrator initialization raise `RuntimeError` which terminates the server.
- **WebSocket close codes are semantic** — distinct numeric codes distinguish auth failure, timeout, loopback restriction, capacity, and service-unavailable conditions.
- **Observability is mandatory** — the `request_observability` middleware ensures every request is logged with `request_id`, method, path, status code, duration, and outcome regardless of success or failure.
- **Tests assert non-leakage** — `test_backend_error_handling.py` is a regression guard against accidental exposure of internal exception messages in API responses.