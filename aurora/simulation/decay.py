"""Decay processor — volatile resource decay and polymer regeneration."""

from __future__ import annotations

from aurora.state import GameState
from aurora.models.resources import ResourceType, RESOURCE_PROPERTIES

BASE_POLYMER_REGEN = 5.0  # tons per year at habitability 1.0


class DecayProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            tick_fraction = state.tick_days / 365.0

            # Stellarium decay
            decay_rate = RESOURCE_PROPERTIES[ResourceType.STELLARIUM]["decay_rate"]
            containment_reduction = state.tech_tree.get_effective_bonus(
                "stellarium_containment", "stellarium_decay_reduction"
            )
            effective_decay = decay_rate * (1.0 - containment_reduction)

            current = colony.stockpile.refined[ResourceType.STELLARIUM]
            if current > 0 and effective_decay > 0:
                lost = current * effective_decay
                colony.stockpile.refined[ResourceType.STELLARIUM] = max(0.0, current - lost)
                if lost > 1.0:
                    events.append(f"Stellarium decay: {lost:.1f} tons lost at {colony.name}.")

            # Polymer regeneration
            regen = BASE_POLYMER_REGEN * colony.habitability * tick_fraction
            colony.stockpile.raw[ResourceType.POLYMERS] += regen

        return events
