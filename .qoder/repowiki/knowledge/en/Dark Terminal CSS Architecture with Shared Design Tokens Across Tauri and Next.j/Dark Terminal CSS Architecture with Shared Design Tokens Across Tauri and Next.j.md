---
kind: frontend_style
name: Dark Terminal CSS Architecture with Shared Design Tokens Across Tauri and Next.js Frontends
category: frontend_style
scope:
    - '**'
source_files:
    - blackmarket-desktop/src/design-tokens.css
    - blackmarket-desktop/src/index.css
    - blackmarket-desktop/src/App.css
    - blackmarket-web/app/globals.css
    - blackmarket-desktop/src/components/ui/TerminalPrimitives.tsx
    - blackmarket-desktop/src/components/charts/LiveMarketChart.tsx
    - blackmarket-desktop/package.json
    - blackmarket-web/package.json
---

# Frontend Style System

## Approach

The repository ships two frontends — a **Tauri desktop app** (`blackmarket-desktop/`) built with React + Vite, and a **Next.js web frontend** (`blackmarket-web/`). Both share a single dark "terminal" aesthetic driven by CSS custom properties (design tokens) rather than a component library or utility-first framework.

- **CSS methodology**: Plain CSS files loaded at the entry point; no CSS-in-JS. The Tauri app uses one massive `App.css` (~7100 lines) plus `index.css` and `design-tokens.css`. The web app is minimal, reusing the same token names via `var(--bg-outer, #...)` fallbacks in `globals.css`.
- **No Tailwind usage despite being installed**: `tailwindcss` ^4.3.5 and `autoprefixer` are listed as devDependencies in `blackmarket-desktop/package.json`, but zero `.tsx` files reference `tw-` classes — grep finds no Tailwind usage anywhere in either frontend. Tailwind appears to be an unused dependency.
- **No design system / UI kit**: No Shadcn, Radix, MUI, AntD, etc. The only shared primitives live in `blackmarket-desktop/src/components/ui/TerminalPrimitives.tsx` (`ScreenHeader`, `SummaryCard`, `EmptyState`, `DetailCard`, `DataTable`, `TableHead`), which render plain `<div>` elements styled via BEM-like class names (`workspace-header`, `workspace-summary-card`, `workspace-empty`, `workspace-detail`, `workspace-table-wrap`).
- **Charts**: Both frontends use `lightweight-charts` ^5.3.0 for candlestick/volume charts; styling of chart SVG elements is done via CSS classes like `.candle-up`, `.candle-down`, `.volume-up`, `.volume-down`.
- **Icons**: `lucide-react` ^1.73.0 is the icon library used across components.
- **State management**: Zustand ^5.1.0 for client state; TanStack Query for data fetching in the desktop app.

## Key Files

| File | Role |
|---|---|
| `blackmarket-desktop/src/design-tokens.css` | Central `:root` design-token palette — colors, typography, spacing, radii, focus ring |
| `blackmarket-desktop/src/index.css` | Global resets, base typography, scrollbars, focus-visible, mobile safe-area rules |
| `blackmarket-desktop/src/App.css` | ~7100 lines of layout, panel, chart, topbar, popover, table, and terminal-specific styles |
| `blackmarket-web/app/globals.css` | Web-side token shim that aliases the same variable names so the web build can reuse the desktop's color vocabulary |
| `blackmarket-desktop/src/components/ui/TerminalPrimitives.tsx` | Small set of reusable React wrapper components with semantic class names |
| `blackmarket-desktop/src/components/charts/LiveMarketChart.tsx` | Lightweight-charts integration, applies token-driven colors to chart SVG |
| `blackmarket-desktop/src/components/panels/*.tsx` | Dashboard panels consuming the token system |

## Architecture & Conventions

### Design tokens
All visual values flow through CSS variables defined in `:root` inside `design-tokens.css`:

