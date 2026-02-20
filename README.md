# Stellar Echoes v0.1

A CLI space simulation game inspired by Aurora 4x's depth-first philosophy, with original mechanics grounded in real demography and economics.

## Features

- **Tick-based simulation** with configurable time increments
- **Procedurally generated star system** — star, planets, moons with distance-based resource distribution
- **6 original resources** (Ferrite, Cryonite, Stellarium, Polymers, Gravitite, Exotics) with raw/refined processing, decay, and environmental effects
- **Demographic population model** — age cohorts (children/working-age/elderly), fertility, mortality, dependency ratio, demographic transition
- **Workforce skill tiers** — unskilled, skilled, specialist with training and decay
- **Autonomous civilian economy** — agriculture, consumer goods, and processing sectors that invest, grow, and shrink based on profitability. Player has zero direct control.
- **Scarcity-driven market prices** — supply/demand ratios create price signals driving civilian investment and labor allocation
- **Consumption and morale** — Maslow-inspired needs hierarchy (food, life support, consumer goods)
- **Mining with geological instability** — over-extraction triggers quakes that damage extractors
- **Research with refinement levels** — techs unlock at prototype quality (50%), improve to 100% with continued investment and risk of breakthroughs/accidents
- **JSON save/load**

## Quick Start

```bash
# Requires Python 3.9+
python -m venv .venv
.venv\Scripts\pip install pytest

# Run the game
.venv\Scripts\python -m aurora

# Run tests (94 tests)
.venv\Scripts\python -m pytest tests/ -v
```

## Commands

| Command | Description |
|---|---|
| `status` | Date, turn, colony overview, alerts |
| `system` | List star system bodies |
| `body <name>` | Body details and resource deposits |
| `colony` | Demographics, workforce, installations |
| `population` | Detailed age cohorts, fertility, mortality |
| `economy` | Civilian sectors, employment, profitability |
| `market` | Resource prices, supply/demand, wages |
| `stockpile` | Raw and refined resource amounts |
| `deposits` | Mineral deposits with accessibility and instability |
| `build <type> <n>` | Queue installation construction |
| `research [tech_id]` | Show tech tree or set active research |
| `tick [n]` | Advance simulation (default 1 tick) |
| `set tick <days>` | Change tick duration |
| `save [name]` | Save game to JSON |
| `load <name>` | Load saved game |
| `help` | List all commands |
| `quit` | Exit |

## Project Structure

```
aurora/
├── models/          # Data models (resources, bodies, colony, economy, research)
├── simulation/      # Tick processors (extraction, refinement, decay, economy,
│                    #   production, research, population)
├── generation/      # Procedural star system generator
├── cli/             # Command-line interface
└── state.py         # GameState with save/load
tests/               # 94 tests covering all processors and serialization
```

## Design Philosophy

The player governs the **state sector** — extractors, refineries, factories, labs, training centers. The civilian economy (agriculture, consumer goods, processing) runs itself based on market signals. This creates emergent dynamics:

- Over-extract resources → heat rises → habitability drops → food production falls → morale crashes
- Build too many state factories → labor shortage → wages spike → civilian sectors struggle
- Neglect extraction → raw resources scarce → prices rise → civilian economy stalls
- Invest in research → tech bonuses apply to both state and civilian sectors
