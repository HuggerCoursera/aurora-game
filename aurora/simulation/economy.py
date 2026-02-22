"""Economy processor — private sectors, consumption, morale, treasury, capital flow."""

from __future__ import annotations

import random

from aurora.state import GameState
from aurora.models.resources import ResourceType, RESOURCE_PROPERTIES
from aurora.models.colony import Colony, InstallationType, INSTALLATION_BUILD_COSTS
from aurora.models.economy import PrivateInstallations

# Constants
FOOD_PER_CAPITA = 0.012
LS_PER_CAPITA = 0.01
CG_PER_CAPITA = 0.008
WORKERS_PER_INSTALLATION = 0.5
BASE_WAGE = 1.0
BASE_PRICE = 1.0
BASE_CIVILIAN_RATE = 8.0  # tons output per installation per year
MAINTENANCE_PER_INSTALLATION = 0.5  # $ per state installation per tick-year-fraction


class EconomyProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            tick_fraction = state.tick_days / 365.0
            ev = self._process_colony(colony, tick_fraction, state)
            events.extend(ev)

        # System-level capital allocation and risk premium
        self._update_risk_premium(state)
        self._allocate_system_capital(state)

        return events

    def _process_colony(self, colony: Colony, tick_fraction: float, state: GameState) -> list[str]:
        events: list[str] = []
        pop = colony.demographics

        # 1. Update market prices
        self._update_prices(colony, tick_fraction)

        # 2. Private refinery processing
        self._private_processing(colony, tick_fraction, state)

        # 3. Agriculture — produces food (private FARM installations)
        food_produced = self._agriculture(colony, tick_fraction)

        # 4. Consumer goods (private CONSUMER_FACTORY installations)
        cg_produced = self._consumer_goods(colony, tick_fraction)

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

        # Negative treasury morale penalty
        if colony.treasury.balance < 0:
            target -= 0.1

        colony.morale.value += (target - colony.morale.value) * 0.1
        colony.morale.value = max(0.0, min(1.0, colony.morale.value))

        # 7. Starvation
        if food_sat < 0.5:
            starvation = total * (0.5 - food_sat) * 0.1 * tick_fraction
            self._apply_starvation(colony, starvation)
            events.append(f"Starvation at {colony.name}: {starvation:.2f}M deaths.")

        # 8. Treasury: revenue and expenses
        self._process_treasury(colony, tick_fraction)

        # 9. Negative treasury consequences
        if colony.treasury.balance < 0:
            events.extend(self._treasury_penalties(colony, tick_fraction))

        # 10. Compute profitability
        self._compute_profitability(colony, tick_fraction)

        # 11. Capital flow: profits → local + system
        self._capital_flow(colony, tick_fraction, state)

        # 12. Labor reallocation
        self._reallocate_labor(colony)

        # 13. Private investment
        inv_events = self._private_investment(colony, state)
        events.extend(inv_events)

        # 14. Divestment (grace period + percentage decay)
        div_events = self._divestment(colony, state)
        events.extend(div_events)

        # 15. Unrest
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
        farm_pi = colony.private_sector.get(InstallationType.FARM)
        food_supply = farm_pi.count * BASE_CIVILIAN_RATE * tick_fraction + 0.1
        colony.market.food_price = BASE_PRICE * (food_demand / food_supply) ** 0.5

        cg_demand = (pop.working_age + pop.elderly) * CG_PER_CAPITA * tick_fraction
        cf_pi = colony.private_sector.get(InstallationType.CONSUMER_FACTORY)
        cg_supply = cf_pi.count * BASE_CIVILIAN_RATE * tick_fraction + 0.1
        colony.market.consumer_goods_price = BASE_PRICE * (cg_demand / cg_supply) ** 0.5

        total_labor_demand = colony.state_labor_demand() + colony.private_sector.total_employed()
        colony.market.wage_level = BASE_WAGE * (
            total_labor_demand / (colony.workforce.total() + 1.0)
        ) ** 0.3

    def _private_processing(self, colony: Colony, tick_fraction: float, state: GameState):
        """Private refineries process raw → refined."""
        pi = colony.private_sector.get(InstallationType.REFINERY)
        if pi.count <= 0:
            return

        tech_bonus = 1.0 + state.tech_tree.get_effective_bonus("advanced_metallurgy", "refine_bonus")
        labor_factor = min(pi.employed / max(pi.count * WORKERS_PER_INSTALLATION, 0.01), 1.0)
        throughput = pi.count * BASE_CIVILIAN_RATE * tick_fraction * tech_bonus * labor_factor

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

    def _agriculture(self, colony: Colony, tick_fraction: float) -> float:
        pi = colony.private_sector.get(InstallationType.FARM)
        if pi.count <= 0:
            return 0.0

        labor_factor = min(pi.employed / max(pi.count * WORKERS_PER_INSTALLATION, 0.01), 1.0)

        polymer_input = pi.count * 0.5 * tick_fraction
        available_polymers = colony.stockpile.refined[ResourceType.POLYMERS]
        actual_polymer = min(polymer_input, available_polymers)
        input_factor = actual_polymer / max(polymer_input, 0.001)
        colony.stockpile.refined[ResourceType.POLYMERS] -= actual_polymer

        food_output = (
            pi.count * BASE_CIVILIAN_RATE
            * colony.habitability * labor_factor * input_factor
            * tick_fraction
        )
        return food_output

    def _consumer_goods(self, colony: Colony, tick_fraction: float) -> float:
        pi = colony.private_sector.get(InstallationType.CONSUMER_FACTORY)
        if pi.count <= 0:
            return 0.0

        labor_factor = min(pi.employed / max(pi.count * WORKERS_PER_INSTALLATION, 0.01), 1.0)

        ferrite_input = pi.count * 0.5 * tick_fraction
        polymer_input = pi.count * 0.3 * tick_fraction

        actual_ferrite = min(ferrite_input, colony.stockpile.refined[ResourceType.FERRITE])
        actual_polymer = min(polymer_input, colony.stockpile.refined[ResourceType.POLYMERS])
        input_factor = min(
            actual_ferrite / max(ferrite_input, 0.001),
            actual_polymer / max(polymer_input, 0.001),
        )
        colony.stockpile.refined[ResourceType.FERRITE] -= actual_ferrite
        colony.stockpile.refined[ResourceType.POLYMERS] -= actual_polymer

        cg_output = (
            pi.count * BASE_CIVILIAN_RATE
            * labor_factor * input_factor * tick_fraction
        )
        return cg_output

    def _process_treasury(self, colony: Colony, tick_fraction: float):
        """Collect taxes and pay state expenses."""
        t = colony.treasury

        # Revenue: income tax on all wages + corporate tax on private profits
        total_employed = colony.state_labor_demand() + colony.private_sector.total_employed()
        total_wages = total_employed * colony.market.wage_level * tick_fraction
        income_tax = total_wages * t.income_tax_rate

        corporate_profit = sum(
            max(pi.profitability, 0) * pi.count
            for pi in colony.private_sector.installations.values()
        )
        corporate_tax = corporate_profit * t.corporate_tax_rate

        t.last_revenue = income_tax + corporate_tax
        t.balance += t.last_revenue

        # Expenses: state wages + maintenance
        state_wages = colony.state_labor_demand() * colony.market.wage_level * tick_fraction
        total_state_inst = sum(colony.state_installations.values())
        maintenance = total_state_inst * MAINTENANCE_PER_INSTALLATION * tick_fraction
        t.last_expenses = state_wages + maintenance
        t.balance -= t.last_expenses

    def _treasury_penalties(self, colony: Colony, tick_fraction: float) -> list[str]:
        """Apply penalties for negative treasury balance."""
        events = []
        if colony.treasury.balance < -50:
            # State installations degrade 1%/tick
            for it in list(colony.state_installations.keys()):
                count = colony.state_installations[it]
                if count > 0:
                    lost = max(1, round(count * 0.01))
                    colony.state_installations[it] = max(0, count - lost)
                    if lost > 0:
                        events.append(f"Treasury crisis at {colony.name}: {lost} {it.name} fell into disrepair.")
        return events

    def _compute_profitability(self, colony: Colony, tick_fraction: float):
        for it, pi in colony.private_sector.installations.items():
            if pi.count <= 0:
                pi.profitability = 0.0
                continue

            labor_cost = pi.employed * colony.market.wage_level * tick_fraction

            if it == InstallationType.FARM:
                output = pi.count * BASE_CIVILIAN_RATE * colony.habitability * tick_fraction
                revenue = output * colony.market.food_price
                input_cost = pi.count * 0.5 * tick_fraction * colony.market.resource_prices.get(ResourceType.POLYMERS, 1.0)
            elif it == InstallationType.CONSUMER_FACTORY:
                output = pi.count * BASE_CIVILIAN_RATE * tick_fraction
                revenue = output * colony.market.consumer_goods_price
                input_cost = (
                    pi.count * 0.5 * tick_fraction * colony.market.resource_prices.get(ResourceType.FERRITE, 1.0)
                    + pi.count * 0.3 * tick_fraction * colony.market.resource_prices.get(ResourceType.POLYMERS, 1.0)
                )
            elif it == InstallationType.REFINERY:
                output = pi.count * BASE_CIVILIAN_RATE * tick_fraction
                avg_price = sum(colony.market.resource_prices.values()) / len(colony.market.resource_prices)
                revenue = output * avg_price * 0.9
                input_cost = output * avg_price * 0.5
            elif it == InstallationType.EXTRACTOR:
                revenue = pi.count * 10.0 * tick_fraction * 0.5 * sum(colony.market.resource_prices.values()) / len(colony.market.resource_prices)
                input_cost = 0.0
            elif it == InstallationType.FACTORY:
                revenue = pi.count * 5.0 * tick_fraction  # contract work estimate
                input_cost = pi.count * 2.0 * tick_fraction
            elif it == InstallationType.SHIPYARD:
                revenue = pi.count * 4.0 * tick_fraction  # ship construction demand
                input_cost = pi.count * 1.5 * tick_fraction
            else:
                # RESEARCH_LAB, TRAINING_CENTER — naturally unprofitable
                revenue = 0.0
                input_cost = 0.0

            profit = revenue - input_cost - labor_cost
            # Diminishing returns
            profit *= 1.0 / (1.0 + 0.03 * pi.count)
            pi.profitability = profit / max(pi.count, 1)

            if pi.profitability < 0:
                pi.unprofitable_ticks += 1
            else:
                pi.unprofitable_ticks = 0

    def _capital_flow(self, colony: Colony, tick_fraction: float, state: GameState):
        """After-tax profits flow to local capital and system pool."""
        corporate_profit = sum(
            max(pi.profitability, 0) * pi.count
            for pi in colony.private_sector.installations.values()
        )
        after_tax = corporate_profit * (1 - colony.treasury.corporate_tax_rate)

        # 70% local, 30% system
        colony.local_capital += after_tax * 0.70
        state.system_finance.capital_pool += after_tax * 0.30

    def _reallocate_labor(self, colony: Colony):
        available_civilian = max(0.0, colony.workforce.total() - colony.state_labor_demand())
        all_pi = [(it, pi) for it, pi in colony.private_sector.installations.items() if pi.count > 0]
        if available_civilian <= 0 or not all_pi:
            for pi in colony.private_sector.installations.values():
                pi.employed = 0.0
            return

        total_weight = sum(max(pi.profitability + 1.0, 0.1) * max(pi.count, 1) for _, pi in all_pi)
        if total_weight <= 0:
            return

        for _, pi in all_pi:
            weight = max(pi.profitability + 1.0, 0.1) * max(pi.count, 1)
            target = available_civilian * (weight / total_weight)
            target = min(target, pi.count * WORKERS_PER_INSTALLATION)
            pi.employed += (target - pi.employed) * 0.05
            pi.employed = max(0.0, pi.employed)

    def _estimate_profitability(self, colony: Colony, it: InstallationType, tick_fraction: float) -> float:
        """Estimate per-installation profitability for a given type."""
        existing = colony.private_sector.get(it).count
        labor_cost = WORKERS_PER_INSTALLATION * colony.market.wage_level * tick_fraction

        if it == InstallationType.EXTRACTOR:
            avg_price = sum(colony.market.resource_prices.values()) / len(colony.market.resource_prices)
            revenue = 10.0 * tick_fraction * 0.5 * avg_price
            input_cost = 0.0
        elif it == InstallationType.REFINERY:
            avg_price = sum(colony.market.resource_prices.values()) / len(colony.market.resource_prices)
            revenue = BASE_CIVILIAN_RATE * tick_fraction * avg_price * 0.9
            input_cost = BASE_CIVILIAN_RATE * tick_fraction * avg_price * 0.5
        elif it == InstallationType.FACTORY:
            revenue = 5.0 * tick_fraction
            input_cost = 2.0 * tick_fraction
        elif it == InstallationType.FARM:
            revenue = BASE_CIVILIAN_RATE * colony.habitability * tick_fraction * colony.market.food_price
            input_cost = 0.5 * tick_fraction * colony.market.resource_prices.get(ResourceType.POLYMERS, 1.0)
        elif it == InstallationType.CONSUMER_FACTORY:
            revenue = BASE_CIVILIAN_RATE * tick_fraction * colony.market.consumer_goods_price
            input_cost = (
                0.5 * tick_fraction * colony.market.resource_prices.get(ResourceType.FERRITE, 1.0)
                + 0.3 * tick_fraction * colony.market.resource_prices.get(ResourceType.POLYMERS, 1.0)
            )
        elif it == InstallationType.SHIPYARD:
            revenue = 4.0 * tick_fraction
            input_cost = 1.5 * tick_fraction
        else:
            return 0.0

        profit = revenue - input_cost - labor_cost
        # Corporate tax
        profit *= (1.0 - colony.treasury.corporate_tax_rate)
        # Diminishing returns
        profit *= 1.0 / (1.0 + 0.03 * existing)
        return profit

    def _private_investment(self, colony: Colony, state: GameState) -> list[str]:
        """Private sector invests local_capital into new installations."""
        events = []
        tick_fraction = state.tick_days / 365.0

        if colony.local_capital <= 0:
            return events

        # Find best investment
        best_type = None
        best_roi = 0.0
        investable_types = [
            InstallationType.EXTRACTOR, InstallationType.REFINERY, InstallationType.FACTORY,
            InstallationType.FARM, InstallationType.CONSUMER_FACTORY, InstallationType.SHIPYARD,
        ]

        for it in investable_types:
            roi = self._estimate_profitability(colony, it, tick_fraction)
            if roi > best_roi:
                best_roi = roi
                best_type = it

        if best_type is None or best_roi <= state.system_finance.risk_premium * tick_fraction * 0.1:
            return events

        # Check cost
        costs = INSTALLATION_BUILD_COSTS.get(best_type, {})
        build_cost_total = sum(costs.values())
        if colony.local_capital < build_cost_total:
            return events

        # Check resource availability
        can_afford = True
        for rt, amount in costs.items():
            if colony.stockpile.refined.get(rt, 0) < amount:
                can_afford = False
                break

        if not can_afford:
            return events

        # Build!
        for rt, amount in costs.items():
            colony.stockpile.refined[rt] -= amount
        colony.local_capital -= build_cost_total

        pi = colony.private_sector.get(best_type)
        pi.count += 1
        events.append(f"Private sector built {best_type.name} at {colony.name}.")
        return events

    def _divestment(self, colony: Colony, state: GameState) -> list[str]:
        """Divest unprofitable private installations with grace period + percentage decay."""
        events = []
        for it, pi in list(colony.private_sector.installations.items()):
            if pi.count <= 0 or pi.unprofitable_ticks < 30:
                continue

            # Base 0.3%/tick, +0.05%/tick beyond grace, cap 2%/tick
            excess = pi.unprofitable_ticks - 30
            decay_rate = 0.003 + 0.0005 * excess
            decay_rate = min(decay_rate, 0.02)
            decay_count = max(1, round(pi.count * decay_rate))
            pi.count = max(0, pi.count - decay_count)

            # Liquidation value: 50% of build cost → system capital pool
            costs = INSTALLATION_BUILD_COSTS.get(it, {})
            liquidation_value = sum(costs.values()) * 0.5 * decay_count
            state.system_finance.capital_pool += liquidation_value

            if decay_count > 0:
                events.append(f"Private {it.name} divested ({decay_count}) at {colony.name}.")
                if pi.count <= 0:
                    pi.unprofitable_ticks = 0

        return events

    def _update_risk_premium(self, state: GameState):
        """Adjust risk premium based on system-wide stability."""
        if not state.colonies:
            return
        avg_morale = sum(c.morale.value for c in state.colonies) / len(state.colonies)
        state.system_finance.risk_premium = 2.0 + (1.0 - avg_morale) * 3.0

    def _allocate_system_capital(self, state: GameState):
        """Distribute system capital pool to colonies based on risk-adjusted ROI."""
        pool = state.system_finance.capital_pool
        if pool <= 0:
            return

        tick_fraction = state.tick_days / 365.0
        allocations = {}

        for colony in state.colonies:
            best_roi = 0.0
            investable_types = [
                InstallationType.EXTRACTOR, InstallationType.REFINERY, InstallationType.FACTORY,
                InstallationType.FARM, InstallationType.CONSUMER_FACTORY, InstallationType.SHIPYARD,
            ]
            for it in investable_types:
                roi = self._estimate_profitability(colony, it, tick_fraction)
                best_roi = max(best_roi, roi)

            colony_risk = (1.0 - colony.morale.value) * 2.0
            adjusted_roi = best_roi - state.system_finance.risk_premium * tick_fraction * 0.1 - colony_risk * tick_fraction * 0.1

            if adjusted_roi > 0:
                allocations[colony.id] = adjusted_roi

        if not allocations:
            return

        total_weight = sum(allocations.values())
        for colony_id, roi in allocations.items():
            share = roi / total_weight
            max_flow = pool * 0.10
            amount = min(pool * share, max_flow)
            colony = state.get_colony(colony_id)
            if colony:
                colony.local_capital += amount
                state.system_finance.capital_pool -= amount

    def _apply_starvation(self, colony: Colony, deaths: float):
        total = colony.demographics.total()
        if total <= 0:
            return
        child_share = colony.demographics.children / total
        working_share = colony.demographics.working_age / total
        elderly_share = colony.demographics.elderly / total

        colony.demographics.children = max(0, colony.demographics.children - deaths * child_share)
        colony.demographics.working_age = max(0, colony.demographics.working_age - deaths * working_share)
        colony.demographics.elderly = max(0, colony.demographics.elderly - deaths * elderly_share)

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

        for it, count in colony.state_installations.items():
            for _ in range(count):
                all_targets.append(("state", it))
        for it, pi in colony.private_sector.installations.items():
            for _ in range(pi.count):
                all_targets.append(("private", it))

        if not all_targets:
            return 0

        random.shuffle(all_targets)
        for target in all_targets[:damage_count]:
            if target[0] == "state":
                it = target[1]
                if colony.state_installations[it] > 0:
                    colony.state_installations[it] -= 1
                    damaged += 1
            else:
                it = target[1]
                pi = colony.private_sector.get(it)
                if pi.count > 0:
                    pi.count -= 1
                    damaged += 1

        return damaged
