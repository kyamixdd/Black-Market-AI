# Disaster Recovery & Backup

<cite>
**Referenced Files in This Document**   
- [disaster_recovery.py](file://core/disaster_recovery.py)
- [backup.py](file://src_tauri/backend/api/routes/backup.py)
- [BACKUP_GUIDE.md](file://docs/BACKUP_GUIDE.md)
- [test_disaster_recovery_phase21.py](file://tests/test_disaster_recovery_phase21.py)
- [test_backup_api.py](file://tests/test_backup_api.py)
- [config.py](file://config.py)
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
This document describes the disaster recovery and backup system for Black Market AI. It explains how automated backups are created, how integrity is verified, how recovery procedures work, and what operational safeguards protect data during corruption, crashes, or accidental deletions. The system focuses on SQLite database consistency, model checkpoint recovery, runtime settings preservation, idempotent event processing, persistent event queuing, position recovery, graceful shutdown, watchdog monitoring, and automated scheduling.

The implementation is primarily contained in the core disaster recovery module, with a FastAPI route exposing manual backup creation and listing. Operational guidance, storage locations, encryption limitations, and restore drills are documented separately.

## Project Structure
The disaster recovery and backup functionality spans several layers:

- Core logic: backup creation, validation, restoration, retention pruning, event idempotency, queue persistence, position recovery, model checkpoint handling, reconnection management, watchdog monitoring, graceful shutdown, and orchestration.
- API layer: authenticated endpoints to create and list backups.
- Configuration: default backup directory, database URL, and data directories.
- Documentation: user-facing backup and recovery guide.
- Tests: coverage for backup behavior, manifest validation, restore safety, retention, settings sidecar handling, orchestrator lifecycle, and endpoint behavior.

```mermaid
graph TB
User["Operator or Automated Process"] --> API["FastAPI Backup Routes"]
API --> Manager["DatabaseBackupManager"]
Manager --> DB["SQLite Database"]
Manager --> Settings["Runtime Settings Sidecar"]
Manager --> Manifest["Backup Manifest JSON"]
Orchestrator["DisasterRecoveryOrchestrator"] --> Manager
Orchestrator --> EventProcessor["IdempotentEventProcessor"]
Orchestrator --> PositionRecovery["PositionRecoveryManager"]
Orchestrator --> ModelRecovery["ModelCheckpointRecovery"]
Orchestrator --> Watchdog["WatchdogMonitor"]
Orchestrator --> Shutdown["GracefulShutdownManager"]
```

**Diagram sources**
- [backup.py:20-58](file://src_tauri/backend/api/routes/backup.py#L20-L58)
- [disaster_recovery.py:45-129](file://core/disaster_recovery.py#L45-L129)
- [disaster_recovery.py:378-510](file://core/disaster_recovery.py#L378-L510)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)
- [disaster_recovery.py:758-799](file://core/disaster_recovery.py#L758-L799)
- [disaster_recovery.py:1037-1132](file://core/disaster_recovery.py#L1037-L1132)
- [disaster_recovery.py:1139-1280](file://core/disaster_recovery.py#L1139-L1280)

**Section sources**
- [disaster_recovery.py:1-23](file://core/disaster_recovery.py#L1-L23)
- [backup.py:1-15](file://src_tauri/backend/api/routes/backup.py#L1-L15)
- [config.py:89-139](file://config.py#L89-L139)
- [BACKUP_GUIDE.md:1-15](file://docs/BACKUP_GUIDE.md#L1-L15)

## Core Components
The disaster recovery subsystem provides:

- **BackupConfig**: defaults for backup directory, retention count, interval, compression, and post-backup verification.
- **DatabaseBackupManager**: creates consistent SQLite backups using the SQLite backup API, validates integrity, writes manifests with SHA-256 checksums, includes runtime settings sidecars, prunes old backups, and performs atomic restores with rollback support.
- **IdempotentEventProcessor**: prevents duplicate processing of critical events using an in-memory cache and database lookup.
- **PersistentEventQueue**: persists critical events in the database so they survive restarts and can be processed by priority.
- **PositionRecoveryManager**: reconstructs paper trading positions, orders, balances, daily P&L, and equity baselines from durable records.
- **ModelCheckpointRecovery**: lists, verifies, and loads ML model checkpoints.
- **WebSocketReconnectionManager**, **RESTResynchronizationManager**, **TelegramRetryManager**: resilience helpers for network and notification failures.
- **WatchdogMonitor**: detects stalls and triggers callbacks.
- **GracefulShutdownManager**: executes shutdown handlers in priority order.
- **DisasterRecoveryOrchestrator**: wires components together, starts periodic backups, handles stall detection, and coordinates shutdown.

Key responsibilities:
- Automated backup scheduling through the orchestrator’s background task.
- Integrity verification via SQLite `PRAGMA integrity_check` and SHA-256 manifest validation.
- Safe restore with temporary files, WAL checkpointing, atomic replacement, and rollback.
- Retention policy based on file modification time.
- Runtime settings preservation and secure permissions where supported.

**Section sources**
- [disaster_recovery.py:26-34](file://core/disaster_recovery.py#L26-L34)
- [disaster_recovery.py:45-129](file://core/disaster_recovery.py#L45-L129)
- [disaster_recovery.py:139-166](file://core/disaster_recovery.py#L139-L166)
- [disaster_recovery.py:252-263](file://core/disaster_recovery.py#L252-L263)
- [disaster_recovery.py:265-376](file://core/disaster_recovery.py#L265-L376)
- [disaster_recovery.py:378-510](file://core/disaster_recovery.py#L378-L510)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)
- [disaster_recovery.py:758-799](file://core/disaster_recovery.py#L758-L799)
- [disaster_recovery.py:1139-1280](file://core/disaster_recovery.py#L1139-L1280)

## Architecture Overview
The backup workflow has two primary paths:

1. **Automated backup**: The orchestrator starts a background loop that sleeps for the configured interval and then creates a verified backup. On graceful shutdown, a final backup is also created.
2. **Manual backup**: An authenticated FastAPI endpoint calls the same manager, returning filename and metadata without exposing arbitrary filesystem paths.

```mermaid
sequenceDiagram
participant Operator as "Operator"
participant API as "FastAPI /backup/create"
participant Manager as "DatabaseBackupManager"
participant DB as "SQLite Database"
participant FS as "Backup Directory"
Operator->>API : POST /api/backup/create
API->>Manager : create_backup(description)
Manager->>DB : SQLite online backup
Manager->>FS : Write compressed backup
Manager->>FS : Write manifest JSON
Manager->>FS : Write settings sidecar
Manager-->>API : Path + metadata
API-->>Operator : {status, filename, metadata}
```

**Diagram sources**
- [backup.py:20-37](file://src_tauri/backend/api/routes/backup.py#L20-L37)
- [disaster_recovery.py:54-129](file://core/disaster_recovery.py#L54-L129)

```mermaid
sequenceDiagram
participant Orchestrator as "DisasterRecoveryOrchestrator"
participant Loop as "_auto_backup_loop"
participant Manager as "DatabaseBackupManager"
Orchestrator->>Loop : start background task
Loop->>Loop : sleep(interval_hours * 3600)
Loop->>Manager : create_backup("auto")
Manager-->>Loop : success or logged error
```

**Diagram sources**
- [disaster_recovery.py:1224-1273](file://core/disaster_recovery.py#L1224-L1273)

## Detailed Component Analysis

### Backup Creation and Validation
Backup creation performs these steps:
- Sanitizes description and derives a safe database name.
- Generates a timestamped backup filename.
- Uses SQLite’s online backup API to copy the live database into a temporary file when compression is enabled, then compresses it.
- Verifies integrity by opening the backup and running `PRAGMA integrity_check`.
- Includes runtime settings if present, writing a `.settings.json` sidecar with restrictive permissions where supported.
- Writes a manifest JSON containing format version, creation time, description, database name, compression flag, backup filename, size, SHA-256 checksum, integrity result, and settings metadata.
- Prunes old backups beyond `max_backups`.

Validation checks archive readability, SQLite integrity, manifest filename match, checksum match, size match, and optional settings sidecar presence and checksum.

```mermaid
flowchart TD
Start(["Create Backup"]) --> Sanitize["Sanitize description<br/>and derive database name"]
Sanitize --> BuildPath["Build timestamped backup path"]
BuildPath --> BackupDB["Use SQLite backup API"]
BackupDB --> Compress{"Compress?"}
Compress --> |Yes| Gzip["Write .db.gz"]
Compress --> |No| Plain["Write .db"]
Gzip --> Verify["Run PRAGMA integrity_check"]
Plain --> Verify
Verify --> Settings{"Runtime settings exist?"}
Settings --> |Yes| WriteSettings["Write .settings.json sidecar"]
Settings --> |No| SkipSettings["Skip settings sidecar"]
WriteSettings --> Manifest["Write manifest JSON"]
SkipSettings --> Manifest
Manifest --> Prune["Prune old backups"]
Prune --> End(["Return backup path"])
```

**Diagram sources**
- [disaster_recovery.py:54-129](file://core/disaster_recovery.py#L54-L129)
- [disaster_recovery.py:187-250](file://core/disaster_recovery.py#L187-L250)

**Section sources**
- [disaster_recovery.py:54-129](file://core/disaster_recovery.py#L54-L129)
- [disaster_recovery.py:139-166](file://core/disaster_recovery.py#L139-L166)
- [disaster_recovery.py:187-250](file://core/disaster_recovery.py#L187-L250)
- [test_disaster_recovery_phase21.py:67-121](file://tests/test_disaster_recovery_phase21.py#L67-L121)

### Restore Procedure and Rollback Safety
Restore performs these operations:
- Validates the selected backup before any changes.
- Copies the backup to a temporary file and runs another integrity check.
- Optionally stages runtime settings restoration alongside the database.
- For live target restoration, checkpoints WAL, closes the database engine, backs up the current database as a rollback file, removes WAL/SHM sidecars, atomically replaces the target, and reinitializes the database.
- If any step fails, attempts to replace the target with the rollback file and restore original settings if needed.
- Cleans up temporary files in all paths.

```mermaid
flowchart TD
Start(["Restore Backup"]) --> Validate["Validate backup and metadata"]
Validate --> CopyTmp["Copy to temporary database file"]
CopyTmp --> IntegrityCheck["Run PRAGMA integrity_check"]
IntegrityCheck --> CheckOK{"Integrity OK?"}
CheckOK --> |No| Fail["Return False without changing target"]
CheckOK --> |Yes| StageSettings["Stage runtime settings sidecar"]
StageSettings --> LiveTarget{"Restoring to live target?"}
LiveTarget --> |Yes| CheckpointWAL["Checkpoint WAL and close engine"]
CheckpointWAL --> BackupCurrent["Copy current database as rollback"]
BackupCurrent --> Replace["Atomic replace target"]
Replace --> Reinit["Reinitialize database"]
Reinit --> ReplaceSettings["Replace staged settings"]
ReplaceSettings --> Cleanup["Cleanup temp and rollback files"]
LiveTarget --> |No| Cleanup
Cleanup --> Success(["Return True"])
Fail --> End(["Exit"])
```

**Diagram sources**
- [disaster_recovery.py:265-376](file://core/disaster_recovery.py#L265-L376)

**Section sources**
- [disaster_recovery.py:265-376](file://core/disaster_recovery.py#L265-L376)
- [BACKUP_GUIDE.md:45-62](file://docs/BACKUP_GUIDE.md#L45-L62)
- [test_disaster_recovery_phase21.py:123-144](file://tests/test_disaster_recovery_phase21.py#L123-L144)
- [test_disaster_recovery_phase21.py:176-212](file://tests/test_disaster_recovery_phase21.py#L176-L212)

### Automated Scheduling and Retention Policy
Scheduling:
- The orchestrator starts `_auto_backup_loop`, which sleeps for `backup_interval_hours * 3600` seconds and then creates an automatic backup.
- Default interval is six hours; this can be changed through `BackupConfig`.

Retention:
- `_prune_old_backups` sorts backup files by modification time and deletes older ones beyond `max_backups`.
- Default retention is 30 backups.
- When pruning, corresponding manifest and settings sidecar files are removed.

```mermaid
flowchart TD
Start(["Start Orchestrator"]) --> CreateTask["Create auto backup task"]
CreateTask --> Sleep["Sleep for interval"]
Sleep --> Running{"Still running?"}
Running --> |Yes| CreateBackup["Create automatic backup"]
CreateBackup --> LogError{"Backup failed?"}
LogError --> |Yes| Log["Log error"]
LogError --> |No| Sleep
Running --> |No| Stop["Stop task"]
```

**Diagram sources**
- [disaster_recovery.py:1224-1273](file://core/disaster_recovery.py#L1224-L1273)
- [disaster_recovery.py:252-263](file://core/disaster_recovery.py#L252-L263)

**Section sources**
- [disaster_recovery.py:252-263](file://core/disaster_recovery.py#L252-L263)
- [disaster_recovery.py:1224-1273](file://core/disaster_recovery.py#L1224-L1273)
- [test_disaster_recovery_phase21.py:104-111](file://tests/test_disaster_recovery_phase21.py#L104-L111)
- [test_disaster_recovery_phase21.py:138-144](file://tests/test_disaster_recovery_phase21.py#L138-L144)

### Integrity Verification Processes
Verification includes:
- SQLite integrity check via `PRAGMA integrity_check`.
- SHA-256 checksum computation for backup archives.
- Manifest validation comparing filename, checksum, and size.
- Optional runtime settings sidecar validation including checksum and size.
- Decompression and temporary-file handling for compressed backups during verification and restore.

Operational guidance recommends running `PRAGMA integrity_check` against a copy of the backup and treating structural integrity as necessary but not sufficient for application-level record completeness.

**Section sources**
- [disaster_recovery.py:131-166](file://core/disaster_recovery.py#L131-L166)
- [disaster_recovery.py:216-250](file://core/disaster_recovery.py#L216-L250)
- [BACKUP_GUIDE.md:33-43](file://docs/BACKUP_GUIDE.md#L33-L43)
- [test_disaster_recovery_phase21.py:114-121](file://tests/test_disaster_recovery_phase21.py#L114-L121)

### Data Protection and Security
- SQLite databases and backup archives are not encrypted by the application.
- OS-level disk encryption and restrictive filesystem permissions are recommended.
- Runtime settings sidecars are written with mode `0o600` where supported.
- Environment secrets from `.env` are not included in backups.
- Backup listing returns filenames and metadata without exposing arbitrary filesystem paths.

**Section sources**
- [BACKUP_GUIDE.md:15-15](file://docs/BACKUP_GUIDE.md#L15-L15)
- [BACKUP_GUIDE.md:102-105](file://docs/BACKUP_GUIDE.md#L102-L105)
- [disaster_recovery.py:81-102](file://core/disaster_recovery.py#L81-L102)
- [backup.py:39-58](file://src_tauri/backend/api/routes/backup.py#L39-L58)

### Recovery Procedures for Failure Scenarios

#### Data Corruption
- Preserve the database and sidecar files before attempting repair.
- Retain logs and the last known-good backup.
- Perform recovery against a copy.
- Avoid destructive SQL operations unless the original data is preserved and the procedure is understood.
- Use the application’s validated restore path rather than ad-hoc fixes.

**Section sources**
- [BACKUP_GUIDE.md:57-62](file://docs/BACKUP_GUIDE.md#L57-L62)
- [disaster_recovery.py:265-376](file://core/disaster_recovery.py#L265-L376)

#### System Crashes
- On startup, the orchestrator recovers paper trading positions and rebuilds balances and daily P&L from durable records.
- Watchdog monitors heartbeats and can trigger persistence and reconnection callbacks on stall detection.
- Graceful shutdown ensures final state persistence and a final backup.

**Section sources**
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)
- [disaster_recovery.py:1037-1132](file://core/disaster_recovery.py#L1037-L1132)
- [disaster_recovery.py:1139-1280](file://core/disaster_recovery.py#L1139-L1280)

#### Accidental Deletions
- Use the latest valid backup from the managed backup directory.
- Validate the backup before restoring.
- Restore using the application’s restore method or a trusted maintenance script.
- Keep the pre-restore database until application-level validation succeeds.

**Section sources**
- [BACKUP_GUIDE.md:45-55](file://docs/BACKUP_GUIDE.md#L45-L55)
- [BACKUP_GUIDE.md:90-99](file://docs/BACKUP_GUIDE.md#L90-L99)
- [test_disaster_recovery_phase21.py:123-136](file://tests/test_disaster_recovery_phase21.py#L123-L136)

### Backup Management API
The FastAPI backup router exposes:
- `POST /api/backup/create`: Creates a consistent, integrity-checked backup and returns status, filename, and metadata.
- `GET /api/backup/list`: Lists managed backups sorted by modification time, excluding manifest and temporary files.

Authentication and authorization are enforced at the API layer; the tests verify that the endpoint uses the application database instance and returns expected metadata.

**Section sources**
- [backup.py:17-37](file://src_tauri/backend/api/routes/backup.py#L17-L37)
- [backup.py:39-58](file://src_tauri/backend/api/routes/backup.py#L39-L58)
- [test_backup_api.py:10-48](file://tests/test_backup_api.py#L10-L48)

### Testing Procedures for Backup Validity and Recovery Success
Tests cover:
- Backup creation and compression.
- Integrity verification after backup.
- Retention pruning.
- Manifest checksum and size validation.
- Corrupt backup rejection without modifying the target.
- Missing backup restore safety.
- Runtime settings inclusion and restoration.
- Settings sidecar checksum corruption rejection.
- Full restore flow and data verification.
- Orchestrator start/stop and position recovery integration.
- Manual backup endpoint behavior.

Recommended drill:
- Create a manual backup.
- Stop the application and backend.
- Preserve the current database and sidecar files.
- Restore using the application’s manager or a trusted local maintenance script.
- Start the app and verify readiness, balances, positions, orders, trade history, risk settings, runtime settings, saved strategies, backtest reports, and workspace snapshots.
- Keep the original database until validation completes.

**Section sources**
- [test_disaster_recovery_phase21.py:67-212](file://tests/test_disaster_recovery_phase21.py#L67-L212)
- [test_disaster_recovery_phase21.py:584-666](file://tests/test_disaster_recovery_phase21.py#L584-L666)
- [test_backup_api.py:10-48](file://tests/test_backup_api.py#L10-L48)
- [BACKUP_GUIDE.md:90-99](file://docs/BACKUP_GUIDE.md#L90-L99)

## Dependency Analysis
The disaster recovery system depends on:
- Configuration for backup directory and database URL.
- Database connection and repositories for schema migrations, event persistence, and position/order/trade records.
- Paper trading simulator for position and balance reconstruction.
- Exchange clients, symbol registry, candle manager, WebSocket manager, and Telegram client for resilience and reconnection workflows.
- FastAPI request context for manual backup creation.

```mermaid
graph LR
Config["config.py"] --> DR["core/disaster_recovery.py"]
DBConn["database/connection.py"] --> DR
Repos["database/repositories.py"] --> DR
Simulator["paper_trading/simulator.py"] --> DR
Exchange["exchange/*"] --> DR
WS["exchange/websocket_manager.py"] --> DR
Telegram["notifications/telegram_client.py"] --> DR
API["src_tauri/backend/api/routes/backup.py"] --> DR
```

**Diagram sources**
- [config.py:89-139](file://config.py#L89-L139)
- [disaster_recovery.py:20-21](file://core/disaster_recovery.py#L20-L21)
- [disaster_recovery.py:378-510](file://core/disaster_recovery.py#L378-L510)
- [disaster_recovery.py:513-755](file://core/disaster_recovery.py#L513-L755)
- [disaster_recovery.py:881-951](file://core/disaster_recovery.py#L881-L951)
- [disaster_recovery.py:954-1035](file://core/disaster_recovery.py#L954-L1035)
- [backup.py:11-12](file://src_tauri/backend/api/routes/backup.py#L11-L12)

**Section sources**
- [config.py:89-139](file://config.py#L89-L139)
- [disaster_recovery.py:378-510](file://core/disaster_recovery.py#L378-L510)
- [disaster_recovery.py:881-951](file://core/disaster_recovery.py#L881-L951)
- [disaster_recovery.py:954-1035](file://core/disaster_recovery.py#L954-L1035)
- [backup.py:11-12](file://src_tauri/backend/api/routes/backup.py#L11-L12)

## Performance Considerations
- Compression reduces backup size but adds CPU overhead during creation and verification.
- SQLite online backup avoids locking the database for long periods but still requires a consistent snapshot.
- Periodic backups use asynchronous sleep intervals to avoid blocking the main event loop.
- Retention pruning operates on file metadata and should remain lightweight.
- Restore performs additional integrity checks and may temporarily hold copies of the database and settings; ensure sufficient disk space and I/O capacity.
- Watchdog and reconnection managers add background tasks; tune intervals and timeouts according to deployment characteristics.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- **Backup verification fails**: The backup may be corrupted or incomplete. Inspect logs, validate the manifest, and compare SHA-256 checksums. Do not rely on a single structural integrity check for business data correctness.
- **Restore rejected**: The backup may fail SQLite integrity checks, have mismatched manifest metadata, or missing settings sidecar. Validate the backup independently before restoring.
- **Live restore fails**: The system attempts rollback to the previous database and original settings. Check logs for WAL checkpoint errors, permission issues, or inability to reopen the database.
- **Automatic backup not running**: Confirm the orchestrator started successfully and the background task is active. Check logs for auto backup failures.
- **Stall detected**: The watchdog triggers persistence and reconnection callbacks. Investigate heartbeats, resource contention, and external service connectivity.
- **Settings sidecar checksum mismatch**: The settings file was altered after backup creation. Restore from a known-good backup or recreate settings carefully.

Operational checklist:
- Confirm active database path and backup directory.
- Confirm latest automatic backup exists.
- Validate backup integrity on a copy.
- Include required models, registry, settings, and logs.
- Store an encrypted or access-controlled secondary copy.
- Perform periodic restore drills using disposable data.
- Confirm restored paper-trading records are consistent and not duplicated.

**Section sources**
- [BACKUP_GUIDE.md:33-62](file://docs/BACKUP_GUIDE.md#L33-L62)
- [BACKUP_GUIDE.md:68-77](file://docs/BACKUP_GUIDE.md#L68-L77)
- [disaster_recovery.py:265-376](file://core/disaster_recovery.py#L265-L376)
- [disaster_recovery.py:1037-1132](file://core/disaster_recovery.py#L1037-L1132)

## Conclusion
The disaster recovery and backup system provides a robust foundation for protecting Black Market AI’s trading data and application state. It combines SQLite-consistent backups, comprehensive integrity verification, safe atomic restores with rollback, automated scheduling, retention policies, runtime settings preservation, idempotent event processing, persistent queues, position recovery, model checkpoint handling, watchdog monitoring, and graceful shutdown. Operators should follow the documented restore procedures, validate backups before use, apply OS-level encryption and access controls, and regularly test recovery drills to ensure business continuity.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Configuration Defaults
- Default backup directory: derived from application data configuration.
- Default database URL: SQLite path under application data directory.
- Default backup retention: 30 backups.
- Default backup interval: 6 hours.
- Compression: enabled by default.
- Post-backup verification: enabled by default.

**Section sources**
- [config.py:89-139](file://config.py#L89-L139)
- [disaster_recovery.py:26-34](file://core/disaster_recovery.py#L26-L34)
- [test_disaster_recovery_phase21.py:37-44](file://tests/test_disaster_recovery_phase21.py#L37-L44)