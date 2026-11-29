---
kind: dependency_management
name: 'Multi-Lang Dependency Management: Pinned Python, Semver-Range Node, Locked Cargo'
category: dependency_management
scope:
    - '**'
source_files:
    - requirements.txt
    - pyproject.toml
    - src_tauri/backend/requirements.txt
    - blackmarket-desktop/package.json
    - blackmarket-desktop/package-lock.json
    - blackmarket-web/package.json
    - blackmarket-web/package-lock.json
    - blackmarket-desktop/src-tauri/Cargo.toml
    - blackmarket-desktop/src-tauri/Cargo.lock
---

## Overview

BlackMarket AI is a multi-language repository with three independent dependency ecosystems:

1. **Python backend** (root + `src_tauri/backend/`)
2. **Node.js frontends** (`blackmarket-desktop/`, `blackmarket-web/`)
3. **Rust Tauri native layer** (`blackmarket-desktop/src-tauri/`)

Each ecosystem uses its canonical package manager and lockfile; there is no cross-language dependency resolution tool.

## Python Dependencies

Two manifests coexist for the Python side:

- **Root `requirements.txt`** — pinned versions via `==` (e.g. `aiohttp==3.14.5`, `websockets==15.0`, `numpy==2.3.0`, `pandas==3.1.1`, `scipy==1.18.1`, `scikit-learn==1.9.1`, `xgboost==3.4.1`, `river==0.27.0`, `ta==0.11.0`, `rich==14.0.0`, `textual==3.0.0`). This is the source of truth for install scripts (`install_unix.sh`, `install_windows.ps1`, `build_release.sh`, `build_release.ps1`).
- **`pyproject.toml`** — declares runtime dependencies as loose semver ranges under `[project.dependencies]` (e.g. `fastapi>=0.165,<1`, `starlette>=1.10,<2`, `uvicorn[standard]>=0.30,<1`) and optional dev deps under `[project.optional-dependencies]` (`pytest`, `pytest-asyncio`). It also configures setuptools packaging and pytest markers (`live`).
- **`src_tauri/backend/requirements.txt`** — includes the root file via `-r ../../requirements.txt` and pins four extra packages used only by the Tauri backend: `fastapi==0.165.0`, `starlette==1.10.0`, `uvicorn[standard]==0.30.0`, `httpx==0.27.0`.

There is no `pip freeze` output committed alongside `requirements.txt`; the `.venv/` directory is gitignored. No private PyPI index, `PYPI_URL`, or `extra-index-url` configuration was found in any config file.

## Node.js Dependencies

Both frontends use npm:

- **`blackmarket-desktop/package.json`** — production deps (`react`, `axios`, `lightweight-charts`, `zustand`, `@tanstack/react-query`, `lucide-react`) declared with caret ranges (`^`); dev deps (`@tauri-apps/api`, `@tauri-apps/cli`, `typescript`, `vite`, `oxlint`, `tailwindcss`, etc.) also with `^`. Lockfile: `package-lock.json` (lockfileVersion 3).
- **`blackmarket-web/package.json`** — similar structure; `next` is pinned to an exact version (`15.5.29`), while other deps use `^`. Uses an `overrides` field to force `postcss` to `8.5.33` across the tree. Lockfile: `package-lock.json` (lockfileVersion 3).

No `.npmrc`, `yarn.lock`, or pnpm lockfile exists. The default public npm registry is used.

## Rust / Tauri Dependencies

- **`blackmarket-desktop/src-tauri/Cargo.toml`** — declares `tauri = { version = "2.12.6", features = ["tray-icon"] }`, `serde_json = "1.0"`, `serde = { version = "1.0", features = ["derive"] }`, `log = "0.4"`, `fs2 = "0.4"`, `uuid = { version = "1", features = ["v4"] }`, plus build dep `tauri-build = { version = "2.7.5", features = [] }`. Edition 2024, rust-version 1.90.
- **`blackmarket-desktop/src-tauri/Cargo.lock`** — fully locked transitive closure with SHA256 checksums sourced from `registry+https://github.com/rust-lang/crates.io-index`.

## Build & Packaging Integration

The top-level release scripts (`build_release.sh`, `build_release.ps1`, `BUILD_WINDOWS_INSTALLER.bat`, `scripts/build_windows_installer.ps1`, `scripts/write_release_manifest.ps1`) orchestrate all three ecosystems together: they invoke `pip` against `requirements.txt`, `npm ci` against each `package-lock.json`, and `cargo build` against `Cargo.lock` to produce the bundled desktop installer.

## Conventions Observed

- Python runtime deps are pinned to exact versions in `requirements.txt`; `pyproject.toml` mirrors them loosely for packaging.
- Node.js deps use caret ranges in `package.json` but are frozen by committed `package-lock.json` files.
- Rust deps use semver ranges in `Cargo.toml` and are frozen by `Cargo.lock`.
- There is no vendored third-party code (no `vendor/`, no checked-in `node_modules/`, no `__pycache__`); all dependencies are resolved at install time from public registries.
- No private registry or proxy configuration was detected anywhere in the repository.