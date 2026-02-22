"""Production processor — state factories build installations."""

from __future__ import annotations

from aurora.state import GameState
from aurora.models.colony import InstallationType, INSTALLATION_BUILD_COSTS

BASE_BUILD_RATE = 10.0  # build points per factory per year
BUILD_POINTS_PER_INSTALLATION = 100.0


class ProductionProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            factory_count = colony.state_installations.get(InstallationType.FACTORY, 0)
            if factory_count <= 0 or not colony.build_queue:
                continue

            tick_fraction = state.tick_days / 365.0
            tech_bonus = 1.0 + state.tech_tree.get_effective_bonus("automated_assembly", "factory_bonus")
            cost_reduction = state.tech_tree.get_effective_bonus("modular_construction", "build_cost_reduction")

            # Morale productivity modifier
            morale = colony.morale.value
            if morale >= 0.8:
                morale_mod = 1.2
            elif morale >= 0.5:
                morale_mod = 1.0
            elif morale >= 0.3:
                morale_mod = 0.8
            else:
                morale_mod = 0.5

            # Labor availability check
            labor_available = colony.workforce.total() - colony.state_labor_demand()
            labor_factor = min(max(labor_available / max(factory_count * 0.5, 0.01), 0.0), 1.0)

            build_points = factory_count * BASE_BUILD_RATE * tick_fraction * tech_bonus * morale_mod * labor_factor

            # Process build queue
            while build_points > 0 and colony.build_queue:
                order = colony.build_queue[0]
                target = BUILD_POINTS_PER_INSTALLATION * (1.0 - cost_reduction)

                # Check resource availability for the build
                costs = INSTALLATION_BUILD_COSTS.get(order.installation_type, {})
                can_afford = True
                for rt, amount in costs.items():
                    needed = amount * (1.0 - cost_reduction)
                    # Resources consumed gradually as progress advances
                    remaining_fraction = 1.0 - (order.progress / target)
                    if colony.stockpile.refined.get(rt, 0) < needed * remaining_fraction * 0.1:
                        can_afford = False
                        break

                if not can_afford:
                    break

                # Consume resources proportional to progress
                progress_added = min(build_points, target - order.progress)
                progress_fraction = progress_added / target

                for rt, amount in costs.items():
                    consume = amount * (1.0 - cost_reduction) * progress_fraction
                    colony.stockpile.refined[rt] = max(0, colony.stockpile.refined.get(rt, 0) - consume)

                order.progress += progress_added
                build_points -= progress_added

                if order.progress >= target:
                    colony.state_installations[order.installation_type] = (
                        colony.state_installations.get(order.installation_type, 0) + 1
                    )
                    order.count -= 1
                    order.progress = 0.0
                    events.append(
                        f"Built {order.installation_type.name} at {colony.name}."
                    )
                    if order.count <= 0:
                        colony.build_queue.pop(0)

        return events
