# Core Orchestration System

<cite>
**Referenced Files in This Document**   
- [orchestrator.py](file://core/orchestrator.py)
- [event_bus.py](file://core/event_bus.py)
- [event_models.py](file://core/event_models.py)
- [health_monitor.py](file://core/health_monitor.py)
- [scheduler.py](file://core/scheduler.py)
- [config_validator.py](file://core/config_validator.py)
- [runtime_settings_store.py](file://core/runtime_settings_store.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
- [schemas.py](file://src_tauri/backend/api/routes/schemas.py)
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
This document explains the core orchestration system that coordinates Black Market AI subsystems. It focuses on:

- The Orchestrator class, which owns lifecycle management for exchange clients, market scanner, intelligence engine, paper trading simulator, risk engine, learning service, and disaster recovery.
- The EventBus implementation used for decoupled communication between components.
- The health monitoring system for tracking subsystem status, diagnostics, and automated health checks.
- The scheduler for periodic tasks and background jobs.
- Configuration validation and runtime settings management.
- Dependency injection patterns and extension points for adding new services or event handlers.

The goal is to make the orchestration layer understandable for both developers extending the system and operators running it reliably.

## Project Structure
The orchestration system lives primarily under `core/`, with supporting API schemas under `src_tauri/backend/api/routes/schemas.py`. Key responsibilities are split into focused modules:

| Module | Responsibility |
|---|---|
| `core/orchestrator.py` | Central coordinator for initialization, event subscriptions, autonomous paper trading decisions, Telegram notifications, drift monitoring, adaptive risk evaluation, state persistence, and shutdown. |
| `core/event_bus.py` | In-memory asynchronous event bus with optional persistence and subscriber dispatch. |
| `core/event_models.py` | Structured event definitions and event type enumeration. |
| `core/health_monitor.py` | Component health tracking, metrics aggregation, and overall system status computation. |
| `core/scheduler.py` | Simple asyncio-based periodic job runner. |
| `core/config_validator.py` | Startup configuration validation with strict error reporting. |
| `core/runtime_settings_store.py` | Atomic, permission-restricted JSON persistence for non-secret runtime settings. |
| `core/disaster_recovery.py` | Database backups, restore, idempotent event processing, persistent queue helpers, position recovery, and model checkpoint utilities. |
| `src_tauri/backend/api/routes/schemas.py` | Pydantic models used by the backend API, including a runtime settings request schema consumed by the orchestrator. |

```mermaid
graph TB
Orchestrator["Orchestrator<br/>Lifecycle, events, autonomous decisions"]
EventBus["EventBus<br/>Async queue + subscribers"]
EventModels["Event Models<br/>EventType + Event"]
HealthMonitor["HealthMonitor<br/>Component health + metrics"]
Scheduler["Scheduler<br/>Periodic tasks"]
ConfigValidator["ConfigValidator<br/>Startup validation"]
RuntimeSettingsStore["RuntimeSettingsStore<br/>Atomic JSON persistence"]
DisasterRecovery["DisasterRecovery<br/>Backups, restore, recovery"]
APISchemas["API Schemas<br/>SettingsRequest + types"]
Orchestrator --> EventBus
Orchestrator --> HealthMonitor
Orchestrator --> DisasterRecovery
Orchestrator --> APISchemas
EventBus --> EventModels
Orchestrator --> RuntimeSettingsStore
Orchestrator --> Scheduler
Orchestrator --> ConfigValidator
```

**Diagram sources**
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [event_bus.py:18-43](file://core/event_bus.py#L18-L43)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [scheduler.py:11-51](file://core/scheduler.py#L11-L51)
- [config_validator.py:14-219](file://core/config_validator.py#L14-L219)
- [runtime_settings_store.py:15-48](file://core/runtime_settings_store.py#L15-L48)
- [disaster_recovery.py:45-129](file://core/disaster_recovery.py#L45-L129)
- [schemas.py:1-58](file://src_tauri/backend/api/routes/schemas.py#L1-L58)

**Section sources**
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [event_bus.py:1-133](file://core/event_bus.py#L1-L133)
- [event_models.py:1-56](file://core/event_models.py#L1-L56)
- [health_monitor.py:1-73](file://core/health_monitor.py#L1-L73)
- [scheduler.py:1-51](file://core/scheduler.py#L1-L51)
- [config_validator.py:1-240](file://core/config_validator.py#L1-L240)
- [runtime_settings_store.py:1-48](file://core/runtime_settings_store.py#L1-L48)
- [disaster_recovery.py:1-800](file://core/disaster_recovery.py#L1-L800)
- [schemas.py:1-250](file://src_tauri/backend/api/routes/schemas.py#L1-L250)

## Core Components
The orchestration system is centered around five primary components:

1. **Orchestrator**: Owns all subsystem instances, initializes them, subscribes to events, runs autonomous paper trading logic, monitors health, persists state, and handles graceful shutdown.
2. **EventBus**: Provides an asynchronous publish/subscribe channel with optional persistence and robust error handling.
3. **HealthMonitor**: Tracks component health transitions, aggregates metrics, and reports uptime and overall status.
4. **Scheduler**: Manages periodic background tasks using asyncio tasks.
5. **Configuration and Settings Layer**: Validates startup configuration and manages runtime settings through atomic file persistence and Pydantic schema validation.

Key responsibilities include:

- Lifecycle management: construction, initialization, running, and stopping.
- Event-driven coordination: subscribing to signals, market data, positions, orders, risk alerts, and learning/model events.
- Autonomous paper trading: confidence gating, strategy weighting, risk validation, execution, and decision recording.
- Observability: logging structured events, collecting health metrics, and exposing diagnostic information.
- Resilience: disaster recovery, backup verification, position recovery, and idempotent event processing.

**Section sources**
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [scheduler.py:11-51](file://core/scheduler.py#L11-L51)
- [config_validator.py:14-219](file://core/config_validator.py#L14-L219)
- [runtime_settings_store.py:15-48](file://core/runtime_settings_store.py#L15-L48)

## Architecture Overview
The Orchestrator acts as the central control plane. It constructs exchange clients, market discovery, symbol registry, rate limiter, WebSocket manager, candle manager, integrity guard, intelligence core, paper trading simulator, adaptive risk engine, scanner, learning service, outcome labeler, performance analyzer, drift monitor, health monitor, and disaster recovery orchestrator.

At runtime:

- Exchange data flows through WebSocket and REST clients into the market cache and candle manager.
- The scanner produces signals, which enter the intelligence pipeline.
- Validated signals trigger autonomous paper trading decisions after confidence gating and risk validation.
- Paper trades update the simulator, which emits position and order events.
- The Orchestrator persists critical events, updates health status, evaluates drift and adaptive risk, and sends Telegram notifications when enabled.

```mermaid
sequenceDiagram
participant Orchestrator as "Orchestrator"
participant Scanner as "Scanner"
participant Intelligence as "IntelligenceCore"
participant EventBus as "EventBus"
participant Simulator as "Simulator"
participant RiskEngine as "AdaptiveRiskEngine"
participant HealthMonitor as "HealthMonitor"
participant DR as "DisasterRecovery"
Orchestrator->>Orchestrator : initialize()
Orchestrator->>DR : start()
Orchestrator->>Scanner : start()
Orchestrator->>EventBus : run()
Scanner-->>EventBus : SIGNAL_PROPOSED
EventBus-->>Orchestrator : _on_signal_proposed()
Orchestrator->>Intelligence : evaluate_signal()
Intelligence-->>EventBus : SIGNAL_VALIDATED / SIGNAL_REJECTED
EventBus-->>Orchestrator : _on_signal_validated()
Orchestrator->>Orchestrator : live_paper_confidence_gate()
Orchestrator->>Simulator : validate_new_position()
Orchestrator->>Simulator : execute_signal()
Simulator-->>EventBus : POSITION_OPENED / ORDER_PLACED
Orchestrator->>RiskEngine : assess_risk()
Orchestrator->>HealthMonitor : refresh_health_status()
```

**Diagram sources**
- [orchestrator.py:257-326](file://core/orchestrator.py#L257-L326)
- [orchestrator.py:434-458](file://core/orchestrator.py#L434-L458)
- [orchestrator.py:460-647](file://core/orchestrator.py#L460-L647)
- [orchestrator.py:1198-1237](file://core/orchestrator.py#L1198-L1237)
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)

## Detailed Component Analysis

### Orchestrator
The Orchestrator is the main entry point for coordinating Black Market AI subsystems. Its constructor builds shared infrastructure and wires dependencies:

- Database and repository access.
- Rate limiting, symbol registry, and market cache.
- Spot and futures exchange clients.
- WebSocket manager and candle manager.
- Data integrity guardian.
- Intelligence core, decision engine, strategy selector, feature engine, and predictor.
- Paper trading simulator with callbacks for persisting orders, positions, partial trades, and daily equity state.
- Adaptive risk engine wired back into the simulator.
- Scanner configured with event bus, registry, cache, clients, candle manager, intelligence, and WebSocket manager.
- Optional Telegram client and async notification worker.
- Live learning service, outcome labeler, performance analyzer, and drift monitor.
- Health monitor and runtime settings store integration.
- Disaster recovery orchestrator created with database, simulator, WebSocket manager, exchange clients, registry, candle manager, Telegram client, state persistence callback, and reconnection callback.

Initialization performs:

- Loading eligible symbols from the database.
- Discovering fresh market universe via exchange APIs.
- Persisting the symbol registry.
- Setting up event persistence and subscriptions.
- Starting disaster recovery.

Runtime behavior includes:

- Running the scanner.
- Optionally starting the live learning service.
- Polling Telegram commands.
- Periodically updating health status, triggering disaster recovery watchdog heartbeats, and persisting open positions and daily equity baseline.
- Graceful shutdown canceling tasks, stopping scanners, WebSocket connections, exchange clients, event bus, and disaster recovery.

Autonomous paper trading flow:

1. A validated signal arrives.
2. Paper trading must be enabled and autonomous entries must not be paused.
3. Confidence gate validates active model availability, model version match against the active registry, historical calibration, market snapshot freshness, sufficient closed candles, feature validity, prediction directionality, and calibrated confidence threshold.
4. Strategy weight is applied.
5. Risk validation checks position sizing and limits.
6. If approved, the simulator executes the signal.
7. Decision evidence is recorded and optionally sent to Telegram.

```mermaid
flowchart TD
Start(["Validated Signal"]) --> PaperEnabled{"Paper Trading Enabled?"}
PaperEnabled --> |No| BlockDisabled["Record BLOCKED<br/>paper_trading_disabled"]
PaperEnabled --> |Yes| AutonomousEnabled{"Autonomous Entries Enabled?"}
AutonomousEnabled --> |No| BlockPaused["Record PAUSED<br/>autonomous_entries_paused"]
AutonomousEnabled --> |Yes| ConfidenceGate["Live Confidence Gate"]
ConfidenceGate --> ConfidenceOK{"Confidence OK?"}
ConfidenceOK --> |No| BlockConfidence["Record BLOCKED<br/>confidence reason"]
ConfidenceOK --> |Yes| RiskCheck["Validate New Position"]
RiskCheck --> RiskOK{"Risk OK?"}
RiskOK --> |No| BlockRisk["Record RISK_REJECTED"]
RiskOK --> |Yes| Execute["Execute Signal"]
Execute --> Executed["Record EXECUTED<br/>position_id"]
```

**Diagram sources**
- [orchestrator.py:604-647](file://core/orchestrator.py#L604-L647)
- [orchestrator.py:481-597](file://core/orchestrator.py#L481-L597)

**Section sources**
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [orchestrator.py:257-326](file://core/orchestrator.py#L257-L326)
- [orchestrator.py:434-458](file://core/orchestrator.py#L434-L458)
- [orchestrator.py:481-597](file://core/orchestrator.py#L481-L597)
- [orchestrator.py:604-733](file://core/orchestrator.py#L604-L733)
- [orchestrator.py:1198-1306](file://core/orchestrator.py#L1198-L1306)

### EventBus
The EventBus provides decoupled communication between subsystems using an asyncio queue. It supports:

- Typed subscriptions per event type.
- Wildcard subscriptions for all events.
- Unsubscribing handlers from both typed and wildcard channels.
- Asynchronous publishing with queue overflow protection.
- Optional persistence callback for critical events.
- Background dispatch loop that persists events before invoking handlers.
- Robust error handling so one failing handler does not stop other event processing.
- Graceful stop with queue drain timeout.

Important behaviors:

- When the queue is full, events are dropped and logged with a recommendation to inspect slow subscribers and persistence latency.
- Persistence failures are logged but do not block event dispatch.
- Handler exceptions are caught and logged, preserving event bus stability.
- Pending and dropped counters provide operational visibility.

```mermaid
classDiagram
class EventBus {
-asyncio.Queue queue
-dict subscribers
-bool running
-bool stopping
-Callable persist
-int dropped
+subscribe(event_type, handler)
+subscribe_all(handler)
+unsubscribe_all(handler)
+set_persist(persist)
+publish(event)
+publish_many(events)
+run()
+stop()
+pending int
+dropped int
}
class Event {
+string event_id
+string event_type
+datetime timestamp
+string source
+string symbol
+string market
+dict payload
+to_dict() dict
}
EventBus --> Event : "dispatches"
```

**Diagram sources**
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:39-56](file://core/event_models.py#L39-L56)

**Section sources**
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

### Health Monitor
The HealthMonitor tracks component health and aggregated metrics:

- `check_component` records whether a component is healthy, stores details, updates overall status, and logs transitions.
- `update_metrics` merges additional runtime metrics such as scanner state, exchange WebSocket state, learning state, paper trading flags, database diagnostics, and drift monitor status.
- `_update_status` computes overall status as UNKNOWN, OK, or DEGRADED based on component health.
- `get_status` returns a snapshot including components, metrics, and uptime seconds.

The Orchestrator uses this during `refresh_health_status` to report scanner health, WebSocket state, learning model availability, paper trading enablement, and various operational metrics.

```mermaid
classDiagram
class HealthMonitor {
-float started_monotonic
-dict metrics
+check_component(name, is_healthy, details)
+update_metrics(metrics)
+get_status() dict
-_update_status()
}
```

**Diagram sources**
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)

**Section sources**
- [health_monitor.py:14-73](file://core/health_monitor.py#L14-L73)
- [orchestrator.py:328-432](file://core/orchestrator.py#L328-L432)

### Scheduler
The Scheduler is a lightweight asyncio-based task manager:

- `schedule` registers a coroutine and interval.
- `start` spawns background tasks for all scheduled jobs.
- Each job runs the coroutine repeatedly after sleeping for the configured interval.
- Exceptions inside scheduled coroutines are logged without crashing the scheduler.
- `stop` cancels tasks and waits for them to finish.

This component can be extended to run periodic health checks, drift evaluations, learning cycles, or custom background operations.

```mermaid
flowchart TD
Schedule["schedule(interval, coro)"] --> Running{"Scheduler running?"}
Running --> |No| Queue["Queue job"]
Running --> |Yes| Spawn["Spawn asyncio task"]
Spawn --> Loop["Run coro() then sleep(interval)"]
Queue --> Start["start() spawns queued jobs"]
Start --> Loop
Loop --> Stop["stop() cancels tasks"]
```

**Diagram sources**
- [scheduler.py:11-51](file://core/scheduler.py#L11-L51)

**Section sources**
- [scheduler.py:11-51](file://core/scheduler.py#L11-L51)

### Configuration Validation and Runtime Settings
Startup configuration validation ensures safe defaults and rejects invalid combinations:

- Environment and log level validation.
- At least one market must be enabled.
- Supported timeframes enforced.
- Positive initial balances required.
- Real trading disabled; paper trading warnings if disabled.
- Risk parameters validated within allowed ranges.
- Learning mode and ML validation thresholds checked.
- River online learning parameters validated.
- Telegram credentials required when enabled.
- SQLite-only database URL enforced.
- Scanner and WebSocket limits validated.
- Signal staleness and dedup window warnings.
- Prediction horizon and walk-forward sample minimums validated.
- Dataset version prefix required.

Runtime settings are managed separately from startup configuration:

- `load_runtime_settings` reads a private JSON file with strict type checking.
- `save_runtime_settings` writes atomically using a temporary file, syncs, replaces, and sets restrictive permissions.
- The Orchestrator loads saved settings at startup and applies them through `apply_runtime_settings`.
- Runtime settings are validated through the API `SettingsRequest` schema, merged with effective runtime state, persisted before mutating live components, and then applied to risk controls, scanner markets/timeframes, Telegram client, and autonomous trading flag.

```mermaid
flowchart TD
Load["Load runtime settings JSON"] --> Validate["Pydantic SettingsRequest validation"]
Validate --> Merge["Merge with effective runtime state"]
Merge --> Persist["Persist next settings atomically"]
Persist --> Apply["Apply risk controls, scanner, Telegram, autonomous flag"]
Apply --> Ready["Runtime settings active"]
```

**Diagram sources**
- [config_validator.py:14-219](file://core/config_validator.py#L14-L219)
- [runtime_settings_store.py:15-48](file://core/runtime_settings_store.py#L15-L48)
- [orchestrator.py:138-253](file://core/orchestrator.py#L138-L253)
- [schemas.py:1-58](file://src_tauri/backend/api/routes/schemas.py#L1-L58)

**Section sources**
- [config_validator.py:14-219](file://core/config_validator.py#L14-L219)
- [runtime_settings_store.py:15-48](file://core/runtime_settings_store.py#L15-L48)
- [orchestrator.py:138-253](file://core/orchestrator.py#L138-L253)
- [schemas.py:1-250](file://src_tauri/backend/api/routes/schemas.py#L1-L250)

### Disaster Recovery
Disaster recovery provides resilience for long-running operation:

- DatabaseBackupManager creates verified backups, compresses them, validates integrity, prunes old backups, and optionally backs up runtime settings alongside the database.
- Restore validates metadata, checksums, size, compressed format, WAL state, and can atomically replace the live database and settings file.
- IdempotentEventProcessor prevents duplicate processing of events using an in-memory cache backed by database lookups.
- PersistentEventQueue stores critical queue events in the system event table with priority ordering.
- PositionRecoveryManager restores open positions, orders, balances, daily P&L, and completed trade history from durable records.
- ModelCheckpointRecovery lists, verifies, and loads model checkpoints.

The Orchestrator integrates disaster recovery during initialization and uses it for heartbeat monitoring and reconnection management.

```mermaid
classDiagram
class DatabaseBackupManager {
+create_backup(description) Path
+validate_backup(backup_path) dict
+restore_backup(backup_path, target_path) bool
-_perform_backup(path)
-_verify_backup(path) bool
-_prune_old_backups()
}
class IdempotentEventProcessor {
+is_processed(event_id) bool
+mark_processed(event_id) void
+process_event(event_id, handler) tuple
}
class PersistentEventQueue {
+enqueue(event_type, payload, priority) string
+dequeue(limit) list
+mark_completed(event_id) void
}
class PositionRecoveryManager {
+recover_positions() dict
-_recover_balances(trades)
}
class ModelCheckpointRecovery {
+list_checkpoints() list
+get_latest_checkpoint(model_type) Path
+verify_checkpoint(checkpoint_path) bool
+load_checkpoint(checkpoint_path)
}
```

**Diagram sources**
- [disaster_recovery.py:45-129](file://core/disaster_recovery.py#L45-L129)
- [disaster_recovery.py:378-510](file://core/disaster_recovery.py#L378-L510)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)
- [disaster_recovery.py:758-800](file://core/disaster_recovery.py#L758-L800)

**Section sources**
- [disaster_recovery.py:45-129](file://core/disaster_recovery.py#L45-L129)
- [disaster_recovery.py:378-510](file://core/disaster_recovery.py#L378-L510)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)
- [disaster_recovery.py:758-800](file://core/disaster_recovery.py#L758-L800)
- [orchestrator.py:125-136](file://core/orchestrator.py#L125-L136)

## Dependency Analysis
The Orchestrator has many direct dependencies because it coordinates multiple subsystems. The most important relationships are:

- Orchestrator depends on EventBus for event-driven communication.
- Orchestrator depends on HealthMonitor for system health reporting.
- Orchestrator depends on DisasterRecovery for backups, restore, and recovery.
- Orchestrator depends on RuntimeSettingsStore for loading and saving runtime settings.
- Orchestrator depends on API Schemas for validating runtime settings requests.
- EventBus depends on EventModels for structured event definitions.
- Orchestrator indirectly depends on exchange clients, market scanner, intelligence engine, paper trading simulator, risk engine, learning service, and Telegram client through constructed instances.

Potential coupling concerns:

- The Orchestrator holds references to many subsystems, making it a central hub. This improves coordination but increases maintenance complexity.
- Event handlers in the Orchestrator perform substantial business logic, including confidence gating, risk checks, and persistence. This keeps event processing cohesive but makes the Orchestrator large.
- Runtime settings validation relies on Pydantic schemas defined elsewhere, introducing cross-module dependency.

```mermaid
graph LR
Orchestrator --> EventBus
Orchestrator --> HealthMonitor
Orchestrator --> DisasterRecovery
Orchestrator --> RuntimeSettingsStore
Orchestrator --> APISchemas
EventBus --> EventModels
Orchestrator --> ExchangeClients["Exchange Clients"]
Orchestrator --> Scanner
Orchestrator --> Intelligence
Orchestrator --> Simulator
Orchestrator --> RiskEngine
Orchestrator --> LearningService
Orchestrator --> TelegramClient
```

**Diagram sources**
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [event_bus.py:18-43](file://core/event_bus.py#L18-L43)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

**Section sources**
- [orchestrator.py:56-136](file://core/orchestrator.py#L56-L136)
- [event_bus.py:18-43](file://core/event_bus.py#L18-L43)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

## Performance Considerations
Several design choices affect performance and reliability:

- EventBus uses an in-memory asyncio queue with configurable capacity. Overflow causes event drops, which should be investigated rather than simply increasing queue size.
- Event persistence is optional and can fail independently of event dispatch, preventing database latency from blocking event processing.
- Telegram notifications use a bounded queue with a dedicated worker task. When full, the oldest notification is dropped to avoid unbounded memory growth.
- Drift monitoring is throttled to once per minute and gracefully falls back when psutil is unavailable.
- Adaptive risk assessment runs on market snapshots and is wrapped in exception handling to avoid disrupting normal event processing.
- State persistence runs periodically and logs failures without stopping the main loop.
- Runtime settings are persisted atomically to avoid partial writes corrupting configuration.

Recommendations:

- Monitor EventBus dropped counts and pending queue size.
- Watch HealthMonitor status transitions and component details.
- Inspect Telegram queue overflow warnings.
- Review drift monitor logs when accuracy or calibration metrics are missing.
- Verify database write diagnostics and disk usage.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

| Symptom | Likely Cause | Recommended Action |
|---|---|---|
| Events are dropped | EventBus queue overflow or slow subscribers | Check dropped count, inspect handler latency, review persistence failures, and optimize slow handlers. |
| Health status is DEGRADED | One or more components unhealthy | Inspect component details returned by HealthMonitor and correlate with recent errors. |
| Autonomous entries blocked | Paper trading disabled, autonomous paused, no active model, stale market data, insufficient candles, model disagreement, or confidence threshold not met | Use `get_autonomous_status` readiness reasons and inspect model registry, calibration, and market data freshness. |
| Telegram notifications not delivered | Telegram disabled, missing bot token/chat ID, queue full, or worker failed | Enable Telegram in environment, verify credentials, check queue overflow warnings, and inspect worker logs. |
| Runtime settings cannot be applied | Invalid schema values, changing paper balances after activity, or missing Telegram credentials when enabling Telegram | Validate settings through `SettingsRequest`, preserve existing balances if activity exists, and configure Telegram secrets. |
| Backup restore fails | Invalid metadata, checksum mismatch, corrupted database, or WAL state issue | Validate backup metadata, verify checksums, ensure WAL is checkpointed, and inspect restore logs. |
| Positions not recovered after restart | Database records missing, incomplete trade history, or balance reconstruction failure | Check open positions, orders, trade history, and daily equity baseline reconstruction. |

**Section sources**
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)
- [health_monitor.py:24-73](file://core/health_monitor.py#L24-L73)
- [orchestrator.py:481-597](file://core/orchestrator.py#L481-L597)
- [orchestrator.py:735-772](file://core/orchestrator.py#L735-L772)
- [orchestrator.py:1080-1139](file://core/orchestrator.py#L1080-L1139)
- [disaster_recovery.py:139-166](file://core/disaster_recovery.py#L139-L166)
- [disaster_recovery.py:265-368](file://core/disaster_recovery.py#L265-L368)
- [disaster_recovery.py:521-755](file://core/disaster_recovery.py#L521-L755)

## Conclusion
The core orchestration system centers on the Orchestrator, which coordinates exchange connectivity, market scanning, intelligence-driven signals, paper trading simulation, risk management, learning feedback, health monitoring, and disaster recovery. The EventBus provides reliable, decoupled communication, while HealthMonitor and Scheduler add observability and periodic task support. Configuration validation and atomic runtime settings persistence ensure safe operation and flexible runtime tuning. Disaster recovery adds resilience through backups, restore, idempotent processing, and position recovery.

For extensions, prefer adding new event handlers through the EventBus, registering new periodic jobs through the Scheduler, and applying runtime settings through the validated settings pipeline. Keep new services loosely coupled through events and avoid tightly coupling them directly to the Orchestrator unless lifecycle ownership requires it.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Extending the Orchestration System
To add a new service:

1. Create a service class with clear initialization, lifecycle methods, and error handling.
2. Inject dependencies through the Orchestrator constructor or a dependency container.
3. Subscribe to relevant events using `EventBus.subscribe`.
4. Publish events using `EventBus.publish` or `EventBus.publish_many`.
5. Report health through `HealthMonitor.check_component`.
6. Add periodic work through `Scheduler.schedule`.
7. Persist important state through the repository or atomic settings storage.
8. Handle shutdown gracefully by canceling tasks and closing resources.

To implement a custom event handler:

1. Define or reuse an event type from `EventType`.
2. Subscribe to the event type in the Orchestrator or another coordinator.
3. Implement an async handler that processes the event payload.
4. Log structured events using the observability layer.
5. Avoid blocking the event bus; offload heavy work to background tasks.
6. Ensure idempotency where necessary, especially for recovery scenarios.

**Section sources**
- [event_bus.py:27-43](file://core/event_bus.py#L27-L43)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [health_monitor.py:24-46](file://core/health_monitor.py#L24-L46)
- [scheduler.py:17-34](file://core/scheduler.py#L17-L34)
- [orchestrator.py:434-458](file://core/orchestrator.py#L434-L458)