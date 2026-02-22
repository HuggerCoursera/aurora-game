"""Refinement processor — raw to refined conversion."""

from __future__ import annotations

from aurora.state import GameState
from aurora.models.resources import ResourceType, RESOURCE_PROPERTIES
from aurora.models.colony import InstallationType


BASE_REFINE_RATE = 15.0  # tons per refinery per year


class RefinementProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            refinery_count = colony.state_installations.get(InstallationType.REFINERY, 0)
            if refinery_count <= 0:
                continue

            tech_bonus = 1.0 + state.tech_tree.get_effective_bonus("advanced_metallurgy", "refine_bonus")
            tick_fraction = state.tick_days / 365.0
            throughput = refinery_count * BASE_REFINE_RATE * tick_fraction * tech_bonus

            # Prioritize refining the resource with the most raw stockpile
            raw_sorted = sorted(
                colony.stockpile.raw.items(),
                key=lambda kv: kv[1],
                reverse=True,
            )

            remaining = throughput
            for rt, raw_amount in raw_sorted:
                if remaining <= 0:
                    break
                if raw_amount <= 0:
                    continue

                to_refine = min(raw_amount, remaining)
                props = RESOURCE_PROPERTIES[rt]
                efficiency = props["refine_efficiency"]

                # Cryonite bonus
                if rt == ResourceType.CRYONITE:
                    efficiency += state.tech_tree.get_effective_bonus("cryogenic_processing", "cryonite_refine_bonus")
                    efficiency = min(efficiency, 1.0)

                refined_output = to_refine * efficiency

                colony.stockpile.raw[rt] -= to_refine
                colony.stockpile.refined[rt] += refined_output
                remaining -= to_refine

        return events
