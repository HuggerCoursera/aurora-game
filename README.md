# Stellar Echoes v0.2

A CLI space simulation game inspired by Aurora 4x's depth-first philosophy, with original mechanics grounded in real demography and economics.

## Features

- **Tick-based simulation** with configurable time increments
- **Procedurally generated star system** — star, planets, moons with distance-based resource distribution
- **6 original resources** (Ferrite, Cryonite, Stellarium, Polymers, Gravitite, Exotics) with raw/refined processing, decay, and environmental effects
- **Demographic population model** — age cohorts (children/working-age/elderly), fertility, mortality, dependency ratio, demographic transition
- **Workforce skill tiers** — unskilled, skilled, specialist with training and decay
- **Unified economy** — state and private sectors compete for resources. Private sector autonomously invests in any installation type (extractors, refineries, factories, farms, consumer factories, shipyards) based on profitability.
- **Treasury and taxation** — income tax and corporate tax fund state operations. Tax rates affect private investment and morale.
- **System-wide capital markets** — private capital flows between colonies chasing the best risk-adjusted returns. 70% retained locally, 30% flows to system pool for reallocation.
- **Scarcity-driven market prices** — supply/demand ratios create price signals driving private investment and labor allocation
- **Consumption and morale** — Maslow-inspired needs hierarchy (food, life support, consumer goods)
- **Mining with geological instability** — over-extraction triggers quakes that damage extractors
- **Research with refinement levels** — techs unlock at prototype quality (50%), improve to 100% with continued investment and risk of breakthroughs/accidents
- **Intra-system trade** — freighters, tankers, and passenger ships move resources and people between colonies
- **Shipyards** — state and private shipyards construct vessels for trade and transport
- **Multi-colony management** — select active colony, manage each independently
- **JSON save/load**

## Quick Start

```bash
# Requires Python 3.9+
python -m venv .venv
.venv\Scripts\pip install pytest

# Run the game
.venv\Scripts\python -m aurora

# Run tests (191 tests)
.venv\Scripts\python -m pytest tests/ -v
```

## Commands

| Command | Description |
|---|---|
| `status` | Date, turn, colony overview, alerts |
| `system` | List star system bodies |
| `body <name>` | Body details and resource deposits |
| `select <colony>` | Set active colony context |
| `colony` | Demographics, workforce, state + private installations, treasury |
| `population` | Detailed age cohorts, fertility, mortality |
| `economy` | Private sector installations, capital pool, freight rate, risk premium |
| `finance` | System-level finance overview (capital pool, freight rate, trade) |
| `market` | Resource prices, supply/demand, wages |
| `stockpile` | Raw and refined resource amounts |
| `deposits` | Mineral deposits with accessibility and instability |
| `build <type> <n>` | Queue installation construction |
| `shipbuild <design>` | Queue ship construction at shipyard |
| `ships` | List all ships |
| `trade` | List trade routes |
| `trade add <origin> <dest> <resource>` | Create a state trade route |
| `trade assign <route> <ship>` | Assign ship to trade route |
| `tax income <rate>` | Set income tax rate (0–50%) |
| `tax corporate <rate>` | Set corporate tax rate (0–50%) |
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
├── models/          # Data models (resources, bodies, colony, economy, ships, research)
├── simulation/      # Tick processors (extraction, refinement, decay, economy,
│                    #   shipyard, production, trade, research, population)
├── generation/      # Procedural star system generator
├── cli/             # Command-line interface
└── state.py         # GameState with save/load
tests/               # 191 tests covering all processors and serialization
```

## Design Philosophy

The player governs the **state sector** — extractors, refineries, factories, labs, training centers. The private economy (farms, consumer factories, extractors, refineries, shipyards, and more) runs itself based on market signals and risk-adjusted ROI. System-wide capital markets allocate investment across colonies. This creates emergent dynamics:

- Over-extract resources → heat rises → habitability drops → food production falls → morale crashes
- Build too many state factories → labor shortage → wages spike → private sectors struggle
- Neglect extraction → raw resources scarce → prices rise → private economy stalls
- Set taxes too high → private investment flees → economic stagnation
- Set taxes too low → treasury runs dry → state installations degrade
- Invest in research → tech bonuses apply to both state and private sectors
- Build ships and trade routes → resources flow between colonies → capital markets respond
