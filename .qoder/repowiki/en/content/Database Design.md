# Database Design

<cite>
**Referenced Files in This Document**
- [models.py](file://database/models.py)
- [connection.py](file://database/connection.py)
- [repositories.py](file://database/repositories.py)
- [disaster_recovery.py](file://core/disaster_recovery.py)
- [test_paper_trading_persistence.py](file://tests/test_paper_trading_persistence.py)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Dependency Analysis](#dependency-analysis)
7. [Performance Considerations](#performance-considerations)
8. [Data Lifecycle](#data-lifecycle)
9. [Schema Versioning and Migration Paths](#schema-versioning-and-migration-paths)
10. [Backup and Restore Procedures](#backup-and-restore-procedures)
11. [Security, Access Control, and Privacy](#security-access-control-and-privacy)
12. [Troubleshooting Guide](#troubleshooting-guide)
13. [Conclusion](#conclusion)

## Introduction
This document describes the SQLite-backed data model powering Black Market AI. It covers entity relationships for symbols, candles, signals, predictions, paper orders, positions, trades, and related system configuration tables. It also documents the repository pattern used to abstract database access, query composition, transaction management, schema migrations, backups, recovery, and operational lifecycle operations.

The design centers on:
- A declarative SQLAlchemy model layer defining tables, primary keys, indexes, and JSON fields.
- A connection layer that configures SQLite pragmas, initializes schemas, and performs safe migrations.
- A repository layer providing idempotent upserts, atomic trade closure, strategy metrics updates, model registry promotion, public strategy publishing, workspace persistence, and assistant memory management.
- Disaster recovery utilities for verified backups, integrity checks, and atomic restores.

## Project Structure
The database-related code is organized into three core modules:

| Module | Responsibility |
|---|---|
| `database/models.py` | Declarative SQLAlchemy models for all persistent entities. |
| `database/connection.py` | Engine creation, session management, SQLite pragma configuration, schema initialization, and migration helpers. |
| `database/repositories.py` | Repository class with methods for reading, writing, updating, and deleting domain entities. |
| `core/disaster_recovery.py` | Backup manager, restore logic, event idempotency, position recovery, and checkpoint utilities. |

```mermaid
graph TB
Models["database/models.py<br/>SQLAlchemy models"]
Connection["database/connection.py<br/>Engine, sessions, migrations"]
Repositories["database/repositories.py<br/>Repository API"]
Recovery["core/disaster_recovery.py<br/>Backups, restore, recovery"]
Tests["tests/test_paper_trading_persistence.py<br/>Migration tests"]
Connection --> Models
Repositories --> Models
Recovery --> Connection
Recovery --> Repositories
Tests --> Connection
```

**Diagram sources**
- [models.py:18-464](file://database/models.py#L18-L464)
- [connection.py:18-199](file://database/connection.py#L18-L199)
- [repositories.py:42-1126](file://database/repositories.py#L42-L1126)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)
- [test_paper_trading_persistence.py:60-112](file://tests/test_paper_trading_persistence.py#L60-L112)

**Section sources**
- [models.py:18-464](file://database/models.py#L18-L464)
- [connection.py:18-199](file://database/connection.py#L18-L199)
- [repositories.py:42-1126](file://database/repositories.py#L42-L1126)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)
- [test_paper_trading_persistence.py:60-112](file://tests/test_paper_trading_persistence.py#L60-L112)

## Core Components
The data model defines trading, research, learning, community, and assistant-related entities. The most important tables for trading operations are:

| Table | Primary Key | Purpose | Important Columns | Indexes |
|---|---|---|---|---|
| `symbols` | `(symbol, market)` | Exchange symbol metadata | `base_asset`, `quote_asset`, `price_precision`, `quantity_precision`, `tick_size`, `step_size`, `min_notional`, `status`, `is_eligible`, `last_updated` | None defined beyond composite PK |
| `candles` | `(symbol, market, timeframe, open_time)` | OHLCV time series | `open`, `high`, `low`, `close`, `volume`, `close_time`, `quote_volume`, `trades_count` | Composite index on `(symbol, market, timeframe, open_time)` |
| `market_snapshots` | `id` | Latest market state snapshots | `symbol`, `market`, `timestamp`, `price`, `volume_24h`, `price_change_24h`, `mark_price`, `funding_rate`, `open_interest`, `bid_ask_spread`, `orderbook_imbalance`, `regime` | None beyond autoincrement PK |
| `signals` | `signal_id` | Strategy-generated trading signals | `symbol`, `market`, `strategy`, `direction`, `timeframe`, `entry`, `stop_loss`, `take_profit`, `raw_score`, `reasons`, `status`, `created_at`, `confidence` | Index on `created_at` |
| `predictions` | `prediction_id` | ML prediction outcomes and evaluation | `signal_id`, `symbol`, `market`, `timeframe`, `model_version`, `strategy_version`, `regime`, `horizon_minutes`, `prob_up`, `prob_down`, `prob_flat`, `predicted_class`, `confidence`, `feature_values`, `created_at`, `eval_time`, `actual_outcome`, `actual_return_pct`, `simulated_pnl`, `transaction_costs`, `is_correct`, `evaluation_notes` | Index on `(is_correct, created_at)` |
| `paper_orders` | `order_id` | Paper trading order state | `signal_id`, `symbol`, `market`, `order_type`, `side`, `amount`, `price`, `stop_loss`, `take_profit`, `status`, `filled_amount`, `avg_fill_price`, `fee`, `leverage`, `created_at`, `updated_at` | Index on `(status, market)` |
| `paper_positions` | `position_id` | Open or closed paper positions | `symbol`, `market`, `side`, `entry_price`, `amount`, `current_price`, `stop_loss`, `take_profit`, `leverage`, `unrealized_pnl`, `realized_pnl`, `fees_paid`, `last_funding_time`, `reserved_notional`, `reserved_margin`, `order_id`, `signal_id`, `strategy`, `order_type`, `status`, `opened_at`, `closed_at`, `close_price`, `max_favorable_excursion_pct`, `max_adverse_excursion_pct`, `decision_snapshot`, `risk_calculation_verified` | Index on `(status, market)` |
| `trade_history` | `id` | Completed trade records | `position_id`, `symbol`, `market`, `side`, `entry_price`, `exit_price`, `amount`, `leverage`, `pnl`, `pnl_pct`, `fee`, `strategy`, `signal_id`, `order_id`, `opened_at`, `closed_at`, `close_reason`, `max_favorable_excursion_pct`, `max_adverse_excursion_pct`, `prediction_correct`, `risk_calculation_verified`, `calculation_audit_json` | Index on `(position_id, closed_at)` |
| `strategy_metrics` | `(strategy, market)` | Aggregated strategy performance counters | `total_signals`, `validated_signals`, `winning_trades`, `losing_trades`, `total_pnl`, `win_rate`, `profit_factor`, `weight`, `last_updated` | None beyond composite PK |
| `model_registry` | `version` | ML model artifact registry | `model_type`, `trained_at`, `metrics`, `file_path`, `status`, `is_active`, `is_champion`, `parent_version`, `evaluation_data`, `promotion_criteria`, `rollback_checkpoint` | None beyond PK |
| `learning_runs` | `run_id` | ML training run metadata | `started_at`, `finished_at`, `samples_count`, `accuracy`, `loss`, `status`, `summary` | None beyond PK |
| `notifications` | `id` | System notifications | `timestamp`, `alert_type`, `title`, `message`, `delivered`, `error` | None beyond autoincrement PK |
| `system_events` | `event_id` | Audit and queue events | `event_type`, `timestamp`, `source`, `symbol`, `market`, `payload` | None beyond PK |
| `saved_strategies` | `strategy_id` | User-authored strategy definitions | `name`, `strategy_key`, `description`, `definition_json`, `tags_json`, `version`, `created_at`, `updated_at` | None beyond PK |
| `backtest_reports` | `report_id` | Immutable backtest results | `strategy_id`, `strategy_name`, `symbol`, `market`, `timeframe`, `status`, `config_json`, `report_json`, `origin`, `created_at` | Index on `strategy_id`, `symbol`, `created_at` |
| `workspaces` | `workspace_id` | Dashboard/workspace state | `name`, `owner_key`, `schema_version`, `payload_json`, `created_at`, `updated_at` | Index on `owner_key` |
| `public_strategies` | `public_id` | Community publication entry | `owner_key`, `name`, `description`, `strategy_key`, `rules_json`, `assets_json`, `timeframes_json`, `risk_json`, `limitations_json`, `report_json`, `report_sha256`, `source_report_id`, `report_provenance`, `version`, `visibility`, `created_at`, `updated_at` | Index on `owner_key`, `name`, `strategy_key` |
| `public_strategy_versions` | `version_id` | Publication version history | `public_id`, `owner_key`, `version`, `snapshot_json`, `created_at` | Index on `public_id`, `owner_key` |
| `strategy_favorites` | `(owner_key, public_id)` | User favorites | `created_at` | Composite PK |
| `strategy_report_flags` | `flag_id` | Community report flags | `public_id`, `reporter_key`, `reason`, `details`, `status`, `created_at` | Index on `public_id`, `reporter_key` |
| `shareable_analysis` | `share_id` | Public analysis snapshot | `payload_json`, `content_sha256`, `created_at` | Index on `content_sha256`, `created_at` |
| `assistant_memories` | `memory_id` | Owner-scoped assistant memory | `owner_key`, `memory_type`, `content`, `source`, `importance`, `confidence`, `tags_json`, `version`, `access_count`, `created_at`, `updated_at`, `last_accessed_at`, `expires_at` | Index on `(owner_key, memory_type, created_at)` |
| `assistant_feedback` | `feedback_id` | Assistant feedback records | `owner_key`, `request_id`, `feedback_type`, `correction`, `comment`, `created_at` | Index on `owner_key`, `request_id`, `feedback_type`, `created_at` |
| `assistant_preferences` | `(owner_key, preference_key)` | Adapted assistant preferences | `preference_value`, `source`, `evidence_count`, `confidence`, `version`, `updated_at` | Composite PK |

**Section sources**
- [models.py:26-464](file://database/models.py#L26-L464)

## Architecture Overview
The database architecture follows a layered approach:

```mermaid
graph TB
subgraph "Application Layer"
API["Backend API routes"]
Orchestrator["Orchestrator / Learning / Paper Trading"]
end
subgraph "Persistence Layer"
Repo["Repository<br/>database/repositories.py"]
Conn["Connection<br/>database/connection.py"]
SQLA["SQLAlchemy Models<br/>database/models.py"]
SQLite["SQLite Engine"]
end
subgraph "Operational Layer"
Backup["DatabaseBackupManager<br/>core/disaster_recovery.py"]
end
API --> Orchestrator
Orchestrator --> Repo
Repo --> Conn
Conn --> SQLA
SQLA --> SQLite
Backup --> Conn
Backup --> Repo
```

**Diagram sources**
- [repositories.py:42-1126](file://database/repositories.py#L42-L1126)
- [connection.py:18-199](file://database/connection.py#L18-L199)
- [models.py:18-464](file://database/models.py#L18-L464)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)

### Data Flow Summary
1. **Market data ingestion**: Symbols and candles are upserted through the repository using batched insert statements.
2. **Signal generation**: Signals are persisted with JSON-encoded lists for reasons and take-profit levels.
3. **Prediction lifecycle**: Predictions are created, updated with outcomes, and queried for unresolved evaluations.
4. **Paper trading flow**: Orders become positions; positions are updated during partial closes and closed atomically with trade history.
5. **Strategy and model lifecycle**: Strategy metrics are incremented, model registry entries are registered, promoted, or rolled back.
6. **Community and research data**: Saved strategies, backtest reports, workspaces, public strategies, and assistant memories are persisted with owner scoping.
7. **Recovery and backup**: Backups are validated, restored atomically, and used to recover positions, balances, and daily P&L.

**Section sources**
- [repositories.py:50-212](file://database/repositories.py#L50-L212)
- [repositories.py:214-397](file://database/repositories.py#L214-L397)
- [repositories.py:400-542](file://database/repositories.py#L400-L542)
- [repositories.py:546-749](file://database/repositories.py#L546-L749)
- [repositories.py:756-895](file://database/repositories.py#L756-L895)
- [repositories.py:897-1126](file://database/repositories.py#L897-L1126)
- [disaster_recovery.py:54-376](file://core/disaster_recovery.py#L54-L376)

## Detailed Component Analysis

### Symbol Model
- **Primary key**: `(symbol, market)`
- **Key constraints**: Non-null base and quote assets; default precision and notional values; eligibility flag; timestamp tracking.
- **Usage**: Used by eligible symbol queries and candle/signal filtering.

```mermaid
classDiagram
class SymbolModel {
+string symbol
+string market
+string base_asset
+string quote_asset
+integer price_precision
+integer quantity_precision
+float tick_size
+float step_size
+float min_notional
+string status
+boolean is_eligible
+datetime last_updated
}
```

**Diagram sources**
- [models.py:26-41](file://database/models.py#L26-L41)

**Section sources**
- [models.py:26-41](file://database/models.py#L26-L41)
- [repositories.py:50-100](file://database/repositories.py#L50-L100)

### Candle Model
- **Primary key**: `(symbol, market, timeframe, open_time)`
- **Index**: Composite index on `(symbol, market, timeframe, open_time)`
- **Key constraints**: Non-null OHLCV fields; epoch-based timestamps; optional quote volume and trade count.
- **Usage**: Charting, outcome evaluation, and historical analysis.

```mermaid
classDiagram
class CandleModel {
+string symbol
+string market
+string timeframe
+integer open_time
+float open
+float high
+float low
+float close
+float volume
+integer close_time
+float quote_volume
+integer trades_count
}
```

**Diagram sources**
- [models.py:43-61](file://database/models.py#L43-L61)

**Section sources**
- [models.py:43-61](file://database/models.py#L43-L61)
- [repositories.py:104-118](file://database/repositories.py#L104-L118)
- [repositories.py:174-212](file://database/repositories.py#L174-L212)

### Signal Model
- **Primary key**: `signal_id`
- **Index**: `created_at`
- **Key constraints**: Direction and timeframe required; JSON text for `take_profit` and `reasons`; status lifecycle from proposed to executed.
- **Usage**: Strategy output, prediction linkage, and paper trading execution.

```mermaid
classDiagram
class SignalModel {
+string signal_id
+string symbol
+string market
+string strategy
+string direction
+string timeframe
+float entry
+float stop_loss
+text take_profit
+float raw_score
+text reasons
+string status
+datetime created_at
+float confidence
}
```

**Diagram sources**
- [models.py:82-102](file://database/models.py#L82-L102)

**Section sources**
- [models.py:82-102](file://database/models.py#L82-L102)
- [repositories.py:148-171](file://database/repositories.py#L148-L171)

### Prediction Model
- **Primary key**: `prediction_id`
- **Index**: `(is_correct, created_at)`
- **Key constraints**: Probability distribution over UP/DOWN/FLAT; optional feature values; evaluation fields populated after outcome resolution.
- **Usage**: ML evaluation, learning pipeline, and trade outcome correlation.

```mermaid
classDiagram
class PredictionModel {
+string prediction_id
+string signal_id
+string symbol
+string market
+string timeframe
+string model_version
+string strategy_version
+string regime
+integer horizon_minutes
+float prob_up
+float prob_down
+float prob_flat
+string predicted_class
+float confidence
+text feature_values
+datetime created_at
+datetime eval_time
+string actual_outcome
+float actual_return_pct
+float simulated_pnl
+float transaction_costs
+boolean is_correct
+text evaluation_notes
}
```

**Diagram sources**
- [models.py:104-133](file://database/models.py#L104-L133)

**Section sources**
- [models.py:104-133](file://database/models.py#L104-L133)
- [repositories.py:214-250](file://database/repositories.py#L214-L250)

### Paper Order Model
- **Primary key**: `order_id`
- **Index**: `(status, market)`
- **Key constraints**: Required side, amount, price; optional stop-loss/take-profit; status transitions include OPEN, PARTIAL, FILLING, FILLED, RECOVERY_REVIEW.
- **Usage**: Order lifecycle, recovery review, and position creation.

```mermaid
classDiagram
class PaperOrderModel {
+string order_id
+string signal_id
+string symbol
+string market
+string order_type
+string side
+float amount
+float price
+float stop_loss
+float take_profit
+string status
+float filled_amount
+float avg_fill_price
+float fee
+float leverage
+datetime created_at
+datetime updated_at
}
```

**Diagram sources**
- [models.py:135-158](file://database/models.py#L135-L158)

**Section sources**
- [models.py:135-158](file://database/models.py#L135-L158)
- [repositories.py:253-279](file://database/repositories.py#L253-L279)

### Paper Position Model
- **Primary key**: `position_id`
- **Index**: `(status, market)`
- **Key constraints**: Required entry price, amount, current price; leverage; unrealized and realized P&L; reserved notional/margin; risk verification flag; decision snapshot.
- **Usage**: Open/closed position tracking, partial closures, and recovery reconstruction.

```mermaid
classDiagram
class PaperPositionModel {
+string position_id
+string symbol
+string market
+string side
+float entry_price
+float amount
+float current_price
+float stop_loss
+float take_profit
+float leverage
+float unrealized_pnl
+float realized_pnl
+float fees_paid
+integer last_funding_time
+float reserved_notional
+float reserved_margin
+string order_id
+string signal_id
+string strategy
+string order_type
+string status
+datetime opened_at
+datetime closed_at
+float close_price
+float max_favorable_excursion_pct
+float max_adverse_excursion_pct
+text decision_snapshot
+boolean risk_calculation_verified
}
```

**Diagram sources**
- [models.py:160-194](file://database/models.py#L160-L194)

**Section sources**
- [models.py:160-194](file://database/models.py#L160-L194)
- [repositories.py:281-302](file://database/repositories.py#L281-L302)
- [disaster_recovery.py:521-657](file://core/disaster_recovery.py#L521-L657)

### Trade History Model
- **Primary key**: `id`
- **Index**: `(position_id, closed_at)`
- **Key constraints**: Required entry/exit prices, amount, P&L; optional audit fields including prediction correctness and calculation audit JSON.
- **Usage**: Completed trade accounting, daily P&L reconstruction, and learning outcome labeling.

```mermaid
classDiagram
class TradeHistoryModel {
+integer id
+string position_id
+string symbol
+string market
+string side
+float entry_price
+float exit_price
+float amount
+float leverage
+float pnl
+float pnl_pct
+float fee
+string strategy
+string signal_id
+string order_id
+datetime opened_at
+datetime closed_at
+string close_reason
+float max_favorable_excursion_pct
+float max_adverse_excursion_pct
+boolean prediction_correct
+boolean risk_calculation_verified
+text calculation_audit_json
}
```

**Diagram sources**
- [models.py:196-225](file://database/models.py#L196-L225)

**Section sources**
- [models.py:196-225](file://database/models.py#L196-L225)
- [repositories.py:304-397](file://database/repositories.py#L304-L397)
- [disaster_recovery.py:659-755](file://core/disaster_recovery.py#L659-L755)

### Strategy Metrics and Model Registry
- **Strategy metrics**: Incremental counters for signals, wins, losses, total P&L, win rate, profit factor, and weight.
- **Model registry**: Tracks trained artifacts, evaluation evidence, promotion criteria, and active/champion status.

```mermaid
classDiagram
class StrategyMetricsModel {
+string strategy
+string market
+integer total_signals
+integer validated_signals
+integer winning_trades
+integer losing_trades
+float total_pnl
+float win_rate
+float profit_factor
+float weight
+datetime last_updated
}
class ModelRegistryModel {
+string version
+string model_type
+datetime trained_at
+text metrics
+string file_path
+string status
+boolean is_active
+boolean is_champion
+string parent_version
+text evaluation_data
+text promotion_criteria
+boolean rollback_checkpoint
}
```

**Diagram sources**
- [models.py:227-258](file://database/models.py#L227-L258)

**Section sources**
- [models.py:227-258](file://database/models.py#L227-L258)
- [repositories.py:400-542](file://database/repositories.py#L400-L542)

### Community, Research, and Assistant Tables
- **Public strategies and versions**: Publication-safe data with SHA-256 report checksums and version snapshots.
- **Saved strategies and backtest reports**: User-authored definitions and immutable research outputs.
- **Workspaces**: Owner-scoped dashboard state with schema versioning.
- **Assistant memory, feedback, preferences**: Owner-scoped adaptive assistant data with expiry and access tracking.

```mermaid
classDiagram
class PublicStrategyModel {
+string public_id
+string owner_key
+string name
+string description
+string strategy_key
+text rules_json
+text assets_json
+text timeframes_json
+text risk_json
+text limitations_json
+text report_json
+string report_sha256
+string source_report_id
+string report_provenance
+integer version
+string visibility
+datetime created_at
+datetime updated_at
}
class SavedStrategyModel {
+string strategy_id
+string name
+string strategy_key
+text description
+text definition_json
+text tags_json
+integer version
+datetime created_at
+datetime updated_at
}
class WorkspaceModel {
+string workspace_id
+string name
+string owner_key
+integer schema_version
+text payload_json
+datetime created_at
+datetime updated_at
}
class AssistantMemoryModel {
+string memory_id
+string owner_key
+string memory_type
+text content
+string source
+float importance
+float confidence
+text tags_json
+integer version
+integer access_count
+datetime created_at
+datetime updated_at
+datetime last_accessed_at
+datetime expires_at
}
```

**Diagram sources**
- [models.py:298-464](file://database/models.py#L298-L464)

**Section sources**
- [models.py:298-464](file://database/models.py#L298-L464)
- [repositories.py:546-895](file://database/repositories.py#L546-L895)
- [repositories.py:961-1126](file://database/repositories.py#L961-L1126)

## Dependency Analysis
The repository layer depends on SQLAlchemy models and uses sessions for transactional operations. The connection layer manages engine lifecycle and SQLite pragmas. Disaster recovery depends on both connection and repository layers for event-based queues and position recovery.

```mermaid
graph LR
Repo["Repository"] --> Models["Models"]
Repo --> Session["SQLAlchemy Session"]
Conn["Connection"] --> Engine["SQLAlchemy Engine"]
Conn --> Pragma["SQLite Pragmas"]
Recovery["Disaster Recovery"] --> Conn
Recovery --> Repo
```

**Diagram sources**
- [repositories.py:42-1126](file://database/repositories.py#L42-L1126)
- [connection.py:18-199](file://database/connection.py#L18-L199)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)

**Section sources**
- [repositories.py:42-1126](file://database/repositories.py#L42-L1126)
- [connection.py:18-199](file://database/connection.py#L18-L199)
- [disaster_recovery.py:45-376](file://core/disaster_recovery.py#L45-L376)

## Performance Considerations
- **Batch upserts**: Symbols and candles use chunked inserts with conflict resolution to reduce round-trips and ensure idempotency.
- **Indexes**: Candles, signals, predictions, paper orders, paper positions, trade history, and assistant memories have targeted indexes for common query patterns.
- **JSON storage**: Many fields store structured data as JSON text; repositories serialize/deserialize safely and validate types where needed.
- **Session reuse**: The connection layer creates a single session maker per process, reducing overhead.
- **SQLite pragmas**: WAL mode, busy timeout, synchronous full, and foreign key enforcement improve concurrency and durability.
- **Query limits**: Most read endpoints apply limits to avoid large result sets.

[No sources needed since this section provides general guidance]

## Data Lifecycle

### Creation
- **Symbols**: Created via bulk upsert deduplicated by `(symbol, market)`.
- **Candles**: Upserted by `(symbol, market, timeframe, open_time)` with OHLCV fields refreshed.
- **Signals**: Created or updated by `signal_id`; JSON fields normalized before persistence.
- **Predictions**: Created or updated by `prediction_id`; outcomes updated separately.
- **Orders**: Created or updated by `order_id`; status transitions tracked.
- **Positions**: Created or updated by `position_id`; reserved notional/margin and risk flags maintained.
- **Trades**: Recorded on completion; position closed atomically.

**Section sources**
- [repositories.py:50-100](file://database/repositories.py#L50-L100)
- [repositories.py:174-212](file://database/repositories.py#L174-L212)
- [repositories.py:148-171](file://database/repositories.py#L148-L171)
- [repositories.py:214-250](file://database/repositories.py#L214-L250)
- [repositories.py:253-302](file://database/repositories.py#L253-L302)
- [repositories.py:304-397](file://database/repositories.py#L304-L397)

### Updates
- **Strategy metrics**: Incremental counters updated within a session.
- **Model registry**: Registered, promoted, or rolled back with strict validation.
- **Public strategies**: Versioned publication with snapshot history.
- **Assistant memories**: Updated with versioning, access tracking, and expiry handling.

**Section sources**
- [repositories.py:400-542](file://database/repositories.py#L400-L542)
- [repositories.py:546-749](file://database/repositories.py#L546-L749)
- [repositories.py:1024-1126](file://database/repositories.py#L1024-L1126)

### Archival and Cleanup
- **Assistant memories**: Expired entries are deleted by an explicit cleanup method.
- **Backups**: Old backups are pruned based on configured retention.
- **System events**: Used for idempotency and queue processing; not directly archived but bounded by retrieval limits.

```mermaid
flowchart TD
Start(["Lifecycle Entry"]) --> Create["Create Entities"]
Create --> Update["Update State"]
Update --> Close["Close Positions and Record Trades"]
Close --> Archive["Archive Reports and Strategies"]
Archive --> Cleanup["Cleanup Expired Memories and Old Backups"]
Cleanup --> End(["Lifecycle Exit"])
```

**Section sources**
- [repositories.py:1096-1107](file://database/repositories.py#L1096-L1107)
- [disaster_recovery.py:252-263](file://core/disaster_recovery.py#L252-L263)

## Schema Versioning and Migration Paths
The connection layer ensures schema compatibility at startup:

- **Initialization**: Creates all tables from SQLAlchemy metadata.
- **Integrity check**: Validates existing SQLite databases before opening.
- **Column migrations**: Adds missing columns to `paper_positions`, `trade_history`, `backtest_reports`, and `public_strategies`.
- **Migration tracking**: Uses a `schema_migrations` table with versions 1, 2, and 3.

```mermaid
flowchart TD
Init(["init_db"]) --> Check["PRAGMA quick_check"]
Check --> CreateTables["Base.metadata.create_all"]
CreateTables --> MigrateColumns["_migrate_paper_trading_columns"]
MigrateColumns --> TrackMigrations["INSERT OR IGNORE schema_migrations"]
TrackMigrations --> Ready(["Database ready"])
```

**Diagram sources**
- [connection.py:59-144](file://database/connection.py#L59-L144)

**Section sources**
- [connection.py:59-144](file://database/connection.py#L59-L144)
- [test_paper_trading_persistence.py:60-112](file://tests/test_paper_trading_persistence.py#L60-L112)

## Backup and Restore Procedures
The disaster recovery module provides robust backup and restore capabilities:

- **Backup creation**: Uses SQLite backup API, optionally compresses, verifies integrity, includes settings metadata, and prunes old backups.
- **Validation**: Checks archive readability, SQLite integrity, manifest hash, size, and optional settings checksum.
- **Restore**: Atomically replaces the live database, checkpoints WAL, backs up the original, restores settings if applicable, and reinitializes the engine.
- **Rollback**: On failure, attempts to restore the original database and settings.

```mermaid
sequenceDiagram
participant App as "Application"
participant BackupMgr as "DatabaseBackupManager"
participant DB as "SQLite Database"
participant FS as "Filesystem"
App->>BackupMgr : create_backup(description)
BackupMgr->>DB : sqlite3.backup()
BackupMgr->>FS : write compressed .db.gz
BackupMgr->>FS : write metadata.json
BackupMgr->>BackupMgr : verify integrity
BackupMgr-->>App : backup path
App->>BackupMgr : restore_backup(backup_path)
BackupMgr->>FS : validate metadata and checksum
BackupMgr->>DB : PRAGMA wal_checkpoint(TRUNCATE)
BackupMgr->>FS : copy original to rollback
BackupMgr->>FS : replace live database
BackupMgr->>DB : init_db()
BackupMgr-->>App : success
```

**Diagram sources**
- [disaster_recovery.py:54-129](file://core/disaster_recovery.py#L54-L129)
- [disaster_recovery.py:139-166](file://core/disaster_recovery.py#L139-L166)
- [disaster_recovery.py:187-250](file://core/disaster_recovery.py#L187-L250)
- [disaster_recovery.py:265-368](file://core/disaster_recovery.py#L265-L368)

**Section sources**
- [disaster_recovery.py:54-376](file://core/disaster_recovery.py#L54-L376)

## Security, Access Control, and Privacy
- **Owner scoping**: Public strategies, saved strategies, workspaces, assistant memories, feedback, and preferences use `owner_key` to isolate user data.
- **Permission checks**: Modifying another user's published strategy raises a permission error; workspace deletion requires ownership.
- **Privacy-preserving publications**: Public strategy tables deliberately store only publication-safe data; sensitive account identity is excluded from shareable analysis.
- **Sensitive data handling**: Runtime settings are backed up with restricted file permissions when possible; assistant memories track access counts and expiration.
- **Auditability**: System events and calculation audit JSON provide traceability for critical operations.

**Section sources**
- [repositories.py:566-571](file://database/repositories.py#L566-L571)
- [repositories.py:880-887](file://database/repositories.py#L880-L887)
- [models.py:345-412](file://database/models.py#L345-L412)
- [models.py:415-464](file://database/models.py#L415-L464)
- [disaster_recovery.py:81-102](file://core/disaster_recovery.py#L81-L102)

## Troubleshooting Guide
Common issues and diagnostics:

- **SQLite integrity failures**: Use `integrity_check()` and `foreign_key_check()` to detect corruption or constraint violations.
- **Migration failures**: Verify `schema_migrations` entries and inspect added columns for `paper_positions` and `trade_history`.
- **Backup validation errors**: Ensure metadata filename, checksum, and size match; decompress `.db.gz` files before inspection.
- **Restore failures**: Check WAL checkpoint behavior, original database rollback, and settings replacement.
- **Position recovery**: Confirm open positions and orders are recovered; verify balances and daily P&L reconstruction.

**Section sources**
- [connection.py:146-164](file://database/connection.py#L146-L164)
- [connection.py:81-144](file://database/connection.py#L81-L144)
- [disaster_recovery.py:139-166](file://core/disaster_recovery.py#L139-L166)
- [disaster_recovery.py:265-368](file://core/disaster_recovery.py#L265-L368)
- [disaster_recovery.py:521-755](file://core/disaster_recovery.py#L521-L755)

## Conclusion
Black Market AI’s database design combines a clear relational schema with pragmatic operational features. The repository pattern centralizes data access, enforces idempotency, and supports complex workflows such as atomic trade closure and model promotion. SQLite pragmas, batched upserts, and targeted indexes provide performance and durability. Disaster recovery utilities ensure safe backups, validated restores, and resilient position recovery. For long-term maintenance, schema migrations, owner-scoped privacy, and auditability should remain central to any future changes.

[No sources needed since this section summarizes without analyzing specific files]