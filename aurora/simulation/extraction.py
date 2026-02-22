"""Extraction processor — mining with instability mechanics."""

from __future__ import annotations

import random

from aurora.state import GameState
from aurora.models.resources import RESOURCE_PROPERTIES
from aurora.models.colony import InstallationType


BASE_EXTRACTION_RATE = 10.0  # tons per extractor per year
DEEP_THRESHOLD = 0.5  # deposits deeper than this need Deep Core Mining
INSTABILITY_DAMAGE_EXTRACTORS = 3
INSTABILITY_ACCESS_PENALTY = 0.15


class ExtractionProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            body = state.system.get_body(colony.body_id)
            if not body:
                continue

            extractor_count = colony.state_installations.get(InstallationType.EXTRACTOR, 0)
            if extractor_count <= 0:
                continue

            # Tech bonuses
            tech_bonus = 1.0 + state.tech_tree.get_effective_bonus("efficient_extraction", "extractor_bonus")
            has_deep_mining = state.tech_tree.get_refinement("deep_core_mining") >= 0

            tick_fraction = state.tick_days / 365.0

            for deposit in body.deposits:
                if deposit.quantity <= 0:
                    continue
                if deposit.depth > DEEP_THRESHOLD and not has_deep_mining:
                    continue

                depth_factor = 1.0 if deposit.depth <= DEEP_THRESHOLD else (1.0 - (deposit.depth - DEEP_THRESHOLD))
                yield_amount = (
                    extractor_count * BASE_EXTRACTION_RATE
                    * deposit.accessibility * depth_factor
                    * tick_fraction * tech_bonus
                )
                yield_amount = min(yield_amount, deposit.quantity)

                if yield_amount <= 0:
                    continue

                deposit.quantity -= yield_amount
                colony.stockpile.raw[deposit.resource] += yield_amount

                # Accessibility decays gently
                deposit.accessibility = max(0.01, deposit.accessibility - yield_amount * 0.0001)

                # Instability increases
                if deposit.quantity > 0:
                    deposit.instability += yield_amount / deposit.quantity
                    deposit.instability = min(deposit.instability, 1.0)

                # Habitability shift from heat
                props = RESOURCE_PROPERTIES[deposit.resource]
                heat = props["heat_per_unit"] * yield_amount * 0.001
                colony.habitability = max(0.0, min(1.0, colony.habitability - heat))

                # Instability check
                if random.random() < deposit.instability * 0.1:
                    damage = min(INSTABILITY_DAMAGE_EXTRACTORS, colony.state_installations.get(InstallationType.EXTRACTOR, 0))
                    colony.state_installations[InstallationType.EXTRACTOR] -= damage
                    deposit.accessibility = max(0.01, deposit.accessibility - INSTABILITY_ACCESS_PENALTY)
                    deposit.instability *= 0.5  # reset partially
                    events.append(
                        f"Geological event on {body.name}! {damage} extractors damaged, "
                        f"{deposit.resource.name} accessibility reduced."
                    )

        return events
