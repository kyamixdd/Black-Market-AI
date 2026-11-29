# System Management Endpoints

<cite>
**Referenced Files in This Document**   
- [main.py](file://src_tauri/backend/main.py)
- [settings.py](file://src_tauri/backend/api/routes/settings.py)
- [backup.py](file://src_tauri/backend/api/routes/backup.py)
- [diagnostics.py](file://src_tauri/backend/api/routes/diagnostics.py)
- [activity.py](file://src_tauri/backend/api/routes/activity.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
- [orchestrator.py](file://core/orchestrator.py)
- [health_monitor.py](file://core/health_monitor.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
- [config.py](file://config.py)
- [BACKUP_GUIDE.md](file://docs/BACKUP_GUIDE.md)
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
This document describes the system management and administration endpoints for BlackMarket AI. It covers application settings, backup management, diagnostics ingestion, activity/event logging, and system health monitoring. Each endpoint includes HTTP methods, URL patterns, request/response schemas, administrative privileges, and operational guidance. The documentation also explains file-system operations for backups, log rotation considerations, data integrity verification, and how these endpoints relate to the orchestrator lifecycle.

## Project Structure
The FastAPI backend registers multiple routers under the `/api` prefix. System-management-related routes are implemented as separate modules:

- Settings: `/api/settings`
- Backup: `/api/backup`
- Diagnostics: `/api/diagnostics`
- Activity: `/api/activity`
- Health and system status: `/health`, `/api/system/status`

```mermaid
graph TB
Client["Client or Desktop UI"] --> API["FastAPI Backend<br/>/api/*"]
API --> Settings["Settings Router<br/>/api/settings"]
API --> Backup["Backup Router<br/>/api/backup"]
API --> Diagnostics["Diagnostics Router<br/>/api/diagnostics"]
API --> Activity["Activity Router<br/>/api/activity"]
API --> Health["Health Endpoint<br/>/health"]
API --> Status["System Status Endpoint<br/>/api/system/status"]
Settings --> Bridge["Orchestrator Bridge"]
Backup --> DR["Disaster Recovery Manager"]
Diagnostics --> Observability["Observability Logger"]
Activity --> Bridge
Health --> Orchestrator["Orchestrator"]
Status --> Orchestrator
```

**Diagram sources**
- [main.py:350-370](file://src_tauri/backend/main.py#L350-L370)
- [settings.py:17-74](file://src_tauri/backend/api/routes/settings.py#L17-L74)
- [backup.py:15-59](file://src_tauri/backend/api/routes/backup.py#L15-L59)
- [diagnostics.py:14-75](file://src_tauri/backend/api/routes/diagnostics.py#L14-L75)
- [activity.py:9-17](file://src_tauri/backend/api/routes/activity.py#L9-L17)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)

**Section sources**
- [main.py:350-370](file://src_tauri/backend/main.py#L350-L370)

## Core Components
- Settings router provides read and write access to runtime configuration and intelligence configuration.
- Backup router exposes authenticated manual backup creation and a managed backup listing endpoint.
- Diagnostics router ingests frontend diagnostic events with validation and sensitive-data redaction.
- Activity router returns recent system events through the orchestrator bridge.
- Health and system-status endpoints expose component health and metrics collected by the orchestrator’s health monitor.

Administrative privilege model:
- All `/api/*` endpoints require Bearer token authentication unless explicitly marked public.
- Public read-only community endpoints are allowed without authentication; system-management endpoints are not public.
- Remote access is disabled by default; loopback binding is enforced unless remote mode is enabled.

**Section sources**
- [main.py:311-347](file://src_tauri/backend/main.py#L311-L347)
- [main.py:350-370](file://src_tauri/backend/main.py#L350-L370)

## Architecture Overview
The system-management endpoints follow a consistent flow:

1. Request arrives at FastAPI.
2. Global middleware validates rate limits, loopback policy, and Bearer token.
3. Route handler validates input using Pydantic schemas.
4. Handler delegates to the orchestrator bridge or disaster recovery manager.
5. Orchestrator updates live components and health state.
6. Response is returned with structured JSON.

```mermaid
sequenceDiagram
participant Client as "Admin Client"
participant API as "FastAPI /api/*"
participant Auth as "Auth Middleware"
participant Handler as "Route Handler"
participant Bridge as "OrchestratorBridge"
participant Orchestrator as "Orchestrator"
participant Health as "HealthMonitor"
Client->>API : "POST /api/settings"
API->>Auth : "Validate bearer token"
Auth-->>API : "Authenticated"
API->>Handler : "update_settings(request)"
Handler->>Bridge : "update_settings(updates)"
Bridge->>Orchestrator : "apply_runtime_settings()"
Orchestrator->>Health : "check_component(...)"
Orchestrator-->>Bridge : "applied settings"
Bridge-->>Handler : "SettingsResponse"
Handler-->>Client : "200 OK"
```

**Diagram sources**
- [main.py:311-347](file://src_tauri/backend/main.py#L311-L347)
- [settings.py:27-44](file://src_tauri/backend/api/routes/settings.py#L27-L44)
- [orchestrator.py:151-257](file://core/orchestrator.py#L151-L257)
- [health_monitor.py:24-48](file://core/health_monitor.py#L24-L48)

## Detailed Component Analysis

### Application Settings Endpoints

#### GET /api/settings
- Purpose: Retrieve current runtime settings.
- Authentication: Required (Bearer token).
- Response schema: `SettingsResponse`.
- Notes: Returns effective settings including market toggles, risk controls, position limits, Telegram flags, and autonomous trading flags.

#### POST /api/settings
- Purpose: Validate, persist, and apply runtime settings.
- Authentication: Required (Bearer token).
- Request schema: `SettingsRequest`.
- Behavior:
  - Applies validated settings to the orchestrator.
  - Triggers spot/futures discovery when enabled.
  - Persists symbol registry after discovery.
  - Raises validation errors for invalid combinations.
- Response schema: `SettingsResponse`.

#### GET /api/settings/intelligence
- Purpose: Get current intelligence configuration.
- Authentication: Required (Bearer token).
- Response schema: `IntelligenceConfig`.

#### PUT /api/settings/intelligence
- Purpose: Update intelligence configuration safely.
- Authentication: Required (Bearer token).
- Request schema: `IntelligenceConfigRequest`.
- Behavior: Merges defaults from selected mode, validates, persists, and returns updated configuration.

Example configuration update:
- Update risk per trade, maximum daily loss, maximum total open risk, leverage, position size, asset exposure, and position counts.
- Toggle spot and futures markets.
- Enable or disable autonomous paper trading.
- Configure Telegram notification preferences.

Security and validation highlights:
- Timeframes must be supported values.
- Risk relationships are validated to prevent unsafe combinations.
- Balance changes are blocked after trading activity exists.

**Section sources**
- [settings.py:17-74](file://src_tauri/backend/api/routes/settings.py#L17-L74)
- [schemas.py:569-640](file://src_tauri/backend/api/routes/schemas.py#L569-L640)
- [orchestrator.py:151-257](file://core/orchestrator.py#L151-L257)

### Backup Management Endpoints

#### POST /api/backup/create
- Purpose: Create a consistent, integrity-checked SQLite backup.
- Authentication: Required (Bearer token).
- Request schema: `BackupRequest` with a description field.
- Behavior:
  - Uses `DatabaseBackupManager` with configured backup directory.
  - Creates compressed or uncompressed backup via SQLite backup API.
  - Validates backup integrity.
  - Includes runtime settings sidecar when available.
  - Writes metadata manifest with checksums and timestamps.
- Response fields:
  - `status`: `"created"`
  - `filename`: Managed backup filename
  - `metadata`: Manifest containing format version, creation time, description, database name, compression flag, backup file name, size, SHA-256 checksum, integrity result, and optional settings metadata.

#### GET /api/backup/list
- Purpose: List managed backups without exposing arbitrary filesystem paths.
- Authentication: Required (Bearer token).
- Response schema: Object with `backups` array.
- Each entry contains:
  - `filename`
  - `size_bytes`
  - `metadata` (if available)

File-system operations and retention:
- Backups are stored under the configured backup directory.
- Old backups beyond the configured maximum are pruned together with their manifests and settings sidecars.
- Metadata files use atomic replacement to avoid partial writes.

Data integrity verification:
- Backup integrity uses SQLite `PRAGMA integrity_check`.
- Manifest validation checks filename, checksum, size, and optional settings file consistency.

Restore procedure:
- Restore is intentionally not exposed as an arbitrary-path HTTP endpoint.
- Use the application’s restore method from a trusted maintenance script while the application is stopped.
- Verify integrity before restoring and retain original database until validation succeeds.

Operational checklist:
- Confirm active database path.
- Confirm latest automatic backup exists.
- Validate backup integrity on a copy.
- Include models, registry, settings, and logs.
- Store encrypted or access-controlled secondary copies.
- Perform periodic restore drills.

**Section sources**
- [backup.py:15-59](file://src_tauri/backend/api/routes/backup.py#L15-L59)
- [disaster_recovery.py:45-166](file://core/disaster_recovery.py#L45-L166)
- [disaster_recovery.py:252-263](file://core/disaster_recovery.py#L252-L263)
- [disaster_recovery.py:265-376](file://core/disaster_recovery.py#L265-L376)
- [config.py:122-125](file://config.py#L122-L125)
- [BACKUP_GUIDE.md:1-105](file://docs/BACKUP_GUIDE.md#L1-L105)

### Diagnostics Ingestion Endpoint

#### POST /api/diagnostics/frontend
- Purpose: Ingest frontend diagnostic events for observability.
- Authentication: Required (Bearer token).
- Request schema: `FrontendDiagnosticBatch` containing up to 50 events.
- Event schema: `FrontendDiagnosticEvent` with fields such as id, timestamp, level, event, operation, status, duration_ms, endpoint, status_code, detail, and recommendation.
- Behavior:
  - Validates endpoint as path-only without query or fragment.
  - Redacts sensitive text in diagnostic fields.
  - Logs structured events via observability logger.
- Response: Accepted count of events.

Example diagnostic payload:
- Log a failed API call with endpoint path, HTTP status code, error detail, and recommended action.

**Section sources**
- [diagnostics.py:14-75](file://src_tauri/backend/api/routes/diagnostics.py#L14-L75)

### Activity and System Events Endpoint

#### GET /api/activity
- Purpose: Retrieve recent system events.
- Authentication: Required (Bearer token).
- Query parameters:
  - `limit`: Number of events to return, between 1 and 1000.
- Response schema: `SystemEventListResponse` with `events` array and `total` count.
- Each event follows `SystemEventResponse`, including event_id, event_type, timestamp, source, symbol, market, and payload.

Use cases:
- Review autonomous decisions, signal lifecycle, risk alerts, and system health transitions.
- Correlate failures with upstream requests and downstream component states.

**Section sources**
- [activity.py:9-17](file://src_tauri/backend/api/routes/activity.py#L9-L17)
- [schemas.py:437-463](file://src_tauri/backend/api/routes/schemas.py#L437-L463)

### Health and System Status Endpoints

#### GET /health
- Purpose: Lightweight health check for orchestration readiness.
- Authentication: Not required for basic readiness, but internal components may still require authentication for other endpoints.
- Response schema: `HealthResponse` with fields such as status, backend_ready, websocket_connected, database_connected, market_data_active, learning_active, paper_trading_active, uptime_seconds, and version.

#### GET /api/system/status
- Purpose: Detailed system status including component health and metrics.
- Authentication: Required (Bearer token).
- Response schema: `SystemHealthResponse` with status, components, metrics, and uptime_seconds.
- Component health is maintained by `HealthMonitor` and refreshed by the orchestrator.

Component coverage:
- Database initialization and connectivity.
- Market scanner health and failure counts.
- Exchange WebSocket state.
- Learning model availability and training state.
- Paper trading enablement and autonomous entries.
- Drift monitor status and database diagnostics.

**Section sources**
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [schemas.py:430-435](file://src_tauri/backend/api/routes/schemas.py#L430-L435)
- [schemas.py:642-652](file://src_tauri/backend/api/routes/schemas.py#L642-L652)

## Dependency Analysis
The following diagram shows how system-management endpoints depend on core components:

```mermaid
graph LR
Settings["/api/settings"] --> Bridge["OrchestratorBridge"]
Activity["/api/activity"] --> Bridge
Bridge --> Orchestrator["Orchestrator"]
Orchestrator --> Health["HealthMonitor"]
Backup["/api/backup"] --> DR["DatabaseBackupManager"]
DR --> Config["BACKUP_DIR"]
Diagnostics["/api/diagnostics"] --> Observability["log_event"]
HealthEndpoint["/health"] --> Orchestrator
StatusEndpoint["/api/system/status"] --> Orchestrator
```

**Diagram sources**
- [settings.py:7-15](file://src_tauri/backend/api/routes/settings.py#L7-L15)
- [activity.py:6-7](file://src_tauri/backend/api/routes/activity.py#L6-L7)
- [backup.py:11-12](file://src_tauri/backend/api/routes/backup.py#L11-L12)
- [diagnostics.py:11-11](file://src_tauri/backend/api/routes/diagnostics.py#L11-L11)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [config.py:122-125](file://config.py#L122-L125)

**Section sources**
- [settings.py:7-15](file://src_tauri/backend/api/routes/settings.py#L7-L15)
- [activity.py:6-7](file://src_tauri/backend/api/routes/activity.py#L6-L7)
- [backup.py:11-12](file://src_tauri/backend/api/routes/backup.py#L11-L12)
- [diagnostics.py:11-11](file://src_tauri/backend/api/routes/diagnostics.py#L11-L11)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [config.py:122-125](file://config.py#L122-L125)

## Performance Considerations
- Settings updates perform full effective configuration validation before mutating live components, preventing inconsistent runtime state.
- Backup creation uses SQLite’s online backup API and verifies integrity immediately; compressed backups reduce storage but add decompression overhead during validation.
- Diagnostic ingestion batches events and redacts sensitive text to minimize log noise and protect confidentiality.
- Health status refresh aggregates scanner, WebSocket, learning, and drift-monitor metrics efficiently.
- Rate limiting protects against excessive administrative calls.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

Common issues and resolutions:

- Settings update fails with validation error:
  - Check timeframe values and risk relationship constraints.
  - Ensure balance changes are not attempted after trading activity.
  - Inspect response detail for exact validation message.

- Backup creation fails:
  - Confirm the application database is ready.
  - Check backup directory permissions and disk space.
  - Inspect backend logs for integrity-check failures.
  - Validate the created backup using the documented integrity procedure.

- Backup list returns incomplete metadata:
  - Missing or unreadable metadata indicates a partial manifest or permission issue.
  - Re-create the backup and verify manifest presence.

- Diagnostics ingestion rejected:
  - Ensure endpoint values are path-only without query strings or fragments.
  - Keep event payloads within length limits.
  - Avoid sending secrets in detail or recommendation fields.

- Activity endpoint returns fewer events than expected:
  - Adjust the limit parameter within allowed bounds.
  - Verify that events are being persisted by the orchestrator.

- Health status shows degraded components:
  - Inspect component details for scanner, WebSocket, learning model, or paper-trading status.
  - Correlate with system events and backend logs.

Log rotation policies:
- The repository defines a log directory but does not implement application-level log rotation in the referenced files.
- Use operating-system tools or external log rotators to manage log growth.
- Preserve relevant logs during incident diagnosis and before cleanup.

Data integrity verification:
- Run SQLite integrity checks against backups and restored databases.
- Validate manifests and checksums before replacing the live database.
- Retain original database and backups until application-level validation completes.

**Section sources**
- [settings.py:27-44](file://src_tauri/backend/api/routes/settings.py#L27-L44)
- [backup.py:20-59](file://src_tauri/backend/api/routes/backup.py#L20-L59)
- [diagnostics.py:32-42](file://src_tauri/backend/api/routes/diagnostics.py#L32-L42)
- [activity.py:12-17](file://src_tauri/backend/api/routes/activity.py#L12-L17)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [config.py:132-137](file://config.py#L132-L137)
- [BACKUP_GUIDE.md:33-87](file://docs/BACKUP_GUIDE.md#L33-L87)

## Conclusion
The system-management endpoints provide secure, validated interfaces for configuring runtime behavior, creating verified backups, ingesting diagnostics, reviewing system events, and monitoring health. Administrative access is protected by Bearer tokens and loopback restrictions. Backups include integrity verification and metadata manifests, while health endpoints expose component-level diagnostics. For reliable operations, follow the backup and restore procedures, validate integrity before restoration, and use activity and health endpoints for ongoing operational visibility.