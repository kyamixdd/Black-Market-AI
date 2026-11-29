# Scheduler Service

<cite>
**Referenced Files in This Document**   
- [scheduler.py](file://core/scheduler.py)
- [event_bus.py](file://core/event_bus.py)
- [orchestrator.py](file://core/orchestrator.py)
- [main.py](file://main.py)
- [test_core.py](file://tests/test_core.py)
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
This document explains the scheduler service responsible for managing periodic tasks and background jobs in Black Market AI. The current implementation provides a lightweight, asyncio-based interval scheduler that repeatedly executes registered coroutines with configurable intervals. It is intentionally minimal: it does not implement cron-like expressions, one-time delayed execution, task prioritization, retry policies, or built-in resource isolation.

The scheduler integrates with the application lifecycle through the orchestrator and event bus. Task completion notifications are not automatically published by the scheduler; components that need to notify other services should publish structured events through the event bus.

## Project Structure
The scheduler lives under the core package alongside the event bus, orchestrator, observability utilities, and domain modules. The application entry point initializes the database, creates the orchestrator, starts the event bus loop, and handles graceful shutdown.

```mermaid
graph TB
Main["Application Entry<br/>main.py"] --> Orchestrator["Orchestrator<br/>core/orchestrator.py"]
Orchestrator --> EventBus["Event Bus<br/>core/event_bus.py"]
Orchestrator --> Scheduler["Scheduler<br/>core/scheduler.py"]
Scheduler --> Tasks["Registered Coroutines<br/>interval loops"]
EventBus --> Handlers["Component Event Handlers"]
```

**Diagram sources**
- [main.py:45-100](file://main.py#L45-L100)
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [scheduler.py:11-50](file://core/scheduler.py#L11-L50)

**Section sources**
- [main.py:45-100](file://main.py#L45-L100)
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)

## Core Components
- **Scheduler**: Manages a list of scheduled jobs and runs each job as an asyncio task. Each job is a coroutine wrapped in a loop that sleeps for a configured interval between executions.
- **EventBus**: Provides asynchronous publish/subscribe communication using an asyncio queue. It supports typed subscriptions, wildcard subscriptions, optional persistence, and robust error handling.
- **Orchestrator**: Initializes subsystems, sets up event subscriptions, manages long-running tasks, and coordinates shutdown.
- **Application Entry Point**: Configures logging, validates configuration, initializes the database, starts the orchestrator, and ensures clean shutdown.

**Section sources**
- [scheduler.py:11-50](file://core/scheduler.py#L11-L50)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)
- [main.py:45-100](file://main.py#L45-L100)

## Architecture Overview
The scheduler is a simple time-driven executor. It does not parse scheduling expressions or maintain a priority queue. Instead, callers register coroutines with fixed intervals, and the scheduler spawns one asyncio task per job. Errors inside a job are logged but do not stop the loop. Cancellation is respected so that `stop()` can terminate all running tasks.

```mermaid
sequenceDiagram
participant App as "Application"
participant Orchestrator as "Orchestrator"
participant Scheduler as "Scheduler"
participant Job as "Registered Coroutine"
participant EventBus as "EventBus"
App->>Orchestrator : initialize()
Orchestrator->>EventBus : set_persist(persistence_callback)
Orchestrator->>EventBus : subscribe(event_type, handler)
App->>Scheduler : schedule(interval, coroutine)
App->>Scheduler : start()
Scheduler->>Job : await coroutine()
Job-->>Scheduler : success or exception
Scheduler->>Scheduler : sleep(interval)
Job->>EventBus : publish(Event)
EventBus->>EventBus : persist(event)
EventBus->>Handlers : dispatch(handler)
App->>Scheduler : stop()
Scheduler->>Scheduler : cancel all tasks
```

**Diagram sources**
- [orchestrator.py:261-330](file://core/orchestrator.py#L261-L330)
- [scheduler.py:17-50](file://core/scheduler.py#L17-L50)
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)

## Detailed Component Analysis

### Scheduler Implementation
The scheduler maintains three internal collections:
- `_jobs`: pending `(interval, coroutine)` pairs registered before startup.
- `_tasks`: active asyncio tasks created when jobs run.
- `_running`: boolean flag controlling the job loop.

Key behaviors:
- `schedule(interval, coro)` registers a job immediately. If the scheduler is already running, it spawns the job right away.
- `_spawn_job` wraps the coroutine in an async loop that calls the coroutine, logs exceptions, and sleeps for the configured interval.
- `start()` transitions the scheduler into the running state and spawns all previously registered jobs.
- `stop()` sets `_running` to false, cancels all tasks, gathers them with exception suppression, and clears the task list.

```mermaid
flowchart TD
Start([Schedule Call]) --> Register["Append interval and coroutine to _jobs"]
Register --> Running{"Scheduler already running?"}
Running --> |Yes| Spawn["Create asyncio task with wrapper loop"]
Running --> |No| WaitStart["Wait for start()"]
WaitStart --> StartLoop["start(): set _running=True"]
StartLoop --> SpawnAll["Spawn all registered jobs"]
Spawn --> Loop["Wrapper loop: await coroutine(), catch exceptions, sleep(interval)"]
SpawnAll --> Loop
Loop --> StopCall{"stop() called?"}
StopCall --> |Yes| Cancel["Cancel all tasks and gather"]
StopCall --> |No| Continue["Continue sleeping and executing"]
Cancel --> End([Stopped])
Continue --> Loop
```

**Diagram sources**
- [scheduler.py:17-50](file://core/scheduler.py#L17-L50)

#### Supported Scheduling Patterns
- **Interval-based execution**: Supported. Callers pass a float interval in seconds.
- **Cron-like expressions**: Not supported. There is no expression parser or calendar-aware scheduling.
- **One-time delayed tasks**: Not supported. The wrapper always loops until the scheduler stops.
- **Task prioritization**: Not supported. Jobs execute independently without a priority queue.
- **Retry mechanisms**: Not implemented. Exceptions are logged, but the loop continues without retries.
- **Resource management**: No built-in concurrency limits, rate limiting, or per-job resource isolation.

**Section sources**
- [scheduler.py:11-50](file://core/scheduler.py#L11-L50)

### Execution Context Management
Each scheduled job runs in its own asyncio task. This means:
- Jobs share the same event loop.
- Jobs do not have isolated process-level resources unless they manage their own connections or caches.
- Long-running or blocking operations can delay other tasks if they do not yield control properly.
- Cancellation is propagated through `asyncio.CancelledError`, which the wrapper re-raises to allow clean shutdown.

```mermaid
classDiagram
class Scheduler {
-list _jobs
-list _tasks
-bool _running
+schedule(interval, coro)
+start()
+stop()
-_spawn_job(interval, coro)
}
class Task {
+await coroutine()
+sleep(interval)
+handle_exception()
}
Scheduler --> Task : "creates asyncio.Task"
```

**Diagram sources**
- [scheduler.py:11-50](file://core/scheduler.py#L11-L50)

**Section sources**
- [scheduler.py:17-50](file://core/scheduler.py#L17-L50)

### Error Handling and Logging
- Scheduled task exceptions are caught and logged at error level.
- `CancelledError` is re-raised so that `stop()` can cancel tasks cleanly.
- The scheduler does not track failure counts, last execution times, or backoff strategies.

For broader system errors, the event bus logs handler failures and persistence failures separately, allowing event processing to continue even when individual handlers or persistence fail.

**Section sources**
- [scheduler.py:20-28](file://core/scheduler.py#L20-L28)
- [event_bus.py:79-107](file://core/event_bus.py#L79-L107)

### Integration with the Event Bus
The scheduler itself does not publish events. However, components that use the scheduler often publish events through the event bus after completing work. The event bus:
- Accepts typed and wildcard subscribers.
- Persists events optionally via a callback configured on the orchestrator.
- Dispatches events to subscribers sequentially within the event bus worker loop.
- Tracks dropped events when the queue is full.

```mermaid
sequenceDiagram
participant Job as "Scheduled Job"
participant EventBus as "EventBus"
participant Handler as "Subscriber Handler"
participant Persist as "Persistence Callback"
Job->>EventBus : publish(Event)
EventBus->>Persist : persist(event)
Persist-->>EventBus : success or exception
EventBus->>Handler : await handler(event)
Handler-->>EventBus : success or exception
```

**Diagram sources**
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)
- [orchestrator.py:306-315](file://core/orchestrator.py#L306-L315)

**Section sources**
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [orchestrator.py:306-315](file://core/orchestrator.py#L306-L315)

### Application Lifecycle and Shutdown
The application entry point:
- Loads environment variables and config.
- Validates configuration.
- Initializes the database.
- Creates and initializes the orchestrator.
- Starts the event bus as a background task.
- Registers signal handlers for graceful shutdown.
- Stops the orchestrator and cancels background tasks during cleanup.

The orchestrator coordinates component initialization, disaster recovery, event subscriptions, and runtime settings.

**Section sources**
- [main.py:45-100](file://main.py#L45-L100)
- [orchestrator.py:261-330](file://core/orchestrator.py#L261-L330)

### Usage Examples

#### Creating a Scheduled Task
To create a periodic task:
1. Import the scheduler.
2. Define an async coroutine representing the task logic.
3. Call `schedule(interval, coroutine)` before or after starting the scheduler.
4. Call `start()` to begin execution.
5. Call `stop()` when shutting down.

A test demonstrates this pattern by registering a coroutine, starting the scheduler, waiting briefly, and stopping it.

**Section sources**
- [test_core.py:89-103](file://tests/test_core.py#L89-L103)
- [scheduler.py:30-50](file://core/scheduler.py#L30-L50)

#### Implementing Task Callbacks
A task callback is simply an async function that performs the desired work. If the callback needs to notify other components, it should publish events through the event bus rather than calling components directly. This keeps the scheduler decoupled from business logic.

Recommended callback responsibilities:
- Perform I/O asynchronously.
- Handle internal errors and log meaningful context.
- Publish structured events for downstream consumers.
- Avoid blocking operations.

**Section sources**
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)

#### Monitoring Task Execution
The current scheduler does not expose execution metrics such as run count, last success time, or failure history. For monitoring:
- Use structured logging around task callbacks.
- Publish completion or failure events through the event bus.
- Subscribe to those events in a monitoring or dashboard component.
- Optionally persist relevant events using the event bus persistence callback.

**Section sources**
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)
- [orchestrator.py:306-315](file://core/orchestrator.py#L306-L315)

## Dependency Analysis
The scheduler has minimal external dependencies:
- It uses asyncio for concurrency.
- It uses standard logging.
- It does not depend on the event bus, database, or exchange clients.

The orchestrator depends on many subsystems, including the event bus, scanner, simulator, intelligence core, learning services, and disaster recovery. The scheduler is not currently wired into the orchestrator’s main lifecycle in the analyzed code paths, meaning it must be explicitly instantiated and managed by higher-level code if used.

```mermaid
graph LR
Scheduler["Scheduler"] --> Asyncio["asyncio"]
Scheduler --> Logging["logging"]
Orchestrator["Orchestrator"] --> EventBus["EventBus"]
Orchestrator --> Scanner["Scanner"]
Orchestrator --> Simulator["Simulator"]
Orchestrator --> Intelligence["IntelligenceCore"]
Orchestrator --> Learning["Learning Services"]
Orchestrator --> Recovery["Disaster Recovery"]
```

**Diagram sources**
- [scheduler.py:1-50](file://core/scheduler.py#L1-L50)
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)

**Section sources**
- [scheduler.py:1-50](file://core/scheduler.py#L1-L50)
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)

## Performance Considerations
- **Concurrency model**: All jobs share the event loop. CPU-bound work should be offloaded to threads or processes to avoid blocking other tasks.
- **Interval accuracy**: The interval includes both coroutine execution time and sleep time. Slow coroutines effectively increase the effective period.
- **Memory usage**: Each scheduled job creates an asyncio task. A large number of jobs increases memory and context-switch overhead.
- **Queue pressure**: If tasks publish many events, the event bus queue may fill up. Dropped events are tracked and logged.
- **Shutdown latency**: `stop()` cancels all tasks and waits for them to finish. Long-running coroutines can delay shutdown.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Scheduled Task Fails Repeatedly
Symptoms:
- Logs show repeated “Scheduled task failed” messages.
- The task continues running despite failures.

Likely causes:
- The coroutine raises an exception on every iteration.
- External I/O (database, network, file system) is failing.
- Missing configuration or unavailable resources.

Actions:
- Inspect the logged exception and surrounding context.
- Add structured logging or publish diagnostic events from the task.
- Verify connectivity and configuration for external dependencies.
- Consider adding retry logic inside the task if appropriate.

**Section sources**
- [scheduler.py:20-28](file://core/scheduler.py#L20-L28)

### Event Bus Drops Events
Symptoms:
- Logs indicate the event bus is full and dropping events.
- Downstream components miss events.

Likely causes:
- Subscribers are slow.
- Persistence is slow or failing.
- Too many events are being published.

Actions:
- Identify slow subscribers and optimize their handlers.
- Check persistence health and database latency.
- Reduce event volume or batch events where possible.
- Monitor the dropped event counter.

**Section sources**
- [event_bus.py:44-57](file://core/event_bus.py#L44-L57)
- [event_bus.py:127-133](file://core/event_bus.py#L127-L133)

### Scheduler Does Not Stop Immediately
Symptoms:
- Application shutdown takes longer than expected.
- Background tasks remain active briefly after `stop()`.

Likely causes:
- Coroutines contain long-running operations.
- Coroutines do not respond promptly to cancellation.

Actions:
- Ensure coroutines check for cancellation or use short await points.
- Avoid blocking I/O inside scheduled tasks.
- Add timeouts around long operations.

**Section sources**
- [scheduler.py:43-50](file://core/scheduler.py#L43-L50)

### No Task Completion Notifications
Symptoms:
- Other components are unaware when a scheduled task finishes.

Likely causes:
- The scheduler does not automatically publish events.
- The task callback does not publish events.

Actions:
- Publish structured events from the task callback.
- Subscribe to completion events in monitoring or UI components.
- Persist important completion events if recovery or audit trails are required.

**Section sources**
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)

## Conclusion
Black Market AI’s scheduler is a focused, asyncio-based interval executor. It is well-suited for simple periodic background work but does not provide advanced scheduling features such as cron expressions, one-time delays, priorities, retries, or built-in resource isolation. For richer scheduling requirements, consider extending the scheduler with expression parsing, a priority queue, retry/backoff logic, and explicit metrics. Until then, the recommended pattern is to keep task callbacks small, asynchronous, resilient, and event-driven so that the rest of the system remains observable and loosely coupled.

[No sources needed since this section summarizes without analyzing specific files]