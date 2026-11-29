# UI Components Library

<cite>
**Referenced Files in This Document**
- [Overview.tsx](file://blackmarket-desktop/src/components/panels/Overview.tsx)
- [PortfolioPanel.tsx](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx)
- [RiskPanel.tsx](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx)
- [MarketBreadthPanel.tsx](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx)
- [LongShortPanel.tsx](file://blackmarket-desktop/src/components/panels/LongShortPanel.tsx)
- [VolumePanel.tsx](file://blackmarket-desktop/src/components/panels/VolumePanel.tsx)
- [HeatmapPanel.tsx](file://blackmarket-desktop/src/components/panels/HeatmapPanel.tsx)
- [TerminalPrimitives.tsx](file://blackmarket-desktop/src/components/ui/TerminalPrimitives.tsx)
- [LiveMarketChart.tsx](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx)
- [MarketChart.tsx](file://blackmarket-desktop/src/components/charts/MarketChart.tsx)
- [api.ts](file://blackmarket-desktop/src/services/api.ts)
- [marketStore.ts](file://blackmarket-desktop/src/stores/marketStore.ts)
- [DashboardScreens.tsx](file://blackmarket-desktop/src/screens/DashboardScreens.tsx)
- [App.tsx](file://blackmarket-desktop/src/App.tsx)
- [index.css](file://blackmarket-desktop/src/index.css)
- [design-tokens.css](file://blackmarket-desktop/src/design-tokens.css)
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
This document describes the panel-based dashboard and UI components library used by the Black Market AI desktop application. It covers:
- Major panel components: Overview, PortfolioPanel, RiskPanel, MarketBreadthPanel, LongShortPanel, VolumePanel, HeatmapPanel.
- Charting implementation using Lightweight Charts for real-time market visualization.
- Terminal-style primitives, TailwindCSS styling, and responsive design patterns.
- Component props interfaces, event handling patterns, and customization options.
- Accessibility compliance, cross-browser compatibility, and performance optimization for large datasets.
- Guidelines for creating new panels and integrating with the existing component ecosystem.

## Project Structure
The UI layer is organized into:
- Panels under `components/panels` for domain-specific dashboards.
- Charting components under `components/charts`.
- Shared terminal-style UI primitives under `components/ui`.
- Services for API communication under `services`.
- Global state store under `stores`.
- Dashboard screens under `screens`.
- Application shell and orchestration under `App.tsx`.
- Global styles and design tokens under `index.css` and `design-tokens.css`.

```mermaid
graph TB
App["App.tsx"] --> Screens["DashboardScreens.tsx"]
App --> LiveChart["LiveMarketChart.tsx"]
Screens --> Panels["Panels (Overview, Portfolio, Risk, Breadth, Volume, LongShort, Heatmap)"]
Panels --> Api["api.ts"]
LiveChart --> MarketData["marketStore.ts"]
Panels --> MarketData
App --> Styles["index.css + design-tokens.css"]
```

**Diagram sources**
- [App.tsx:30-47](file://blackmarket-desktop/src/App.tsx#L30-L47)
- [DashboardScreens.tsx:1-10](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1-L10)
- [Overview.tsx:1-8](file://blackmarket-desktop/src/components/panels/Overview.tsx#L1-L8)
- [api.ts:79-108](file://blackmarket-desktop/src/services/api.ts#L79-L108)
- [marketStore.ts:1-72](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L72)
- [index.css:1-53](file://blackmarket-desktop/src/index.css#L1-L53)
- [design-tokens.css:1-77](file://blackmarket-desktop/src/design-tokens.css#L1-L77)

**Section sources**
- [App.tsx:30-47](file://blackmarket-desktop/src/App.tsx#L30-L47)
- [DashboardScreens.tsx:1-10](file://blackmarket-desktop/src/screens/DashboardScreens.tsx#L1-L10)
- [Overview.tsx:1-8](file://blackmarket-desktop/src/components/panels/Overview.tsx#L1-L8)
- [api.ts:79-108](file://blackmarket-desktop/src/services/api.ts#L79-L108)
- [marketStore.ts:1-72](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L72)
- [index.css:1-53](file://blackmarket-desktop/src/index.css#L1-L53)
- [design-tokens.css:1-77](file://blackmarket-desktop/src/design-tokens.css#L1-L77)

## Core Components
This section summarizes each major panel and its responsibilities.

- Overview
  - Orchestrates the dashboard layout and composes other panels.
  - Performs initial data fetches for markets and portfolio balance.
  - Uses Tailwind grid to arrange Portfolio, Risk, Heatmap, Market Breadth, Volume, and Long/Short panels.

- PortfolioPanel
  - Displays total equity, spot/futures balances, P&L, and return percentages.
  - Polls `/portfolio/balance` every 5 seconds with retry logic and error states.
  - Uses shared API client and consistent loading/error UI.

- RiskPanel
  - Shows risk capacity usage, exposure, daily loss capacity, leverage limits, and position caps.
  - Polls `/risk/status` every 10 seconds with validation and status labeling.
  - Visualizes capacity via a conic-gradient dial.

- MarketBreadthPanel
  - Presents advancing/declining/neutral counts and percentages per market (Spot, Futures).
  - Polls `/markets/breadth` every 30 seconds and renders sample size, quote volume, spread, and orderbook imbalance.

- LongShortPanel
  - Displays long/short ratio, open interest, funding rate, and volume distribution.
  - Polls `/markets/long-short` every 60 seconds with strict data validation.

- VolumePanel
  - Shows sampled buyer/seller-initiated volumes and rolling 24h quote volume vs 7-day average.
  - Polls `/markets/volume` every 30 seconds with flow sample metadata.

- HeatmapPanel
  - Renders a grid of symbols colored by 24h price change.
  - Polls `/markets/heatmap` every 30 seconds and filters invalid items.

**Section sources**
- [Overview.tsx:9-69](file://blackmarket-desktop/src/components/panels/Overview.tsx#L9-L69)
- [PortfolioPanel.tsx:28-151](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx#L28-L151)
- [RiskPanel.tsx:30-145](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx#L30-L145)
- [MarketBreadthPanel.tsx:34-109](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L34-L109)
- [LongShortPanel.tsx:23-156](file://blackmarket-desktop/src/components/panels/LongShortPanel.tsx#L23-L156)
- [VolumePanel.tsx:26-100](file://blackmarket-desktop/src/components/panels/VolumePanel.tsx#L26-L100)
- [HeatmapPanel.tsx:29-131](file://blackmarket-desktop/src/components/panels/HeatmapPanel.tsx#L29-L131)

## Architecture Overview
The dashboard architecture combines:
- A top-level app orchestrating WebSocket channels, polling, and screen state.
- Panel components that consume REST endpoints through a centralized API service.
- Chart components built on Lightweight Charts for candlestick and volume rendering.
- Global styles and design tokens ensuring a consistent terminal aesthetic.

```mermaid
sequenceDiagram
participant User as "User"
participant App as "App.tsx"
participant WS as "WebSocket Manager"
participant API as "api.ts"
participant Panel as "Panel Components"
participant Chart as "LiveMarketChart.tsx"
User->>App : Open dashboard
App->>WS : Subscribe to channels
WS-->>App : stateChange / events
App->>API : Fetch snapshot + candles
API-->>App : Market data
App->>Chart : Provide candles + symbol/timeframe
App->>Panel : Trigger analytics refresh
Panel->>API : GET /portfolio,/risk,/markets/*
API-->>Panel : JSON payloads
Panel-->>User : Render metrics and charts
```

**Diagram sources**
- [App.tsx:154-163](file://blackmarket-desktop/src/App.tsx#L154-L163)
- [App.tsx:617-681](file://blackmarket-desktop/src/App.tsx#L617-L681)
- [App.tsx:691-776](file://blackmarket-desktop/src/App.tsx#L691-L776)
- [api.ts:79-108](file://blackmarket-desktop/src/services/api.ts#L79-L108)
- [LiveMarketChart.tsx:54-314](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L54-L314)

## Detailed Component Analysis

### Overview Panel
- Purpose: Compose multiple panels and provide a high-level market overview.
- Data flow: Initial fetches for markets and portfolio balance; delegates detailed analytics to child panels.
- Layout: Responsive grid using Tailwind classes; fixed heights for chart panels.
- Accessibility: Semantic headings and button actions.

```mermaid
flowchart TD
Start(["Mount Overview"]) --> FetchMarkets["Fetch /api/markets"]
FetchMarkets --> FetchPortfolio["Fetch /api/portfolio/balance"]
FetchPortfolio --> RenderGrid["Render grid of panels"]
RenderGrid --> Portfolio["PortfolioPanel"]
RenderGrid --> Risk["RiskPanel"]
RenderGrid --> Heatmap["HeatmapPanel"]
RenderGrid --> Breadth["MarketBreadthPanel"]
RenderGrid --> Volume["VolumePanel"]
RenderGrid --> LS["LongShortPanel"]
```

**Diagram sources**
- [Overview.tsx:10-25](file://blackmarket-desktop/src/components/panels/Overview.tsx#L10-L25)
- [Overview.tsx:39-66](file://blackmarket-desktop/src/components/panels/Overview.tsx#L39-L66)

**Section sources**
- [Overview.tsx:9-69](file://blackmarket-desktop/src/components/panels/Overview.tsx#L9-L69)

### PortfolioPanel
- Props: None (reads from global API client).
- State: `data`, `loading`, `error`, request guards.
- Data source: `api.getPortfolioBalance()` polling every 5 seconds.
- Validation: Ensures response is an object before updating state.
- Error handling: Sets error message and provides Retry action.
- Accessibility: Loading uses `role="status"`; errors use `role="alert"`.

```mermaid
flowchart TD
Mount["Mount PortfolioPanel"] --> Guard["Guard concurrent requests"]
Guard --> CallAPI["GET /portfolio/balance"]
CallAPI --> Validate{"Valid object?"}
Validate --> |Yes| UpdateState["Set data, clear error"]
Validate --> |No| SetError["Set error message"]
UpdateState --> Render["Render metrics"]
SetError --> RenderError["Render error + Retry"]
```

**Diagram sources**
- [PortfolioPanel.tsx:35-57](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx#L35-L57)
- [PortfolioPanel.tsx:59-68](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx#L59-L68)
- [PortfolioPanel.tsx:70-88](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx#L70-L88)
- [PortfolioPanel.tsx:90-148](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx#L90-L148)

**Section sources**
- [PortfolioPanel.tsx:28-151](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx#L28-L151)

### RiskPanel
- Props: None (reads from global API client).
- State: `data`, `loading`, `error`, request guards.
- Data source: `api.getRiskStatus()` polling every 10 seconds.
- Validation: Checks required numeric fields and string status.
- Visualization: Conic gradient dial for capacity usage; status label mapping.
- Accessibility: Section labeled with `aria-label`; status elements use `role="status"`.

```mermaid
flowchart TD
Mount["Mount RiskPanel"] --> Guard["Guard concurrent requests"]
Guard --> CallAPI["GET /risk/status"]
CallAPI --> Validate{"Required fields valid?"}
Validate --> |Yes| UpdateState["Set data, clear error"]
Validate --> |No| SetError["Set error message"]
UpdateState --> Render["Render dial + stats"]
SetError --> RenderError["Render error + Retry"]
```

**Diagram sources**
- [RiskPanel.tsx:37-61](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx#L37-L61)
- [RiskPanel.tsx:63-72](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx#L63-L72)
- [RiskPanel.tsx:74-95](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx#L74-L95)
- [RiskPanel.tsx:101-141](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx#L101-L141)

**Section sources**
- [RiskPanel.tsx:30-145](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx#L30-L145)

### MarketBreadthPanel
- Props: None (reads from global API client).
- State: `data`, `loading`, `error`, request guards.
- Data source: `api.getBreadth()` polling every 30 seconds.
- Validation: Ensures payload contains `markets` object.
- Rendering: Per-market cards with advancing/declining/neutral bars and combined metrics.

```mermaid
flowchart TD
Mount["Mount MarketBreadthPanel"] --> Guard["Guard concurrent requests"]
Guard --> CallAPI["GET /markets/breadth"]
CallAPI --> Validate{"Has 'markets' object?"}
Validate --> |Yes| UpdateState["Set data, clear error"]
Validate --> |No| SetError["Set error message"]
UpdateState --> Render["Render breadth cards"]
SetError --> RenderError["Render error + Retry"]
```

**Diagram sources**
- [MarketBreadthPanel.tsx:41-59](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L41-L59)
- [MarketBreadthPanel.tsx:61-70](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L61-L70)
- [MarketBreadthPanel.tsx:75-105](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L75-L105)

**Section sources**
- [MarketBreadthPanel.tsx:34-109](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L34-L109)

### LongShortPanel
- Props: None (reads from global API client).
- State: `data`, `loading`, `error`, request guards.
- Data source: `api.getLongShort()` polling every 60 seconds.
- Validation: Strict type guard for all numeric fields.
- Rendering: Ratio display, open interest, funding rate, and volume bars.

```mermaid
flowchart TD
Mount["Mount LongShortPanel"] --> Guard["Guard concurrent requests"]
Guard --> CallAPI["GET /markets/long-short"]
CallAPI --> Validate{"All numeric fields valid?"}
Validate --> |Yes| UpdateState["Set data, clear error"]
Validate --> |No| SetError["Set error message"]
UpdateState --> Render["Render ratio + volume bars"]
SetError --> RenderError["Render error + Retry"]
```

**Diagram sources**
- [LongShortPanel.tsx:13-18](file://blackmarket-desktop/src/components/panels/LongShortPanel.tsx#L13-L18)
- [LongShortPanel.tsx:30-48](file://blackmarket-desktop/src/components/panels/LongShortPanel.tsx#L30-L48)
- [LongShortPanel.tsx:50-59](file://blackmarket-desktop/src/components/panels/LongShortPanel.tsx#L50-L59)
- [LongShortPanel.tsx:81-150](file://blackmarket-desktop/src/components/panels/LongShortPanel.tsx#L81-L150)

**Section sources**
- [LongShortPanel.tsx:23-156](file://blackmarket-desktop/src/components/panels/LongShortPanel.tsx#L23-L156)

### VolumePanel
- Props: None (reads from global API client).
- State: `data`, `loading`, `error`, request guards.
- Data source: `api.getVolume()` polling every 30 seconds.
- Validation: Ensures buy/sell volumes are non-negative numbers.
- Rendering: Sampled aggressor-side flows, rolling 24h quote volume, and comparison metrics.

```mermaid
flowchart TD
Mount["Mount VolumePanel"] --> Guard["Guard concurrent requests"]
Guard --> CallAPI["GET /markets/volume"]
CallAPI --> Validate{"buy_volume & sell_volume valid?"}
Validate --> |Yes| UpdateState["Set data, clear error"]
Validate --> |No| SetError["Set error message"]
UpdateState --> Render["Render flow bars + metrics"]
SetError --> RenderError["Render error + Retry"]
```

**Diagram sources**
- [VolumePanel.tsx:33-53](file://blackmarket-desktop/src/components/panels/VolumePanel.tsx#L33-L53)
- [VolumePanel.tsx:55-64](file://blackmarket-desktop/src/components/panels/VolumePanel.tsx#L55-L64)
- [VolumePanel.tsx:69-95](file://blackmarket-desktop/src/components/panels/VolumePanel.tsx#L69-L95)

**Section sources**
- [VolumePanel.tsx:26-100](file://blackmarket-desktop/src/components/panels/VolumePanel.tsx#L26-L100)

### HeatmapPanel
- Props: None (reads from global API client).
- State: `heatmap`, `loading`, `error`, request guards.
- Data source: `api.getHeatmap()` polling every 30 seconds.
- Validation: Filters array items against a type guard.
- Rendering: Grid of tiles colored by 24h change with tooltips.

```mermaid
flowchart TD
Mount["Mount HeatmapPanel"] --> Guard["Guard concurrent requests"]
Guard --> CallAPI["GET /markets/heatmap"]
CallAPI --> Filter["Filter valid heatmap items"]
Filter --> UpdateState["Set heatmap, clear error"]
UpdateState --> Render["Render tile grid"]
```

**Diagram sources**
- [HeatmapPanel.tsx:18-27](file://blackmarket-desktop/src/components/panels/HeatmapPanel.tsx#L18-L27)
- [HeatmapPanel.tsx:36-57](file://blackmarket-desktop/src/components/panels/HeatmapPanel.tsx#L36-L57)
- [HeatmapPanel.tsx:59-68](file://blackmarket-desktop/src/components/panels/HeatmapPanel.tsx#L59-L68)
- [HeatmapPanel.tsx:70-125](file://blackmarket-desktop/src/components/panels/HeatmapPanel.tsx#L70-L125)

**Section sources**
- [HeatmapPanel.tsx:29-131](file://blackmarket-desktop/src/components/panels/HeatmapPanel.tsx#L29-L131)

### Charting Implementation: Lightweight Charts
Two chart components exist:
- LiveMarketChart: Real-time focused, incremental updates, indicator overlays, and user navigation detection.
- MarketChart: Simpler static chart with basic candlestick and volume series.

Key behaviors:
- Chart creation with dark theme, grid lines, crosshair, and scales.
- Candlestick and histogram volume series.
- Optional SMA/EMA line series computed locally.
- ResizeObserver for responsive sizing.
- Efficient update strategy: full setData when resetting or rebasing; incremental update() for live ticks.
- Visible range change triggers history loading when near the left edge after user navigation.

```mermaid
classDiagram
class LiveMarketChart {
+props candles
+props symbol
+props marketType
+props timeframe
+props indicators
+props autoScale
+props crosshair
+props onLoadOlder
+createChart()
+updateSeries()
+computeIndicators()
}
class MarketChart {
+props symbol
+props market
+props timeframe
+props height
+loadCandles()
+createChart()
}
LiveMarketChart <.. MarketChart : "both use lightweight-charts"
```

**Diagram sources**
- [LiveMarketChart.tsx:21-30](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L21-L30)
- [LiveMarketChart.tsx:54-314](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L54-L314)
- [MarketChart.tsx:12-17](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L12-L17)
- [MarketChart.tsx:19-169](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L19-L169)

**Section sources**
- [LiveMarketChart.tsx:1-315](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L1-L315)
- [MarketChart.tsx:1-170](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L1-L170)

### Terminal Primitives and Styling
- TerminalPrimitives provide reusable building blocks: ScreenHeader, SummaryCard, EmptyState, DetailCard, DataTable, TableHead.
- Design tokens define colors, typography, spacing, radii, and focus rings.
- Base CSS sets dark color scheme, font smoothing, focus-visible outlines, and mobile safe areas.
- Panels consistently use Tailwind utility classes for layout and responsiveness.

```mermaid
graph LR
Tokens["design-tokens.css"] --> Styles["index.css"]
Styles --> Primitives["TerminalPrimitives.tsx"]
Primitives --> Panels["Panel Components"]
```

**Diagram sources**
- [design-tokens.css:1-77](file://blackmarket-desktop/src/design-tokens.css#L1-L77)
- [index.css:1-53](file://blackmarket-desktop/src/index.css#L1-L53)
- [TerminalPrimitives.tsx:1-28](file://blackmarket-desktop/src/components/ui/TerminalPrimitives.tsx#L1-L28)

**Section sources**
- [TerminalPrimitives.tsx:1-28](file://blackmarket-desktop/src/components/ui/TerminalPrimitives.tsx#L1-L28)
- [index.css:1-53](file://blackmarket-desktop/src/index.css#L1-L53)
- [design-tokens.css:1-77](file://blackmarket-desktop/src/design-tokens.css#L1-L77)

## Dependency Analysis
- Panels depend on `api.ts` for REST endpoints.
- `App.tsx` coordinates WebSocket channels and triggers periodic refreshes for market and analytics data.
- `marketStore.ts` holds global state for selected symbol, market, timeframe, and cached candles.
- Chart components consume market data and render visualizations.

```mermaid
graph TB
Panels["Panels"] --> Api["api.ts"]
App["App.tsx"] --> WS["WebSocket Channels"]
App --> Store["marketStore.ts"]
App --> Charts["Charts"]
Charts --> Store
```

**Diagram sources**
- [api.ts:79-108](file://blackmarket-desktop/src/services/api.ts#L79-L108)
- [App.tsx:154-163](file://blackmarket-desktop/src/App.tsx#L154-L163)
- [marketStore.ts:1-72](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L72)
- [LiveMarketChart.tsx:1-17](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L1-L17)

**Section sources**
- [api.ts:79-108](file://blackmarket-desktop/src/services/api.ts#L79-L108)
- [App.tsx:154-163](file://blackmarket-desktop/src/App.tsx#L154-L163)
- [marketStore.ts:1-72](file://blackmarket-desktop/src/stores/marketStore.ts#L1-L72)
- [LiveMarketChart.tsx:1-17](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L1-L17)

## Performance Considerations
- Request deduplication: Each panel uses a ref flag to prevent overlapping requests.
- Mounted checks: Prevents state updates after unmount to avoid memory leaks.
- Polling intervals: Panels poll at different cadences based on data volatility (e.g., 5s for portfolio, 10s for risk, 30s for breadth/volume/heatmap, 60s for long/short).
- Chart efficiency:
  - Incremental `update()` for live ticks.
  - Full `setData()` only when resetting or rebasing due to window roll.
  - ResizeObserver avoids recreating charts on container changes.
  - Visible range subscription triggers history loading only after user navigation near the left edge.
- Data validation: Type guards and field checks reduce downstream errors and unnecessary re-renders.
- Accessibility and UX:
  - Tabular numerics and monospace fonts improve readability for financial figures.
  - Focus-visible outlines ensure keyboard accessibility.
  - Color choices maintain contrast in dark mode.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:
- Invalid backend responses: Panels validate payloads and set error messages; use Retry buttons to re-fetch.
- Authentication failures: The API interceptor records diagnostics and suggests re-establishing the desktop session token.
- WebSocket connectivity: App tracks connection state and schedules refreshes only when connected; check channel subscriptions and error logs.
- Chart not updating: Ensure the correct symbol/market/timeframe key is used; verify candle timestamps and series rebasing logic.
- Large datasets: Prefer incremental updates; avoid frequent full resets; monitor visible range changes to load older history efficiently.

**Section sources**
- [api.ts:34-76](file://blackmarket-desktop/src/services/api.ts#L34-L76)
- [App.tsx:617-681](file://blackmarket-desktop/src/App.tsx#L617-L681)
- [LiveMarketChart.tsx:166-204](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L166-L204)
- [LiveMarketChart.tsx:207-292](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L207-L292)

## Conclusion
The UI components library provides a cohesive, terminal-styled dashboard with robust panel components and efficient charting powered by Lightweight Charts. Panels follow consistent patterns for data fetching, validation, error handling, and accessibility. The architecture separates concerns between orchestration (`App.tsx`), data services (`api.ts`), state (`marketStore.ts`), and presentation (panels and charts). Following the guidelines below will help extend the system safely and performantly.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Component Props Interfaces
- LiveMarketChart
  - `candles`: Array of candle objects.
  - `symbol`: Trading symbol.
  - `marketType`: Market segment (e.g., SPOT/FUTURES).
  - `timeframe`: Time interval (e.g., 1h).
  - `indicators`: Array of indicator keys (SMA20, EMA20).
  - `autoScale`: Enable/disable automatic price scaling.
  - `crosshair`: Show/hide crosshair lines.
  - `onLoadOlder`: Callback to load older history when navigating left.

- MarketChart
  - `symbol`: Default symbol if none provided.
  - `market`: Default market if none provided.
  - `timeframe`: Default timeframe if none provided.
  - `height`: Chart height in pixels.

**Section sources**
- [LiveMarketChart.tsx:21-30](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L21-L30)
- [MarketChart.tsx:12-17](file://blackmarket-desktop/src/components/charts/MarketChart.tsx#L12-L17)

### Event Handling Patterns
- Panels:
  - Use `useEffect` to set up timers and cleanup on unmount.
  - Guard concurrent requests with refs.
  - Check mounted state before updating.
  - Provide Retry buttons to re-trigger data fetches.

- Charts:
  - Subscribe to visible range changes to trigger history loading.
  - Listen to pointer/wheel/touch events to detect user navigation.
  - Apply options reactively for autoScale and crosshair toggles.

**Section sources**
- [PortfolioPanel.tsx:59-68](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx#L59-L68)
- [RiskPanel.tsx:63-72](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx#L63-L72)
- [MarketBreadthPanel.tsx:61-70](file://blackmarket-desktop/src/components/panels/MarketBreadthPanel.tsx#L61-L70)
- [LongShortPanel.tsx:50-59](file://blackmarket-desktop/src/components/panels/LongShortPanel.tsx#L50-L59)
- [VolumePanel.tsx:55-64](file://blackmarket-desktop/src/components/panels/VolumePanel.tsx#L55-L64)
- [HeatmapPanel.tsx:59-68](file://blackmarket-desktop/src/components/panels/HeatmapPanel.tsx#L59-L68)
- [LiveMarketChart.tsx:166-204](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L166-L204)
- [LiveMarketChart.tsx:303-311](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L303-L311)

### Customization Options
- Styling:
  - Use Tailwind utilities for layout and spacing.
  - Extend design tokens for colors, typography, and spacing.
  - Maintain dark mode and focus-visible outlines.

- Chart themes:
  - Adjust Lightweight Charts layout, grid, crosshair, and scale options.
  - Customize series colors and visibility.

- Panel behavior:
  - Adjust polling intervals per data volatility.
  - Add additional metrics or visualizations while preserving validation and error states.

**Section sources**
- [index.css:1-53](file://blackmarket-desktop/src/index.css#L1-L53)
- [design-tokens.css:1-77](file://blackmarket-desktop/src/design-tokens.css#L1-L77)
- [LiveMarketChart.tsx:83-127](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L83-L127)

### Accessibility Compliance
- Keyboard navigation:
  - Focus-visible outlines for interactive elements.
  - Buttons have explicit labels and roles where appropriate.

- Screen readers:
  - Loading states use `role="status"`.
  - Errors use `role="alert"`.
  - Chart containers include `role="img"` and descriptive `aria-label`.

**Section sources**
- [index.css:37-41](file://blackmarket-desktop/src/index.css#L37-L41)
- [PortfolioPanel.tsx:70-75](file://blackmarket-desktop/src/components/panels/PortfolioPanel.tsx#L70-L75)
- [RiskPanel.tsx:74-95](file://blackmarket-desktop/src/components/panels/RiskPanel.tsx#L74-L95)
- [LiveMarketChart.tsx:313-314](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L313-L314)

### Cross-Browser Compatibility
- Dark color scheme and font smoothing across browsers.
- Touch interactions enabled for charts and controls.
- Safe area insets for mobile devices.

**Section sources**
- [index.css:1-14](file://blackmarket-desktop/src/index.css#L1-L14)
- [index.css:47-52](file://blackmarket-desktop/src/index.css#L47-L52)
- [LiveMarketChart.tsx:115-126](file://blackmarket-desktop/src/components/charts/LiveMarketChart.tsx#L115-L126)

### Guidelines for Creating New Panels
Steps:
1. Define a TypeScript interface for the expected payload.
2. Implement a React functional component with:
   - Local state for data, loading, and error.
   - Refs for request guards and mounted checks.
   - A `fetchData` function calling `api.<endpoint>()`.
   - A `useEffect` hook to schedule initial fetch and polling interval.
   - Validation of the response before updating state.
   - Consistent loading and error UI with Retry support.
3. Use Tailwind classes for layout and responsive design.
4. Integrate with design tokens and terminal primitives where applicable.
5. Add accessibility attributes (`aria-label`, `role`) for meaningful semantics.
6. Test error paths and ensure cleanup of timers and listeners.

Example integration points:
- Add a new endpoint method to `api.ts`.
- Compose the panel within `Overview.tsx` or another dashboard screen.
- If charting is needed, reuse `LiveMarketChart.tsx` or create a specialized chart component.

**Section sources**
- [api.ts:79-108](file://blackmarket-desktop/src/services/api.ts#L79-L108)
- [Overview.tsx:39-66](file://blackmarket-desktop/src/components/panels/Overview.tsx#L39-L66)
- [TerminalPrimitives.tsx:1-28](file://blackmarket-desktop/src/components/ui/TerminalPrimitives.tsx#L1-L28)