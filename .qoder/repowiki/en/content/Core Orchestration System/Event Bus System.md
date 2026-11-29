# Event Bus System

<cite>
**Referenced Files in This Document**
- [event_bus.py](file://core/event_bus.py)
- [event_models.py](file://core/event_models.py)
- [orchestrator.py](file://core/orchestrator.py)
- [intelligence_core.py](file://intelligence/intelligence_core.py)
- [decision_engine.py](file://intelligence/decision_engine.py)
- [realtime_intelligence.py](file://src_tauri/backend/realtime_intelligence.py)
- [main.py](file://src_tauri/backend/main.py)
- [test_event_bus.py](file://tests/test_event_bus.py)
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
This document explains the Black Market AI event-driven communication layer built around the `EventBus`. The bus decouples producers and consumers by routing structured events through an in-process asynchronous queue. It supports typed subscriptions, wildcard subscriptions, optional persistence, error isolation per handler, and graceful lifecycle management.

The system is used across market scanning, signal generation, paper trading decisions, real-time monitoring, and backend health reporting. Events carry a stable envelope with identifiers, timestamps, source metadata, symbol/market context, and a flexible payload dictionary.

## Project Structure
The EventBus implementation lives under `core`, while its consumers are spread across intelligence, orchestration, and backend layers:

```mermaid
graph TB
subgraph "Core"
EB["EventBus<br/>core/event_bus.py"]
EM["Event + EventType<br/>core/event_models.py"]
ORCH["Orchestrator<br/>core/orchestrator.py"]
end
subgraph "Intelligence"
IC["IntelligenceCore<br/>intelligence/intelligence_core.py"]
DE["DecisionEngine<br/>intelligence/decision_engine.py"]
end
subgraph "Backend"
MAIN["FastAPI Lifespan<br/>src_tauri/backend/main.py"]
RTI["RealtimeIntelligence<br/>src_tauri/backend/realtime_intelligence.py"]
end
EM --> EB
IC --> EB
DE --> EB
ORCH --> EB
MAIN --> EB
RTI --> EB
```

**Diagram sources**
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [orchestrator.py:58-105](file://core/orchestrator.py#L58-L105)
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [main.py:160-187](file://src_tauri/backend/main.py#L160-L187)
- [realtime_intelligence.py:52-77](file://src_tauri/backend/realtime_intelligence.py#L52-L77)

**Section sources**
- [event_bus.py:1-133](file://core/event_bus.py#L1-L133)
- [event_models.py:1-56](file://core/event_models.py#L1-L56)
- [orchestrator.py:58-105](file://core/orchestrator.py#L58-L105)
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)
- [main.py:160-187](file://src_tauri/backend/main.py#L160-L187)
- [realtime_intelligence.py:52-77](file://src_tauri/backend/realtime_intelligence.py#L52-L77)

## Core Components
The EventBus system consists of two primary building blocks:

| Component | Responsibility | Key Behaviors |
|---|---|---|
| `Event` and `EventType` | Define the message contract | Immutable-style Pydantic model, unique ID, timestamp, source, symbol, market, and JSON-like payload. Enumerated event types cover market data, signals, trades, positions, orders, learning, models, risk, and system health. |
| `EventBus` | In-process async event router | Bounded `asyncio.Queue`, typed and wildcard subscribers, optional persistence callback, per-handler exception isolation, drop-on-overflow logging, and lifecycle methods for running and stopping. |

Important characteristics:
- Publishing is non-blocking from the caller’s perspective; overflow is logged and counted rather than raising to the producer.
- The bus dispatches both exact-type handlers and wildcard handlers for each event.
- Persistence failures do not stop event dispatching.
- Handler exceptions are caught and logged without terminating the bus loop.
- The bus exposes pending queue size and dropped event count for diagnostics.

**Section sources**
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)

## Architecture Overview
At runtime, the FastAPI backend initializes the database, creates the orchestrator, starts WebSocket and real-time services, and runs the event bus as an asyncio task. Producers publish `Event` objects; the bus persists them (if configured), then invokes matching subscribers.

```mermaid
sequenceDiagram
participant Producer as "Producer Component"
participant Bus as "EventBus"
participant Persist as "Persistence Callback"
participant Subscriber as "Typed/Wildcard Subscriber"
Producer->>Bus : "publish(event)"
Bus->>Bus : "queue.put_nowait(event)"
alt Queue full
Bus-->>Producer : "no exception; increment dropped counter"
else Queued successfully
Bus->>Persist : "persist(event) if configured"
Persist-->>Bus : "success or exception"
Bus->>Subscriber : "await handler(event)"
Subscriber-->>Bus : "success or exception"
end
```

**Diagram sources**
- [event_bus.py:44-109](file://core/event_bus.py#L44-L109)
- [main.py:174-187](file://src_tauri/backend/main.py#L174-L187)

### Lifecycle Integration
The backend lifespan:
1. Validates configuration and database integrity.
2. Creates and initializes the orchestrator.
3. Starts WebSocket and real-time intelligence services.
4. Starts the event bus task.
5. Publishes a system health readiness event.
6. On shutdown, stops real-time intelligence, orchestrator, event bus, WebSocket manager, and database.

**Section sources**
- [main.py:121-210](file://src_tauri/backend/main.py#L121-L210)

## Detailed Component Analysis

### Event Model and Message Types
The event model defines a consistent envelope for all internal messages.

| Field | Type | Meaning |
|---|---|---|
| `event_id` | string | Unique identifier generated per event. |
| `event_type` | string | One of the enumerated domain events. |
| `timestamp` | datetime | UTC creation time. |
| `source` | string | Component that produced the event. |
| `symbol` | string or null | Trading symbol when applicable. |
| `market` | string or null | Market context such as spot or futures. |
| `payload` | dict | Flexible business data attached to the event. |

Common event categories include:
- Market data and snapshots.
- Signal lifecycle: proposed, validated, rejected, expired.
- Prediction and learning updates.
- Trade and order lifecycle.
- Position lifecycle.
- Model training, promotion, and rollback.
- Risk alerts and system health.

A helper function constructs events with the required fields and optional symbol/market context.

**Section sources**
- [event_models.py:12-56](file://core/event_models.py#L12-L56)

### EventBus Implementation
The bus manages:
- An `asyncio.Queue` with configurable capacity.
- A subscriber registry mapping event types to lists of async handlers.
- A wildcard subscription key for global handlers.
- Optional persistence via a callable set through `set_persist`.
- Dropped-event counting and structured observability logs.

Key behaviors:
- `subscribe`: register a handler for a specific event type.
- `subscribe_all`: register a handler for every event.
- `unsubscribe_all`: remove a handler from both typed and wildcard subscriptions.
- `publish`: enqueue events; on overflow, increment a dropped counter and log.
- `publish_many`: iterate over events and publish each asynchronously.
- `run`: main dispatch loop that persists, routes, and handles errors per event and per handler.
- `stop`: mark stopping state, wait for queue drain with timeout, and update status.
- Properties `pending` and `dropped` expose runtime metrics.

```mermaid
flowchart TD
Start(["Event published"]) --> Enqueue["Try queue.put_nowait"]
Enqueue --> Full{"Queue full?"}
Full --> |Yes| Drop["Increment dropped counter<br/>Log overflow"]
Full --> |No| Dispatch["Get event from queue"]
Dispatch --> PersistCheck{"Persistence configured?"}
PersistCheck --> |Yes| Persist["Call persist(event)"]
PersistCheck --> |No| Route["Collect handlers"]
Persist --> Route
Route --> Handlers["Invoke typed and wildcard handlers"]
Handlers --> HandlerError{"Handler raised?"}
HandlerError --> |Yes| LogHandler["Log handler failure<br/>Continue with next handler"]
HandlerError --> |No| NextEvent["Next event"]
LogHandler --> NextEvent
Drop --> End(["Return to caller"])
NextEvent --> End
```

**Diagram sources**
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)

**Section sources**
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)

### Orchestrator Subscriptions and Routing
The orchestrator acts as a central hub and registers many event handlers during initialization. It wires:
- Signal validation and autonomous paper-trading decisions.
- Market data and snapshot handling.
- Learning feedback through position closure.
- Order and trade lifecycle tracking.
- Risk alerts.
- System health events.
- Model lifecycle events.

The orchestrator also sets the event persistence callback before registering handlers, ensuring critical events can be persisted for recovery.

```mermaid
classDiagram
class Orchestrator {
+initialize()
+_setup_subscriptions()
+_on_signal_proposed(event)
+_on_signal_validated(event)
+_on_signal_rejected(event)
+_on_market_data(event)
+_on_market_snapshot(event)
+_on_position_closed(event)
+_on_position_opened(event)
+_on_order_placed(event)
+_on_order_filled(event)
+_on_order_cancelled(event)
+_on_risk_alert(event)
+_on_system_health(event)
+_on_model_trained(event)
+_on_model_promoted(event)
+_on_model_rolled_back(event)
}
class EventBus {
+subscribe(event_type, handler)
+subscribe_all(handler)
+unsubscribe_all(handler)
+set_persist(persist)
+publish(event)
+publish_many(events)
+run()
+stop()
}
Orchestrator --> EventBus : "registers handlers"
```

**Diagram sources**
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)
- [event_bus.py:27-42](file://core/event_bus.py#L27-L42)

**Section sources**
- [orchestrator.py:306-315](file://core/orchestrator.py#L306-L315)
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)

### Intelligence Pipeline and Decision Engine
Signal generation flows through the intelligence core and decision engine before reaching the event bus:

1. `IntelligenceCore.analyze_symbol` builds multi-timeframe features and runs strategies.
2. Valid strategy outputs become signals with regime and weight metadata.
3. `IntelligenceCore.process_signals` deduplicates and submits signals to the decision engine.
4. `DecisionEngine.evaluate_signal` validates the signal, calculates confidence, and publishes either `SIGNAL_VALIDATED` or `SIGNAL_REJECTED`.

```mermaid
sequenceDiagram
participant Scanner as "Scanner / External Producer"
participant IC as "IntelligenceCore"
participant DE as "DecisionEngine"
participant Bus as "EventBus"
participant Orchestrator as "Orchestrator"
Scanner->>IC : "analyze_symbol(symbol, market)"
IC->>IC : "build OHLC features"
IC->>IC : "run strategies"
IC->>DE : "evaluate_signal(signal)"
DE->>Bus : "publish(SIGNAL_PROPOSED or SIGNAL_REJECTED)"
alt High confidence
DE->>Bus : "publish(SIGNAL_VALIDATED)"
Bus->>Orchestrator : "_on_signal_validated(event)"
Orchestrator->>Orchestrator : "confidence gate, risk check, paper execution"
else Low confidence
DE->>Bus : "publish(SIGNAL_REJECTED)"
Bus->>Orchestrator : "_on_signal_rejected(event)"
end
```

**Diagram sources**
- [intelligence_core.py:61-144](file://intelligence/intelligence_core.py#L61-L144)
- [decision_engine.py:21-47](file://intelligence/decision_engine.py#L21-L47)
- [orchestrator.py:608-650](file://core/orchestrator.py#L608-L650)

**Section sources**
- [intelligence_core.py:29-144](file://intelligence/intelligence_core.py#L29-L144)
- [decision_engine.py:15-47](file://intelligence/decision_engine.py#L15-L47)

### Real-Time Intelligence Consumer
The real-time intelligence service subscribes to all events but only processes market data and snapshot events. It maintains bounded queues, tracks duplicate event IDs, and evaluates monitoring tasks against price thresholds.

Key behaviors:
- Subscribes globally using `subscribe_all`.
- Filters to market events.
- Drops oldest queued market update when saturated to keep current state.
- Deduplicates events by `event_id`.
- Tracks active monitoring tasks with expiry and trigger state.

```mermaid
flowchart TD
OnEvent["RealtimeIntelligence.on_event(event)"] --> Filter{"Market event?"}
Filter --> |No| Ignore["Ignore event"]
Filter --> |Yes| QueuePut["Try queue.put_nowait"]
QueuePut --> Saturated{"Queue full?"}
Saturated --> |Yes| Evict["Drop oldest event<br/>Keep newest"]
Saturated --> |No| Worker["Worker picks event"]
Evict --> Worker
Worker --> Dedup{"Duplicate event_id?"}
Dedup --> |Yes| Skip["Skip processing"]
Dedup --> |No| Evaluate["Evaluate monitoring tasks"]
Evaluate --> Update["Update task state and counters"]
```

**Diagram sources**
- [realtime_intelligence.py:72-157](file://src_tauri/backend/realtime_intelligence.py#L72-L157)

**Section sources**
- [realtime_intelligence.py:52-157](file://src_tauri/backend/realtime_intelligence.py#L52-L157)

### Backend SSE Stream
The backend exposes an authenticated Server-Sent Events stream that subscribes to all events and forwards serialized event dictionaries to dashboard clients. When the SSE client queue fills, it drops the oldest entry to avoid blocking the trading event bus.

**Section sources**
- [main.py:373-414](file://src_tauri/backend/main.py#L373-L414)

## Dependency Analysis
The EventBus has low coupling with producers and consumers because they interact only through the public API and the event envelope.

```mermaid
graph LR
EM["event_models.py"] --> EB["event_bus.py"]
IC["intelligence_core.py"] --> EB
DE["decision_engine.py"] --> EB
ORCH["orchestrator.py"] --> EB
MAIN["main.py"] --> EB
RTI["realtime_intelligence.py"] --> EB
```

**Diagram sources**
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [intelligence_core.py:29-52](file://intelligence/intelligence_core.py#L29-L52)
- [decision_engine.py:7-47](file://intelligence/decision_engine.py#L7-L47)
- [orchestrator.py:24-78](file://core/orchestrator.py#L24-L78)
- [main.py:35-37](file://src_tauri/backend/main.py#L35-L37)
- [realtime_intelligence.py:17-18](file://src_tauri/backend/realtime_intelligence.py#L17-L18)

### Coupling and Cohesion
- `EventBus` is cohesive around queue management, subscription routing, persistence integration, and lifecycle control.
- Consumers depend on `EventBus` for publishing and subscribing, keeping domain logic separate from transport details.
- The orchestrator centralizes handler registration, improving cohesion of cross-cutting concerns like risk, learning, and system health.

### Potential Risks
- Overflow behavior silently drops events without backpressure to callers.
- No built-in retry or replay mechanism after restart.
- Wildcard subscriptions can increase handler load.
- Persistence failures are isolated but may hide downstream issues if not monitored.

**Section sources**
- [event_bus.py:44-109](file://core/event_bus.py#L44-L109)
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)

## Performance Considerations
- **Queue capacity**: The default bus queue capacity is 4096. If producers outpace consumers, events will be dropped and counted. Increase capacity only after identifying slow subscribers or persistence bottlenecks.
- **Handler latency**: Each handler runs synchronously in the bus dispatch loop. Long-running handlers block subsequent events. Offload heavy work to background tasks where appropriate.
- **Persistence cost**: Persistence is called before dispatch. Database write latency directly affects event throughput. Ensure persistence is fast and resilient.
- **Wildcard handlers**: Global handlers receive every event. Use them sparingly and ensure they are lightweight.
- **Memory usage**: The event envelope includes a payload dictionary. Avoid attaching large payloads; prefer references or compact structures.
- **Backpressure alternatives**: For high-frequency market data, consider specialized consumers like `RealtimeIntelligence`, which intentionally evicts older updates to preserve recency.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Symptoms and Causes
| Symptom | Likely Cause | Recommended Action |
|---|---|---|
| Events never reach subscribers | Bus not started or handler not registered | Verify `bus.run()` is scheduled and `subscribe`/`subscribe_all` is called before publishing. |
| Events are dropped | Queue overflow due to slow consumers or persistence | Check `bus.dropped`, inspect handler latency, and review persistence performance. |
| Handler crashes do not stop the bus | Per-handler exception isolation | Inspect handler traceback and fix the failing component; other events continue processing. |
| Persistence fails but events still process | Persistence callback raises exceptions | Monitor persistence logs and database health; the bus continues dispatching. |
| Dashboard SSE lags | SSE client queue full | The backend drops oldest SSE entries; verify client consumption speed. |
| Real-time monitoring misses updates | Realtime intelligence queue saturated | Review queue capacity and consumer processing rate; monitor dropped event counters. |

### Diagnostic Properties and Logs
- `EventBus.pending`: number of queued events waiting for dispatch.
- `EventBus.dropped`: total number of events dropped due to queue overflow.
- Structured logs include operation outcomes, event types, handler names, exception types, and recommendations.

**Section sources**
- [event_bus.py:44-133](file://core/event_bus.py#L44-L133)
- [main.py:373-414](file://src_tauri/backend/main.py#L373-L414)
- [realtime_intelligence.py:91-157](file://src_tauri/backend/realtime_intelligence.py#L91-L157)

## Conclusion
The Black Market AI EventBus provides a simple, robust foundation for decoupled communication between components. It emphasizes structured events, asynchronous processing, error isolation, and observable behavior. While it currently drops events on overflow and lacks durable replay, it offers clear extension points for persistence, backpressure, and advanced routing.

For production reliability:
- Keep handlers fast and idempotent.
- Monitor queue depth, dropped counts, and persistence failures.
- Use typed subscriptions for critical paths and wildcard subscriptions only for lightweight observers.
- Plan durable outbox/inbox and replay mechanisms for mission-critical events.
- Size queues according to observed throughput and consumer latency.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Creating Custom Events
To create a custom event:
1. Choose an appropriate event type or extend the event type enumeration if adding a new domain event.
2. Construct an `Event` using the provided helper or directly instantiate the model.
3. Include meaningful `source`, `symbol`, `market`, and `payload` fields.
4. Publish through the shared `EventBus` instance.

Example reference path:
- [event_models.py:39-56](file://core/event_models.py#L39-L56)
- [event_bus.py:44-61](file://core/event_bus.py#L44-L61)

### Implementing Event Handlers
To implement a handler:
1. Define an async function accepting an `Event`.
2. Register it with `subscribe` for a specific event type or `subscribe_all` for all events.
3. Handle expected payload fields safely.
4. Catch and log exceptions inside the handler to avoid leaking errors into the bus loop.

Example reference path:
- [event_bus.py:27-42](file://core/event_bus.py#L27-L42)
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)

### Handling Event Errors
- Persistence errors are logged and do not stop event dispatch.
- Handler errors are logged with handler identity and exception type.
- Overflow events increment a dropped counter and emit structured logs.
- Use observability logs to identify slow handlers, database issues, and queue saturation.

Example reference path:
- [event_bus.py:79-107](file://core/event_bus.py#L79-L107)

### Testing the EventBus
The test suite demonstrates:
- Basic publish-subscribe flow.
- Continuation when persistence raises an exception.
- Graceful stop behavior even when the bus was never started.

Example reference path:
- [test_event_bus.py:10-69](file://tests/test_event_bus.py#L10-L69)