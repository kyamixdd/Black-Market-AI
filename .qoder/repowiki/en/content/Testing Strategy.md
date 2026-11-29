# Testing Strategy

<cite>
**Referenced Files in This Document**   
- [README.md](file://README.md)
- [test_backend_api.py](file://tests/test_backend_api.py)
- [test_paper_trading_phase5.py](file://tests/test_paper_trading_phase5.py)
- [test_strategies_and_simulator.py](file://tests/test_strategies_and_simulator.py)
- [test_database.py](file://tests/test_database.py)
- [test_exchange.py](file://tests/test_exchange.py)
- [backendClient.test.ts](file://blackmarket-desktop/src/services/backendClient.test.ts)
- [test_market_analytics.py](file://tests/test_market_analytics.py)
- [test_intelligence.py](file://tests/test_intelligence.py)
- [test_learning_phase6.py](file://tests/test_learning_phase6.py)
- [test_websocket.py](file://tests/test_websocket.py)
- [test_evolution_service.py](file://tests/test_evolution_service.py)
- [test_backtest_phase16.py](file://tests/test_backtest_phase16.py)
- [test_integration_phase8.py](file://tests/test_integration_phase8.py)
</cite>

## Update Summary
**Changes Made**   
- Added comprehensive evolution service testing coverage with 241 lines of tests
- Enhanced backtesting test suite with 419 lines covering Phase 16 features
- Updated integration testing section to include autonomous trading lifecycle planning
- Expanded machine learning pipeline validation with evolution service state management
- Added strategy evolution engine testing for parameter tuning and shadow testing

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
This document defines the testing strategy for BlackMarket AI, covering unit tests, integration tests, and system validation across the Python backend, Tauri desktop frontend, market data simulation, paper trading, machine learning pipeline, and continuous strategy evolution. It explains test organization, naming conventions, mocking strategies, fixture usage, continuous integration expectations, coverage guidance, debugging practices, and performance and regression testing approaches.

The project is a local-first cryptocurrency analysis and paper-trading application with a FastAPI backend, Tauri desktop shell, SQLite persistence, simulated exchange execution, and optional live market connectivity. Tests are primarily driven by pytest for Python and Node's built-in test runner for selected TypeScript services.

**Section sources**
- [README.md:1-45](file://README.md#L1-L45)

## Project Structure
Testing is organized around feature areas rather than strict layer folders:

- `tests/` contains Python backend, engine, database, exchange, orchestration, evolution service, and backtesting tests.
- `blackmarket-desktop/src/services/*.test.ts` contains frontend service tests for API client behavior, diagnostics, and WebSocket integration.
- Live or network-dependent tests use explicit markers so they can be excluded from normal runs.

```mermaid
graph TB
subgraph "Python Backend Tests"
TBA["tests/test_backend_api.py"]
TPP["tests/test_paper_trading_phase5.py"]
TDB["tests/test_database.py"]
TEX["tests/test_exchange.py"]
TMK["tests/test_market_analytics.py"]
TIN["tests/test_intelligence.py"]
TLN["tests/test_learning_phase6.py"]
TWS["tests/test_websocket.py"]
TES["tests/test_evolution_service.py"]
TBT["tests/test_backtest_phase16.py"]
TINT["tests/test_integration_phase8.py"]
end
subgraph "Frontend Service Tests"
BCT["blackmarket-desktop/src/services/backendClient.test.ts"]
end
TBA --> TDB
TBA --> TMK
TBA --> TIN
TPP --> TBA
TEX --> TWS
BCT --> TBA
TES --> TBT
TBT --> TLN
TINT --> TES
```

**Diagram sources**
- [test_backend_api.py:1-120](file://tests/test_backend_api.py#L1-L120)
- [test_paper_trading_phase5.py:1-60](file://tests/test_paper_trading_phase5.py#L1-L60)
- [test_database.py:1-45](file://tests/test_database.py#L1-L45)
- [test_exchange.py:1-46](file://tests/test_exchange.py#L1-L46)
- [backendClient.test.ts:1-30](file://blackmarket-desktop/src/services/backendClient.test.ts#L1-L30)
- [test_evolution_service.py:1-242](file://tests/test_evolution_service.py#L1-L242)
- [test_backtest_phase16.py:1-419](file://tests/test_backtest_phase16.py#L1-L419)
- [test_integration_phase8.py:1-200](file://tests/test_integration_phase8.py#L1-L200)

**Section sources**
- [README.md:35-45](file://README.md#L35-L45)
- [README.md:64-81](file://README.md#L64-L81)

## Core Components
The testing strategy centers on these core components:

| Area | Primary Test Files | Purpose |
|---|---|---|
| Backend API and orchestration bridge | `tests/test_backend_api.py` | Validates FastAPI routes, authentication, CORS, WebSocket routing, health/status endpoints, activity persistence, and orchestrator bridge behavior. |
| Paper trading simulator | `tests/test_paper_trading_phase5.py`, `tests/test_strategies_and_simulator.py` | Validates fees, slippage, spread, limit orders, funding, liquidation, risk limits, P&L, idempotency, concurrency safety, and state snapshots. |
| Database persistence | `tests/test_database.py` | Validates schema initialization, migrations, integrity checks, repository CRUD, deduplication, indexes, and concurrent engine access. |
| Exchange clients and discovery | `tests/test_exchange.py` | Smoke tests against public Binance endpoints; marked as live. |
| Market analytics and freshness | `tests/test_market_analytics.py` | Validates data freshness thresholds, volatility metrics, volume comparisons, and candle requirements. |
| Intelligence and strategy evaluation | `tests/test_intelligence.py` | Validates strategy signals, intelligence core flow, signal validation, confidence scoring, strategy selection, and deduplication. |
| Machine learning pipeline | `tests/test_learning_phase6.py` | Validates feature engineering, predictor fallback, walk-forward validation, dataset building, labeling, training, and ensemble evaluation. |
| **Strategy evolution service** | `tests/test_evolution_service.py` | **Validates continuous strategy evolution, parameter tuning, shadow testing, promotion/rollback logic, and state machine transitions.** |
| **Enhanced backtesting** | `tests/test_backtest_phase16.py` | **Validates historical backtesting engine, strategy laboratory, parameter sensitivity analysis, out-of-sample testing, and performance attribution.** |
| Frontend backend client | `blackmarket-desktop/src/services/backendClient.test.ts` | Validates bearer auth, error handling, retries, timeouts, metrics, diagnostics redaction, and environment-specific URL resolution. |
| WebSocket infrastructure | `tests/test_websocket.py` | Validates WebSocket manager lifecycle, message handling, and logging. |
| Integration testing | `tests/test_integration_phase8.py` | Validates complete application startup, multi-component integration, and autonomous trading lifecycle scenarios. |

**Section sources**
- [test_backend_api.py:1-120](file://tests/test_backend_api.py#L1-L120)
- [test_paper_trading_phase5.py:1-60](file://tests/test_paper_trading_phase5.py#L1-L60)
- [test_strategies_and_simulator.py:1-60](file://tests/test_strategies_and_simulator.py#L1-L60)
- [test_database.py:1-45](file://tests/test_database.py#L1-L45)
- [test_exchange.py:1-46](file://tests/test_exchange.py#L1-L46)
- [test_market_analytics.py:1-73](file://tests/test_market_analytics.py#L1-L73)
- [test_intelligence.py:1-60](file://tests/test_intelligence.py#L1-L60)
- [test_learning_phase6.py:1-60](file://tests/test_learning_phase6.py#L1-L60)
- [test_evolution_service.py:1-242](file://tests/test_evolution_service.py#L1-L242)
- [test_backtest_phase16.py:1-419](file://tests/test_backtest_phase16.py#L1-L419)
- [backendClient.test.ts:1-30](file://blackmarket-desktop/src/services/backendClient.test.ts#L1-L30)
- [test_websocket.py:1-57](file://tests/test_websocket.py#L1-L57)
- [test_integration_phase8.py:1-200](file://tests/test_integration_phase8.py#L1-L200)

## Architecture Overview
The testing architecture mirrors the runtime architecture:

```mermaid
sequenceDiagram
participant TestRunner as "pytest / node : test"
participant FrontendClient as "Backend Client Tests"
participant FastAPI as "FastAPI App"
participant Bridge as "OrchestratorBridge"
participant DB as "SQLite Repository"
participant Simulator as "Paper Trading Simulator"
participant EvolutionService as "StrategyEvolutionService"
participant Backtester as "HistoricalBacktester"
participant Exchange as "Exchange Clients"
TestRunner->>FrontendClient : Run frontend service tests
FrontendClient->>FastAPI : HTTP requests with bearer token
FastAPI-->>FrontendClient : JSON responses or errors
TestRunner->>FastAPI : Route and WebSocket tests
FastAPI->>Bridge : Read portfolio, intelligence, learning
Bridge->>DB : Persisted snapshots and trade history
Bridge->>Simulator : Simulated fills, risk checks, P&L
TestRunner->>EvolutionService : Parameter tuning experiments
EvolutionService->>Backtester : Shadow testing and validation
Backtester->>DB : Historical data and results
TestRunner->>Exchange : Live smoke tests (marked live)
```

**Diagram sources**
- [test_backend_api.py:108-178](file://tests/test_backend_api.py#L108-L178)
- [test_backend_api.py:354-386](file://tests/test_backend_api.py#L354-L386)
- [test_paper_trading_phase5.py:193-303](file://tests/test_paper_trading_phase5.py#L193-L303)
- [test_database.py:56-96](file://tests/test_database.py#L56-L96)
- [test_exchange.py:14-46](file://tests/test_exchange.py#L14-L46)
- [backendClient.test.ts:10-46](file://blackmarket-desktop/src/services/backendClient.test.ts#L10-L46)
- [test_evolution_service.py:151-242](file://tests/test_evolution_service.py#L151-L242)
- [test_backtest_phase16.py:65-274](file://tests/test_backtest_phase16.py#L65-L274)

## Detailed Component Analysis

### Backend API and Orchestration Bridge Tests
The backend test suite validates:

- WebSocket subscription, channel typing, event propagation, authentication, and disconnect handling.
- REST route registration, typed responses, activity persistence, diagnostics ingestion, and secret redaction.
- Health and system status endpoints, internal shutdown authorization, and CORS restrictions.
- Orchestrator bridge behavior such as historical candle bounds, sorting, deduplication, and persisted market analytics.

```mermaid
sequenceDiagram
participant PyTest as "pytest"
participant TestClient as "FastAPI TestClient"
participant WSManager as "WebSocketManager"
participant EventBus as "EventBus"
participant Routes as "API Routes"
participant Bridge as "OrchestratorBridge"
PyTest->>TestClient : POST /api/diagnostics/frontend
TestClient->>Routes : Validate payload and redaction
PyTest->>TestClient : GET /api/system/status
TestClient->>Routes : Return SystemHealthResponse
PyTest->>WSManager : Subscribe to channels
WSManager->>EventBus : Publish market and position events
EventBus-->>WSManager : Typed channel updates
PyTest->>Bridge : get_candles(...)
Bridge-->>PyTest : Sorted, bounded, deduplicated candles
```

**Diagram sources**
- [test_backend_api.py:39-90](file://tests/test_backend_api.py#L39-L90)
- [test_backend_api.py:446-480](file://tests/test_backend_api.py#L446-L480)
- [test_backend_api.py:507-543](file://tests/test_backend_api.py#L507-L543)
- [test_backend_api.py:767-800](file://tests/test_backend_api.py#L767-L800)

Key testing patterns:
- In-process FastAPI `TestClient` with monkeypatched bridges.
- Fake WebSocket objects and loopback-scoped test clients.
- Assertions on response schemas, status codes, headers, and event payloads.
- Temporary SQLite databases for repository-backed endpoints.

**Section sources**
- [test_backend_api.py:14-106](file://tests/test_backend_api.py#L14-L106)
- [test_backend_api.py:108-178](file://tests/test_backend_api.py#L108-L178)
- [test_backend_api.py:180-266](file://tests/test_backend_api.py#L180-L266)
- [test_backend_api.py:354-411](file://tests/test_backend_api.py#L354-L411)
- [test_backend_api.py:446-543](file://tests/test_backend_api.py#L446-L543)
- [test_backend_api.py:649-763](file://tests/test_backend_api.py#L649-L763)
- [test_backend_api.py:767-800](file://tests/test_backend_api.py#L767-L800)

### Paper Trading Simulation and Risk Validation
Paper trading tests cover the complete simulated order lifecycle:

- Fee calculation, slippage, spread, fill price logic.
- Limit order placement, filling, cancellation, retry, and concurrency safety.
- Funding payments for futures positions.
- Liquidation detection and margin ratio calculations.
- Risk controls: daily loss limits, maximum positions, symbol exposure, leverage validation.
- State snapshotting and restoration for restart recovery.
- Idempotent close operations and protection against non-finite fee values.

```mermaid
flowchart TD
Start(["Signal Received"]) --> ValidateRisk["Apply Risk Manager Checks"]
ValidateRisk --> RiskOK{"Risk OK?"}
RiskOK --> |No| Reject["Reject Signal"]
RiskOK --> |Yes| PlaceOrder["Place Market or Limit Order"]
PlaceOrder --> FillCheck["Check Fill Conditions"]
FillCheck --> Filled{"Filled?"}
Filled --> |No| Monitor["Monitor Price Updates"]
Filled --> |Yes| UpdatePosition["Update Position and Balance"]
Monitor --> FillCheck
UpdatePosition --> ExitChecks["Check Stop Loss / Take Profit / Liquidation"]
ExitChecks --> Closed{"Closed?"}
Closed --> |Yes| RecordTrade["Record Closed Trade and PnL"]
Closed --> |No| Monitor
RecordTrade --> End(["Simulation Step Complete"])
```

**Diagram sources**
- [test_paper_trading_phase5.py:17-57](file://tests/test_paper_trading_phase5.py#L17-L57)
- [test_paper_trading_phase5.py:60-99](file://tests/test_paper_trading_phase5.py#L60-L99)
- [test_paper_trading_phase5.py:101-159](file://tests/test_paper_trading_phase5.py#L101-L159)
- [test_paper_trading_phase5.py:161-190](file://tests/test_paper_trading_phase5.py#L161-L190)
- [test_paper_trading_phase5.py:193-303](file://tests/test_paper_trading_phase5.py#L193-L303)
- [test_paper_trading_phase5.py:305-400](file://tests/test_paper_trading_phase5.py#L305-L400)
- [test_paper_trading_phase5.py:402-444](file://tests/test_paper_trading_phase5.py#L402-L444)
- [test_paper_trading_phase5.py:447-550](file://tests/test_paper_trading_phase5.py#L447-L550)
- [test_paper_trading_phase5.py:551-614](file://tests/test_paper_trading_phase5.py#L551-L614)
- [test_paper_trading_phase5.py:616-754](file://tests/test_paper_trading_phase5.py#L616-L754)
- [test_paper_trading_phase5.py:756-800](file://tests/test_paper_trading_phase5.py#L756-L800)

Additional strategy-to-simulator integration is validated through a momentum strategy producing a signal that the simulator executes and closes at take profit.

**Section sources**
- [test_strategies_and_simulator.py:11-60](file://tests/test_strategies_and_simulator.py#L11-L60)
- [test_paper_trading_phase5.py:193-303](file://tests/test_paper_trading_phase5.py#L193-L303)

### Database Persistence and Repository Tests
Database tests ensure reliable persistence and schema evolution:

- Initialization, health checks, and integrity verification.
- Idempotent migration behavior.
- Corrupt database detection before initialization.
- Research workspace, backtest reports, strategy definitions, and symbol registry persistence.
- Snapshot ordering, trade history deduplication, and system event upserts.
- Index presence and concurrent engine creation.

```mermaid
flowchart TD
Init["Initialize SQLite Database"] --> Migrate["Run Additive Migrations"]
Migrate --> Integrity["Run Integrity Check"]
Integrity --> WriteOps["Write Strategies, Reports, Workspaces, Symbols"]
WriteOps --> Restart["Close and Reopen Database"]
Restart --> ReadOps["Read and Verify Data"]
ReadOps --> Cleanup["Delete Records and Close"]
```

**Diagram sources**
- [test_database.py:8-43](file://tests/test_database.py#L8-L43)
- [test_database.py:46-53](file://tests/test_database.py#L46-L53)
- [test_database.py:56-96](file://tests/test_database.py#L56-L96)
- [test_database.py:112-140](file://tests/test_database.py#L112-L140)
- [test_database.py:141-165](file://tests/test_database.py#L141-L165)
- [test_database.py:167-245](file://tests/test_database.py#L167-L245)

**Section sources**
- [test_database.py:8-43](file://tests/test_database.py#L8-L43)
- [test_database.py:46-96](file://tests/test_database.py#L46-L96)
- [test_database.py:99-165](file://tests/test_database.py#L99-L165)
- [test_database.py:167-245](file://tests/test_database.py#L167-L245)

### Exchange Connectivity and Live Smoke Tests
Exchange tests are explicitly marked as live because they call public Binance endpoints. They validate spot and futures client connectivity, rate limiting, market discovery, and symbol registry population.

```mermaid
sequenceDiagram
participant PyTest as "pytest"
participant SpotClient as "SpotClient"
participant FuturesClient as "FuturesClient"
participant Discovery as "MarketDiscovery"
participant Registry as "SymbolRegistry"
PyTest->>SpotClient : get_exchange_info()
SpotClient-->>PyTest : Exchange info with symbols
PyTest->>FuturesClient : get_exchange_info()
FuturesClient-->>PyTest : Exchange info with symbols
PyTest->>Discovery : discover_all()
Discovery->>Registry : Populate eligible symbols
Registry-->>PyTest : Symbol count > 0
```

**Diagram sources**
- [test_exchange.py:14-46](file://tests/test_exchange.py#L14-L46)

**Section sources**
- [test_exchange.py:1-46](file://tests/test_exchange.py#L1-L46)

### Market Analytics and Data Freshness
Market analytics tests verify:

- Data freshness classification into LIVE, DELAYED, STALE, and UNKNOWN.
- Volatility and ATR computation using hourly returns and true range.
- Volume comparison using completed daily quote volume and aggregate trades.
- Handling of insufficient candle data.

```mermaid
flowchart TD
Input["Candle and Ticker Inputs"] --> Freshness["Compute Data Freshness"]
Freshness --> Volatility["Compute Volatility and ATR"]
Volatility --> Volume["Compute Volume Stats"]
Volume --> Output["Return Metrics or None When Insufficient"]
```

**Diagram sources**
- [test_market_analytics.py:10-42](file://tests/test_market_analytics.py#L10-L42)
- [test_market_analytics.py:44-69](file://tests/test_market_analytics.py#L44-L69)

**Section sources**
- [test_market_analytics.py:10-42](file://tests/test_market_analytics.py#L10-L42)
- [test_market_analytics.py:44-69](file://tests/test_market_analytics.py#L44-L69)

### Intelligence Pipeline and Strategy Evaluation
Intelligence tests validate:

- Multiple strategy families: momentum, breakout, trend following, mean reversion, reversal.
- Candle manager setup with multi-timeframe OHLC data.
- Intelligence core signal emission structure and data freshness honesty.
- Signal validation rules, confidence scoring, strategy weighting, and deduplication.

```mermaid
classDiagram
class CandleManager {
+add_candle(market, symbol, timeframe, time, open, high, low, close, volume)
+get_ohlc(market, symbol, timeframe)
}
class MomentumStrategy {
+analyze(symbol, market, ohlc_data)
}
class BreakoutStrategy {
+analyze(symbol, market, ohlc_data)
}
class TrendFollowingStrategy {
+analyze(symbol, market, ohlc_data)
}
class MeanReversionStrategy {
+analyze(symbol, market, ohlc_data)
}
class ReversalStrategy {
+analyze(symbol, market, ohlc_data)
}
class IntelligenceCore {
+analyze_symbol(symbol, market)
-_is_duplicate(signal)
-_store_signal(signal)
}
CandleManager <.. MomentumStrategy : "uses OHLC"
CandleManager <.. BreakoutStrategy : "uses OHLC"
CandleManager <.. TrendFollowingStrategy : "uses OHLC"
CandleManager <.. MeanReversionStrategy : "uses OHLC"
CandleManager <.. ReversalStrategy : "uses OHLC"
IntelligenceCore --> CandleManager : "consumes"
```

**Diagram sources**
- [test_intelligence.py:16-27](file://tests/test_intelligence.py#L16-L27)
- [test_intelligence.py:30-121](file://tests/test_intelligence.py#L30-L121)
- [test_intelligence.py:123-143](file://tests/test_intelligence.py#L123-L143)
- [test_intelligence.py:196-219](file://tests/test_intelligence.py#L196-L219)

**Section sources**
- [test_intelligence.py:16-27](file://tests/test_intelligence.py#L16-L27)
- [test_intelligence.py:30-121](file://tests/test_intelligence.py#L30-L121)
- [test_intelligence.py:123-143](file://tests/test_intelligence.py#L123-L143)
- [test_intelligence.py:145-219](file://tests/test_intelligence.py#L145-L219)

### Machine Learning Pipeline Validation
Learning tests validate:

- Feature engineering shape and input handling.
- Predictor fallback when no trained model exists.
- Walk-forward validation with insufficient data and ensemble evaluation.
- Dataset builder lifecycle and outcome labeling.
- Model trainer directory creation and full synthetic training pipeline.

```mermaid
flowchart TD
Features["FeatureEngine.build_features"] --> Labeler["OutcomeLabeler.map outcomes"]
Labeler --> Builder["DatasetBuilder.prepare dataset"]
Builder --> Validator["WalkForwardValidator.validate_ensemble"]
Validator --> Trainer["ModelTrainer.fit models"]
Trainer --> Predictor["Predictor.predict with untrained fallback"]
```

**Diagram sources**
- [test_learning_phase6.py:18-40](file://tests/test_learning_phase6.py#L18-L40)
- [test_learning_phase6.py:42-58](file://tests/test_learning_phase6.py#L42-L58)
- [test_learning_phase6.py:60-95](file://tests/test_learning_phase6.py#L60-L95)
- [test_learning_phase6.py:97-130](file://tests/test_learning_phase6.py#L97-L130)
- [test_learning_phase6.py:133-168](file://tests/test_learning_phase6.py#L133-L168)
- [test_learning_phase6.py:171-206](file://tests/test_learning_phase6.py#L171-L206)

**Section sources**
- [test_learning_phase6.py:18-58](file://tests/test_learning_phase6.py#L18-L58)
- [test_learning_phase6.py:60-95](file://tests/test_learning_phase6.py#L60-L95)
- [test_learning_phase6.py:97-168](file://tests/test_learning_phase6.py#L97-L168)
- [test_learning_phase6.py:171-206](file://tests/test_learning_phase6.py#L171-L206)

### Strategy Evolution Service Testing
**Updated** New comprehensive evolution service testing validates the continuous strategy evolution workflow:

- Tunable parameter sampling within evolution space constraints.
- Backtest window configuration with recent lookback periods.
- Shadow testing acceptance criteria and promotion logic.
- State machine transitions between idle, waiting_for_history, shadow_testing, observing, and rejected states.
- Promotion rollback when observed accuracy falls below thresholds.
- Live parameter application to active strategies.

```mermaid
flowchart TD
Idle["Idle State"] --> Sampling["Sample Parameter Changes"]
Sampling --> Experiment["Generate Experiment"]
Experiment --> Backtest["Run Backtest with Lookback Window"]
Backtest --> ShadowTest{"Shadow Test Required?"}
ShadowTest --> |Yes| ShadowTesting["Shadow Testing State"]
ShadowTest --> |No| Evaluate["Evaluate Results"]
ShadowTesting --> Acceptance{"Acceptance Criteria Met?"}
Acceptance --> |Yes| Accepted["Accepted State"]
Acceptance --> |No| Rejected["Rejected State"]
Accepted --> Observation["Observation Period"]
Observation --> AccuracyCheck{"Observed Accuracy Valid?"}
AccuracyCheck --> |Yes| ApplyLive["Apply Live Parameters"]
AccuracyCheck --> |No| Rollback["Rollback to Shipped Params"]
ApplyLive --> Idle
Rollback --> Idle
Rejected --> Idle
```

**Diagram sources**
- [test_evolution_service.py:75-91](file://tests/test_evolution_service.py#L75-L91)
- [test_evolution_service.py:93-149](file://tests/test_evolution_service.py#L93-L149)
- [test_evolution_service.py:151-242](file://tests/test_evolution_service.py#L151-L242)

Key testing patterns:
- Mock orchestrator with fake strategies and repository.
- Recording backtester double for deterministic result sequencing.
- State machine assertions for all lifecycle transitions.
- Parameter validation within evolution space boundaries.

**Section sources**
- [test_evolution_service.py:17-34](file://tests/test_evolution_service.py#L17-L34)
- [test_evolution_service.py:37-73](file://tests/test_evolution_service.py#L37-L73)
- [test_evolution_service.py:75-91](file://tests/test_evolution_service.py#L75-L91)
- [test_evolution_service.py:93-149](file://tests/test_evolution_service.py#L93-L149)
- [test_evolution_service.py:151-242](file://tests/test_evolution_service.py#L151-L242)

### Enhanced Backtesting and Strategy Laboratory
**Updated** Comprehensive backtesting tests validate Phase 16 features:

- Backtest configuration with default and custom parameters.
- Historical backtester initialization with populated candle data.
- Basic backtest execution with metric validation.
- Performance attribution by strategy, market, symbol, and regime.
- Drawdown calculation and risk ratios (Sharpe, Sortino, Calmar).
- Out-of-sample testing with holdout period isolation.
- Parameter sensitivity analysis across multiple values.
- Strategy laboratory experiment management and history tracking.

```mermaid
flowchart TD
Config["BacktestConfig Creation"] --> Universe["Resolve Trading Universe"]
Universe --> Engine["HistoricalBacktester.run_backtest"]
Engine --> Execution["Execute Strategy Signals"]
Execution --> Metrics["Calculate Performance Metrics"]
Metrics --> Attribution["Performance Attribution"]
Attribution --> OOS["Out-of-Sample Validation"]
OOS --> Sensitivity["Parameter Sensitivity Analysis"]
Sensitivity --> Lab["StrategyLaboratory Management"]
```

**Diagram sources**
- [test_backtest_phase16.py:31-63](file://tests/test_backtest_phase16.py#L31-L63)
- [test_backtest_phase16.py:65-120](file://tests/test_backtest_phase16.py#L65-L120)
- [test_backtest_phase16.py:136-274](file://tests/test_backtest_phase16.py#L136-L274)
- [test_backtest_phase16.py:276-390](file://tests/test_backtest_phase16.py#L276-L390)

Key testing patterns:
- Temporary SQLite databases for isolated test environments.
- Synthetic trending data generation for predictable outcomes.
- Async test methods for backtester operations.
- Comprehensive metric validation including edge cases.

**Section sources**
- [test_backtest_phase16.py:31-63](file://tests/test_backtest_phase16.py#L31-L63)
- [test_backtest_phase16.py:65-120](file://tests/test_backtest_phase16.py#L65-L120)
- [test_backtest_phase16.py:121-274](file://tests/test_backtest_phase16.py#L121-L274)
- [test_backtest_phase16.py:276-390](file://tests/test_backtest_phase16.py#L276-L390)
- [test_backtest_phase16.py:392-419](file://tests/test_backtest_phase16.py#L392-L419)

### Frontend Backend Client Tests
Frontend tests validate:

- Bearer token attachment and cache control headers.
- Startup failure surfacing instead of placeholder data.
- Portfolio refresh after paper order submission.
- Rejection reason preservation.
- Authentication failure handling.
- Hosted browser vs Tauri runtime URL selection.
- Bounded transient retries and timeout reporting.
- Request metrics without sensitive request details.
- Diagnostics traces that exclude query parameters.

```mermaid
sequenceDiagram
participant Test as "node : test"
participant Client as "createBackendClient"
participant Fetcher as "Mock fetcher"
participant Diagnostics as "frontendDiagnostics"
Test->>Client : get('/portfolio/balance')
Client->>Fetcher : Attach Authorization and cache=no-store
Fetcher-->>Client : 200 JSON
Test->>Client : post('/trades', payload)
Client->>Fetcher : Submit paper order
Fetcher-->>Client : Accepted or rejected response
Test->>Client : get('/portfolio/balance')
Client->>Fetcher : Refresh balance
Fetcher-->>Client : Updated total_balance
Test->>Diagnostics : Inspect last diagnostic event
Diagnostics-->>Test : Endpoint without query secrets
```

**Diagram sources**
- [backendClient.test.ts:10-46](file://blackmarket-desktop/src/services/backendClient.test.ts#L10-L46)
- [backendClient.test.ts:48-66](file://blackmarket-desktop/src/services/backendClient.test.ts#L48-L66)
- [backendClient.test.ts:69-91](file://blackmarket-desktop/src/services/backendClient.test.ts#L69-L91)
- [backendClient.test.ts:93-139](file://blackmarket-desktop/src/services/backendClient.test.ts#L93-L139)
- [backendClient.test.ts:141-171](file://blackmarket-desktop/src/services/backendClient.test.ts#L141-L171)

**Section sources**
- [backendClient.test.ts:10-46](file://blackmarket-desktop/src/services/backendClient.test.ts#L10-L46)
- [backendClient.test.ts:48-91](file://blackmarket-desktop/src/services/backendClient.test.ts#L48-L91)
- [backendClient.test.ts:93-171](file://blackmarket-desktop/src/services/backendClient.test.ts#L93-L171)

### WebSocket Infrastructure Tests
WebSocket tests validate deterministic connection management, handler registration, message reception across SPOT and FUTURES markets, and startup logging.

**Section sources**
- [test_websocket.py:12-57](file://tests/test_websocket.py#L12-L57)

### Integration Testing and Autonomous Trading Lifecycle
**Updated** Integration tests now include comprehensive application startup validation and autonomous trading lifecycle planning:

- Complete orchestrator initialization with all subsystems.
- Database table creation verification for all 13 required tables.
- Market discovery structure and symbol registry validation.
- Multi-timeframe analysis with candle manager operations.
- Autonomous trading lifecycle harness planning with step/restart/pause/resume/emergency_stop operations.
- Golden-path autonomous lifecycle test design covering analyze → predict → decide → claim → fill → position flow.

```mermaid
sequenceDiagram
participant Test as "Integration Test"
participant Orchestrator as "Orchestrator"
participant DB as "Database"
participant EvolutionService as "Evolution Service"
participant Backtester as "Backtester"
participant Simulator as "Simulator"
Test->>Orchestrator : Initialize with temp database
Orchestrator->>DB : Create all required tables
Test->>EvolutionService : Configure parameter tuning
EvolutionService->>Backtester : Run shadow testing
Backtester->>DB : Store historical results
Test->>Simulator : Execute autonomous lifecycle
Simulator->>DB : Persist positions and trades
```

**Diagram sources**
- [test_integration_phase8.py:29-78](file://tests/test_integration_phase8.py#L29-L78)
- [test_integration_phase8.py:80-145](file://tests/test_integration_phase8.py#L80-L145)
- [test_integration_phase8.py:147-200](file://tests/test_integration_phase8.py#L147-L200)

**Section sources**
- [test_integration_phase8.py:29-78](file://tests/test_integration_phase8.py#L29-L78)
- [test_integration_phase8.py:80-145](file://tests/test_integration_phase8.py#L80-L145)
- [test_integration_phase8.py:147-200](file://tests/test_integration_phase8.py#L147-L200)

## Dependency Analysis
Tests depend on specific subsystems and external boundaries:

- Backend tests depend on FastAPI, WebSocket routing, event bus, orchestrator bridge, and SQLite repositories.
- Paper trading tests depend on fee, funding, liquidation, risk, and simulator modules.
- Database tests depend on SQLAlchemy-backed connections and repository abstractions.
- Exchange tests depend on live Binance endpoints and rate limiting.
- Intelligence tests depend on candle management and multiple strategy implementations.
- Learning tests depend on scikit-learn, XGBoost, and synthetic datasets.
- **Evolution service tests depend on strategy evolution engine, backtester doubles, and mock orchestrators.**
- **Enhanced backtesting tests depend on historical backtester, strategy laboratory, and temporary databases.**
- Frontend tests depend on Node's `fetch` semantics and Tauri runtime detection.

```mermaid
graph LR
BackendTests["Backend Tests"] --> FastAPI["FastAPI"]
BackendTests --> Bridge["OrchestratorBridge"]
BackendTests --> Repo["Repository"]
PaperTests["Paper Trading Tests"] --> Simulator["Simulator"]
PaperTests --> Risk["RiskManager"]
PaperTests --> Fees["FeeCalculator"]
PaperTests --> Funding["FundingCalculator"]
PaperTests --> Liquidation["LiquidationEngine"]
DBTests["Database Tests"] --> Connection["Database"]
ExchangeTests["Exchange Tests"] --> Binance["Public Binance API"]
IntelTests["Intelligence Tests"] --> Strategies["Strategy Implementations"]
MLTests["Learning Tests"] --> SKLearn["scikit-learn"]
MLTests --> XGB["XGBoost"]
EvolutionTests["Evolution Service Tests"] --> EvolutionEngine["StrategyEvolutionEngine"]
EvolutionTests --> BacktesterDouble["RecordingBacktester"]
BacktestTests["Enhanced Backtesting Tests"] --> HistoricalBacktester["HistoricalBacktester"]
BacktestTests --> StrategyLab["StrategyLaboratory"]
FrontendTests["Frontend Tests"] --> NodeFetch["Node fetch"]
```

**Diagram sources**
- [test_backend_api.py:108-178](file://tests/test_backend_api.py#L108-L178)
- [test_paper_trading_phase5.py:17-190](file://tests/test_paper_trading_phase5.py#L17-L190)
- [test_database.py:8-43](file://tests/test_database.py#L8-L43)
- [test_exchange.py:14-46](file://tests/test_exchange.py#L14-L46)
- [test_intelligence.py:30-121](file://tests/test_intelligence.py#L30-L121)
- [test_learning_phase6.py:171-206](file://tests/test_learning_phase6.py#L171-L206)
- [test_evolution_service.py:17-73](file://tests/test_evolution_service.py#L17-L73)
- [test_backtest_phase16.py:65-120](file://tests/test_backtest_phase16.py#L65-L120)
- [backendClient.test.ts:10-46](file://blackmarket-desktop/src/services/backendClient.test.ts#L10-L46)

**Section sources**
- [test_backend_api.py:108-178](file://tests/test_backend_api.py#L108-L178)
- [test_paper_trading_phase5.py:17-190](file://tests/test_paper_trading_phase5.py#L17-L190)
- [test_database.py:8-43](file://tests/test_database.py#L8-L43)
- [test_exchange.py:14-46](file://tests/test_exchange.py#L14-L46)
- [test_intelligence.py:30-121](file://tests/test_intelligence.py#L30-L121)
- [test_learning_phase6.py:171-206](file://tests/test_learning_phase6.py#L171-L206)
- [test_evolution_service.py:17-73](file://tests/test_evolution_service.py#L17-L73)
- [test_backtest_phase16.py:65-120](file://tests/test_backtest_phase16.py#L65-L120)
- [backendClient.test.ts:10-46](file://blackmarket-desktop/src/services/backendClient.test.ts#L10-L46)

## Performance Considerations
Recommended performance and load testing practices:

- Keep unit tests fast and deterministic; avoid real network calls unless explicitly marked live.
- Use temporary SQLite files for database tests to avoid shared-state contention.
- Mock expensive ML training where possible; reserve full pipeline tests for controlled environments.
- For market data simulation, prefer synthetic OHLC arrays over live streams.
- For paper trading concurrency, assert idempotency and single realization of P&L.
- For evolution service testing, use recording backtester doubles to avoid expensive historical computations.
- For enhanced backtesting, use synthetic trending data and limited timeframes for faster test execution.
- For backend load testing, use FastAPI `TestClient` or an external load tool against a local instance, measuring latency, throughput, and memory growth.
- For WebSocket stress testing, simulate many subscribers and publish bursts while asserting message ordering and backpressure behavior.
- Track p95/p99 latency and error rates in CI; fail builds on regressions beyond defined thresholds.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and how the tests help diagnose them:

- **Authentication failures**: Backend tests assert 401 responses and CORS behavior; frontend tests assert rejection messages and missing authorization headers.
- **WebSocket misrouting**: Backend tests assert channel subscriptions, typed events, and unknown channel rejection.
- **Database corruption**: Backend startup tests and direct database tests assert integrity check failures and early termination.
- **Non-deterministic fills**: Paper trading tests assert idempotent closes, concurrent limit-order protection, and recovery states.
- **Secret leakage**: Diagnostics ingestion tests assert redaction of query parameters and sensitive fields.
- **ML pipeline instability**: Learning tests assert validator reasons, ensemble pass/fail flags, and untrained predictor fallback behavior.
- **Evolution service state issues**: Evolution service tests assert state machine transitions, parameter validation, and promotion/rollback logic.
- **Backtesting metric inconsistencies**: Enhanced backtesting tests validate metric calculations, drawdown computations, and out-of-sample isolation.

Debugging steps:

1. Run failing tests with verbose output and capture logs.
2. Isolate the component under test using targeted test files.
3. Replace live dependencies with fakes or mocks.
4. Use temporary databases and clean fixtures.
5. Reduce test scope to minimal reproduction cases.
6. Inspect response schemas, event payloads, and persisted records.
7. For evolution service issues, check state transitions and parameter boundaries.
8. For backtesting problems, verify data sufficiency and metric calculations.

**Section sources**
- [test_backend_api.py:446-480](file://tests/test_backend_api.py#L446-L480)
- [test_backend_api.py:483-504](file://tests/test_backend_api.py#L483-L504)
- [test_backend_api.py:649-763](file://tests/test_backend_api.py#L649-L763)
- [test_paper_trading_phase5.py:551-754](file://tests/test_paper_trading_phase5.py#L551-L754)
- [test_learning_phase6.py:60-95](file://tests/test_learning_phase6.py#L60-L95)
- [test_evolution_service.py:151-242](file://tests/test_evolution_service.py#L151-L242)
- [test_backtest_phase16.py:121-274](file://tests/test_backtest_phase16.py#L121-L274)

## Conclusion
BlackMarket AI's testing strategy combines isolated unit tests, integration tests across API, database, and simulation layers, selective live smoke tests, and comprehensive evolution service and backtesting coverage. The suite emphasizes deterministic behavior, security-sensitive redaction, idempotency, concurrency safety, and clear separation between offline and online test execution. The new evolution service tests provide robust validation of continuous strategy improvement workflows, while enhanced backtesting tests ensure reliable historical performance analysis. Future improvements should expand performance benchmarks, add regression baselines for ML outcomes, formalize coverage targets per subsystem, and implement the planned autonomous trading lifecycle harness for end-to-end validation.

[No sources needed since this section summarizes without analyzing specific files]