- **Colors**: `--bg-outer`, `--bg-terminal`, `--bg-panel`, `--bg-elevated`, `--bg-hover`, `--border-subtle`, `--border-panel`, `--border-strong`, `--text-primary`, `--text-secondary`, `--text-muted`, `--text-disabled`, `--accent-positive`, `--accent-negative`, `--accent-neutral`.
- **Semantic aliases**: `--bg`, `--panel`, `--panel-raised`, `--border`, `--grid`, `--text`, `--secondary`, `--muted`, `--positive`, `--negative`, `--warning`, `--danger-digit`, `--accent` — these back-compat aliases let existing screens keep their old class names while pointing at the new palette.
- **Typography**: `--font-sans` (Inter stack), `--mono` (JetBrains Mono / Cascadia Code stack), numeric sizes from `--font-xs` (9px) to `--font-metric` (20px). Financial figures get tabular-nums via `.font-mono-num` / `.tabular-nums`.
- **Spacing**: `--space-0` (2px) through `--space-6` (24px).
- **Geometry**: Flat, low-radius system — `--radius-xs: 2px`, `--radius-sm: 3px`, `--radius-control: 3px`, `--radius-panel: 4px`, `--radius-card: 4px`, `--terminal-radius: 4px`.
- **Focus ring**: `--focus-ring: 1px solid #777780` applied globally via `button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible, [tabindex]:focus-visible`.

### Dark-only theme
`color-scheme: dark` is declared in both `design-tokens.css` and `index.css`; there is no light-mode toggle or alternate stylesheet. The entire UI is authored against this dark palette.

### Layout model
- Desktop dashboard uses CSS Grid: `.dashboard` is a two-column grid (`minmax(0, 2.43fr) minmax(265px, 1fr)`); inner columns split into rows via `grid-template-rows`.
- Panels follow a consistent structure: `.panel` → `.panel-heading` → content area.
- Charts use a flex row `.chart-layout` with a fixed-width axis column (`.chart-axis`, 47px) and a fluid chart area.
- Responsive behavior is limited to a single breakpoint: `@media (max-width: 540px)` adjusts `min-height` to `100dvh` and adds `env(safe-area-inset-bottom)` for mobile bottom bars.

### Class naming
BEM-style class names scoped to feature areas: `.startup-*`, `.topbar`, `.nav-link`, `.global-search`, `.popover-*`, `.panel-*`, `.chart-*`, `.instrument-*`, `.connection-state`, `.timeframe-button`, `.heatmap-panel`, `.breadth-panel`, `.portfolio-panel`, `.risk-panel`, `.volume-panel`, `.long-short-panel`, `.strategy-lab-*`, `.workspace-*`.

### Cross-frontend token sharing
The web frontend does not import the desktop's CSS file. Instead, `blackmarket-web/app/globals.css` re-declares the same variable names with identical fallback hex values, so any web component that references `var(--bg-outer)` renders identically to the desktop version.

### Component conventions
- Components compose small DOM fragments and rely on global CSS classes rather than scoped stylesheets or CSS modules.
- Primitive wrappers in `TerminalPrimitives.tsx` expose typed props and render semantic class names (`workspace-summary-card`, `workspace-detail`, `workspace-table-wrap`) consumed by higher-level panels.
- Chart visuals are styled by targeting the SVG children produced by `lightweight-charts` using CSS selectors like `.candle-up rect`, `.volume-down`.

## Conventions and Constraints

- **Use CSS custom properties for all colors, fonts, spacing, and radii** — observed in every style rule referencing `var(--*)` from `design-tokens.css`.
- **Do not introduce new hard-coded color literals in component CSS** — the codebase consistently routes through `--text-*`, `--bg-*`, `--border-*`, `--positive`, `--negative`.
- **Keep the theme dark-only** — `color-scheme: dark` is declared at the root level in both frontends; no light-mode media query exists.
- **Use the shared token names when extending the web frontend** — `blackmarket-web/app/globals.css` explicitly mirrors the desktop token names so the web build stays visually aligned.
- **Panel components follow the `.panel` / `.panel-heading` / content block pattern** — seen across HeatmapPanel, LongShortPanel, MarketBreadthPanel, PortfolioPanel, RiskPanel, VolumePanel.
- **Financial numbers use monospace + tabular-nums** — enforced via the `.font-mono-num, .tabular-nums` selector that sets `font-family: var(--numeric-font)` and `font-variant-numeric: tabular-nums`.
- **Flat geometry** — radii never exceed 4px; shadows are subtle (`--shadow-panel: inset 0 1px 0 rgba(255,255,255,.018)`).
- **Tailwind is not used** — although `tailwindcss` is a devDependency, grep finds zero `tw-` class usages; adding Tailwind utilities would diverge from the established CSS-variable approach.
- **Responsive strategy is breakpoint-minimal** — only `max-width: 540px` is handled; larger breakpoints are expressed via `minmax()` grid tracks rather than media queries.