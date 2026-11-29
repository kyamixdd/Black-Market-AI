# Candle & Price Data Management

<cite>
**Referenced Files in This Document**
- [candle_manager.py](file://market/candle_manager.py)
- [data_integrity.py](file://market/data_integrity.py)
- [data_reliability.py](file://market/data_reliability.py)
- [models.py](file://database/models.py)
- [repositories.py](file://database/repositories.py)
- [test_market_timeframes.py](file://tests/test_market_timeframes.py)
- [test_integration_phase8.py](file://tests/test_integration_phase8.py)
- [MarketChart.tsx](file://blackmarket-desktop/src/components/charts/MarketChart.tsx)
- [websocket.ts](file://blackmarket-desktop/src/services/websocket.ts)
- [main.py](file://src_tauri/backend/main.py)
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
This document explains the candle and price data management system used by the project. It focuses on how OHLCV (Open, High, Low, Close, Volume) data is collected, validated, organized across multiple timeframes from 1m to 1d, persisted, and consumed by downstream components such as analytics, strategies, and the frontend charting UI.

The system is composed of:
- A candle manager that organizes in-memory OHLCV series per market, symbol, and timeframe.
- A data integrity guardian that checks freshness, continuity, ticker consistency, and anomalies.
- Shared validation and reliability primitives for symbols, prices, volumes, candles, source health, and TTL caching.
- A database schema and repository layer for persistent historical candles and related market data.
- Frontend and backend integration points for retrieving and displaying candle data.

## Project Structure
The relevant code lives under three main areas:
- Market data processing: `market/candle_manager.py`, `market/data_integrity.py`, `market/data_reliability.py`
- Persistence: `database/models.py`, `database/repositories.py`
- Frontend and backend integration: `blackmarket-desktop/src/components/charts/MarketChart.tsx`, `blackmarket-desktop/src/services/websocket.ts`, `src_tauri/backend/main.py`

```mermaid
graph TB
CM["CandleManager<br/>In-memory OHLCV"] --> DI["DataIntegrityGuardian<br/>Freshness, gaps, anomalies"]
CM --> DR["DataReliabilityPrimitives<br/>Validation, health, TTL cache"]
CM --> DBRepo["Repository.save_candles()<br/>Upsert historical candles"]
DBRepo --> DBModel["CandleModel<br/>SQLite schema"]
Frontend["MarketChart.tsx<br/>Fetches candles"] --> API["Backend API"]
BackendMain["Backend startup<br/>WebSocket + Orchestrator"] --> Frontend
```

**Diagram sources**
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)
- [models.py:43-61](file://database/models.py#L43-L61)
- [repositories.py:174-212](file://database/repositories.py#L174-L212)
- [MarketChart.tsx:39-62](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L39-L62)
- [websocket.ts:26-367](file://blackmarket-desktop/src/services/websocket.ts#L26-L367)
- [main.py:145-207](file://src_tauri/backend/main.py#L145-L207)

**Section sources**
- [candle_manager.py:1-285](file://market/candle_manager.py#L1-L285)
- [data_integrity.py:1-144](file://market/data_integrity.py#L1-L144)
- [data_reliability.py:1-147](file://market/data_reliability.py#L1-L147)
- [models.py:1-464](file://database/models.py#L1-L464)
- [repositories.py:1-1126](file://database/repositories.py#L1-L1126)
- [MarketChart.tsx:39-82](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L39-L82)
- [websocket.ts:1-367](file://blackmarket-desktop/src/services/websocket.ts#L1-L367)
- [main.py:145-207](file://src_tauri/backend/main.py#L145-L207)

## Core Components
- CandleManager: Maintains sorted OHLCV series per `(market, symbol, timeframe)`, supports adding new candles, updating the current unclosed candle, detecting missing candles, returning OHLC arrays, and collecting historical data from exchange clients.
- DataIntegrityGuardian: Validates freshness, continuity, ticker consistency, and anomaly detection using ATR; tracks per-symbol health status.
- DataReliabilityPrimitives: Provides symbol validation, price/volume validation, candle validation with timestamp and range checks, market data health tracking, and a bounded TTL cache.
- Database Models and Repository: Defines the SQLite schema for candles and other entities, and provides bulk upsert operations for historical candles.

Key responsibilities:
- Organize OHLCV data across supported timeframes from 1m to 1d.
- Validate incoming data before insertion or update.
- Detect gaps and anomalies to protect signal generation.
- Persist validated historical candles efficiently.
- Expose retrieval APIs for charts and analysis.

**Section sources**
- [candle_manager.py:23-285](file://market/candle_manager.py#L23-L285)
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)
- [models.py:43-61](file://database/models.py#L43-L61)
- [repositories.py:174-212](file://database/repositories.py#L174-L212)

## Architecture Overview
The candle and price data pipeline connects exchange clients, in-memory aggregation, integrity checks, persistence, and frontend consumption.

```mermaid
sequenceDiagram
participant Exchange as "Exchange Client"
participant CM as "CandleManager"
participant DR as "DataReliability"
participant DI as "DataIntegrityGuardian"
participant Repo as "Repository"
participant DB as "SQLite"
participant FE as "Frontend Chart"
Exchange->>CM : get_klines(symbol, timeframe, limit)
CM->>DR : validate_candle(...)
DR-->>CM : valid/invalid
CM->>CM : add_candle/update_current_candle
CM->>DI : detect_missing_candles()
DI-->>CM : gap detected or OK
CM->>Repo : save_candles(validated candles)
Repo->>DB : upsert candles
FE->>Repo : get_candles(symbol, market, timeframe)
Repo-->>FE : ordered candles
```

**Diagram sources**
- [candle_manager.py:209-285](file://market/candle_manager.py#L209-L285)
- [data_reliability.py:44-64](file://market/data_reliability.py#L44-L64)
- [data_integrity.py:47-55](file://market/data_integrity.py#L47-L55)
- [repositories.py:174-212](file://database/repositories.py#L174-L212)
- [repositories.py:104-118](file://database/repositories.py#L104-L118)

## Detailed Component Analysis

### CandleManager
CandleManager is the central in-memory organizer for OHLCV data. It maintains:
- A dictionary keyed by `(market, symbol, timeframe)` mapping to a list of candle dictionaries.
- A maximum series length to bound memory usage.
- Collection status and warning suppression for historical refresh operations.

Supported timeframes include 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 12h, 1d, and 1w. The manager validates each candle through shared validation functions before insertion.

Key behaviors:
- Add candle: deduplicates by `open_time`, inserts in sorted order, enforces max series size.
- Update current candle: replaces the latest unclosed candle only if it is newer than the stored close time.
- Missing candle detection: scans recent series for gaps larger than expected interval.
- Retrieval helpers: returns series, closes, volumes, highs, lows, and OHLC arrays.
- Historical collection: fetches klines from exchange client, computes clock offset, updates collection status, and logs recovery/failure.

```mermaid
flowchart TD
Start(["add_candle"]) --> Validate["Validate market/symbol/timeframe"]
Validate --> ValidTF{"Valid timeframe?"}
ValidTF --> |No| Reject["Return False"]
ValidTF --> |Yes| ValidateCandle["validate_candle(...)"]
ValidateCandle --> ValidCandle{"Candle valid?"}
ValidCandle --> |No| Reject
ValidCandle --> |Yes| FindIndex["_find_candle_index(series, open_time)"]
FindIndex --> Duplicate{"Duplicate open_time?"}
Duplicate --> |Yes| Reject
Duplicate --> |No| Insert["Insert candle at index"]
Insert --> Trim{"Series exceeds max?"}
Trim --> |Yes| TrimSeries["Trim oldest entries"]
Trim --> |No| ReturnTrue["Return True"]
TrimSeries --> ReturnTrue
```

**Diagram sources**
- [candle_manager.py:79-108](file://market/candle_manager.py#L79-L108)
- [data_reliability.py:44-64](file://market/data_reliability.py#L44-L64)

**Section sources**
- [candle_manager.py:15-208](file://market/candle_manager.py#L15-L208)
- [test_market_timeframes.py:1-22](file://tests/test_market_timeframes.py#L1-L22)

### Data Integrity Guardian
DataIntegrityGuardian protects downstream logic from bad data by checking:
- Freshness: ensures the latest candle is not too old relative to timeframe expectations.
- Continuity: detects gaps in recent historical data.
- Ticker consistency: compares WebSocket ticker price with last 1m candle close.
- Anomaly detection: uses ATR to flag unusual price moves.

It also tracks per-symbol health status and resets after successful resyncs.

```mermaid
flowchart TD
Start(["is_symbol_valid"]) --> SelectTF["Select finest timeframe with data"]
SelectTF --> HasTF{"Timeframe found?"}
HasTF --> |No| MarkUnhealthy["Mark unhealthy: No candle data"]
HasTF --> |Yes| CheckFresh["validate_freshness(...)"]
CheckFresh --> FreshOK{"Fresh?"}
FreshOK --> |No| MarkStale["Mark unhealthy: Stale data"]
FreshOK --> |Yes| CheckContinuity["check_continuity(...)"]
CheckContinuity --> GapFound{"Gap detected?"}
GapFound --> |Yes| MarkGap["Mark unhealthy: Gap in data"]
GapFound --> |Yes| ReturnFalse["Return False"]
GapFound --> |No| HealthCheck["Overall health check"]
HealthCheck --> Healthy{"Healthy?"}
Healthy --> |No| ReturnFalse
Healthy --> |Yes| ReturnTrue["Return True"]
```

**Diagram sources**
- [data_integrity.py:98-120](file://market/data_integrity.py#L98-L120)
- [data_integrity.py:24-55](file://market/data_integrity.py#L24-L55)

**Section sources**
- [data_integrity.py:13-144](file://market/data_integrity.py#L13-L144)

### Data Reliability Primitives
Shared utilities provide:
- Symbol validation via regex pattern.
- Price and volume validation ensuring finite positive values.
- Candle validation enforcing timestamp ordering, non-negative volume, and OHLC range correctness.
- MarketDataHealth tracking source timestamps and connection state, exposing a stable snapshot with states like LIVE, DELAYED, STALE, RECONNECTING, OFFLINE, UNAVAILABLE.
- TTLCache for short-lived bounded LRU/TTL storage.

These primitives are used by CandleManager and DataIntegrityGuardian to ensure robust input handling and consistent freshness semantics.

**Section sources**
- [data_reliability.py:15-147](file://market/data_reliability.py#L15-L147)

### Database Schema and Indexing
The persistent model for candles defines:
- Primary key columns: `symbol`, `market`, `timeframe`, `open_time`.
- OHLCV fields: `open`, `high`, `low`, `close`, `volume`.
- Additional fields: `close_time`, `quote_volume`, `trades_count`.
- Composite index: `idx_candle_sym_tf_time` over `symbol`, `market`, `timeframe`, `open_time`.

This indexing strategy optimizes queries filtering by symbol, market, timeframe, and time ranges.

```mermaid
erDiagram
CANDLE {
string symbol PK
string market PK
string timeframe PK
integer open_time PK
float open
float high
float low
float close
float volume
integer close_time
float quote_volume
integer trades_count
}
```

**Diagram sources**
- [models.py:43-61](file://database/models.py#L43-L61)

**Section sources**
- [models.py:43-61](file://database/models.py#L43-L61)

### Repository Operations for Candles
The repository provides:
- `get_candles`: retrieves candles for a given symbol, market, and timeframe, ordered by time ascending.
- `save_candles`: performs an upsert operation in chunks of 500 rows, deduplicating by `open_time` and updating OHLCV fields on conflict.

Bulk operations use SQLite insert with conflict resolution to avoid duplicate writes and reduce transaction overhead.

```mermaid
flowchart TD
Start(["save_candles"]) --> Empty{"Candles empty?"}
Empty --> |Yes| ReturnZero["Return 0"]
Empty --> |No| Dedup["Deduplicate by open_time"]
Dedup --> Chunk["Chunk into batches of 500"]
Chunk --> Upsert["sqlite_insert(...).on_conflict_do_update(...)"]
Upsert --> Commit["session.commit()"]
Commit --> ReturnCount["Return number of candles"]
```

**Diagram sources**
- [repositories.py:174-212](file://database/repositories.py#L174-L212)

**Section sources**
- [repositories.py:104-118](file://database/repositories.py#L104-L118)
- [repositories.py:174-212](file://database/repositories.py#L174-L212)

### Frontend Consumption and Real-time Integration
The frontend chart component requests candle data and formats it for visualization, including both price and volume series. The backend initializes WebSocket services and orchestrators during startup, enabling real-time event distribution.

```mermaid
sequenceDiagram
participant FE as "MarketChart.tsx"
participant API as "Backend API"
participant WS as "WebSocketService"
participant BE as "Backend Main"
FE->>API : GET /api/candles?symbol&market&timeframe
API-->>FE : JSON candles array
FE->>FE : Format time/open/high/low/close/volume
WS->>BE : Connect + authenticate
BE-->>WS : authenticated
WS->>FE : Subscribe channels + emit events
```

**Diagram sources**
- [MarketChart.tsx:39-62](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L39-L62)
- [websocket.ts:26-367](file://blackmarket-desktop/src/services/websocket.ts#L26-L367)
- [main.py:145-207](file://src_tauri/backend/main.py#L145-L207)

**Section sources**
- [MarketChart.tsx:39-82](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L39-L82)
- [websocket.ts:1-367](file://blackmarket-desktop/src/services/websocket.ts#L1-L367)
- [main.py:145-207](file://src_tauri/backend/main.py#L145-L207)

## Dependency Analysis
The components interact as follows:
- CandleManager depends on DataReliabilityPrimitives for validation and on DataIntegrityGuardian indirectly through consumers that rely on its series and gap detection.
- DataIntegrityGuardian depends on CandleManager for series access and on VolatilityAnalyzer for ATR-based anomaly detection.
- Repository depends on SQLAlchemy models for schema definition and uses SQLite-specific upsert constructs.
- Frontend consumes backend APIs and WebSocket events for live updates.

```mermaid
graph LR
DR["DataReliabilityPrimitives"] --> CM["CandleManager"]
CM --> DI["DataIntegrityGuardian"]
DI --> VA["VolatilityAnalyzer"]
CM --> Repo["Repository"]
Repo --> Model["CandleModel"]
FE["Frontend Chart"] --> API["Backend API"]
WS["WebSocketService"] --> BE["Backend Main"]
```

**Diagram sources**
- [candle_manager.py:11-12](file://market/candle_manager.py#L11-L12)
- [data_integrity.py:8-8](file://market/data_integrity.py#L8-L8)
- [repositories.py:14-37](file://database/repositories.py#L14-L37)
- [MarketChart.tsx:39-62](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L39-L62)
- [websocket.ts:26-367](file://blackmarket-desktop/src/services/websocket.ts#L26-L367)
- [main.py:145-207](file://src_tauri/backend/main.py#L145-L207)

**Section sources**
- [candle_manager.py:1-285](file://market/candle_manager.py#L1-L285)
- [data_integrity.py:1-144](file://market/data_integrity.py#L1-L144)
- [repositories.py:1-1126](file://database/repositories.py#L1-L1126)

## Performance Considerations
- In-memory series trimming: CandleManager limits series length to prevent unbounded growth.
- Binary search insertion: `_find_candle_index` uses binary search for efficient insertion into sorted series.
- Bulk upserts: Repository chunks candle writes into batches of 500 rows and uses SQLite upsert to minimize conflicts and transaction costs.
- Timeframe-aware freshness thresholds: DataIntegrityGuardian applies relaxed freshness checks based on timeframe duration.
- Clock skew handling: CandleManager computes exchange clock offset to align timestamps.

Recommendations:
- Use appropriate limits when querying candles to avoid large payloads.
- Prefer timeframe-specific queries leveraging the composite index.
- Monitor collection status and suppressed warnings to detect persistent exchange issues.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Stale data: If DataIntegrityGuardian marks data stale, verify exchange connectivity and refresh historical candles via CandleManager.collect_historical.
- Gaps in data: Use detect_missing_candles to identify missing intervals; trigger incremental syncs to fill gaps.
- Ticker inconsistency: Compare WebSocket ticker with last 1m close; investigate exchange feed discrepancies.
- Anomalies: ATR-based anomaly detection may flag spikes; review volatility analyzer outputs and consider temporary gating of signals.
- Database integrity: Backend startup checks SQLite integrity; failures require restoring from backup.

Operational tips:
- Inspect collection status via CandleManager.get_collection_status to diagnose failed refreshes.
- Reset integrity status after successful resync using DataIntegrityGuardian.reset_status.
- Use repository methods to verify persisted candles and ensure upserts succeeded.

**Section sources**
- [data_integrity.py:24-96](file://market/data_integrity.py#L24-L96)
- [candle_manager.py:209-285](file://market/candle_manager.py#L209-L285)
- [main.py:145-158](file://src_tauri/backend/main.py#L145-L158)

## Conclusion
The candle and price data management system combines robust in-memory organization, strict validation, integrity monitoring, and efficient persistence to support reliable trading analytics and frontend visualization. By validating inputs, detecting gaps and anomalies, and providing bulk upsert capabilities, the system ensures data quality and performance. Frontend and backend integration points enable real-time updates and interactive charting.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Examples of Retrieving Candle Data
- Retrieve candles from repository:
  - Call `Repository.get_candles(symbol, market, timeframe, limit=200)` to obtain ordered candles.
- Filter by time ranges:
  - Apply client-side filters on returned candles using `open_time` and `close_time`.
- Handle partial datasets:
  - Use `CandleManager.has_enough_data(market, symbol, timeframe, min_count)` to determine sufficiency before analysis.

**Section sources**
- [repositories.py:104-118](file://database/repositories.py#L104-L118)
- [candle_manager.py:203-204](file://market/candle_manager.py#L203-L204)

### Data Synchronization Processes
- Incremental updates:
  - CandleManager.update_current_candle replaces the latest unclosed candle when newer values arrive.
- Cleanup procedures:
  - Series trimming keeps memory bounded; collection status logs suppressed warnings and recovery events.

**Section sources**
- [candle_manager.py:110-139](file://market/candle_manager.py#L110-L139)
- [candle_manager.py:106-108](file://market/candle_manager.py#L106-L108)
- [candle_manager.py:33-62](file://market/candle_manager.py#L33-L62)

### Cross-Validation Between Exchanges
- While cross-exchange comparison is not explicitly implemented in the analyzed files, the architecture allows multiple exchange clients to feed CandleManager. Consumers can compare series from different markets or symbols to assess consistency.

[No sources needed since this section discusses conceptual extension beyond analyzed code]