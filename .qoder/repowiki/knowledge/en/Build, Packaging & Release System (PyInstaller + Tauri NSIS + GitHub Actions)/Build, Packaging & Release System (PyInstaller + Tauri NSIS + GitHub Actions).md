---
kind: build_system
name: Build, Packaging & Release System (PyInstaller + Tauri NSIS + GitHub Actions)
category: build_system
scope:
    - '**'
source_files:
    - pyproject.toml
    - build_release.sh
    - build_release.ps1
    - .github/workflows/desktop-release.yml
    - .github/workflows/assistant-outcome-benchmark.yml
    - scripts/build_windows_installer.ps1
    - scripts/build_windows_backend.ps1
    - scripts/verify_release_version.py
    - scripts/write_release_manifest.ps1
    - blackmarket-desktop/package.json
    - blackmarket-desktop/src-tauri/Cargo.toml
    - src_tauri/backend/requirements.txt
---

## Overview

BlackMarket AI is a multi-language project with three build targets:

1. **Python package** (`blackmarket-ai`) — built via setuptools from `pyproject.toml`.
2. **Desktop app** — React/Vite frontend + Rust Tauri wrapper that embeds a self-contained Python backend frozen by PyInstaller, packaged as an NSIS Windows installer.
3. **Release source archives** — versioned zip/tar.gz snapshots of the repository tree produced by PowerShell and Bash scripts.

There is no Dockerfile or Makefile; cross-platform orchestration is done through `.github/workflows` plus per-OS shell scripts.

## Key Files

| Area | File(s) | Role |
|---|---|---|
| Python packaging | `pyproject.toml`, `requirements.txt`, `src_tauri/backend/requirements.txt` | Declares dependencies, pytest config, setuptools packages, and the pinned backend runtime requirements |
| Source release archives | `build_release.sh`, `build_release.ps1` | Copies repo contents into a versioned directory, strips caches/logs/dbs/models, writes `VERSION` and `LICENSE`, emits `dist/` tar.gz and `release-output/` zip |
| Desktop frontend | `blackmarket-desktop/package.json`, `vite.config.ts` | Vite + TypeScript build; `tauri:build` invokes Tauri NSIS bundler |
| Desktop Rust/Tauri | `blackmarket-desktop/src-tauri/Cargo.toml`, `tauri.conf.json`, `build.rs` | Rust crate (edition 2024, rust-version 1.90), Tauri 2.12.6, staticlib + cdylib + rlib outputs |
| Backend freeze | `scripts/build_windows_backend.ps1` | Creates a temp venv, installs `src_tauri/backend/requirements.txt` + `pyinstaller==6.14.2`, freezes `src_tauri/backend/main.py` into `BlackMarketBackend.exe`, runs `--check-imports`, copies into `src-tauri/resources/backend/` |
| Installer assembly | `scripts/build_windows_installer.ps1` | Calls backend freeze → `npm ci` → `npm run build` → `npm run tauri:build` |
| CI release pipeline | `.github/workflows/desktop-release.yml` | Tag-triggered (`v*`) workflow on `windows-latest`; builds, installs, smoke-tests health endpoint, uninstalls, generates checksum + manifest, drafts GitHub Release |
| CI benchmark | `.github/workflows/assistant-outcome-benchmark.yml` | PR/scheduled job running `benchmarks.assistant_outcomes.evaluate` against a fixed dataset |
| Version verification | `scripts/verify_release_version.py` | Enforced by CI to ensure tag matches product version in `tauri.conf.json` |
| Manifest generation | `scripts/write_release_manifest.ps1` | Produces `release-output/release-manifest.json` and `release-output/installer.sha256` |
| Unix install/run | `install_unix.sh`, `run_unix.sh`, `test_unix.sh`, `START_BLACKMARKET.bat`, `CHECK_BLACKMARKET.bat` | Convenience entry points for local development |

## Architecture & Conventions

### Versioning

- The desktop product version lives in two places: `blackmarket-desktop/src-tauri/Cargo.toml` (`version = "1.0.0"`) and `blackmarket-desktop/package.json` (`version": "1.0.0"`).
- `pyproject.toml` also declares `version = "1.0.0"` for the pip-installable package.
- CI enforces that the Git tag (`GITHUB_REF_NAME`) equals `v$($config.version)` read from `tauri.conf.json` before building; mismatches abort the release.
- Local release scripts accept a `$Version` parameter (default `1.0.0`) and write it into both `VERSION` and `LICENSE` inside the archive.

### Python Build

- `pyproject.toml` uses `setuptools.build_meta` with `requires-python = ">=3.12"`.
- Packages are explicitly enumerated under `[tool.setuptools] packages = [...]`, including `src_tauri.backend.api.routes` and websocket subpackages.
- Optional `dev` extras pull in `pytest` and `pytest-asyncio`; pytest is configured with `asyncio_mode = "auto"` and `testpaths = ["tests"]`.
- The Tauri backend has its own `src_tauri/backend/requirements.txt` used by both CI and the PyInstaller freeze step.

