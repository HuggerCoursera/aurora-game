# Changelog

All notable changes to Stellar Echoes are documented here. Format follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added
- Unified installation model: private sector can build any installation type (extractors, refineries, factories, farms, consumer factories, shipyards)
- Colony treasury with income tax and corporate tax (0–50% rates)
- System-wide financial sector (`SystemFinance`) with capital allocation across colonies
- Risk-adjusted investment: capital flows proportionally to ROI with risk premium and flow caps
- Ships: freighter, tanker, passenger classes with fuel, crew, maintenance
- Shipyard installation type for ship construction (state + private yards contribute)
- Intra-system trade routes with global freight rate
- Private trade route establishment (autonomous when profitable)
- Colony selection command (`select`)
- Tax rate commands (`tax income`, `tax corporate`)
- Ship and trade commands (`ships`, `trade`, `trade add`, `trade assign`, `shipbuild`)
- System finance overview command (`finance`)
- 78 new tests (191 total) covering private sector, treasury, system finance, divestment, ships, shipyard, trade, unified production

### Changed
- Private sector replaces old civilian sectors (agriculture/consumer goods/processing → unified `PrivateSector` with typed `PrivateInstallations`)
- `colony.installations` renamed to `colony.state_installations` throughout
- Divestment: percentage-based decay with 30-tick grace period (was fixed 1-per-10-ticks)
- Liquidation: divested installations recover 50% build cost to system capital pool
- Factory capacity shared between state and private with owner-priority + idle crossover
- Extraction and refinement processors count both state and private installations
- Tick pipeline expanded: extraction → refinement → decay → economy → shipyard → production → trade → research → population
- Version bumped to v0.2

### Removed
- `CivilianSectorType` enum (AGRICULTURE, CONSUMER_GOODS, PROCESSING)
- `CivilianSector` dataclass (replaced by `PrivateSector` + `PrivateInstallations`)

## [0.1.1] — 2026-02-20

### Fixed
- Civilian economy collapse: labor cost in profitability calculation was not scaled by tick_fraction, making it ~180x too large relative to per-tick revenue — sectors appeared unprofitable even when producing well
- Capital decay threshold increased from 10 to 20 unprofitable ticks, giving sectors more resilience against temporary downturns

### Changed
- Civilian installation cost reduced from 50 to 20 resource-equivalent units, allowing organic civilian growth within reasonable timeframes
- Starting civilian sectors now begin with modest accumulated capital (agriculture: 5, consumer goods: 3, processing: 2)

## [0.1.0] — 2026-02-20

### Added
- Tick-based simulation engine with configurable time increments (default 5 days)
- Procedural star system generation (1 star, 4–8 planets, 0–3 moons each) with seeded RNG
- 6 original resources: Ferrite, Cryonite, Stellarium, Polymers, Gravitite, Exotics
- Raw/refined resource processing with per-resource refining efficiency
- Stellarium fuel cell decay (2%/tick) and Polymer regeneration based on habitability
- Demographic population model: age cohorts (children/working-age/elderly), fertility, mortality
- Demographic transition: fertility drifts toward replacement under prosperity, stays high under stress
- Workforce skill tiers: unskilled → skilled → specialist, with training centers and skill decay
- Consumption and morale system: food, life support, consumer goods with Maslow-inspired priority
- Starvation mechanics when food satisfaction drops below 50%
- Autonomous civilian economy: agriculture, consumer goods, processing sectors
- Scarcity-driven market prices with supply/demand elasticity
- Civilian investment: sectors accumulate capital and build installations when profitable
- Capital decay: unprofitable sectors lose installations after 10 consecutive unprofitable ticks
- Labor market with gradual reallocation and wage-based competition between state and civilian sectors
- Mining with geological instability: over-extraction triggers quakes damaging extractors
- Habitability affected by extraction heat (Stellarium/Gravitite worsen, Cryonite improves)
- State installations: extractors, refineries, factories, research labs, training centers
- Factory build queue consuming refined resources proportionally
- Research system with discovery + refinement levels (prototype 50% → perfected 100%)
- Breakthrough/accident risk accumulating during research
- 10-tech initial tech tree across extraction, refinement, production, population, energy
- Unrest events at low morale (<0.3) damaging random installations
- CLI interface with 17 commands (status, system, body, colony, population, economy, market, stockpile, deposits, build, research, tick, set tick, save, load, help, quit)
- JSON save/load with full state serialization
- 94 unit tests covering all simulation processors and serialization round-trips
