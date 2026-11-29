# Orchestrator Core

<cite>
**Referenced Files in This Document**
- [orchestrator.py](file://core/orchestrator.py)
- [main.py](file://main.py)
- [config.py](file://config.py)
- [event_bus.py](file://core/event_bus.py)
- [event_models.py](file://core/event_models.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
- [orchestrator_bridge.py](file://src_tauri/backend/bridge/orchestrator_bridge.py)
- [drift_monitor.py](file://monitoring/drift_monitor.py)
- [evolution_service.py](file://learning/evolution_service.py)
</cite>

## Update Summary
**Changes Made**
- Enhanced drift monitoring with real-time accuracy metrics and calibration tracking
- Added per-strategy Sharpe ratio computation and trade count integration
- Integrated StrategyEvolutionService for autonomous strategy parameter evolution
- Updated health monitoring to include evolution service status
- Enhanced autonomous decision tracking with strategy performance metrics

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
The Orchestrator is the central nervous system of Black Market AI. It owns the application lifecycle, wires subsystems together through dependency injection, coordinates market data and intelligence flows, runs paper trading simulation, integrates learning and strategy evolution, monitors health and drift, and provides disaster recovery and runtime control. It exposes a stable bridge for API endpoints while keeping execution logic centralized.

**Updated** Enhanced with advanced drift monitoring capabilities including real-time accuracy metrics, per-strategy Sharpe ratios, and autonomous strategy evolution through StrategyEvolutionService integration.

## Project Structure
At startup, `main.py` validates configuration, initializes the database, constructs the Orchestrator, starts the event bus, registers signal handlers, and then runs either the terminal dashboard or the headless engine. The Orchestrator loads symbol registries, discovers exchange symbols, subscribes to events, starts disaster recovery, and launches background services such as scanning, learning, evolution, and Telegram command polling.

```mermaid
graph TB
Main["main.py<br/>Application entrypoint"] --> DB["Database"]
Main --> Orchestrator["Orchestrator<br/>Lifecycle and coordination"]
Orchestrator --> EventBus["EventBus<br/>Async queue + persistence"]
Orchestrator --> Scanner["Scanner<br/>Market discovery and analysis"]
Orchestrator --> Intelligence["IntelligenceCore<br/>Decision, features, strategies"]
Orchestrator --> Simulator["Simulator<br/>Paper trading execution"]
Orchestrator --> Risk["AdaptiveRiskEngine<br/>Dynamic risk controls"]
Orchestrator --> Learning["LiveLearningService<br/>Model training and promotion"]
Orchestrator --> Evolution["StrategyEvolutionService<br/>Autonomous parameter evolution"]
Orchestrator --> DriftMonitor["DriftMonitor<br/>Real-time accuracy & Sharpe tracking"]
Orchestrator --> Recovery["DisasterRecovery<br/>Backups, replay, idempotency"]
Orchestrator --> Bridge["OrchestratorBridge<br/>API access layer"]
```

**Diagram sources**
- [main.py:45-100](file://main.py#L45-L100)
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [drift_monitor.py:136-191](file://monitoring/drift_monitor.py#L136-L191)
- [evolution_service.py:57-84](file://learning/evolution_service.py#L57-L84)

**Section sources**
- [main.py:45-100](file://main.py#L45-L100)
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)

## Core Components
The Orchestrator composes these subsystems during initialization:

- Database and repository access for durable state.
- Event bus for asynchronous inter-component communication with optional persistence.
- Exchange clients for spot and futures markets, plus WebSocket management and rate limiting.
- Symbol registry and market cache for universe and snapshot state.
- Candle manager and data integrity guardian for OHLC series validation.
- Intelligence core exposing decision engine, feature engine, predictor, and strategy selector.
- Paper trading simulator wired with callbacks for orders, positions, trades, partial fills, and daily equity.
- Adaptive risk engine integrated into both simulator and orchestrator monitoring.
- Scanner coordinating market discovery, streaming, and analysis.
- Live learning service, outcome labeler, performance analyzer, and drift monitor.
- **Enhanced** Strategy evolution service for continuous autonomous parameter tuning with shadow testing and automatic rollback.
- **Enhanced** Drift monitor with real-time accuracy metrics, per-strategy Sharpe ratios, and trade count integration.
- Health monitor aggregating component readiness and metrics.
- Disaster recovery orchestrator providing backups, position recovery, idempotent processing, and persistent queues.
- Optional Telegram client for notifications and remote commands.

Key responsibilities include:
- Loading and persisting symbol registries.
- Subscribing to structured events.
- Running autonomous paper trading decisions with confidence gating.
- Persisting orders, positions, trades, and runtime state.
- Monitoring health, drift, and adaptive risk with enhanced metrics.
- Managing autonomous strategy evolution through StrategyEvolutionService.
- Exposing status and control via the API bridge.

**Updated** Added StrategyEvolutionService for autonomous parameter evolution and enhanced DriftMonitor with real-time accuracy and per-strategy performance tracking.

**Section sources**
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)
- [event_models.py:12-56](file://core/event_models.py#L12-L56)
- [event_bus.py:18-133](file://core/event_bus.py#L18-L133)
- [drift_monitor.py:136-191](file://monitoring/drift_monitor.py#L136-L191)
- [evolution_service.py:57-84](file://learning/evolution_service.py#L57-L84)

## Architecture Overview
The Orchestrator follows an event-driven architecture with explicit lifecycle phases:

1. Initialization phase loads symbols, discovers exchange universes, persists registry, configures event persistence, subscribes handlers, and starts disaster recovery.
2. Runtime phase starts scanner, optionally learning and evolution loops, Telegram command polling, periodic health checks, and state persistence.
3. Shutdown phase cancels tasks, stops scanners and WebSocket connections, closes exchange clients, stops the event bus, and finalizes disaster recovery.

```mermaid
sequenceDiagram
participant App as "main.py"
participant DB as "Database"
participant Orchestrator as "Orchestrator"
participant EventBus as "EventBus"
participant Recovery as "DisasterRecovery"
participant Scanner as "Scanner"
participant Learning as "LiveLearningService"
participant Evolution as "StrategyEvolutionService"
App->>DB : Initialize database
App->>Orchestrator : Construct Orchestrator(db)
App->>Orchestrator : initialize()
Orchestrator->>Orchestrator : Load symbols from repository
Orchestrator->>Orchestrator : Discover exchange symbols
Orchestrator->>Orchestrator : Persist symbol registry
Orchestrator->>EventBus : set_persist(_persist_event)
Orchestrator->>Orchestrator : _setup_subscriptions()
Orchestrator->>Recovery : start()
App->>EventBus : run()
App->>Orchestrator : run()
Orchestrator->>Scanner : start()
Orchestrator->>Learning : run() if AUTO_MODEL_TRAINING
Orchestrator->>Evolution : run() if AUTO_STRATEGY_EVOLUTION_ENABLED
Orchestrator->>Orchestrator : Periodic health, persistence, watchdog
App->>Orchestrator : stop()
Orchestrator->>Scanner : stop()
Orchestrator->>Recovery : ws_reconnection.stop(), stop()
Orchestrator->>EventBus : stop()
```

**Diagram sources**
- [main.py:45-100](file://main.py#L45-L100)
- [orchestrator.py:261-330](file://core/orchestrator.py#L261-L330)
- [orchestrator.py:1212-1264](file://core/orchestrator.py#L1212-L1264)
- [orchestrator.py:1293-1319](file://core/orchestrator.py#L1293-L1319)
- [event_bus.py:63-115](file://core/event_bus.py#L63-L115)

## Detailed Component Analysis

### Orchestrator Lifecycle and Dependency Injection
The constructor performs dependency injection by creating shared components and wiring callbacks:

- Repository is created from the database session maker.
- Event bus is instantiated and later configured with persistence.
- Rate limiter, symbol registry, and market cache are shared across exchange clients and scanner.
- Spot and futures clients receive the rate limiter.
- Candle manager and integrity guardian support market data validation.
- Intelligence core receives event bus, candle manager, and integrity guardian; its decision engine, strategy selector, feature engine, and predictor are exposed directly on the orchestrator.
- Simulator receives event bus and cache; it is wired with persistence callbacks for orders, positions, trades, partial trades, and daily equity.
- Adaptive risk engine is attached to simulator and given a callback to close the riskiest position.
- Scanner receives event bus, registry, cache, exchange clients, candle manager, intelligence, and websocket manager.
- Optional Telegram client is created based on configuration.
- Learning service, outcome labeler, performance analyzer, drift monitor, and strategy evolution service are attached.
- Health monitor aggregates diagnostics.
- Market discovery is initialized with enabled market flags.
- Daily equity state is loaded and persisted through the simulator callback.
- Disaster recovery orchestrator is constructed with database, simulator, websocket manager, exchange clients, registry, candle manager, telegram client, state persistence function, and reconnect callback.

```mermaid
classDiagram
class Orchestrator {
-db
-repo
-event_bus
-rate_limiter
-registry
-cache
-spot_client
-futures_client
-ws_manager
-candle_manager
-integrity
-intelligence
-decision_engine
-strategy_selector
-feature_engine
-predictor
-simulator
-adaptive_risk
-scanner
-telegram
-learning_service
-outcome_labeler
-performance_analyzer
-drift_monitor
-strategy_evolution
-health_monitor
-disaster_recovery
+initialize()
+run()
+stop()
+apply_runtime_settings(settings, persist)
+refresh_health_status()
+get_autonomous_status()
+get_autonomous_decisions(limit)
}
```

**Diagram sources**
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)

**Section sources**
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)

### Initialization Sequence
Initialization performs durable setup before any live trading activity:

1. Log initialization start.
2. Load eligible symbols from the repository into the symbol registry.
3. Discover fresh exchange symbols using market discovery.
4. Persist the updated symbol registry.
5. Configure event bus persistence handler.
6. Register event subscriptions for signals, market data, positions, orders, risk alerts, system health, and model lifecycle events.
7. Start disaster recovery to recover positions and manage reconnections.
8. Log completion with timing metrics.

```mermaid
flowchart TD
Start([Initialize]) --> LoadSymbols["Load eligible symbols from repository"]
LoadSymbols --> Discover["Discover exchange symbols"]
Discover --> PersistRegistry["Persist symbol registry"]
PersistRegistry --> ConfigurePersistence["Configure event persistence"]
ConfigurePersistence --> SubscribeHandlers["Register event subscribers"]
SubscribeHandlers --> StartRecovery["Start disaster recovery"]
StartRecovery --> Complete([Initialization complete])
```

**Diagram sources**
- [orchestrator.py:261-330](file://core/orchestrator.py#L261-L330)

**Section sources**
- [orchestrator.py:261-330](file://core/orchestrator.py#L261-L330)

### Runtime Control and Background Services
The runtime loop starts the scanner, optionally schedules learning and evolution, polls Telegram commands, and periodically updates health and persists state.

- Scanner starts market scanning and streaming.
- Learning service runs when automatic model training is enabled.
- **Enhanced** Strategy evolution service runs when automatic evolution is enabled, performing autonomous parameter tuning with shadow testing and automatic rollback.
- Telegram command loop polls commands and applies runtime settings.
- Every minute, the orchestrator triggers disaster recovery heartbeat, refreshes health status, and persists open positions and daily equity baseline.

```mermaid
flowchart TD
RunStart([Run]) --> StartScanner["Start scanner"]
StartScanner --> CheckLearning{"AUTO_MODEL_TRAINING?"}
CheckLearning --> |Yes| StartLearning["Schedule learning service"]
CheckLearning --> |No| DisableLearning["Set learning disabled"]
StartLearning --> CheckEvolution{"AUTO_STRATEGY_EVOLUTION_ENABLED?"}
DisableLearning --> CheckEvolution
CheckEvolution --> |Yes| StartEvolution["Schedule evolution service"]
CheckEvolution --> |No| DisableEvolution["Set evolution disabled"]
StartEvolution --> TelegramLoop["Start Telegram command loop"]
DisableEvolution --> TelegramLoop
TelegramLoop --> Loop["Every 60 seconds"]
Loop --> Heartbeat["Disaster recovery heartbeat"]
Heartbeat --> Health["Refresh health status"]
Health --> PersistState["Persist positions and daily equity"]
PersistState --> Loop
```

**Diagram sources**
- [orchestrator.py:1212-1264](file://core/orchestrator.py#L1212-L1264)

**Section sources**
- [orchestrator.py:1212-1264](file://core/orchestrator.py#L1212-L1264)

### Shutdown and Signal Handling
Shutdown ensures orderly cleanup:

- Mark running as false.
- Cancel all background tasks and gather exceptions.
- Stop scanner, WebSocket reconnection manager, exchange clients, and event bus.
- Stop disaster recovery.
- Log shutdown duration.

Signal handling supports both async signal handlers and synchronous callbacks that schedule shutdown safely.

```mermaid
sequenceDiagram
participant Main as "main.py"
participant Orchestrator as "Orchestrator"
participant Tasks as "Background Tasks"
participant Scanner as "Scanner"
participant WS as "WebSocketManager"
participant Clients as "Exchange Clients"
participant Bus as "EventBus"
participant Recovery as "DisasterRecovery"
Main->>Orchestrator : handle_signal(sig)
Orchestrator->>Tasks : cancel()
Orchestrator->>Scanner : stop()
Orchestrator->>WS : stop()
Orchestrator->>Clients : close()
Orchestrator->>Bus : stop()
Orchestrator->>Recovery : stop()
Orchestrator-->>Main : shutdown complete
```

**Diagram sources**
- [main.py:64-99](file://main.py#L64-L99)
- [orchestrator.py:1293-1332](file://core/orchestrator.py#L1293-L1332)

**Section sources**
- [orchestrator.py:1293-1332](file://core/orchestrator.py#L1293-L1332)
- [main.py:64-99](file://main.py#L64-L99)

### Inter-Component Communication via Event Bus
The Orchestrator subscribes to many event types:

- Signal lifecycle: proposed, validated, rejected, expired.
- Market data: price updates and snapshots.
- Position and order lifecycle: opened, closed, placed, filled, cancelled.
- Risk alerts and system health.
- Model lifecycle: trained, promoted, rolled back.

The event bus publishes events asynchronously, persists critical events, dispatches to typed and wildcard subscribers, and logs failures without stopping the pipeline.

```mermaid
sequenceDiagram
participant Scanner as "Scanner"
participant EventBus as "EventBus"
participant Orchestrator as "Orchestrator"
participant Decision as "DecisionEngine"
participant Simulator as "Simulator"
participant Repo as "Repository"
Scanner->>EventBus : publish(SIGNAL_PROPOSED)
EventBus->>Orchestrator : _on_signal_proposed()
Orchestrator->>Decision : evaluate_signal()
Decision-->>EventBus : SIGNAL_VALIDATED / SIGNAL_REJECTED
EventBus->>Orchestrator : _on_signal_validated()
Orchestrator->>Orchestrator : confidence gate and risk check
Orchestrator->>Simulator : execute_signal()
Simulator-->>EventBus : POSITION_OPENED / ORDER_PLACED
EventBus->>Orchestrator : _on_position_opened() / _on_order_placed()
Orchestrator->>Repo : save_position() / save_order()
```

**Diagram sources**
- [orchestrator.py:438-465](file://core/orchestrator.py#L438-L465)
- [orchestrator.py:608-650](file://core/orchestrator.py#L608-L650)
- [orchestrator.py:1017-1055](file://core/orchestrator.py#L1017-L1055)
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)

**Section sources**
- [orchestrator.py:438-465](file://core/orchestrator.py#L438-L465)
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)

### Autonomous Paper Trading Confidence Gate
When a validated signal arrives, the orchestrator enforces a fail-closed confidence gate:

- Requires a trained predictor with a matching active model version.
- Validates market and symbol presence.
- Checks market snapshot freshness against a configurable stale threshold.
- Builds features from multiple timeframes.
- Runs prediction and verifies directional agreement between strategy direction and model prediction.
- Applies historical calibration thresholds.
- Persists predictions and records autonomous decision evidence.
- Only proceeds to risk validation and paper execution if all gates pass.

```mermaid
flowchart TD
Start([Validated signal]) --> CheckPaperEnabled{"Paper trading enabled?"}
CheckPaperEnabled --> |No| BlockDisabled["Record BLOCKED: paper_trading_disabled"]
CheckPaperEnabled --> |Yes| CheckAutonomous{"Autonomous entries enabled?"}
CheckAutonomous --> |No| BlockPaused["Record PAUSED: autonomous_entries_paused"]
CheckAutonomous --> |Yes| ConfidenceGate["Run confidence gate"]
ConfidenceGate --> ModelAvailable{"Trained model matches active registry?"}
ModelAvailable --> |No| BlockModel["Record BLOCKED: model unavailable"]
ModelAvailable --> |Yes| DataFresh{"Snapshot within staleness window?"}
DataFresh --> |No| BlockStale["Record BLOCKED: market_data_stale"]
DataFresh --> |Yes| FeaturesReady{"Features finite and correct shape?"}
FeaturesReady --> |No| BlockFeatures["Record BLOCKED: features_unavailable"]
FeaturesReady --> |Yes| DirectionAgreement{"Prediction agrees with strategy direction?"}
DirectionAgreement --> |No| BlockDisagree["Record BLOCKED: model_strategy_disagreement"]
DirectionAgreement --> |Yes| CalibrationPass{"Calibration threshold passed?"}
CalibrationPass --> |No| BlockCalibration["Record BLOCKED: confidence_gate_error or not calibrated"]
CalibrationPass --> |Yes| RiskCheck["Validate new position with risk manager"]
RiskCheck --> |Rejected| BlockRisk["Record RISK_REJECTED"]
RiskCheck --> |Approved| Execute["Execute paper signal"]
Execute --> Executed["Record EXECUTED"]
```

**Diagram sources**
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [orchestrator.py:608-650](file://core/orchestrator.py#L608-L650)
- [orchestrator.py:669-737](file://core/orchestrator.py#L669-L737)

**Section sources**
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [orchestrator.py:608-650](file://core/orchestrator.py#L608-L650)
- [orchestrator.py:669-737](file://core/orchestrator.py#L669-L737)

### Runtime Settings and Configuration Parameters
Runtime settings are validated through a schema, merged with effective current state, persisted before mutation, and applied to live components. They control:

- Enabled markets: SPOT and FUTURES.
- Scanner behavior: timeframes and symbol limit.
- Paper trading balances: initial spot and futures balances.
- Risk parameters: per-trade risk, daily loss limit, total open risk, leverage, position size, asset exposure, and maximum positions.
- Telegram enablement and notification preferences.
- Autonomous paper trading toggle.

Configuration defaults and environment variables are defined centrally. Examples include:

- Market scanning: `SCAN_ALL_ELIGIBLE_SYMBOLS`, `SPOT_ENABLED`, `USDM_FUTURES_ENABLED`, `TIMEFRAMES`.
- Paper capital: `SPOT_INITIAL_BALANCE`, `FUTURES_INITIAL_BALANCE`, `PAPER_TRADING_ENABLED`.
- Risk management: `RISK_PER_TRADE_PCT`, `RISK_MAX_DAILY_LOSS_PCT`, `RISK_MAX_TOTAL_OPEN_PCT`, `RISK_MAX_LEVERAGE`, `RISK_MAX_POSITION_SIZE_PCT`, `RISK_MAX_ASSET_EXPOSURE_PCT`, `MAX_SPOT_POSITIONS`, `MAX_FUTURES_POSITIONS`.
- Learning: `LEARNING_MODE`, `ML_ENABLED`, `ADAPTIVE_LEARNING_ENABLED`, `AUTO_MODEL_TRAINING`, `AUTO_PAPER_TRADING_ENABLED`, `MODEL_VALIDATION_REQUIRED`.
- **Enhanced** Strategy evolution: `AUTO_STRATEGY_EVOLUTION_ENABLED`, `STRATEGY_EVOLUTION_INTERVAL_SECONDS`, `STRATEGY_EVOLUTION_LOOKBACK_DAYS`.
- Telegram: `TELEGRAM_ENABLED`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
- System safety: `SIGNAL_STALE_SECONDS`, `AUTO_RECOVERY_ENABLED`, `MODEL_ROLLBACK_ENABLED`.
- Scanner limits: `MAX_WEBSOCKET_CONNECTIONS`, `MAX_STREAMS_PER_CONNECTION`, `MAX_CONCURRENT_SCANS`, `SCANNER_ANALYSIS_BATCH_SIZE`, `SCANNER_STREAM_SYMBOL_LIMIT`, `MIN_NOTIONAL`, `SIGNAL_DEDUP_WINDOW_SECONDS`.
- Learning horizons and validation thresholds: `PREDICTION_HORIZON_MINUTES`, `WALK_FORWARD_MIN_SAMPLES`, `MODEL_RETRAIN_MIN_DAYS`, `MIN_VALIDATION_ACCURACY`, `MIN_VALIDATION_F1`, `VALIDATION_METRIC`.
- River online learning: `RIVER_LEARNING_RATE`, `RIVER_GRACE_PERIOD`.
- Dataset and paths: `DATASET_VERSION_PREFIX`, `DATA_DIR`, `HISTORICAL_DIR`, `CACHE_DIR`, `BACKUP_DIR`, `MODELS_DIR`, `LOG_DIR`.

```mermaid
flowchart TD
Patch(["apply_runtime_settings(settings)"]) --> ValidateSchema["Merge effective state and validate schema"]
ValidateSchema --> PersistNext["Persist next settings before mutation"]
PersistNext --> ApplyRisk["Apply numeric risk controls"]
ApplyRisk --> ApplyBalances{"Initial balances changed?"}
ApplyBalances --> |Yes| ResetBalances["Reset simulator balances"]
ApplyBalances --> |No| ApplyScanner["Update scanner markets, timeframes, symbol limit"]
ResetBalances --> ApplyScanner
ApplyScanner --> ToggleTelegram["Enable/disable Telegram client"]
ToggleTelegram --> UpdateRuntime["_runtime_settings and autonomous flag"]
UpdateRuntime --> LogApplied["Log runtime settings applied"]
```

**Diagram sources**
- [orchestrator.py:151-257](file://core/orchestrator.py#L151-L257)
- [config.py:44-141](file://config.py#L44-L141)

**Section sources**
- [orchestrator.py:151-257](file://core/orchestrator.py#L151-L257)
- [config.py:44-141](file://config.py#L44-L141)

### Enhanced Health Monitoring and Drift Awareness
Health monitoring collects scanner status, WebSocket state, model availability, paper trading readiness, database diagnostics, and drift monitor status. **Enhanced** Drift monitoring evaluates recent accuracy and calibration, per-strategy Sharpe proxies, regime context, and system resources at throttled intervals.

**Updated** The drift monitor now computes real-time accuracy metrics from labeled predictions, calculates Brier score calibration, tracks per-strategy Sharpe ratios with trade counts, and monitors system resources (CPU, memory, disk usage).

```mermaid
flowchart TD
Refresh([refresh_health_status]) --> ScannerStatus["Collect scanner status"]
ScannerStatus --> WSStatus["Collect WebSocket status"]
WSStatus --> ModelStatus["Check predictor trained and active"]
ModelStatus --> HealthChecks["Update health monitor components"]
HealthChecks --> Metrics["Update metrics: scanner, symbols, websocket, learning, paper trading, database, drift"]
Metrics --> DriftEvaluation["Evaluate drift metrics"]
DriftEvaluation --> Accuracy["Compute recent accuracy from labeled predictions"]
Accuracy --> Calibration["Calculate Brier score calibration"]
Calibration --> StrategyMetrics["Compute per-strategy Sharpe ratios"]
StrategyMetrics --> TradeCounts["Track trade counts per strategy"]
TradeCounts --> Return([Return health status])
```

**Diagram sources**
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [orchestrator.py:899-976](file://core/orchestrator.py#L899-L976)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)

**Section sources**
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [orchestrator.py:899-976](file://core/orchestrator.py#L899-L976)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)

### Enhanced Drift Monitoring with Real-Time Metrics
**New** The drift monitor provides comprehensive performance degradation detection with real-time accuracy tracking:

- **Real-time Accuracy**: Computes prediction accuracy from labeled predictions over rolling windows
- **Calibration Tracking**: Monitors Brier score deterioration to detect probability calibration issues
- **Per-Strategy Performance**: Calculates Sharpe ratios for individual strategies with minimum trade thresholds
- **Trade Count Integration**: Tracks trade volumes per strategy to ensure statistical significance
- **System Resource Monitoring**: Watches CPU, memory, and disk usage with configurable thresholds
- **Regime Detection**: Monitors market regime stability and adverse regime persistence

```mermaid
flowchart TD
DriftInput["Drift Monitor Input"] --> AccuracyCalc["Accuracy Calculation"]
DriftInput --> CalibrationCalc["Brier Score Calibration"]
DriftInput --> StrategyAnalysis["Per-Strategy Analysis"]
AccuracyCalc --> RollingWindow["Rolling Window Metrics"]
CalibrationCalc --> BaselineComparison["Baseline Comparison"]
StrategyAnalysis --> SharpeCalc["Sharpe Ratio Computation"]
StrategyAnalysis --> TradeTracking["Trade Count Tracking"]
SharpeCalc --> ThresholdCheck["Threshold Evaluation"]
TradeTracking --> StatisticalSignificance["Statistical Significance Check"]
BaselineComparison --> AlertGeneration["Alert Generation"]
ThresholdCheck --> AlertGeneration
StatisticalSignificance --> AlertGeneration
```

**Diagram sources**
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [drift_monitor.py:405-482](file://monitoring/drift_monitor.py#L405-L482)
- [orchestrator.py:934-976](file://core/orchestrator.py#L934-L976)

**Section sources**
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [drift_monitor.py:405-482](file://monitoring/drift_monitor.py#L405-L482)
- [orchestrator.py:934-976](file://core/orchestrator.py#L934-L976)

### StrategyEvolutionService Integration for Autonomous Management
**New** The StrategyEvolutionService provides continuous autonomous strategy parameter evolution:

- **Experiment Generation**: Creates parameter experiments within safe boundaries (EVOLUTION_SPACE)
- **Backtest Acceptance Gate**: Validates experiments through historical backtesting
- **Shadow Testing**: Performs rolling out-of-sample A/B testing against baseline performance
- **Automatic Promotion**: Applies successful experiments to live strategies
- **Post-Promotion Observation**: Monitors prediction accuracy after promotion with automatic rollback
- **Safety Boundaries**: Never modifies risk limits, leverage, or position caps - only strategy parameters

```mermaid
flowchart TD
Start([Strategy Evolution Cycle]) --> GenerateExp["Generate Parameter Experiment"]
GenerateExp --> BacktestGate["Historical Backtest Gate"]
BacktestGate --> |Reject| RejectExp["Reject Experiment"]
BacktestGate --> |Accept| ShadowTest["Shadow A/B Testing"]
ShadowTest --> MinDays{"Minimum Days Met?"}
MinDays --> |No| ContinueShadow["Continue Shadow Testing"]
MinDays --> |Yes| EvaluateShadow["Evaluate Shadow Results"]
EvaluateShadow --> |Reject| RejectAfterShadow["Reject After Shadow Test"]
EvaluateShadow --> |Accept| PromoteLive["Promote to Live Strategies"]
PromoteLive --> ObserveAcc["Observe Prediction Accuracy"]
ObserveAcc --> AccDrop{"Accuracy Drop > Threshold?"}
AccDrop --> |Yes| Rollback["Automatic Rollback"]
AccDrop --> |No| Stable["Stable Performance"]
Rollback --> Idle["Return to Idle State"]
Stable --> ContinueObserve["Continue Observation"]
ContinueObserve --> NextCycle["Next Evolution Cycle"]
```

**Diagram sources**
- [evolution_service.py:87-121](file://learning/evolution_service.py#L87-L121)
- [evolution_service.py:125-182](file://learning/evolution_service.py#L125-L182)
- [evolution_service.py:207-275](file://learning/evolution_service.py#L207-L275)
- [evolution_service.py:279-355](file://learning/evolution_service.py#L279-L355)

**Section sources**
- [evolution_service.py:87-121](file://learning/evolution_service.py#L87-L121)
- [evolution_service.py:125-182](file://learning/evolution_service.py#L125-L182)
- [evolution_service.py:207-275](file://learning/evolution_service.py#L207-L275)
- [evolution_service.py:279-355](file://learning/evolution_service.py#L279-L355)

### Disaster Recovery Integration
Disaster recovery is constructed with references to database, simulator, WebSocket manager, exchange clients, symbol registry, candle manager, Telegram client, state persistence, and reconnect callback. During initialization, recovery is started to restore positions and prepare backup/replay infrastructure. During runtime, periodic state persistence saves open positions and daily equity baseline.

Key capabilities include:

- Database backup creation, verification, pruning, and restoration.
- Idempotent event processing to avoid duplicate handling.
- Persistent event queue for critical operations.
- Position recovery reconstructing simulator state from durable records.
- Model checkpoint listing, verification, and loading.

```mermaid
graph TB
Orchestrator["Orchestrator"] --> DR["DisasterRecovery"]
DR --> Backup["DatabaseBackupManager"]
DR --> Idempotent["IdempotentEventProcessor"]
DR --> Queue["PersistentEventQueue"]
DR --> Positions["PositionRecoveryManager"]
DR --> Checkpoints["ModelCheckpointRecovery"]
```

**Diagram sources**
- [orchestrator.py:129-140](file://core/orchestrator.py#L129-L140)
- [orchestrator.py:1265-1291](file://core/orchestrator.py#L1265-L1291)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)

**Section sources**
- [orchestrator.py:129-140](file://core/orchestrator.py#L129-L140)
- [orchestrator.py:1265-1291](file://core/orchestrator.py#L1265-L1291)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)

### API Bridge and External Control
The OrchestratorBridge provides read-only and control-oriented access to orchestrator state for FastAPI endpoints. It exposes market data status, snapshots, candles, analytics, signals, portfolio, positions, trades, intelligence metrics, learning status, model registry, and risk metrics. It also allows runtime control through the orchestrator's settings and status methods.

```mermaid
graph TB
API["FastAPI Endpoints"] --> Bridge["OrchestratorBridge"]
Bridge --> Orchestrator["Orchestrator"]
Bridge --> Repo["Repository"]
Bridge --> Candles["CandleManager"]
Bridge --> Simulator["Simulator"]
Bridge --> Intelligence["IntelligenceCore"]
```

**Diagram sources**
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [orchestrator_bridge.py:51-61](file://src_tauri/backend/bridge/orchestrator_bridge.py#L51-L61)
- [orchestrator_bridge.py:303-372](file://src_tauri/backend/bridge/orchestrator_bridge.py#L303-L372)
- [orchestrator_bridge.py:376-468](file://src_tauri/backend/bridge/orchestrator_bridge.py#L376-L468)
- [orchestrator_bridge.py:472-587](file://src_tauri/backend/bridge/orchestrator_bridge.py#L472-L587)
- [orchestrator_bridge.py:589-626](file://src_tauri/backend/bridge/orchestrator_bridge.py#L589-L626)
- [orchestrator_bridge.py:630-753](file://src_tauri/backend/bridge/orchestrator_bridge.py#L630-L753)
- [orchestrator_bridge.py:757-800](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L800)

**Section sources**
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [orchestrator_bridge.py:51-61](file://src_tauri/backend/bridge/orchestrator_bridge.py#L51-L61)
- [orchestrator_bridge.py:303-372](file://src_tauri/backend/bridge/orchestrator_bridge.py#L303-L372)
- [orchestrator_bridge.py:376-468](file://src_tauri/backend/bridge/orchestrator_bridge.py#L376-L468)
- [orchestrator_bridge.py:472-587](file://src_tauri/backend/bridge/orchestrator_bridge.py#L472-L587)
- [orchestrator_bridge.py:589-626](file://src_tauri/backend/bridge/orchestrator_bridge.py#L589-L626)
- [orchestrator_bridge.py:630-753](file://src_tauri/backend/bridge/orchestrator_bridge.py#L630-L753)
- [orchestrator_bridge.py:757-800](file://src_tauri/backend/bridge/orchestrator_bridge.py#L757-L800)

## Dependency Analysis
The Orchestrator has high cohesion around lifecycle and coordination but depends on many subsystems. Key coupling patterns:

- Orchestrator depends on repository for durable state and on event bus for communication.
- Scanner depends on exchange clients, registry, cache, candle manager, intelligence, and websocket manager.
- Intelligence core depends on event bus, candle manager, and integrity guardian.
- Simulator depends on event bus, cache, and adaptive risk engine.
- Adaptive risk engine depends on simulator callbacks and orchestrator scheduling.
- **Enhanced** Strategy evolution service depends on orchestrator for strategy access and repository for experiment persistence.
- **Enhanced** Drift monitor depends on repository for prediction history and risk engine for adaptive risk context.
- Disaster recovery depends on database, simulator, websocket manager, exchange clients, registry, candle manager, telegram client, and orchestrator persistence functions.
- API bridge depends on orchestrator, repository, candle manager, simulator, and intelligence.

Potential circular dependencies are avoided by passing only necessary references and using lazy imports where appropriate.

```mermaid
graph LR
Orchestrator --> Repository
Orchestrator --> EventBus
Orchestrator --> Scanner
Orchestrator --> Intelligence
Orchestrator --> Simulator
Orchestrator --> Risk
Orchestrator --> Evolution
Orchestrator --> DriftMonitor
Orchestrator --> Recovery
Orchestrator --> Bridge
Scanner --> ExchangeClients
Scanner --> Registry
Scanner --> Cache
Scanner --> CandleManager
Scanner --> Intelligence
Intelligence --> EventBus
Intelligence --> CandleManager
Intelligence --> Integrity
Simulator --> EventBus
Simulator --> Cache
Simulator --> Risk
Evolution --> Orchestrator
Evolution --> Repository
DriftMonitor --> Repository
DriftMonitor --> Risk
Recovery --> Database
Recovery --> Simulator
Recovery --> WSManager
Recovery --> ExchangeClients
Recovery --> Registry
Recovery --> CandleManager
Recovery --> TelegramClient
Bridge --> Orchestrator
Bridge --> Repository
Bridge --> CandleManager
Bridge --> Simulator
Bridge --> Intelligence
```

**Diagram sources**
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)
- [evolution_service.py:60-84](file://learning/evolution_service.py#L60-L84)
- [drift_monitor.py:152-191](file://monitoring/drift_monitor.py#L152-L191)

**Section sources**
- [orchestrator.py:58-140](file://core/orchestrator.py#L58-L140)
- [orchestrator_bridge.py:25-37](file://src_tauri/backend/bridge/orchestrator_bridge.py#L25-L37)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)
- [evolution_service.py:60-84](file://learning/evolution_service.py#L60-L84)
- [drift_monitor.py:152-191](file://monitoring/drift_monitor.py#L152-L191)

## Performance Considerations
- Event bus queue overflow protection drops events when full and logs detailed diagnostics.
- Confidence gate caches calibration results for five minutes to reduce repeated database queries.
- **Enhanced** Drift monitor evaluation is throttled to once per minute and uses optional psutil metrics with fallbacks.
- **Enhanced** Per-strategy Sharpe ratio computation processes recent trades efficiently with minimum trade thresholds.
- State persistence batches open positions and daily equity baseline writes.
- Scanner and WebSocket limits are configurable to prevent resource exhaustion.
- Telegram notification queue is bounded and drops oldest messages under load.
- **New** Strategy evolution service operates independently with its own scheduling and error handling.

Recommendations:
- Monitor event bus dropped counts and queue sizes.
- Tune `SIGNAL_STALE_SECONDS` and scanner batch sizes according to exchange latency.
- Ensure disk space and SQLite WAL mode are healthy for backups and persistence.
- Use health status and autonomous status APIs to detect readiness degradation early.
- Monitor drift alert frequency and severity for early warning of model degradation.
- Track evolution service state and experiment outcomes for autonomous parameter optimization.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and diagnostic steps:

- No active model:
  - Check learning service state and last training result.
  - Verify model registry and predictor version match.
  - Inspect confidence calibration status.

- Signals blocked by confidence gate:
  - Review model evidence attached to signals.
  - Confirm market snapshot freshness and sufficient closed candles.
  - Check feature shape and finiteness.
  - Validate strategy direction versus predicted class.

- Paper trading paused or disabled:
  - Check `PAPER_TRADING_ENABLED` and `_autonomous_enabled`.
  - Use `/pause` and `/resume` Telegram commands to control autonomous entries.

- WebSocket or scanner unhealthy:
  - Inspect WebSocket state and scanner market statuses.
  - Verify exchange connectivity and enabled market configuration.

- State persistence failures:
  - Check database write diagnostics and disk space.
  - Review disaster recovery logs and backup metadata.

- **Enhanced** Drift monitor not firing or generating excessive alerts:
  - Ensure enough labeled predictions and recent trades.
  - Verify regime detection and system resource metrics.
  - Check minimum trade thresholds for strategy performance metrics.
  - Review drift threshold configurations for accuracy, calibration, and Sharpe ratios.

- **New** Strategy evolution service issues:
  - Check `AUTO_STRATEGY_EVOLUTION_ENABLED` configuration.
  - Review evolution service state and last cycle status.
  - Monitor experiment generation, shadow testing, and promotion outcomes.
  - Verify backtest data coverage and historical data availability.
  - Check for automatic rollbacks due to post-promotion accuracy degradation.

**Section sources**
- [orchestrator.py:332-436](file://core/orchestrator.py#L332-L436)
- [orchestrator.py:485-601](file://core/orchestrator.py#L485-L601)
- [orchestrator.py:899-976](file://core/orchestrator.py#L899-L976)
- [drift_monitor.py:192-278](file://monitoring/drift_monitor.py#L192-L278)
- [evolution_service.py:87-121](file://learning/evolution_service.py#L87-L121)
- [event_bus.py:44-115](file://core/event_bus.py#L44-L115)

## Conclusion
The Orchestrator centralizes Black Market AI's lifecycle, coordination, and resilience. It wires exchange clients, market scanner, intelligence engine, paper trading simulator, risk engine, learning service, strategy evolution, disaster recovery, and observability into a coherent system. Its initialization sequence, dependency injection, event-driven communication, confidence-gated autonomous execution, runtime settings, enhanced health monitoring with real-time drift detection, and shutdown guarantees make it suitable for long-running research and simulation workloads. Operators should use the health and autonomous status APIs, configure environment variables carefully, rely on disaster recovery and event persistence for robust operation, and monitor the enhanced drift monitoring and autonomous strategy evolution capabilities for optimal performance.

**Updated** The enhanced drift monitoring provides real-time accuracy metrics, per-strategy Sharpe ratios, and trade count integration for comprehensive performance degradation detection. The StrategyEvolutionService enables autonomous strategy parameter evolution with built-in safety mechanisms including shadow testing and automatic rollback, making the system more adaptive and self-optimizing while maintaining operational safety.