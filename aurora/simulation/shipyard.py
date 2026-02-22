"""Shipyard processor — ship construction at colonies with SHIPYARD installations."""

from __future__ import annotations

import uuid

from aurora.state import GameState
from aurora.models.colony import InstallationType
from aurora.models.ships import Ship


BASE_SHIP_BUILD_RATE = 10.0  # build points per shipyard per year


class ShipyardProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            if not colony.ship_build_queue:
                continue

            # Total shipyard capacity: state + private
            state_yards = colony.state_installations.get(InstallationType.SHIPYARD, 0)
            private_yards = colony.private_sector.get(InstallationType.SHIPYARD).count
            total_yards = state_yards + private_yards

            if total_yards <= 0:
                continue

            tick_fraction = state.tick_days / 365.0
            build_points = total_yards * BASE_SHIP_BUILD_RATE * tick_fraction

            while build_points > 0 and colony.ship_build_queue:
                order = colony.ship_build_queue[0]

                # Find design
                design = None
                for d in state.ship_designs:
                    if d.name == order.design_name:
                        design = d
                        break
                if not design:
                    colony.ship_build_queue.pop(0)
                    continue

                target = design.build_points

                # Check resource availability
                if order.progress == 0:
                    can_afford = True
                    for rt, amount in design.build_cost.items():
                        if colony.stockpile.refined.get(rt, 0) < amount:
                            can_afford = False
                            break
                    if not can_afford:
                        break
                    # Consume resources upfront
                    for rt, amount in design.build_cost.items():
                        colony.stockpile.refined[rt] -= amount

                progress_added = min(build_points, target - order.progress)
                order.progress += progress_added
                build_points -= progress_added

                if order.progress >= target:
                    ship = Ship(
                        id=str(uuid.uuid4())[:8],
                        design_name=design.name,
                        owner=order.owner,
                        home_colony_id=colony.id,
                    )
                    state.ships.append(ship)
                    colony.ship_build_queue.pop(0)
                    events.append(f"Ship {design.name} ({order.owner}) completed at {colony.name}.")

        return events