### Desktop App Build

The Windows installer flow is strictly sequential:

1. `scripts/build_windows_backend.ps1` — requires Python 3.12 on the build machine, creates an isolated venv, installs pinned deps, freezes the backend with PyInstaller 6.14.2 using explicit `--hidden-import` entries for uvicorn loops/protocols/lifespan, collects scipy array API compat and xgboost binaries/data, then runs the generated exe with `--check-imports` as a smoke test.
2. `scripts/build_windows_installer.ps1` — calls the backend script, then `npm ci`, `npm run build` (tsc + vite), then `npm run tauri:build` which resolves to `tauri build --bundles nsis`.
3. The resulting NSIS installer is at `blackmarket-desktop/src-tauri/target/release/bundle/nsis/*.exe`.

Node toolchain is pinned to Node.js 22.12.0 in CI; frontend linting uses oxlint (`oxlintrc.json`); tests run via `node --experimental-strip-types --test src/services/*.test.ts`.

### CI Pipelines

- **`desktop-release.yml`**: Triggered by `push` tags matching `v*`. Runs on `windows-latest` with a 90-minute timeout. Steps:
  - Checkout tagged source (`fetch-depth: 0`).
  - Set up Python 3.12, Node 22.12.0 (cached via `package-lock.json`), Rust stable.
  - Run `scripts/verify_release_version.py` and compare `GITHUB_REF_NAME` to `v$(tauri.conf.json.version)`.
  - Build installer via `./scripts/build_windows_installer.ps1`.
  - Install the NSIS exe silently (`/S`), poll `http://127.0.0.1:8765/health` until `backend_ready`, `database_connected`, and `websocket_connected` are all true within 3 minutes.
  - Verify the process exits cleanly after closing the main window and that `BlackMarketBackend` is not left running.
  - Verify uninstaller exists and leaves no orphan processes.
  - Generate `release-manifest.json` + `installer.sha256` via `scripts/write_release_manifest.ps1`.
  - Upload artifacts (`*.exe`, manifest, sha256) with 30-day retention.
  - Create a draft GitHub Release (`gh release create ... --draft --verify-tag`) attaching the installer and metadata files, title derived from `tauri.conf.json.version`, notes from `docs/RELEASE_NOTES.md`.

- **`assistant-outcome-benchmark.yml`**: Runs on PRs to `black-market-ai-beta`, manual dispatch, and weekly cron (`17 4 * * 1`). Installs backend deps from `src_tauri/backend/requirements.txt`, executes `benchmarks.assistant_outcomes.evaluate` with an optional baseline report and `--enforce-promotion`, uploads the JSON artifact with 90-day retention.

- **`desktop-ui-checks.yml`**: Exists but was not examined here.

### Release Artifacts

Two distinct artifact types exist:

1. **Source archives** (`build_release.sh` / `build_release.ps1`):
   - Exclude patterns include `.git`, `.claude`, `.vscode`, `.idea`, `node_modules`, `venv`/`.venv`/`env`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.nox`, `target`, `build`, `tests`, `backups`, `cache`, `data`, `historical`, `logs`, `release-output`, `.db`/`.sqlite`/`.sqlite3`, `.joblib`, `.pkl`, `.pem`, `.key`, `.secret`, `.log`, `.pyc`, `.pyo`, `.tmp`, `.temp`, `.DS_Store`, `Thumbs.db`, `.env.*` (except `.env.example`).
   - Output: `dist/blackmarket-ai-${VERSION}.tar.gz` (Unix) and `release-output/blackmarket-ai-${VERSION}.zip` (Windows).
   - Each archive contains a `VERSION` file and a `LICENSE` file with the hardcoded text "Local Paper Trading Research System" and "Paper trading only."

2. **Desktop installer artifacts** (CI):
   - NSIS `.exe` installer.
   - `release-output/installer.sha256`.
   - `release-output/release-manifest.json`.

### Constraints Enforced by Code

- Python version is pinned to 3.12 everywhere: `pyproject.toml` (`requires-python = ">=3.12"`), CI (`actions/setup-python@v5` with `python-version: "3.12"`), and `scripts/build_windows_backend.ps1` (explicitly looks for `py -3.12` and throws if absent).
- PyInstaller is pinned to `6.14.2` in the backend freeze script.
- Tauri is pinned to `2.12.6` in `Cargo.toml`; Node is pinned to `22.12.0` in CI.
- Release tags must match the product version declared in `tauri.conf.json`; CI throws on mismatch.
- Existing releases are never overwritten: `build_release.ps1` throws if the versioned output path already exists.
- The installer smoke test asserts that the bundled backend becomes healthy on port 8765 and that no `BlackMarketBackend` process remains after shutdown/uninstall.
- The benchmark workflow supports `--enforce-promotion` when a baseline report is supplied, gating assistant outcome regressions.