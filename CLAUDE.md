# Stellar Echoes — Developer Guide

## Project Overview

CLI space simulation game (v0.2). Player governs the state sector (extractors, refineries, factories, labs, training centers) while a unified private economy invests autonomously in any installation type based on profitability. System-level finance allocates capital across colonies, and ships enable intra-system trade.

### Architecture

- **`aurora/models/`** — Data models with `to_dict()`/`from_dict()` serialization. All enums serialize as `.name` strings.
  - `colony.py` — Colony, InstallationType, Demographics, Workforce, Morale, BuildOrder, ShipBuildOrder
  - `economy.py` — PrivateSector, PrivateInstallations, Treasury, SystemFinance, Market
  - `ships.py` — ShipClass, ShipDesign, Ship, TradeRoute, DEFAULT_SHIP_DESIGNS
  - `resources.py` — ResourceType, ResourceStockpile, ResourceDeposit
- **`aurora/simulation/`** — Tick processors run in fixed order: extraction → refinement → decay → economy → shipyard → production → trade → research → population. Each returns `list[str]` event messages.
  - `shipyard.py` — Ship construction using state + private shipyard installations
  - `trade.py` — Intra-system trade routes, freight rate, cargo/fuel/profit
- **`aurora/generation/`** — Procedural star system generator. Seeded RNG for determinism.
- **`aurora/cli/`** — Command dispatch (`app.py`), implementations (`commands.py`), text tables (`display.py`).
- **`aurora/state.py`** — `GameState` top-level container with JSON save/load. Includes `system_finance`, `ships`, `trade_routes`, `ship_designs`.

### Key Patterns

- Population is millions (floats), not headcounts. `Demographics.total()` returns millions.
- Resources have raw/refined split. Shared stockpile — state and private sectors both draw from it.
- **Unified private sector**: `PrivateSector` holds `PrivateInstallations` per installation type. Private sector can build any type (extractors, refineries, factories, farms, consumer factories, shipyards). Investment flows to highest risk-adjusted ROI.
- **System-level finance**: `SystemFinance` manages a global `capital_pool` that allocates capital across colonies proportionally by risk-adjusted ROI, with flow caps and risk premium.
- **Treasury per colony**: income tax (on wages) + corporate tax (on profits) fund state operations. Negative balance degrades state productivity and installations.
- **Ships and trade**: `Ship` models (freighter/tanker/passenger) enable intra-system freight. Global `freight_rate` decreases with more private ships. `TradeRoute` transfers cargo between colonies.
- **Divestment**: 30-tick grace period, then percentage-based decay (0.3%+0.05%/tick, cap 2%). 50% build cost recovered as liquidation value to system capital pool.
- Research has refinement levels 0–100. Prototype (0) = 50% effectiveness, perfected (100) = 100%.
- Habitability affected by extraction heat. Cryonite mining improves it, Stellarium worsens it.

### Running

```bash
# Tests
powershell -Command ".venv\Scripts\python.exe -m pytest tests/ -v 2>&1"

# Play
powershell -Command ".venv\Scripts\python.exe -m aurora 2>&1"
```

### Dependencies

Runtime: Python 3.9+ stdlib only (no external deps).
Dev: pytest (installed in venv).

### Changelog

**Always update `CHANGELOG.md`** when making user-visible changes (new features, bug fixes, balance tweaks, removed mechanics). Follow [Keep a Changelog](https://keepachangelog.com/) format. Group entries under Added/Changed/Fixed/Removed. Add an `[Unreleased]` section for in-progress work; promote it to a versioned section on release.

---

## Development Environment Notes

### Running Commands (Windows + Russian Locale)

This project runs on Windows 10 with a Russian locale. Terminal tools (Claude Code, CI runners, etc.) must account for several pitfalls:

1. **Always use PowerShell to invoke Python**, not bare `bash` or `cmd /c`. The bash layer cannot resolve Windows-style paths (`D:\...`) and `cmd /c` swallows stdout from subprocesses.


2. **PowerShell treats Python stderr as an error.** Python logging writes to stderr, which makes PowerShell report `NativeCommandError` and exit code 1 even when the script succeeds. Append `2>&1` to merge streams and check actual output instead of trusting the exit code.

3. **Russian text in file paths causes mojibake.** Output filenames contain Cyrillic (e.g. `просч_по_дате_...`). When running from non-UTF-8 terminals, these paths render as `?` sequences. The files are valid — only the terminal display is corrupted. Use `chcp 65001` in cmd or `[Console]::OutputEncoding = [Text.Encoding]::UTF8` in PowerShell if readable output is needed.

4. **Virtual environment path.** Always use the local venv:
   ```
   .venv\Scripts\python.exe
   ```
   Do not use system Python or bare `python` — dependencies (openpyxl, tqdm) are installed only in the venv.
