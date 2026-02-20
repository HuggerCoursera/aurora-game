"""Economy processor — civilian sectors, consumption, morale, market prices."""

from __future__ import annotations

import random

from aurora.state import GameState
from aurora.models.resources import ResourceType
from aurora.models.colony import Colony, InstallationType
from aurora.models.economy import CivilianSectorType

# Constants
FOOD_PER_CAPITA = 0.012
LS_PER_CAPITA = 0.01
CG_PER_CAPITA = 0.008
WORKERS_PER_INSTALLATION = 0.5
INSTALLATION_COST = 20.0
BASE_WAGE = 1.0
BASE_PRICE = 1.0
BASE_CIVILIAN_RATE = 8.0  # tons output per installation per year


class EconomyProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            tick_fraction = state.tick_days / 365.0
            ev = self._process_colony(colony, tick_fraction, state)
            events.extend(ev)
        return events

    def _process_colony(self, colony: Colony, tick_fraction: float, state: GameState) -> list[str]:
        events: list[str] = []
        pop = colony.demographics

        # 1. Update market prices
        self._update_prices(colony, tick_fraction)

        # 2. Civilian processing
        self._civilian_processing(colony, tick_fraction, state)

        # 3. Civilian agriculture — produces food
        food_produced = self._civilian_agriculture(colony, tick_fraction)

        # 4. Civilian consumer goods
        cg_produced = self._civilian_consumer_goods(colony, tick_fraction)

        # 5. Population consumption
        total = pop.total()

        colony.needs.food_demand = total * FOOD_PER_CAPITA * tick_fraction
        colony.needs.food_supply = food_produced

        colony.needs.life_support_demand = total * LS_PER_CAPITA * tick_fraction
        ls_stellarium = min(
            colony.stockpile.refined[ResourceType.STELLARIUM],
            colony.needs.life_support_demand * 0.5,
        )
        ls_cryonite = min(
            colony.stockpile.refined[ResourceType.CRYONITE],
            colony.needs.life_support_demand * 0.5,
        )
        colony.stockpile.refined[ResourceType.STELLARIUM] -= ls_stellarium
        colony.stockpile.refined[ResourceType.CRYONITE] -= ls_cryonite
        colony.needs.life_support_supply = ls_stellarium + ls_cryonite

        colony.needs.consumer_goods_demand = (pop.working_age + pop.elderly) * CG_PER_CAPITA * tick_fraction
        colony.needs.consumer_goods_supply = cg_produced

        # 6. Morale update
        food_sat = colony.needs.food_satisfaction()
        ls_sat = colony.needs.life_support_satisfaction()
        cg_sat = colony.needs.consumer_goods_satisfaction()
        target = food_sat * 0.4 + ls_sat * 0.35 + cg_sat * 0.25
        colony.morale.value += (target - colony.morale.value) * 0.1
        colony.morale.value = max(0.0, min(1.0, colony.morale.value))

        # 7. Starvation
        if food_sat < 0.5:
            starvation = total * (0.5 - food_sat) * 0.1 * tick_fraction
            self._apply_starvation(colony, starvation)
            events.append(f"Starvation at {colony.name}: {starvation:.2f}M deaths.")

        # 8. Compute profitability
        self._compute_profitability(colony, tick_fraction)

        # 9. Labor reallocation
        self._reallocate_labor(colony)

        # 10. Investment
        inv_events = self._civilian_investment(colony)
        events.extend(inv_events)

        # 11. Capital decay
        decay_events = self._capital_decay(colony)
        events.extend(decay_events)

        # 12. Unrest
        if colony.morale.value < 0.3:
            if random.random() < 0.2:
                dmg = self._unrest_damage(colony)
                events.append(f"Unrest at {colony.name}! {dmg} installations damaged.")

        return events

    def _update_prices(self, colony: Colony, tick_fraction: float):
        pop = colony.demographics
        total = pop.total()

        for rt in ResourceType:
            supply = colony.stockpile.raw[rt] + colony.stockpile.refined[rt] + 1.0
            demand = total * 0.005 * tick_fraction + 1.0
            colony.market.resource_prices[rt] = BASE_PRICE * (demand / supply) ** 0.5

        food_demand = total * FOOD_PER_CAPITA * tick_fraction
        agri = colony.get_sector(CivilianSectorType.AGRICULTURE)
        food_supply = (agri.installations if agri else 0) * BASE_CIVILIAN_RATE * tick_fraction + 0.1
        colony.market.food_price = BASE_PRICE * (food_demand / food_supply) ** 0.5

        cg_demand = (pop.working_age + pop.elderly) * CG_PER_CAPITA * tick_fraction
        cg_sector = colony.get_sector(CivilianSectorType.CONSUMER_GOODS)
        cg_supply = (cg_sector.installations if cg_sector else 0) * BASE_CIVILIAN_RATE * tick_fraction + 0.1
        colony.market.consumer_goods_price = BASE_PRICE * (cg_demand / cg_supply) ** 0.5

        total_labor_demand = colony.state_labor_demand() + sum(
            s.employed for s in colony.civilian_sectors
        )
        colony.market.wage_level = BASE_WAGE * (
            total_labor_demand / (colony.workforce.total() + 1.0)
        ) ** 0.3

    def _civilian_processing(self, colony: Colony, tick_fraction: float, state: GameState):
        sector = colony.get_sector(CivilianSectorType.PROCESSING)
        if not sector or sector.installations <= 0:
            return

        from aurora.models.resources import RESOURCE_PROPERTIES
        tech_bonus = 1.0 + state.tech_tree.get_effective_bonus("advanced_metallurgy", "refine_bonus")
        labor_factor = min(sector.employed / max(sector.installations * WORKERS_PER_INSTALLATION, 0.01), 1.0)
        throughput = sector.installations * BASE_CIVILIAN_RATE * tick_fraction * tech_bonus * labor_factor

        raw_sorted = sorted(colony.stockpile.raw.items(), key=lambda kv: kv[1], reverse=True)
        remaining = throughput
        for rt, raw_amount in raw_sorted:
            if remaining <= 0:
                break
            if raw_amount <= 0:
                continue
            to_refine = min(raw_amount, remaining)
            eff = RESOURCE_PROPERTIES[rt]["refine_efficiency"]
            colony.stockpile.raw[rt] -= to_refine
            colony.stockpile.refined[rt] += to_refine * eff
            remaining -= to_refine

    def _civilian_agriculture(self, colony: Colony, tick_fraction: float) -> float:
        sector = colony.get_sector(CivilianSectorType.AGRICULTURE)
        if not sector or sector.installations <= 0:
            return 0.0

        labor_factor = min(sector.employed / max(sector.installations * WORKERS_PER_INSTALLATION, 0.01), 1.0)

        # Consume polymers as input
        polymer_input = sector.installations * 0.5 * tick_fraction
        available_polymers = colony.stockpile.refined[ResourceType.POLYMERS]
        actual_polymer = min(polymer_input, available_polymers)
        input_factor = actual_polymer / max(polymer_input, 0.001)
        colony.stockpile.refined[ResourceType.POLYMERS] -= actual_polymer

        food_output = (
            sector.installations * BASE_CIVILIAN_RATE
            * colony.habitability * labor_factor * input_factor
            * tick_fraction
        )
        return food_output

    def _civilian_consumer_goods(self, colony: Colony, tick_fraction: float) -> float:
        sector = colony.get_sector(CivilianSectorType.CONSUMER_GOODS)
        if not sector or sector.installations <= 0:
            return 0.0

        labor_factor = min(sector.employed / max(sector.installations * WORKERS_PER_INSTALLATION, 0.01), 1.0)

        # Consume ferrite + polymers
        ferrite_input = sector.installations * 0.5 * tick_fraction
        polymer_input = sector.installations * 0.3 * tick_fraction

        actual_ferrite = min(ferrite_input, colony.stockpile.refined[ResourceType.FERRITE])
        actual_polymer = min(polymer_input, colony.stockpile.refined[ResourceType.POLYMERS])
        input_factor = min(
            actual_ferrite / max(ferrite_input, 0.001),
            actual_polymer / max(polymer_input, 0.001),
        )
        colony.stockpile.refined[ResourceType.FERRITE] -= actual_ferrite
        colony.stockpile.refined[ResourceType.POLYMERS] -= actual_polymer

        cg_output = (
            sector.installations * BASE_CIVILIAN_RATE
            * labor_factor * input_factor * tick_fraction
        )
        return cg_output

    def _compute_profitability(self, colony: Colony, tick_fraction: float):
        for sector in colony.civilian_sectors:
            if sector.installations <= 0:
                sector.profitability = 0.0
                continue

            # Labor cost must be per-tick like revenue and input costs
            labor_cost = sector.employed * colony.market.wage_level * tick_fraction

            if sector.sector_type == CivilianSectorType.AGRICULTURE:
                output = sector.installations * BASE_CIVILIAN_RATE * colony.habitability * tick_fraction
                revenue = output * colony.market.food_price
                input_cost = sector.installations * 0.5 * tick_fraction * colony.market.resource_prices.get(ResourceType.POLYMERS, 1.0)
            elif sector.sector_type == CivilianSectorType.CONSUMER_GOODS:
                output = sector.installations * BASE_CIVILIAN_RATE * tick_fraction
                revenue = output * colony.market.consumer_goods_price
                input_cost = (
                    sector.installations * 0.5 * tick_fraction * colony.market.resource_prices.get(ResourceType.FERRITE, 1.0)
                    + sector.installations * 0.3 * tick_fraction * colony.market.resource_prices.get(ResourceType.POLYMERS, 1.0)
                )
            elif sector.sector_type == CivilianSectorType.PROCESSING:
                output = sector.installations * BASE_CIVILIAN_RATE * tick_fraction
                avg_price = sum(colony.market.resource_prices.values()) / len(colony.market.resource_prices)
                revenue = output * avg_price * 0.9
                input_cost = output * avg_price * 0.5
            else:
                revenue = 0.0
                input_cost = 0.0

            profit = revenue - input_cost - labor_cost
            sector.profitability = profit / max(sector.installations, 1)

            if sector.profitability < 0:
                sector.unprofitable_ticks += 1
            else:
                sector.unprofitable_ticks = 0

    def _reallocate_labor(self, colony: Colony):
        available_civilian = max(0.0, colony.workforce.total() - colony.state_labor_demand())
        if available_civilian <= 0:
            for s in colony.civilian_sectors:
                s.employed = 0.0
            return

        total_weight = sum(max(s.profitability + 1.0, 0.1) * max(s.installations, 1) for s in colony.civilian_sectors)
        if total_weight <= 0:
            return

        for sector in colony.civilian_sectors:
            weight = max(sector.profitability + 1.0, 0.1) * max(sector.installations, 1)
            target = available_civilian * (weight / total_weight)
            target = min(target, sector.installations * WORKERS_PER_INSTALLATION)
            sector.employed += (target - sector.employed) * 0.05
            sector.employed = max(0.0, sector.employed)

    def _civilian_investment(self, colony: Colony) -> list[str]:
        events = []
        for sector in colony.civilian_sectors:
            if sector.profitability > 0:
                sector.accumulated_capital += sector.profitability * 0.5

            if sector.accumulated_capital >= INSTALLATION_COST:
                # Check if resources available
                ferrite_needed = 10.0
                if colony.stockpile.refined[ResourceType.FERRITE] >= ferrite_needed:
                    colony.stockpile.refined[ResourceType.FERRITE] -= ferrite_needed
                    sector.installations += 1
                    sector.accumulated_capital -= INSTALLATION_COST
                    events.append(
                        f"Civilian {sector.sector_type.name.lower()} sector built a new installation at {colony.name}."
                    )
        return events

    def _capital_decay(self, colony: Colony) -> list[str]:
        events = []
        for sector in colony.civilian_sectors:
            if sector.unprofitable_ticks >= 20 and sector.installations > 0:
                sector.installations -= 1
                sector.unprofitable_ticks = 0
                events.append(
                    f"Civilian {sector.sector_type.name.lower()} installation abandoned at {colony.name}."
                )
        return events

    def _apply_starvation(self, colony: Colony, deaths: float):
        total = colony.demographics.total()
        if total <= 0:
            return
        # Distribute deaths proportionally across cohorts
        child_share = colony.demographics.children / total
        working_share = colony.demographics.working_age / total
        elderly_share = colony.demographics.elderly / total

        colony.demographics.children = max(0, colony.demographics.children - deaths * child_share)
        colony.demographics.working_age = max(0, colony.demographics.working_age - deaths * working_share)
        colony.demographics.elderly = max(0, colony.demographics.elderly - deaths * elderly_share)

        # Also reduce workforce proportionally
        wf_total = colony.workforce.total()
        if wf_total > 0 and deaths * working_share > 0:
            wf_deaths = deaths * working_share
            wf_ratio = wf_deaths / wf_total
            colony.workforce.unskilled = max(0, colony.workforce.unskilled - colony.workforce.unskilled * wf_ratio)
            colony.workforce.skilled = max(0, colony.workforce.skilled - colony.workforce.skilled * wf_ratio)
            colony.workforce.specialist = max(0, colony.workforce.specialist - colony.workforce.specialist * wf_ratio)

    def _unrest_damage(self, colony: Colony) -> int:
        damage_count = random.randint(1, 3)
        damaged = 0
        all_targets = []

        for it, count in colony.installations.items():
            for _ in range(count):
                all_targets.append(("state", it))
        for sector in colony.civilian_sectors:
            for _ in range(sector.installations):
                all_targets.append(("civilian", sector))

        if not all_targets:
            return 0

        random.shuffle(all_targets)
        for target in all_targets[:damage_count]:
            if target[0] == "state":
                it = target[1]
                if colony.installations[it] > 0:
                    colony.installations[it] -= 1
                    damaged += 1
            else:
                sector = target[1]
                if sector.installations > 0:
                    sector.installations -= 1
                    damaged += 1

        return damaged
