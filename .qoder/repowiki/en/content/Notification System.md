# Notification System

<cite>
**Referenced Files in This Document**   
- [telegram_client.py](file://notifications/telegram_client.py)
- [orchestrator.py](file://core/orchestrator.py)
- [config.py](file://config.py)
- [TELEGRAM_SETUP.md](file://docs/TELEGRAM_SETUP.md)
- [test_phase7_dashboard_telegram.py](file://tests/test_phase7_dashboard_telegram.py)
- [evolution_service.py](file://learning/evolution_service.py)
</cite>

## Update Summary
**Changes Made**   
- Enhanced Telegram client with improved delivery awareness and connection state tracking
- Added robust message deduplication system with configurable time-to-live (TTL)
- Integrated evolution status tracking via `/evolution` command for strategy evolution monitoring
- Improved error handling and connection state management throughout the notification pipeline
- Enhanced command interface with comprehensive evolution status reporting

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
This document explains the notification system that delivers alerts and updates through Telegram. It covers the enhanced Telegram client implementation with improved delivery awareness, advanced deduplication mechanisms, and comprehensive evolution status tracking capabilities. The system provides bot setup guidance, message formatting options, channel/group management, event-driven notification triggers for trading events, system alerts, operational notifications, and integration with the strategy evolution engine.

The system is intentionally paper-trading focused: all autonomous execution is simulation-only, and Telegram commands cannot enable real-money trading.

## Project Structure
The notification feature lives primarily under `notifications/`, with integration points in the core orchestrator, learning services, and environment configuration.

```mermaid
graph TB
subgraph "Backend"
Orchestrator["Orchestrator<br/>Event handlers + Command processing"]
Config["Configuration<br/>Environment variables"]
EvolutionService["Strategy Evolution Service<br/>Status tracking"]
end
subgraph "Notifications"
TelegramClient["Enhanced TelegramClient<br/>Delivery awareness + Deduplication + Templates"]
end
subgraph "External"
TelegramAPI["Telegram Bot API"]
end
Orchestrator --> TelegramClient
TelegramClient --> TelegramAPI
Orchestrator --> Config
TelegramClient --> Config
Orchestrator --> EvolutionService
```

**Diagram sources**
- [orchestrator.py:48-95](file://core/orchestrator.py#L48-L95)
- [telegram_client.py:15-28](file://notifications/telegram_client.py#L15-L28)
- [config.py:83-86](file://config.py#L83-L86)
- [evolution_service.py:392-402](file://learning/evolution_service.py#L392-L402)

**Section sources**
- [telegram_client.py:1-28](file://notifications/telegram_client.py#L1-L28)
- [orchestrator.py:48-95](file://core/orchestrator.py#L48-L95)
- [config.py:83-86](file://config.py#L83-L86)

## Core Components
- **Enhanced TelegramClient**: Provides improved delivery awareness, robust connection state tracking, advanced message deduplication with configurable TTL, command polling with offset management, and comprehensive message formatting.
- **Orchestrator**: Subscribes to internal events, routes them to Telegram via bounded queues, handles command processing including evolution status queries, and applies runtime preference filters.
- **Strategy Evolution Service**: Tracks experiment lifecycle, parameter changes, and provides status summaries accessible via Telegram commands.
- **Configuration**: Provides environment-driven flags and secrets for enabling Telegram and supplying credentials.

Key responsibilities:
- **TelegramClient** handles token validation, chat authorization, HTML message formatting, intelligent duplicate suppression with 5-minute TTL, connection state tracking, and error recovery without leaking secrets.
- **Orchestrator** maps business events to notification methods, processes Telegram commands including evolution status queries, and applies runtime preference filters.
- **Configuration** centralizes environment variables such as `TELEGRAM_ENABLED`, `TELEGRAM_BOT_TOKEN`, and `TELEGRAM_CHAT_ID`.

**Section sources**
- [telegram_client.py:15-58](file://notifications/telegram_client.py#L15-L58)
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)
- [config.py:83-86](file://config.py#L83-L86)

## Architecture Overview
The enhanced notification flow features improved delivery awareness and deduplication:

```mermaid
sequenceDiagram
participant Engine as "Trading / Risk / Learning Engine"
participant Bus as "EventBus"
participant Orchestrator as "Orchestrator"
participant Queue as "Telegram Queue"
participant Worker as "Telegram Worker Task"
participant Client as "Enhanced TelegramClient"
participant API as "Telegram Bot API"
Engine->>Bus : Emit event (signal, position, risk, model, health)
Bus-->>Orchestrator : Event handler invoked
Orchestrator->>Queue : Enqueue notification factory
Queue-->>Worker : Dequeue factory
Worker->>Client : Call specific send_* method
Client->>Client : Check deduplication (5min TTL)
Client->>Client : Verify connection state
Client->>API : Send formatted message
API-->>Client : Delivery result
Client->>Client : Update connection state
Client-->>Worker : Boolean result
Worker-->>Queue : Mark task done
```

**Diagram sources**
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)
- [orchestrator.py:742-776](file://core/orchestrator.py#L742-L776)
- [telegram_client.py:113-151](file://notifications/telegram_client.py#L113-L151)

## Detailed Component Analysis

### Enhanced TelegramClient
The enhanced Telegram client provides:
- **Improved Delivery Awareness**: Connection state tracking with automatic recovery and error state management.
- **Advanced Deduplication**: Hash-based message deduplication with configurable 5-minute TTL window.
- **Robust Command Polling**: Offset-based update processing to prevent duplicate command handling.
- **Rich Message Formatting**: Comprehensive HTML-formatted messages for different notification types.
- **Connection State Management**: Automatic connection testing, error tracking, and recovery mechanisms.

Important behaviors:
- `_ensure_bot` lazily creates the bot instance with connection testing and state tracking.
- `poll_commands` uses offset-based processing to avoid duplicate command handling and validates chat authorization.
- `send_message` implements sophisticated deduplication with MD5 hashing and TTL-based cleanup, plus connection state verification.
- Dedicated methods format trading signals, positions, P&L, risk warnings, learning reports, system errors, connection status, early warnings, daily summaries, autonomous decisions, and evolution status.

```mermaid
classDiagram
class TelegramClient {
+string token
+string chat_id
-Bot _bot
-bool _enabled
-dict _sent_hashes
-float _dedup_ttl_seconds
-bool _connected
-string _last_connection_error
-int _update_offset
+__init__(token, chat_id)
+_ensure_bot() bool
+status() dict
+test_connection() dict
+poll_commands(handler) void
+_make_hash(text) string
+_is_duplicate(text) bool
+send_message(text, parse_mode, force) bool
+send_autonomous_decision(decision) bool
+send_strong_setup(signal) bool
+send_signal_update(signal, update_type) bool
+send_position_opened(position) bool
+send_position_closed(trade) bool
+send_daily_risk_warning(daily_pnl, balance, threshold_pct) bool
+send_learning_report(report) bool
+send_system_error(error, source) bool
+send_connection_status(component, status, details) bool
+send_early_warning(message, symbol, market) bool
+send_daily_summary(stats) bool
+_format_duration(opened, closed) string
}
```

**Diagram sources**
- [telegram_client.py:15-379](file://notifications/telegram_client.py#L15-L379)

**Section sources**
- [telegram_client.py:30-48](file://notifications/telegram_client.py#L30-L48)
- [telegram_client.py:60-76](file://notifications/telegram_client.py#L60-L76)
- [telegram_client.py:78-111](file://notifications/telegram_client.py#L78-L111)
- [telegram_client.py:113-151](file://notifications/telegram_client.py#L113-L151)
- [telegram_client.py:153-379](file://notifications/telegram_client.py#L153-L379)

### Orchestrator Integration
The orchestrator subscribes to events and routes them to Telegram via a bounded queue and worker task, with enhanced command processing including evolution status tracking.

Event-to-notification mapping:
- Signal validated/rejected/expired → decision or signal update notifications.
- Position opened/closed → execution notifications.
- Risk alerts (daily loss, margin risk, liquidation) → risk warning or early warning notifications.
- Model trained/promoted/rolled back → learning report and model lifecycle notifications.
- System health changes → connection status notifications.

Runtime preferences:
- Category-based toggles control whether decisions, executions, risk, and learning notifications are sent.
- Preferences are read from runtime settings using a consistent naming pattern.

Queueing and worker:
- Notifications are enqueued asynchronously.
- A dedicated worker task consumes the queue and calls the appropriate TelegramClient method.
- If the queue is full, the oldest item is dropped and a warning is logged.

Enhanced command handling:
- The orchestrator exposes commands like `/help`, `/pause`, `/resume`, `/status`, `/positions`, `/balance`, `/performance`, `/learning`, and `/evolution`.
- Commands modify runtime settings or return live engine information including evolution status.

```mermaid
flowchart TD
Start(["Event Received"]) --> CheckEnabled{"Telegram enabled?"}
CheckEnabled --> |No| Skip["Skip notification"]
CheckEnabled --> |Yes| CheckPref{"Category allowed?"}
CheckPref --> |No| Skip
CheckPref --> |Yes| Enqueue["Enqueue notification factory"]
Enqueue --> Worker["Telegram worker task"]
Worker --> Send["TelegramClient.send_*"]
Send --> DedupCheck{"Deduplication check"}
DedupCheck --> |Duplicate| Suppress["Suppress message"]
DedupCheck --> |Unique| ConnectCheck{"Connection OK?"}
ConnectCheck --> |No| Retry["Update connection state"]
ConnectCheck --> |Yes| Deliver["Deliver to Telegram"]
Deliver --> Result{"Delivery success?"}
Result --> |Yes| Done(["Done"])
Result --> |No| LogError["Log error and update connection state"]
LogError --> Done
```

**Diagram sources**
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)
- [orchestrator.py:739-776](file://core/orchestrator.py#L739-L776)
- [orchestrator.py:1057-1082](file://core/orchestrator.py#L1057-L1082)
- [orchestrator.py:1175-1188](file://core/orchestrator.py#L1175-L1188)

**Section sources**
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)
- [orchestrator.py:608-657](file://core/orchestrator.py#L608-L657)
- [orchestrator.py:848-851](file://core/orchestrator.py#L848-L851)
- [orchestrator.py:997-1022](file://core/orchestrator.py#L997-L1022)
- [orchestrator.py:1057-1082](file://core/orchestrator.py#L1057-L1082)
- [orchestrator.py:1084-1153](file://core/orchestrator.py#L1084-L1153)
- [orchestrator.py:1175-1188](file://core/orchestrator.py#L1175-L1188)

### Configuration and Setup
Environment variables:
- `TELEGRAM_ENABLED`: Enables or disables Telegram integration.
- `TELEGRAM_BOT_TOKEN`: Private bot token.
- `TELEGRAM_CHAT_ID`: Authorized numeric chat ID.

Setup steps:
1. Create a bot with BotFather and copy its token.
2. Start a private chat with the bot and obtain your chat ID.
3. Add the environment variables to the backend's private environment.
4. Restart the application so it reloads private environment settings.
5. Use the UI to enable Telegram and choose notification categories.
6. Confirm readiness by checking the Telegram status in the Autonomous dashboard.

Security notes:
- Tokens and chat IDs remain in the backend environment and are not returned by the API.
- Only the configured chat ID can trigger commands.
- Error logs avoid printing secret tokens.

**Section sources**
- [config.py:83-86](file://config.py#L83-L86)
- [TELEGRAM_SETUP.md:1-22](file://docs/TELEGRAM_SETUP.md#L1-L22)
- [telegram_client.py:30-48](file://notifications/telegram_client.py#L30-L48)
- [telegram_client.py:78-111](file://notifications/telegram_client.py#L78-L111)

### Message Templates and Customization
Notification types and their purpose:
- Strong setup alert: Strategy-generated opportunity with entry, stop loss, targets, confidence, regime, strategy, timeframe, and mode.
- Signal update: Validated, rejected, expired, or executed signal status.
- Position opened: Entry, amount, stop loss, take profit, fees, leverage, and position ID.
- Position closed: Entry, exit, amount, P&L, fee, duration, and identifier.
- Daily risk warning: Daily P&L, limit, balance, and action guidance.
- Learning report: Training status, samples, validation metrics, promotion, and labeling counts.
- System error: Source, truncated error text, and UTC timestamp; always forced.
- Connection status: Component name, status, and optional details.
- Early warning: Generic operational or market warning with optional symbol/market context.
- Daily summary: Balances, realized/unrealized P&L, performance metrics, and trade count.
- Autonomous decision: Decision status, asset, strategy, direction, and reason.

Customization options:
- Runtime settings include category-level toggles for decisions, executions, risk, and learning notifications.
- Messages use HTML formatting and emojis for readability.
- Advanced deduplication prevents repeated identical messages within a configurable 5-minute TTL window.

Recipient management:
- All messages are sent to the configured chat ID.
- Commands are accepted only from the authorized chat.

**Section sources**
- [telegram_client.py:153-379](file://notifications/telegram_client.py#L153-L379)
- [orchestrator.py:739-740](file://core/orchestrator.py#L739-L740)
- [orchestrator.py:742-776](file://core/orchestrator.py#L742-L776)

### Event-Based Notification Triggers
Trigger categories:
- Trading events:
  - Signal proposed → evaluated by decision engine.
  - Signal validated → autonomous decision path and possible position opening.
  - Signal rejected/expired → decision or signal update notifications.
  - Position opened/closed → execution notifications.
- Risk events:
  - Daily loss, margin risk, liquidation → risk warning or early warning notifications.
- Learning events:
  - Model trained/promoted/rolled back → learning report and lifecycle notifications.
- System events:
  - Health monitor component status → connection status notifications.

Preference filtering ensures only enabled categories generate notifications.

**Section sources**
- [orchestrator.py:438-462](file://core/orchestrator.py#L438-L462)
- [orchestrator.py:608-657](file://core/orchestrator.py#L608-L657)
- [orchestrator.py:848-851](file://core/orchestrator.py#L848-L851)
- [orchestrator.py:997-1022](file://core/orchestrator.py#L997-L1022)
- [orchestrator.py:1057-1082](file://core/orchestrator.py#L1057-L1082)
- [orchestrator.py:1175-1188](file://core/orchestrator.py#L1175-L1188)

### Enhanced Command Interface
Supported commands:
- `/help`: Lists available commands and confirms paper-only mode.
- `/pause`: Disables new autonomous entries while keeping monitoring active.
- `/resume`: Re-enables entries after readiness checks.
- `/status`: Returns backend running state, mode, entry state, and readiness reasons.
- `/positions`: Lists open paper positions.
- `/balance`: Shows spot/futures balances and total equity.
- `/performance`: Summarizes closed trades, realized P&L, and win rate.
- `/learning`: Reports learning state, cycle status, bootstrap samples, online updates, and last validation.
- `/evolution`: Reports strategy evolution state, current experiment, live parameters, and experiment lifecycle metrics (generated, promoted, rejected, rolled back).

Authorization:
- Commands are processed only when received from the configured chat ID.

**Section sources**
- [telegram_client.py:78-111](file://notifications/telegram_client.py#L78-L111)
- [orchestrator.py:1084-1153](file://core/orchestrator.py#L1084-L1153)

### Security Considerations
- Token privacy: Error logging avoids including the bot token; only exception type names are recorded.
- Chat authorization: Command polling validates the effective chat ID against the configured value.
- Environment isolation: Credentials are loaded from environment variables and never exposed via API responses.
- Paper-only enforcement: All autonomous execution is simulation-only; Telegram commands cannot enable real trading.

**Section sources**
- [telegram_client.py:30-48](file://notifications/telegram_client.py#L30-L48)
- [telegram_client.py:78-111](file://notifications/telegram_client.py#L78-L111)
- [TELEGRAM_SETUP.md:1-22](file://docs/TELEGRAM_SETUP.md#L1-L22)

### Rate Limiting and API Restrictions
- The client uses the official Telegram Bot API through the Python Telegram library.
- The client does not implement custom per-message rate limiting; it relies on the underlying HTTP client behavior and retries gracefully on failures.
- Advanced deduplication reduces redundant messages but does not replace API rate limits.
- Operational best practice: avoid sending high-frequency identical messages and rely on the built-in 5-minute deduplication window.

[No sources needed since this section provides general guidance]

## Dependency Analysis
The notification system depends on:
- Configuration module for environment variables.
- Orchestrator for event subscription and notification routing.
- Strategy evolution service for evolution status tracking.
- Telegram library for API access.
- Tests for verifying behavior and command filtering.

```mermaid
graph LR
Config["config.py"] --> TelegramClient["notifications/telegram_client.py"]
Orchestrator["core/orchestrator.py"] --> TelegramClient
Orchestrator --> Config
EvolutionService["learning/evolution_service.py"] --> Orchestrator
Tests["tests/test_phase7_dashboard_telegram.py"] --> TelegramClient
```

**Diagram sources**
- [config.py:83-86](file://config.py#L83-L86)
- [telegram_client.py:10-28](file://notifications/telegram_client.py#L10-L28)
- [orchestrator.py:48-95](file://core/orchestrator.py#L48-L95)
- [evolution_service.py:392-402](file://learning/evolution_service.py#L392-L402)
- [test_phase7_dashboard_telegram.py:77-99](file://tests/test_phase7_dashboard_telegram.py#L77-L99)

**Section sources**
- [config.py:83-86](file://config.py#L83-L86)
- [telegram_client.py:10-28](file://notifications/telegram_client.py#L10-L28)
- [orchestrator.py:48-95](file://core/orchestrator.py#L48-L95)
- [evolution_service.py:392-402](file://learning/evolution_service.py#L392-L402)
- [test_phase7_dashboard_telegram.py:77-99](file://tests/test_phase7_dashboard_telegram.py#L77-L99)

## Performance Considerations
- Asynchronous queue decouples event processing from network I/O.
- Worker task serializes Telegram sends to avoid concurrent API bursts.
- Advanced deduplication with 5-minute TTL reduces unnecessary API calls for repeated messages.
- Queue overflow drops the oldest notification and logs a warning to prevent memory growth.
- Connection state is updated on failures to avoid repeated attempts until recovery.
- Command polling uses offset-based processing to prevent duplicate command handling.

Recommendations:
- Keep message content concise to reduce payload size.
- Avoid excessive command polling frequency; the client already polls with timeouts.
- Monitor logs for queue-full warnings and adjust workload accordingly.
- Leverage the built-in deduplication to minimize redundant notifications.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Telegram not configured:
  - Ensure `TELEGRAM_ENABLED=true`, `TELEGRAM_BOT_TOKEN`, and `TELEGRAM_CHAT_ID` are set.
  - Restart the app to reload environment settings.
- Test message fails:
  - Verify bot token validity and chat ID correctness.
  - Check network connectivity to Telegram API.
- Commands ignored:
  - Confirm the message originates from the configured chat ID.
  - Ensure the bot has permission to receive messages in the target chat.
- No notifications received:
  - Check runtime settings for category toggles (`decisions`, `executions`, `risk`, `learning`).
  - Inspect logs for connection errors or queue-full warnings.
- Duplicate suppression:
  - Identical messages within the 5-minute deduplication window are suppressed; use unique content or force-send where appropriate.
- Evolution status not updating:
  - Verify that strategy evolution is enabled in the configuration.
  - Check evolution service status via `/evolution` command.

Operational checks:
- Use the Telegram test endpoint to validate connectivity.
- Review the orchestrator's autonomous status for readiness reasons.
- Validate command responses for pause/resume and status queries.
- Monitor connection state through the status endpoint.

**Section sources**
- [telegram_client.py:60-76](file://notifications/telegram_client.py#L60-L76)
- [telegram_client.py:78-111](file://notifications/telegram_client.py#L78-L111)
- [orchestrator.py:742-776](file://core/orchestrator.py#L742-L776)
- [orchestrator.py:1084-1153](file://core/orchestrator.py#L1084-L1153)
- [test_phase7_dashboard_telegram.py:77-99](file://tests/test_phase7_dashboard_telegram.py#L77-L99)

## Conclusion
The enhanced notification system integrates Telegram into BlackMarket AI's event-driven architecture with improved delivery awareness, advanced deduplication mechanisms, and comprehensive evolution status tracking. It provides secure, categorized, and formatted alerts for trading signals, positions, risk conditions, learning outcomes, system health, and strategy evolution progress. Configuration is environment-based, commands are restricted to an authorized chat, and delivery is resilient through asynchronous queueing, sophisticated deduplication, and connection state management. All autonomous execution remains simulation-only, ensuring safe operation during development and paper trading.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Configuration Reference
- `TELEGRAM_ENABLED`: Enable/disable Telegram integration.
- `TELEGRAM_BOT_TOKEN`: Private bot token.
- `TELEGRAM_CHAT_ID`: Authorized numeric chat ID.

**Section sources**
- [config.py:83-86](file://config.py#L83-L86)
- [TELEGRAM_SETUP.md:1-22](file://docs/TELEGRAM_SETUP.md#L1-L22)

### Example Scenarios
- Sending a strong setup alert:
  - Triggered by strategy signals and formatted with entry, stop loss, targets, confidence, regime, strategy, timeframe, and mode.
- Handling delivery failures:
  - Connection state is updated, errors are logged without secrets, and subsequent attempts retry automatically.
- Managing notification preferences:
  - Toggle categories via runtime settings to control decisions, executions, risk, and learning notifications.
- Monitoring evolution status:
  - Use `/evolution` command to track strategy evolution progress, experiment lifecycle, and parameter changes.

**Section sources**
- [telegram_client.py:168-209](file://notifications/telegram_client.py#L168-L209)
- [telegram_client.py:129-151](file://notifications/telegram_client.py#L129-L151)
- [orchestrator.py:739-740](file://core/orchestrator.py#L739-L740)
- [orchestrator.py:1143-1152](file://core/orchestrator.py#L1143-L1152)