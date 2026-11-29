# Monitoring & Observability

<cite>
**Referenced Files in This Document**   
- [health_monitor.py](file://core/health_monitor.py)
- [observability.py](file://core/observability.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
- [main.py](file://src_tauri/backend/main.py)
- [diagnostics.py](file://src_tauri/backend/api/routes/diagnostics.py)
- [activity.py](file://src_tauri/backend/api/routes/activity.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [backend.rs](file://blackmarket-desktop/src-tauri/src/backend.rs)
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
This document explains the monitoring and observability systems that provide visibility into Black Market AI operations. It covers health monitoring, structured logging, performance drift detection, diagnostic ingestion, API exposure for operational status, log redaction, and integration points with the desktop backend. The goal is to help operators understand how subsystem health is tracked, how logs and metrics are collected, how alerts are generated, and how to extend or integrate these capabilities with external monitoring platforms.

## Project Structure
The monitoring and observability features are implemented across several modules:

- Core health tracking: `core/health_monitor.py`
- Structured logging, SQL write observation, and sensitive data redaction: `core/observability.py`
- Performance drift and reliability alerting: `monitoring/drift_monitor.py`
- Backend API endpoints exposing health, diagnostics, activity, and system status: `src_tauri/backend/main.py`, `src_tauri/backend/api/routes/diagnostics.py`, `src_tauri/backend/api/routes/activity.py`
- Bridge layer aggregating orchestrator state for APIs: `src_tauri/backend/bridge/orchestrator_bridge.py`
- Desktop-side log tailing and redaction: `blackmarket-desktop/src-tauri/src/backend.rs`

```mermaid
graph TB
subgraph "Backend API"
Health["GET /health"]
SystemStatus["GET /api/system/status"]
Diagnostics["POST /api/diagnostics/frontend"]
Activity["GET /api/activity"]
end
subgraph "Core Monitoring"
HealthMonitor["HealthMonitor"]
DriftMonitor["DriftMonitor"]
Observability["Structured Logging<br/>SQL Write Observer"]
end
subgraph "Bridge Layer"
OrchestratorBridge["OrchestratorBridge"]
end
subgraph "Desktop"
DesktopLogTail["Desktop Log Tailer"]
end
Health --> HealthMonitor
SystemStatus --> HealthMonitor
Diagnostics --> Observability
Activity --> OrchestratorBridge
OrchestratorBridge --> HealthMonitor
HealthMonitor --> Observability
DriftMonitor --> Observability
DesktopLogTail --> Observability
```

**Diagram sources**
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [main.py:537-550](file://src_tauri/backend/main.py#L537-L550)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [activity.py:12-16](file://src_tauri/backend/api/routes/activity.py#L12-L16)
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)
- [drift_monitor.py:136-278](file://monitoring/drift_monitor.py#L136-L278)
- [observability.py:36-78](file://core/observability.py#L36-L78)
- [backend.rs:1018-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L1018-L1050)

**Section sources**
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)
- [observability.py:36-78](file://core/observability.py#L36-L78)
- [drift_monitor.py:136-278](file://monitoring/drift_monitor.py#L136-L278)
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [activity.py:12-16](file://src_tauri/backend/api/routes/activity.py#L12-L16)
- [backend.rs:1018-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L1018-L1050)

## Core Components
This section summarizes the primary building blocks used for monitoring and observability.

- HealthMonitor tracks component health, aggregates metrics, computes overall status, and emits structured events when component states change.
- Observability provides structured JSON logging, sensitive field redaction, and an SQL write observer that aggregates successful writes and reports failures without logging SQL values.
- DriftMonitor detects prediction accuracy degradation, model calibration deterioration, strategy underperformance, feature distribution shifts, market regime instability, data quality issues, and system resource exhaustion; it generates actionable alerts with recovery recommendations.
- Backend API exposes health checks, system status, frontend diagnostic ingestion, and recent activity retrieval.
- Desktop backend tails and redacts sensitive log lines before surfacing them to the UI.

**Section sources**
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)
- [observability.py:36-78](file://core/observability.py#L36-L78)
- [drift_monitor.py:136-278](file://monitoring/drift_monitor.py#L136-L278)
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [backend.rs:1018-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L1018-L1050)

## Architecture Overview
The monitoring architecture combines runtime health tracking, structured logging, drift detection, and API-driven observability.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "FastAPI Backend"
participant Health as "HealthMonitor"
participant Bridge as "OrchestratorBridge"
participant Logs as "Structured Logger"
participant Drift as "DriftMonitor"
Client->>API : GET /health
API->>Bridge : get_market_data_status()
Bridge-->>API : market status snapshot
API->>Health : get_status()
Health-->>API : {status, components, metrics}
API-->>Client : health response
Client->>API : POST /api/diagnostics/frontend
API->>Logs : log_event(frontend_diagnostic)
Logs-->>API : accepted
Note over Drift,Logs : DriftMonitor periodically evaluates metrics and emits warnings/critical alerts via logger
```

**Diagram sources**
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [orchestrator_bridge.py:51-61](file://src_tauri/backend/bridge/orchestrator_bridge.py#L51-L61)
- [health_monitor.py:61-72](file://core/health_monitor.py#L61-L72)
- [observability.py:71-78](file://core/observability.py#L71-L78)

## Detailed Component Analysis

### Health Monitor
HealthMonitor maintains a running view of component health and aggregate metrics. It updates overall status based on component health, records last check timestamps, and emits structured events when component transitions occur.

Key behaviors:
- Tracks per-component health and details.
- Computes overall status: UNKNOWN, OK, or DEGRADED.
- Exposes uptime seconds derived from monotonic time.
- Emits structured events for component transitions using the shared logging utility.

```mermaid
classDiagram
class HealthMonitor {
+dict metrics
+check_component(name, is_healthy, details) void
+update_metrics(metrics) void
+get_status() dict
-_update_status() void
}
```

**Diagram sources**
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)

**Section sources**
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)

### Structured Logging and SQL Write Observation
Observability provides:
- A JSON formatter that emits compact structured log entries.
- Redaction of sensitive text patterns (tokens, passwords, secrets).
- A helper to log bounded, non-sensitive fields.
- An SQL write observer that aggregates successful write batches and immediately reports failed statements without capturing SQL values or bound parameters.

Important aspects:
- Sensitive field names are filtered out of structured payloads.
- SQL write batching reduces log volume while preserving outcome and duration information.
- Failed SQL executions produce error-level events with operation, table, exception type, and recommendation guidance.

```mermaid
flowchart TD
Start(["SQL Execution"]) --> Before["before_cursor_execute<br/>capture operation/table"]
Before --> Execute["execute statement"]
Execute --> Success{"Success?"}
Success --> |Yes| After["after_cursor_execute<br/>record_success(operation, table, duration, rows)"]
Success --> |No| Error["handle_error<br/>record_failure() + error event"]
After --> Flush["flush() every ~10s or force"]
Flush --> BatchEvent["database_write_batch_summary"]
Error --> End(["End"])
BatchEvent --> End
```

**Diagram sources**
- [observability.py:90-215](file://core/observability.py#L90-L215)

**Section sources**
- [observability.py:36-78](file://core/observability.py#L36-L78)
- [observability.py:90-215](file://core/observability.py#L90-L215)

### Performance Drift and Reliability Monitoring
DriftMonitor monitors multiple dimensions of system and model performance:
- Prediction accuracy drift with trend and absolute thresholds.
- Model calibration deterioration using Brier score increases.
- Strategy performance degradation by Sharpe ratio trends and drops.
- Feature distribution shifts using PSI thresholds.
- Market regime instability and adverse regime persistence.
- Data quality score degradation.
- System resource exhaustion (CPU, memory, disk).

It produces structured alerts with severity levels and recovery recommendations, and exposes methods to query recent alerts and monitor status.

```mermaid
flowchart TD
CheckAll["check_all(...)"] --> Accuracy["Check prediction accuracy drift"]
CheckAll --> Calibration["Check model calibration drift"]
CheckAll --> Strategy["Check strategy performance drift"]
CheckAll --> Features["Check feature distribution drift"]
CheckAll --> Regime["Check market regime shift"]
CheckAll --> DataQuality["Check data quality degradation"]
CheckAll --> Resources["Check system resources"]
Accuracy --> Alerts["Collect new alerts"]
Calibration --> Alerts
Strategy --> Alerts
Features --> Alerts
Regime --> Alerts
DataQuality --> Alerts
Resources --> Alerts
Alerts --> Store["Store alerts and update last_check"]
Store --> Return["Return new alerts"]
```

**Diagram sources**
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)

**Section sources**
- [drift_monitor.py:136-278](file://monitoring/drift_monitor.py#L136-L278)
- [drift_monitor.py:280-792](file://monitoring/drift_monitor.py#L280-L792)

### Backend API Exposure
The backend exposes several endpoints relevant to monitoring and observability:

- GET /health: Returns process-level health including backend readiness, WebSocket connectivity, database connection, scanner activity, learning engine state, paper trading state, uptime, and version.
- GET /api/system/status: Returns orchestrator health status, components, metrics, and uptime.
- POST /api/diagnostics/frontend: Accepts frontend diagnostic events, validates and redacts input, and logs them as structured events.
- GET /api/activity: Retrieves recent system events through the bridge layer.

```mermaid
sequenceDiagram
participant Client as "Client"
participant API as "FastAPI"
participant Health as "HealthMonitor"
participant Bridge as "OrchestratorBridge"
Client->>API : GET /health
API->>Health : get_status()
Health-->>API : {status, components, metrics}
API-->>Client : health response
Client->>API : GET /api/system/status
API->>Health : get_status()
Health-->>API : {status, components, metrics}
API-->>Client : system status response
Client->>API : POST /api/diagnostics/frontend
API->>API : validate + redact payload
API->>API : log_event(frontend_diagnostic)
API-->>Client : accepted count
Client->>API : GET /api/activity
API->>Bridge : get_recent_events(limit)
Bridge-->>API : events
API-->>Client : event list
```

**Diagram sources**
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [main.py:537-550](file://src_tauri/backend/main.py#L537-L550)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [activity.py:12-16](file://src_tauri/backend/api/routes/activity.py#L12-L16)

**Section sources**
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [main.py:537-550](file://src_tauri/backend/main.py#L537-L550)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [activity.py:12-16](file://src_tauri/backend/api/routes/activity.py#L12-L16)

### Desktop Log Tailing and Redaction
The desktop backend reads recent log lines and applies redaction rules before displaying them in the UI. This ensures sensitive tokens and credentials are not exposed in the desktop application.

Key behaviors:
- Limits the number of lines read.
- Applies redaction logic to lines containing sensitive markers.
- Caps line length to prevent oversized UI payloads.

**Section sources**
- [backend.rs:1018-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L1018-L1050)

## Dependency Analysis
Monitoring and observability components have clear dependency relationships:

- HealthMonitor depends on structured logging utilities for emitting transition events.
- DriftMonitor uses rolling metrics and threshold comparisons to generate alerts; it can be integrated with risk engines and repositories but does not directly depend on logging for core detection logic.
- Backend API endpoints depend on HealthMonitor and OrchestratorBridge to expose aggregated status.
- Frontend diagnostics route depends on structured logging for ingestion.
- Desktop log tailer depends on redaction logic to sanitize output.

```mermaid
graph LR
HealthMonitor --> Observability
DriftMonitor --> Observability
API_Health["GET /health"] --> HealthMonitor
API_SystemStatus["GET /api/system/status"] --> HealthMonitor
API_Diagnostics["POST /api/diagnostics/frontend"] --> Observability
API_Activity["GET /api/activity"] --> OrchestratorBridge
DesktopLogTail --> Observability
```

**Diagram sources**
- [health_monitor.py:9-72](file://core/health_monitor.py#L9-L72)
- [observability.py:36-78](file://core/observability.py#L36-L78)
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [main.py:537-550](file://src_tauri/backend/main.py#L537-L550)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [activity.py:12-16](file://src_tauri/backend/api/routes/activity.py#L12-L16)
- [backend.rs:1018-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L1018-L1050)

**Section sources**
- [health_monitor.py:9-72](file://core/health_monitor.py#L9-L72)
- [observability.py:36-78](file://core/observability.py#L36-L78)
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [activity.py:12-16](file://src_tauri/backend/api/routes/activity.py#L12-L16)
- [backend.rs:1018-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L1018-L1050)

## Performance Considerations
- Structured logging overhead: JSON formatting and redaction add CPU cost; configure log level appropriately to balance detail and performance.
- SQL write batching: Aggregates successful writes to reduce log volume; flush interval prevents excessive logging while still providing timely summaries.
- Drift detection windows: Rolling metric windows control memory usage and responsiveness; tune window sizes and thresholds based on workload characteristics.
- API responses: Health and system status endpoints should remain lightweight; avoid heavy computations inside health checks.
- Desktop log tailing: Limiting line count and applying redaction helps keep UI responsive.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common operational issues and how to investigate them:

- Health status shows DEGRADED:
  - Inspect component health details via GET /api/system/status.
  - Review structured logs for health_component_transition events indicating component changes.
  - Correlate with DriftMonitor alerts for related performance degradations.

- Frequent frontend diagnostic errors:
  - Use POST /api/diagnostics/frontend to ingest client-side diagnostics.
  - Validate payload constraints (endpoint path format, duration bounds, status codes).
  - Search structured logs for frontend_diagnostic events and correlate with endpoint and status_code fields.

- Database write failures:
  - Observe database_write_failed events for operation, table, exception type, and duration.
  - Check database availability and schema constraints.
  - Review database_write_batch_summary for partial failure counts and affected tables.

- High CPU/memory/disk usage:
  - Feed system resource percentages into DriftMonitor.check_all to generate resource-related alerts.
  - Follow recovery recommendations such as reducing scanning frequency, clearing caches, or archiving old data.

- Sensitive data exposure concerns:
  - Ensure structured logging redaction is active.
  - Verify desktop log tailer redaction rules are applied before UI display.

**Section sources**
- [health_monitor.py:24-45](file://core/health_monitor.py#L24-L45)
- [observability.py:160-215](file://core/observability.py#L160-L215)
- [drift_monitor.py:628-736](file://monitoring/drift_monitor.py#L628-L736)
- [diagnostics.py:17-42](file://src_tauri/backend/api/routes/diagnostics.py#L17-L42)
- [backend.rs:1025-1050](file://blackmarket-desktop/src-tauri/src/backend.rs#L1025-L1050)

## Conclusion
Black Market AI’s monitoring and observability stack provides comprehensive visibility into system health, structured logging with sensitive data protection, SQL write performance aggregation, and robust drift detection with actionable alerts. The backend API exposes essential operational endpoints, while the desktop layer ensures safe log presentation. Operators can extend these capabilities by integrating additional monitors, tuning thresholds, and connecting structured logs to external observability platforms.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Example: Setting Up Custom Monitors
- Define a custom monitor class that collects domain-specific metrics and compares them against thresholds.
- Emit structured events using the shared logging helper to ensure consistent formatting and redaction.
- Integrate with DriftMonitor by feeding computed metrics into check_all for unified alerting.

**Section sources**
- [observability.py:71-78](file://core/observability.py#L71-L78)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)

### Example: Creating Diagnostic Reports
- Ingest frontend diagnostics via POST /api/diagnostics/frontend.
- Query recent activity via GET /api/activity to correlate backend events with frontend operations.
- Aggregate structured logs to build reports on error rates, latency distributions, and component health transitions.

**Section sources**
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [activity.py:12-16](file://src_tauri/backend/api/routes/activity.py#L12-L16)

### Example: Integrating With External Monitoring Systems
- Configure structured logging to emit JSON lines suitable for ingestion by log aggregators.
- Export health status snapshots from GET /health and GET /api/system/status to metrics collectors.
- Forward DriftMonitor alerts to alerting pipelines by subscribing to logger events at WARNING and ERROR levels.

**Section sources**
- [observability.py:57-68](file://core/observability.py#L57-L68)
- [main.py:481-510](file://src_tauri/backend/main.py#L481-L510)
- [main.py:537-550](file://src_tauri/backend/main.py#L537-L550)
- [drift_monitor.py:274-278](file://monitoring/drift_monitor.py#L274-L278)