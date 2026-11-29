# Market Scanning & Discovery

<cite>
**Referenced Files in This Document**
- [market_discovery.py](file://exchange/market_discovery.py)
- [symbol_registry.py](file://exchange/symbol_registry.py)
- [scanner.py](file://market/scanner.py)
- [market_cache.py](file://market/market_cache.py)
- [config.py](file://config.py)
- [orchestrator.py](file://core/orchestrator.py)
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
This document explains the market scanning and discovery system that builds a live, tradable universe of exchange symbols, filters them by eligibility and liquidity, refreshes their market data, and feeds downstream technical analysis and strategy evaluation. The system is composed of:

- A **market discovery engine** that queries public exchange endpoints to build an initial symbol registry.
- A **symbol registry** that stores metadata such as precision, minimum notional, tick size, step size, and trading status.
- A **scanner** that periodically retrieves ticker snapshots, ranks candidates by volume, refreshes candle history for selected symbols, and invokes the intelligence core for prioritized analysis.
- An **in-memory market cache** that holds prices, volumes, changes, mark prices, funding rates, and timestamps.
- An **orchestrator** that wires discovery, registry persistence, scanner lifecycle, runtime settings, and health reporting together.

The design emphasizes bounded concurrency, rotation through the eligible universe, exchange rate limiting, event-driven fan-out, and clear observability events for diagnostics.

## Project Structure
The relevant subsystems are split across three layers:

| Layer | Responsibility | Key Files |
|---|---|---|
| Exchange layer | Public REST discovery, symbol metadata extraction, exchange-specific filtering | `exchange/market_discovery.py`, `exchange/symbol_registry.py` |
| Market layer | Scanner orchestration, candidate ranking, candle refresh, stream handling, cache updates | `market/scanner.py`, `market/market_cache.py` |
| Core layer | Lifecycle wiring, initialization, persistence, runtime configuration, health monitoring | `core/orchestrator.py`, `config.py` |

```mermaid
graph TB
Orchestrator["Orchestrator<br/>Lifecycle, persistence, runtime settings"] --> Discovery["MarketDiscovery<br/>Public exchange info"]
Orchestrator --> Registry["SymbolRegistry<br/>Eligible instruments"]
Orchestrator --> Scanner["Scanner<br/>Ticker scan, ranking, analysis"]
Discovery --> Registry
Scanner --> Registry
Scanner --> Cache["MarketCache<br/>Prices, volumes, timestamps"]
Scanner --> Intelligence["IntelligenceCore<br/>Prioritized analysis"]
```

**Diagram sources**
- [orchestrator.py:58-112](file://core/orchestrator.py#L58-L112)
- [market_discovery.py:26-33](file://exchange/market_discovery.py#L26-L33)
- [symbol_registry.py:9-19](file://exchange/symbol_registry.py#L9-L19)
- [scanner.py:24-63](file://market/scanner.py#L24-L63)
- [market_cache.py:13-25](file://market/market_cache.py#L13-L25)

**Section sources**
- [orchestrator.py:58-112](file://core/orchestrator.py#L58-L112)
- [market_discovery.py:1-33](file://exchange/market_discovery.py#L1-L33)
- [symbol_registry.py:1-19](file://exchange/symbol_registry.py#L1-L19)
- [scanner.py:1-63](file://market/scanner.py#L1-L63)
- [market_cache.py:1-25](file://market/market_cache.py#L1-L25)

## Core Components
This section summarizes each component’s role in scanning and discovery.

### Market Discovery
- Queries public Binance Spot and USD-M Futures exchange information endpoints.
- Filters symbols whose status is `TRADING`.
- Extracts exchange-specific filters such as lot size, price filter, and minimum notional.
- Registers eligible symbols into the shared `SymbolRegistry`.
- Uses a rate limiter and retry logic with exponential backoff for unreachable or throttled endpoints.
- Emits observability events for successful retrieval, failures, and final discovery counts.

Key behaviors:
- Spot and futures discovery can be independently enabled.
- Failed requests log structured error events with recommendations.
- The HTTP session is created lazily and closed after discovery completes.

**Section sources**
- [market_discovery.py:22-33](file://exchange/market_discovery.py#L22-L33)
- [market_discovery.py:45-88](file://exchange/market_discovery.py#L45-L88)
- [market_discovery.py:90-133](file://exchange/market_discovery.py#L90-L133)
- [market_discovery.py:135-178](file://exchange/market_discovery.py#L135-L178)
- [market_discovery.py:180-202](file://exchange/market_discovery.py#L180-L202)

### Symbol Registry
- Stores instrument metadata keyed by `market:symbol`.
- Provides eligibility checks based on `is_eligible` and `status`.
- Exposes listing, counting, and dictionary export methods used by persistence and dashboards.
- Supports dynamic eligibility updates without rebuilding the entire registry.

Metadata fields include base asset, quote asset, price and quantity precision, tick size, step size, minimum notional, status, and eligibility flag.

**Section sources**
- [symbol_registry.py:9-19](file://exchange/symbol_registry.py#L9-L19)
- [symbol_registry.py:21-38](file://exchange/symbol_registry.py#L21-L38)
- [symbol_registry.py:40-63](file://exchange/symbol_registry.py#L40-L63)

### Scanner
- Runs per-market loops that fetch all tickers from the exchange client.
- Validates price, volume, and change values before updating the cache.
- Ranks eligible candidates by 24-hour quote volume.
- Rotates through the full eligible universe when configured, otherwise analyzes the top batch.
- Refreshes historical candles only when needed, using bounded concurrency.
- Publishes market snapshot and market data events through the shared event bus.
- Manages WebSocket subscriptions for a bounded liquid subset of symbols.

Configuration is read from environment variables and can be updated at runtime through the orchestrator.

**Section sources**
- [scanner.py:24-63](file://market/scanner.py#L24-L63)
- [scanner.py:82-139](file://market/scanner.py#L82-L139)
- [scanner.py:141-207](file://market/scanner.py#L141-L207)
- [scanner.py:208-255](file://market/scanner.py#L208-L255)
- [scanner.py:257-311](file://market/scanner.py#L257-L311)
- [scanner.py:312-384](file://market/scanner.py#L312-L384)
- [scanner.py:386-454](file://market/scanner.py#L386-L454)

### Market Cache
- Thread-safe in-memory store for latest prices, volumes, percentage changes, mark prices, funding rates, and open interest.
- Tracks update timestamps and data sources (`REST`, `WEBSOCKET`, `WEBSOCKET_BOOK`).
- Provides snapshots and aggregate market data status used by health monitoring and downstream consumers.

**Section sources**
- [market_cache.py:13-25](file://market/market_cache.py#L13-L25)
- [market_cache.py:31-68](file://market/market_cache.py#L31-L68)
- [market_cache.py:74-117](file://market/market_cache.py#L74-L117)
- [market_cache.py:119-163](file://market/market_cache.py#L119-L163)

### Orchestrator Integration
- Initializes the registry, discovery engine, scanner, cache, clients, and websocket manager.
- Loads persisted eligible symbols, runs discovery, and persists the resulting registry.
- Applies runtime settings to scanner behavior, discovery flags, timeframes, and market enablement.
- Reports scanner health, websocket state, eligible symbol counts, and learning model readiness.

**Section sources**
- [orchestrator.py:58-112](file://core/orchestrator.py#L58-L112)
- [orchestrator.py:261-305](file://core/orchestrator.py#L261-L305)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [orchestrator.py:151-257](file://core/orchestrator.py#L151-L257)

## Architecture Overview
The market scanning and discovery pipeline has two major phases:

1. **Discovery phase**: Load persisted symbols, query public exchange metadata, register eligible instruments, and persist the registry.
2. **Scanning phase**: Continuously retrieve tickers, update the cache, rank candidates, refresh candles, and run prioritized analysis.

```mermaid
sequenceDiagram
participant Orchestrator as "Orchestrator"
participant Discovery as "MarketDiscovery"
participant Registry as "SymbolRegistry"
participant Database as "Repository"
participant Scanner as "Scanner"
participant Cache as "MarketCache"
participant Intelligence as "IntelligenceCore"
Orchestrator->>Registry : Load persisted eligible symbols
Orchestrator->>Discovery : discover_all()
Discovery-->>Registry : Register TRADING symbols
Orchestrator->>Database : Persist registry.to_dicts()
Orchestrator->>Scanner : start()
Scanner->>Cache : Update ticker snapshots
Scanner->>Scanner : Rank candidates by volume
Scanner->>Scanner : Refresh candles for selected symbols
Scanner->>Intelligence : run_prioritized_scan(prioritized)
Intelligence-->>Scanner : Signals and analysis results
```

**Diagram sources**
- [orchestrator.py:261-305](file://core/orchestrator.py#L261-L305)
- [market_discovery.py:180-202](file://exchange/market_discovery.py#L180-L202)
- [scanner.py:424-439](file://market/scanner.py#L424-L439)
- [scanner.py:82-139](file://market/scanner.py#L82-L139)
- [scanner.py:208-255](file://market/scanner.py#L208-L255)

## Detailed Component Analysis

### Market Discovery Process
The discovery process queries public exchange APIs, validates trading status, extracts exchange-specific constraints, and registers symbols.

```mermaid
flowchart TD
Start(["discover_all"]) --> CheckSpot{"Spot enabled?"}
CheckSpot --> |No| SkipSpot["Skip spot discovery"]
CheckSpot --> |Yes| FetchSpot["Fetch Spot exchangeInfo"]
SkipSpot --> CheckFutures{"Futures enabled?"}
FetchSpot --> FilterSpot["Filter symbols where status == TRADING"]
CheckFutures --> |No| SkipFutures["Skip futures discovery"]
CheckFutures --> |Yes| FetchFutures["Fetch Futures exchangeInfo"]
FilterSpot --> RegisterSpot["Register eligible spot symbols"]
FetchFutures --> FilterFutures["Filter symbols where status == TRADING"]
FilterFutures --> RegisterFutures["Register eligible futures symbols"]
RegisterSpot --> CloseSession["Close HTTP session"]
RegisterFutures --> CloseSession
CloseSession --> End(["Return spot and futures counts"])
```

**Diagram sources**
- [market_discovery.py:90-133](file://exchange/market_discovery.py#L90-L133)
- [market_discovery.py:135-178](file://exchange/market_discovery.py#L135-L178)
- [market_discovery.py:180-202](file://exchange/market_discovery.py#L180-L202)

#### Exchange-Specific Configuration
- Spot endpoint: public Binance Spot exchange info.
- Futures endpoint: public Binance USD-M futures exchange info.
- Both endpoints require no API keys.
- Rate limiting is enforced through a shared rate limiter.
- Retry behavior uses exponential backoff with jitter for transient errors.

**Section sources**
- [market_discovery.py:22-24](file://exchange/market_discovery.py#L22-L24)
- [market_discovery.py:57-88](file://exchange/market_discovery.py#L57-L88)

#### Trading Status Validation
Only symbols with `status == "TRADING"` are registered. Non-trading symbols are skipped during both spot and futures discovery.

**Section sources**
- [market_discovery.py:106-108](file://exchange/market_discovery.py#L106-L108)
- [market_discovery.py:151-153](file://exchange/market_discovery.py#L151-L153)

#### Metadata Extraction
For each symbol, the discovery engine extracts:
- Base and quote assets.
- Price and quantity precision.
- Tick size from price filters.
- Step size from lot size filters.
- Minimum notional from notional filters.
- Trading status and eligibility flag.

**Section sources**
- [market_discovery.py:45-55](file://exchange/market_discovery.py#L45-L55)
- [market_discovery.py:109-125](file://exchange/market_discovery.py#L109-L125)
- [market_discovery.py:154-170](file://exchange/market_discovery.py#L154-L170)

### Symbol Registry
The registry acts as the canonical source of truth for eligible instruments. It supports:

- Registration by market and symbol.
- Eligibility checks.
- Filtering by market.
- Exporting dictionaries for persistence and dashboard display.
- Dynamic eligibility updates.

```mermaid
classDiagram
class SymbolRegistry {
-_symbols : dict
+register(symbol, market, info) void
+get(symbol, market) dict
+list_symbols(market) list
+is_eligible(symbol, market) bool
+count(market) int
+refresh_eligibility(symbol, market, eligible, status) void
+to_dicts() list
}
```

**Diagram sources**
- [symbol_registry.py:9-63](file://exchange/symbol_registry.py#L9-L63)

**Section sources**
- [symbol_registry.py:9-19](file://exchange/symbol_registry.py#L9-L19)
- [symbol_registry.py:21-38](file://exchange/symbol_registry.py#L21-L38)
- [symbol_registry.py:40-63](file://exchange/symbol_registry.py#L40-L63)

### Scanner Candidate Selection and Filtering
The scanner selects candidates from the in-memory cache rather than directly from the exchange for every analysis cycle. This reduces REST load while still relying on periodic ticker refreshes.

Candidate selection rules:
- Symbols must exist in the cache.
- Quote volume must be greater than zero.
- Symbols must be eligible according to the registry.
- Candidates are sorted by 24-hour quote volume in descending order.
- If `SCAN_ALL_ELIGIBLE_SYMBOLS` is enabled, the scanner rotates through the full eligible universe using an offset; otherwise, it analyzes the top batch.

```mermaid
flowchart TD
Start(["Analyze market"]) --> GetSnapshots["Get market tickers from cache"]
GetSnapshots --> FilterCandidates["Filter by symbol, volume > 0, registry eligibility"]
FilterCandidates --> SortCandidates["Sort by quote volume descending"]
SortCandidates --> HasCandidates{"Any candidates?"}
HasCandidates --> |No| NoData["Mark NO_ELIGIBLE_DATA"]
HasCandidates --> |Yes| SelectBatch["Select batch with rotation or top-N"]
SelectBatch --> Prioritize["Build prioritized (market, symbol) pairs"]
Prioritize --> RefreshCandles["Refresh candles with bounded concurrency"]
RefreshCandles --> RunAnalysis["Run prioritized analysis"]
RunAnalysis --> Complete["Update scan status and emit events"]
```

**Diagram sources**
- [scanner.py:82-139](file://market/scanner.py#L82-L139)
- [scanner.py:141-207](file://market/scanner.py#L141-L207)
- [scanner.py:208-255](file://market/scanner.py#L208-L255)

**Section sources**
- [scanner.py:82-139](file://market/scanner.py#L82-L139)
- [scanner.py:141-207](file://market/scanner.py#L141-L207)
- [scanner.py:208-255](file://market/scanner.py#L208-L255)

### Candle Refresh and Retry Behavior
Candle refresh is conditional:
- If the latest candle is recent enough relative to the timeframe, refresh is skipped.
- Failed refreshes increment failure counters and record retry state.
- Successful refreshes clear retry state.
- Bounded concurrency prevents overwhelming exchange kline endpoints.

```mermaid
flowchart TD
Entry(["needs_refresh(symbol, timeframe)"]) --> GetLatest["Get latest candle"]
GetLatest --> IsRecent{"Candle recent?"}
IsRecent --> |Yes| Skip["Skip refresh"]
IsRecent --> |No| CheckRetry["Check retry state"]
CheckRetry --> RetryDue{"Retry due?"}
RetryDue --> |No| Skip
RetryDue --> |Yes| Allow["Allow refresh"]
Allow --> Collect["Collect historical candles"]
Collect --> Success{"Collection success?"}
Success --> |Yes| ClearRetry["Clear retry state"]
Success --> |No| RecordFailure["Record failure and retry delay"]
ClearRetry --> Exit(["Return True"])
RecordFailure --> Exit
Skip --> Exit
```

**Diagram sources**
- [scanner.py:141-149](file://market/scanner.py#L141-L149)
- [scanner.py:151-200](file://market/scanner.py#L151-L200)

**Section sources**
- [scanner.py:141-200](file://market/scanner.py#L141-L200)

### Stream Handling and Live Data
The scanner integrates with WebSocket streams to keep the cache fresh:
- Book ticker events update mid-price from best bid/ask.
- Ticker events update last price, quote volume, and price change percent.
- Events are validated for price, volume, timestamp freshness, and finite change values.
- Validated events are published through the event bus as `MARKET_DATA`.
- Stream subscriptions are refreshed based on the most liquid eligible symbols.

**Section sources**
- [scanner.py:257-311](file://market/scanner.py#L257-L311)
- [scanner.py:312-331](file://market/scanner.py#L312-L331)

### Relationship to Downstream Components
The scanner connects to downstream components through the event bus and the intelligence core:

- **Event Bus**: Market snapshot and market data events are published for other services.
- **Intelligence Core**: The scanner calls `run_prioritized_scan` with the selected symbol pairs, enabling technical analysis engines and strategy evaluators to operate on up-to-date candle data.
- **Market Cache**: Downstream consumers can read snapshots, prices, volumes, and timestamps.
- **Health Monitor**: The orchestrator reports scanner state, refresh failures, and websocket connectivity.

```mermaid
sequenceDiagram
participant Scanner as "Scanner"
participant EventBus as "EventBus"
participant Intelligence as "IntelligenceCore"
participant Cache as "MarketCache"
Scanner->>Cache : get_market_tickers()
Scanner->>Scanner : rank and select symbols
Scanner->>Scanner : refresh candles
Scanner->>Intelligence : run_prioritized_scan()
Scanner->>EventBus : publish MARKET_SNAPSHOT
Scanner->>EventBus : publish MARKET_DATA
```

**Diagram sources**
- [scanner.py:82-139](file://market/scanner.py#L82-L139)
- [scanner.py:208-255](file://market/scanner.py#L208-L255)
- [scanner.py:358-372](file://market/scanner.py#L358-L372)

**Section sources**
- [scanner.py:82-139](file://market/scanner.py#L82-L139)
- [scanner.py:208-255](file://market/scanner.py#L208-L255)
- [scanner.py:358-372](file://market/scanner.py#L358-L372)

## Dependency Analysis
The following diagram shows how the main components depend on each other.

```mermaid
graph LR
Config["config.py<br/>Environment-based settings"] --> Orchestrator["core/orchestrator.py"]
Orchestrator --> Discovery["exchange/market_discovery.py"]
Orchestrator --> Scanner["market/scanner.py"]
Discovery --> Registry["exchange/symbol_registry.py"]
Scanner --> Registry
Scanner --> Cache["market/market_cache.py"]
Scanner --> Intelligence["intelligence.core.IntelligenceCore"]
```

**Diagram sources**
- [config.py:44-51](file://config.py#L44-L51)
- [config.py:96-102](file://config.py#L96-L102)
- [orchestrator.py:58-112](file://core/orchestrator.py#L58-L112)
- [market_discovery.py:16-18](file://exchange/market_discovery.py#L16-L18)
- [scanner.py:11-19](file://market/scanner.py#L11-L19)

**Section sources**
- [config.py:44-51](file://config.py#L44-L51)
- [config.py:96-102](file://config.py#L96-L102)
- [orchestrator.py:58-112](file://core/orchestrator.py#L58-L112)
- [market_discovery.py:16-18](file://exchange/market_discovery.py#L16-L18)
- [scanner.py:11-19](file://market/scanner.py#L11-L19)

## Performance Considerations
The system includes several mechanisms designed for scanning large symbol universes:

- **Bounded concurrency**: `max_concurrent_scans` limits simultaneous candle refresh tasks.
- **Rotation through eligible universe**: When `SCAN_ALL_ELIGIBLE_SYMBOLS` is enabled, the scanner rotates through all eligible symbols instead of repeatedly analyzing the same top-N set.
- **Conditional refresh**: Candles are refreshed only if they are stale relative to the timeframe.
- **Rate limiting**: Discovery uses a rate limiter for public exchange endpoints.
- **Stream limit**: WebSocket subscriptions are limited to the most liquid symbols via `SCANNER_STREAM_SYMBOL_LIMIT`.
- **In-memory cache**: Fast access to prices, volumes, and timestamps avoids repeated exchange calls for analysis.
- **Retry backoff**: Failed candle refreshes use bounded exponential backoff to reduce pressure on exchanges.

Recommended tuning parameters:

| Parameter | Purpose | Typical Range | Notes |
|---|---|---:|---|
| `MAX_CONCURRENT_SCANS` | Controls parallel candle refresh concurrency | 4–16 | Higher values increase throughput but also exchange load. |
| `SCANNER_ANALYSIS_BATCH_SIZE` | Number of symbols analyzed per market per cycle | 10–100 | Larger batches improve coverage but increase latency. |
| `SCANNER_STREAM_SYMBOL_LIMIT` | Number of symbols subscribed to live streams | 50–200 | Streams should focus on liquid symbols. |
| `TIMEFRAMES` | Time intervals used for analysis | Multiple intervals | More timeframes multiply refresh work per symbol. |
| `SCAN_ALL_ELIGIBLE_SYMBOLS` | Rotate through full eligible universe | true/false | Enables broader coverage at higher cost. |

**Section sources**
- [scanner.py:46-63](file://market/scanner.py#L46-L63)
- [scanner.py:110-121](file://market/scanner.py#L110-L121)
- [scanner.py:139-149](file://market/scanner.py#L139-L149)
- [config.py:44-51](file://config.py#L44-L51)
- [config.py:96-102](file://config.py#L96-L102)

## Troubleshooting Guide

### Discovery Fails or Returns No Eligible Symbols
Symptoms:
- Discovery logs indicate exchange metadata failures.
- Registry remains empty or contains no eligible symbols.

Likely causes:
- Network or DNS issues preventing access to public Binance endpoints.
- Exchange rate limiting or temporary service unavailability.
- Spot or futures discovery disabled by configuration.

Actions:
- Verify `SPOT_ENABLED` and `USDM_FUTURES_ENABLED`.
- Inspect exchange metadata failure events.
- Confirm network reachability to public exchange endpoints.
- Allow retries to complete; discovery includes exponential backoff.

**Section sources**
- [market_discovery.py:57-88](file://exchange/market_discovery.py#L57-L88)
- [market_discovery.py:90-104](file://exchange/market_discovery.py#L90-L104)
- [market_discovery.py:135-149](file://exchange/market_discovery.py#L135-L149)
- [config.py:46-47](file://config.py#L46-L47)

### Scanner Finds No Eligible Candidates
Symptoms:
- Scanner marks market state as `NO_ELIGIBLE_DATA`.
- No symbols are sent to prioritized analysis.

Likely causes:
- Cache has no ticker snapshots yet.
- Symbols are not registered as eligible.
- Volume validation rejects all candidates.

Actions:
- Wait for the first ticker refresh loop to populate the cache.
- Confirm symbols are registered by the discovery engine.
- Check registry eligibility and trading status.
- Review scanner candidate ranking events.

**Section sources**
- [scanner.py:93-108](file://market/scanner.py#L93-L108)
- [symbol_registry.py:21-38](file://exchange/symbol_registry.py#L21-L38)

### Candle Refresh Failures Increase
Symptoms:
- Scanner reports refresh failures.
- Retry state records delayed retries for specific symbols and timeframes.

Likely causes:
- Exchange kline endpoints returning failed collection states.
- Invalid or missing candle data.
- Rate limiting or network timeouts.

Actions:
- Inspect scanner candle refresh failure events.
- Reduce `MAX_CONCURRENT_SCANS` or `TIMEFRAMES` count.
- Validate symbol eligibility and interval support.
- Monitor retry delays and allow backoff to recover.

**Section sources**
- [scanner.py:151-200](file://market/scanner.py#L151-L200)
- [scanner.py:208-255](file://market/scanner.py#L208-L255)

### WebSocket Subscriptions Do Not Update Prices
Symptoms:
- Cache prices remain stale or show `UNKNOWN` source.
- Stream handler does not update book ticker or ticker data.

Likely causes:
- WebSocket manager not initialized or handler not registered.
- Symbol not eligible.
- Invalid payload fields or timestamp drift.

Actions:
- Ensure the scanner starts and registers the stream handler.
- Confirm the symbol is eligible in the registry.
- Validate incoming message structure and timestamps.
- Check websocket manager status through orchestrator health reporting.

**Section sources**
- [scanner.py:257-311](file://market/scanner.py#L257-L311)
- [scanner.py:424-439](file://market/scanner.py#L424-L439)
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)

## Conclusion
The market scanning and discovery system provides a robust foundation for maintaining a live universe of tradable assets. Discovery builds the eligible symbol set from public exchange metadata, the registry tracks instrument metadata and eligibility, and the scanner continuously refreshes market data, ranks candidates by liquidity, and triggers downstream analysis.

For production use, tune concurrency, batch sizes, timeframes, and stream limits according to exchange capacity and infrastructure resources. Use the observability events and health reporting to monitor discovery success, candidate selection, candle refresh reliability, and downstream analysis outcomes.