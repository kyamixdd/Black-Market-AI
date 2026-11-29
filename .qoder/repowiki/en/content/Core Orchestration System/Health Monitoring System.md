# Health Monitoring System

<cite>
**Referenced Files in This Document**   
- [health_monitor.py](file://core/health_monitor.py)
- [orchestrator.py](file://core/orchestrator.py)
- [main.py](file://src_tauri/backend/main.py)
- [route.ts](file://blackmarket-web/app/api/health/route.ts)
- [diagnostics.py](file://src_tauri/backend/api/routes/diagnostics.py)
- [observability.py](file://core/observability.py)
- [event_models.py](file://core/event_models.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
- [adaptive_risk.py](file://risk/adaptive_risk.py)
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
This document explains the health monitoring system used by the BlackMarket AI orchestrator. It covers how subsystem status is tracked, how health checks are registered and evaluated, how component statuses are aggregated into a single health report, and how that report is exposed to external consumers. It also documents diagnostic event ingestion, structured logging, alerting behavior, integration with the API layer, and the relationship between health monitoring, lifecycle management, and failure recovery.

The system is intentionally lightweight: it does not implement its own periodic scheduler inside `HealthMonitor`. Instead, the orchestrator refreshes health state on demand from API endpoints and internal loops, while `HealthMonitor` focuses on component registration, aggregation, uptime tracking, and structured event emission.

## Project Structure
The health monitoring capability spans several modules:

| Area | Responsibility | Key File(s) |
|---|---|---|
| Health state storage and aggregation | Tracks components, metrics, overall status, and uptime | `core/health_monitor.py` |
| Health check registration and evaluation | Builds readiness signals for database, scanner, WebSocket, model, and paper trading | `core/orchestrator.py` |
| External health exposure | `/health`, `/api/system/status`, and Next.js proxy endpoint | `src_tauri/backend/main.py`, `blackmarket-web/app/api/health/route.ts` |
| Diagnostic event ingestion | Accepts frontend diagnostics and emits structured events | `src_tauri/backend/api/routes/diagnostics.py` |
| Structured logging and redaction | JSON log formatter, sensitive-field filtering, SQL write observation | `core/observability.py` |
| Event bus types | Defines `SYSTEM_HEALTH` and other event types | `core/event_models.py` |
| Drift monitoring integration | Provides drift status included in health metrics | `monitoring/drift_monitor.py` |
| Risk system integration | Uses validated system-health scores as part of risk assessment | `risk/adaptive_risk.py` |

```mermaid
graph TB
Client["External Client"] --> WebProxy["Next.js Health Proxy<br/>blackmarket-web/app/api/health/route.ts"]
WebProxy --> BackendAPI["FastAPI /health<br/>src_tauri/backend/main.py"]
BackendAPI --> Orchestrator["Orchestrator.refresh_health_status<br/>core/orchestrator.py"]
Orchestrator --> HealthMonitor["HealthMonitor<br/>core/health_monitor.py"]
Orchestrator --> Scanner["Scanner Status"]
Orchestrator --> WebSocket["WebSocket Manager"]
Orchestrator --> Model["Learning Predictor"]
Orchestrator --> PaperTrading["Paper Trading Simulator"]
Orchestrator --> Drift["Drift Monitor"]
HealthMonitor --> Observability["Structured Logging<br/>core/observability.py"]
DiagnosticsRoute["Diagnostics Route<br/>src_tauri/backend/api/routes/diagnostics.py"] --> Observability
```

**Diagram sources**
- [route.ts:6-33](file://blackmarket-web/app/api/health/route.ts#L6-L33)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [observability.py:71-78](file://core/observability.py#L71-L78)

**Section sources**
- [health_monitor.py:1-72](file://core/health_monitor.py#L1-L72)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [route.ts:6-33](file://blackmarket-web/app/api/health/route.ts#L6-L33)
- [diagnostics.py:51-74](file://src_tauri/backend/api/routes/diagnostics.py#L51-L74)
- [observability.py:71-78](file://core/observability.py#L71-L78)

## Core Components
The health monitoring system has two primary responsibilities:

1. **Component health registration and aggregation**: `HealthMonitor` stores per-component health results, computes an overall status, tracks last-check timestamps, and exposes a snapshot including uptime.
2. **Subsystem readiness evaluation**: `Orchestrator.refresh_health_status` inspects live subsystems and updates `HealthMonitor` accordingly.

Key behaviors:

- `check_component(name, is_healthy, details)` records a component result, recomputes overall status, and logs a transition event when the result changes.
- `update_metrics(metrics)` merges additional runtime metrics into the health snapshot.
- `get_status()` returns a copy-safe view of component data and computed metrics, including `uptime_seconds`.
- The orchestrator evaluates database availability, scanner state, WebSocket state, learning model availability, and paper trading configuration.

**Section sources**
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)

## Architecture Overview
The health flow is request-driven rather than internally scheduled:

1. An external client calls `/health` or `/api/system/status`.
2. The FastAPI handler refreshes runtime health through `Orchestrator.refresh_health_status`.
3. The orchestrator queries scanner, WebSocket, predictor, simulator, drift monitor, and database diagnostics.
4. Each subsystem result is registered via `HealthMonitor.check_component`.
5. Additional metrics are merged via `HealthMonitor.update_metrics`.
6. The final health snapshot is returned to the caller.

```mermaid
sequenceDiagram
participant Client as "Client"
participant NextJS as "Next.js Health Proxy"
participant FastAPI as "FastAPI /health"
participant Orchestrator as "Orchestrator"
participant HealthMonitor as "HealthMonitor"
participant Subsystems as "Scanner/WebSocket/Model/Paper Trading"
Client->>NextJS : GET /api/health
NextJS->>FastAPI : GET /health
FastAPI->>Orchestrator : refresh_health_status()
Orchestrator->>Subsystems : Read scanner, WebSocket, model, paper trading
Orchestrator->>HealthMonitor : check_component(...)
Orchestrator->>HealthMonitor : update_metrics(...)
HealthMonitor-->>Orchestrator : status updated
Orchestrator-->>FastAPI : health snapshot
FastAPI-->>NextJS : health response
NextJS-->>Client : backend readiness result
```

**Diagram sources**
- [route.ts:6-33](file://blackmarket-web/app/api/health/route.ts#L6-L33)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [health_monitor.py:24-72](file://core/health_monitor.py#L24-L72)

## Detailed Component Analysis

### HealthMonitor
`HealthMonitor` is the central state object for health reporting. It maintains:

- A top-level `status`: `UNKNOWN`, `OK`, or `DEGRADED`.
- A `components` map keyed by component name.
- A `metrics` map for operational telemetry such as scanner state, exchange WebSocket state, learning state, paper trading flags, database diagnostics, and drift monitor status.
- Uptime tracking based on monotonic time.

Important implementation characteristics:

- Component transitions are detected by comparing previous healthy state and details.
- Only changed transitions emit structured events.
- Overall status is derived from all registered components: if any component is unhealthy, the system becomes `DEGRADED`; otherwise it is `OK`.
- `get_status()` returns copies of component and metric maps so callers cannot mutate internal state.

```mermaid
classDiagram
class HealthMonitor {
- datetime _started_monotonic
- dict metrics
+ check_component(name, is_healthy, details) void
+ update_metrics(metrics) void
- _update_status() void
+ get_status() dict
}
```

**Diagram sources**
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)

**Section sources**
- [health_monitor.py:14-72](file://core/health_monitor.py#L14-L72)

### Orchestrator Health Evaluation
`Orchestrator.refresh_health_status` is the main source of truth for subsystem health. It performs these evaluations:

| Subsystem | Health Condition | Details Behavior |
|---|---|---|
| Database | Database instance exists | Reports missing initialization when unavailable |
| Market Scanner | Enabled markets exist, scanner is running, market states are valid, and refresh failures are absent | Reports per-market state and refresh failure counts |
| Exchange WebSocket | No enabled markets or WebSocket state is `LIVE` | Reports current WebSocket state |
| Learning Model | Predictor reports trained and active | Reports absence of validated active model or learning state |
| Paper Trading | Simulator exists; optional disabled-by-config detail | Reports disabled state when configured off |

It also aggregates:

- Scanner configuration and market status.
- Eligible symbol counts.
- Exchange WebSocket status.
- Learning service state and cycle status.
- Paper trading enablement and autonomous entry flag.
- Database write diagnostics.
- Drift monitor status.

```mermaid
flowchart TD
Start(["refresh_health_status"]) --> ReadScanner["Read scanner status"]
ReadScanner --> EvaluateScanner{"Scanner healthy?"}
EvaluateScanner --> |Yes| RegisterScanner["Register scanner component"]
EvaluateScanner --> |No| RegisterScannerDegraded["Register scanner component with details"]
RegisterScanner --> ReadWebSocket["Read WebSocket status"]
RegisterScannerDegraded --> ReadWebSocket
ReadWebSocket --> EvaluateWebSocket{"WebSocket healthy?"}
EvaluateWebSocket --> |Yes| RegisterWebSocket["Register WebSocket component"]
EvaluateWebSocket --> |No| RegisterWebSocketDegraded["Register WebSocket component with details"]
RegisterWebSocket --> CheckModel["Check predictor trained and active"]
RegisterWebSocketDegraded --> CheckModel
CheckModel --> RegisterModel["Register learning model component"]
RegisterModel --> RegisterPaperTrading["Register paper trading component"]
RegisterPaperTrading --> UpdateMetrics["Update metrics"]
UpdateMetrics --> ReturnStatus["Return health status"]
```

**Diagram sources**
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)

**Section sources**
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)

### Health Endpoints and External Integration
The backend exposes two primary health-related endpoints:

| Endpoint | Purpose | Response Characteristics |
|---|---|---|
| `GET /health` | Liveness/readiness probe for orchestration and deployment tools | Returns backend readiness, WebSocket connection, database connectivity, market data activity, learning activity, paper trading activity, uptime, and version |
| `GET /api/system/status` | Operational health report for dashboards and diagnostics | Returns overall status, component map, metrics map, and uptime |

The Next.js health proxy validates backend readiness before exposing a simplified health result to higher-level UI or deployment logic.

```mermaid
sequenceDiagram
participant Caller as "Caller"
participant NextJS as "Next.js Health Proxy"
participant FastAPI as "FastAPI"
participant Orchestrator as "Orchestrator"
participant HealthMonitor as "HealthMonitor"
Caller->>NextJS : GET /api/health
NextJS->>FastAPI : GET /health
FastAPI->>Orchestrator : refresh_health_status()
Orchestrator->>HealthMonitor : get_status()
HealthMonitor-->>Orchestrator : health snapshot
Orchestrator-->>FastAPI : health snapshot
FastAPI-->>NextJS : backend health
NextJS-->>Caller : backend readiness summary
```

**Diagram sources**
- [route.ts:6-33](file://blackmarket-web/app/api/health/route.ts#L6-L33)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [health_monitor.py:61-72](file://core/health_monitor.py#L61-L72)

**Section sources**
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [route.ts:6-33](file://blackmarket-web/app/api/health/route.ts#L6-L33)

### Diagnostic Data Gathering and Log Correlation
Diagnostic data flows through structured logging rather than ad hoc text logs:

- `core/observability.log_event` writes bounded, non-sensitive fields and redacts secrets.
- `JsonLogFormatter` produces one compact JSON record per log entry.
- Sensitive field names and secret-like patterns are filtered or redacted.
- Frontend diagnostics are accepted through `/api/diagnostics/frontend`, validated with Pydantic, and emitted as structured events.

This design supports log correlation because every event includes consistent fields such as `event`, `component`, `operation`, `outcome`, `details`, and `recommendation`.

```mermaid
flowchart TD
Frontend["Frontend Diagnostic Event"] --> DiagnosticsRoute["/api/diagnostics/frontend"]
DiagnosticsRoute --> Validate["Pydantic Validation"]
Validate --> Redact["Sensitive Text Redaction"]
Redact --> LogEvent["log_event"]
LogEvent --> StructuredLog["JSON Log Record"]
```

**Diagram sources**
- [diagnostics.py:17-74](file://src_tauri/backend/api/routes/diagnostics.py#L17-L74)
- [observability.py:20-78](file://core/observability.py#L20-L78)

**Section sources**
- [diagnostics.py:17-74](file://src_tauri/backend/api/routes/diagnostics.py#L17-L74)
- [observability.py:20-78](file://core/observability.py#L20-L78)

### Alerting Mechanisms
Alerting in this system is primarily event-driven and observability-oriented:

- Component health transitions emit structured events with level `INFO` for healthy transitions and `WARNING` for degraded transitions.
- The recommendation field guides operators toward inspection of component details and correlated operation failures.
- Risk alerts use the event bus type `RISK_ALERT`, which the orchestrator subscribes to.
- System health events are defined as `SYSTEM_HEALTH`, allowing downstream consumers to react to health changes through the event bus.

There is no built-in external alerting integration in the analyzed files; alerting is represented as structured events and logs suitable for consumption by external monitoring systems.

**Section sources**
- [health_monitor.py:24-45](file://core/health_monitor.py#L24-L45)
- [event_models.py:12-36](file://core/event_models.py#L12-L36)
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)

### Metrics Collection and Aggregation
Health metrics include:

- Scanner running state, configured timeframes, and per-market status.
- Eligible symbol counts for spot and futures markets.
- Exchange WebSocket status.
- Learning service state, active model availability, and last cycle status.
- Paper trading enablement and autonomous entries flag.
- Database write diagnostics.
- Drift monitor status.

These metrics are merged into `HealthMonitor.metrics` and exposed through `get_status()`. They provide rich context for dashboards, automated health checks, and post-incident analysis.

**Section sources**
- [orchestrator.py:409-435](file://core/orchestrator.py#L409-L435)
- [health_monitor.py:47-72](file://core/health_monitor.py#L47-L72)

### Relationship with Lifecycle Management and Failure Recovery
The orchestrator owns the full lifecycle of subsystems and integrates health monitoring into that lifecycle:

- During initialization, the orchestrator loads symbols, discovers markets, persists registry state, sets up event persistence, registers subscriptions, starts disaster recovery, and logs completion.
- Disaster recovery is created with callbacks for reconnecting WebSocket streams and persisting state.
- Health evaluation is refreshed whenever `/health` or `/api/system/status` is called.
- The event bus connects health-related events to subscribers, enabling decoupled reactions to system health changes.

```mermaid
stateDiagram-v2
[*] --> Initializing
Initializing --> Discovery : "Load symbols and discover markets"
Discovery --> Recovery : "Start disaster recovery"
Recovery --> Running : "Initialize completed"
Running --> Refreshing : "Health endpoint called"
Refreshing --> Running : "Health status updated"
Running --> Shutdown : "Graceful shutdown"
Shutdown --> [*]
```

**Diagram sources**
- [orchestrator.py:261-330](file://core/orchestrator.py#L261-L330)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)

**Section sources**
- [orchestrator.py:261-330](file://core/orchestrator.py#L261-L330)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)

## Dependency Analysis
The health monitoring system has clear dependencies:

- `HealthMonitor` depends on `core.observability.log_event` for structured event emission.
- `Orchestrator` depends on many subsystems but uses `HealthMonitor` as the single aggregation point.
- The FastAPI layer depends on `Orchestrator` and `HealthMonitor` to expose health information.
- The Next.js health proxy depends on the backend `/health` endpoint.
- Drift monitoring and adaptive risk integrate indirectly with health status through metrics and validated system-health scoring.

```mermaid
graph LR
HealthMonitor["HealthMonitor"] --> Observability["Observability"]
Orchestrator["Orchestrator"] --> HealthMonitor
Orchestrator --> Scanner["Scanner"]
Orchestrator --> WebSocketManager["WebSocket Manager"]
Orchestrator --> Predictor["Predictor"]
Orchestrator --> Simulator["Simulator"]
Orchestrator --> DriftMonitor["Drift Monitor"]
FastAPI["FastAPI"] --> Orchestrator
NextJS["Next.js Health Proxy"] --> FastAPI
AdaptiveRisk["Adaptive Risk"] --> HealthScore["System Health Score"]
```

**Diagram sources**
- [health_monitor.py:9-72](file://core/health_monitor.py#L9-L72)
- [orchestrator.py:52-105](file://core/orchestrator.py#L52-L105)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [route.ts:6-33](file://blackmarket-web/app/api/health/route.ts#L6-L33)
- [adaptive_risk.py:419-433](file://risk/adaptive_risk.py#L419-L433)

**Section sources**
- [health_monitor.py:9-72](file://core/health_monitor.py#L9-L72)
- [orchestrator.py:52-105](file://core/orchestrator.py#L52-L105)
- [main.py:481-550](file://src_tauri/backend/main.py#L481-L550)
- [route.ts:6-33](file://blackmarket-web/app/api/health/route.ts#L6-L33)
- [adaptive_risk.py:419-433](file://risk/adaptive_risk.py#L419-L433)

## Performance Considerations
- Health evaluation is synchronous and invoked on demand. Heavy subsystem status reads should remain fast because they run on the request path.
- `HealthMonitor.get_status()` returns copied dictionaries to avoid mutating internal state, which adds small overhead but improves safety.
- Component transition logging only occurs when health state or details change, reducing log volume during stable periods.
- Structured logging avoids emitting sensitive data, which helps prevent accidental log bloat and security exposure.
- The Next.js health proxy uses a short timeout when calling the backend, preventing slow backend responses from blocking frontend health checks.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Interpreting Health Status Reports
When reviewing health output:

| Field | Meaning | Action |
|---|---|---|
| `status` | Overall system health: `UNKNOWN`, `OK`, or `DEGRADED` | Investigate components if not `OK` |
| `components` | Per-component health, details, and last-check timestamp | Inspect unhealthy components and their details |
| `metrics` | Operational telemetry such as scanner, WebSocket, learning, paper trading, database, and drift status | Use for deeper diagnosis beyond boolean health |
| `uptime_seconds` | Process uptime since `HealthMonitor` creation | Helps correlate recent restarts with failures |

Common interpretations:

- `UNKNOWN`: No components have been registered yet. Call `refresh_health_status` or wait for the first health endpoint call.
- `DEGRADED`: At least one registered component is unhealthy. Review component details and correlated logs.
- `OK`: All registered components are healthy.

**Section sources**
- [health_monitor.py:51-72](file://core/health_monitor.py#L51-L72)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)

### Responding to Health Alerts
Recommended steps:

1. Identify the unhealthy component from `components[name].details`.
2. Search logs for the corresponding structured event, especially `health_component_transition`.
3. Correlate with related operational events such as signal validation, execution, risk alerts, or database write failures.
4. If the issue is transient, verify whether the component recovers after retry or restart.
5. If persistent, inspect configuration, connectivity, model training state, or resource constraints.

**Section sources**
- [health_monitor.py:24-45](file://core/health_monitor.py#L24-L45)
- [observability.py:71-78](file://core/observability.py#L71-L78)

### Implementing Custom Health Checks
To add a custom health check:

1. Create a function or method that returns a boolean health result and optional human-readable details.
2. Call `orchestrator.health_monitor.check_component("custom_name", is_healthy, details)` during `refresh_health_status` or another appropriate evaluation point.
3. Optionally add related telemetry through `orchestrator.health_monitor.update_metrics({...})`.
4. Ensure the custom component appears in the health report and can be inspected through `/api/system/status`.

Example pattern reference:

- See how database, scanner, WebSocket, learning model, and paper trading are registered in the orchestrator’s health refresh method.

**Section sources**
- [orchestrator.py:384-408](file://core/orchestrator.py#L384-L408)
- [health_monitor.py:24-49](file://core/health_monitor.py#L24-L49)

### Diagnosing Common Failures
| Symptom | Likely Cause | Diagnostic Focus |
|---|---|---|
| Overall status remains `UNKNOWN` | No components registered | Verify health refresh is called |
| Scanner marked degraded | Scanner not running, invalid market state, or refresh failures | Check scanner status and per-market errors |
| WebSocket marked degraded | WebSocket not `LIVE` while markets are enabled | Check exchange connectivity and WebSocket manager state |
| Learning model degraded | Predictor not trained or no active validated model | Check learning service state and model registry |
| Paper trading degraded | Simulator missing or disabled by configuration | Check paper trading configuration and simulator initialization |
| High error rate in logs | API failures, database write failures, or risk/alert events | Use structured event fields and request IDs |

**Section sources**
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [main.py:265-308](file://src_tauri/backend/main.py#L265-L308)
- [observability.py:90-157](file://core/observability.py#L90-L157)

## Conclusion
The health monitoring system centers around a simple but robust design: `HealthMonitor` aggregates component health and metrics, while `Orchestrator.refresh_health_status` supplies accurate readiness signals for critical subsystems. External consumers access health through well-defined endpoints, and structured logging provides safe, searchable, and correlatable diagnostics. The system integrates with the orchestrator’s lifecycle, disaster recovery, event bus, and risk mechanisms, making it suitable for both manual troubleshooting and automated operational automation.

[No sources needed since this section summarizes without analyzing specific files]