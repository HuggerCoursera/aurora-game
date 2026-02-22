"""Population processor — demographics, reproduction, aging, training."""

from __future__ import annotations

from aurora.state import GameState
from aurora.models.colony import InstallationType

BASE_TRAINING_RATE = 2.0  # millions per center per year
SKILL_DECAY_RATE = 0.01  # per tick, fraction of unsupported specialists


class PopulationProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            tick_fraction = state.tick_days / 365.0
            demo = colony.demographics
            wf = colony.workforce

            # 1. Births
            infant_mort_modifier = 1.0 + 2.0 * (1.0 - colony.needs.life_support_satisfaction())
            effective_infant_mortality = min(demo.infant_mortality * infant_mort_modifier, 0.5)
            new_births = (
                (demo.working_age / 2.0)
                * (demo.fertility_rate / 30.0)
                * tick_fraction
                * (1.0 - effective_infant_mortality)
            )
            new_births = max(0.0, new_births)
            demo.children += new_births

            # 2. Aging
            child_to_working = demo.children * tick_fraction / 16.0
            working_to_elderly = demo.working_age * tick_fraction / 49.0

            demo.children = max(0.0, demo.children - child_to_working)
            demo.working_age += child_to_working - working_to_elderly
            demo.elderly += working_to_elderly

            # New working-age entrants are unskilled
            wf.unskilled += child_to_working

            # 3. Death (primarily elderly)
            ls_sat = colony.needs.life_support_satisfaction()
            mortality_modifier = 1.0 + 2.0 * (1.0 - ls_sat) + 0.5 * (1.0 - colony.habitability)
            elderly_deaths = demo.elderly * demo.base_mortality * mortality_modifier * tick_fraction
            elderly_deaths = min(elderly_deaths, demo.elderly)
            demo.elderly = max(0.0, demo.elderly - elderly_deaths)

            # Working-age also has small mortality
            working_deaths = demo.working_age * demo.base_mortality * 0.2 * mortality_modifier * tick_fraction
            working_deaths = min(working_deaths, demo.working_age)
            demo.working_age = max(0.0, demo.working_age - working_deaths)

            # Distribute working-age deaths across workforce tiers
            if working_deaths > 0 and wf.total() > 0:
                ratio = working_deaths / wf.total()
                wf.unskilled = max(0, wf.unskilled - wf.unskilled * ratio)
                wf.skilled = max(0, wf.skilled - wf.skilled * ratio)
                wf.specialist = max(0, wf.specialist - wf.specialist * ratio)

            # 4. Fertility adjustment (demographic transition)
            if colony.morale.value > 0.7 and colony.needs.consumer_goods_satisfaction() > 0.8:
                fertility_target = 2.0
            else:
                fertility_target = 3.0
            demo.fertility_rate += (fertility_target - demo.fertility_rate) * 0.01

            # 5. Training
            morale = colony.morale.value
            centers = colony.state_installations.get(InstallationType.TRAINING_CENTER, 0)

            if morale >= 0.3 and centers > 0:
                tech_bonus = 1.0 + state.tech_tree.get_effective_bonus("advanced_training", "training_bonus")
                train_speed = BASE_TRAINING_RATE * centers * tick_fraction * tech_bonus
                if morale < 0.5:
                    train_speed *= 0.5

                # Unskilled → skilled
                upgrade_to_skilled = min(train_speed * 0.7, wf.unskilled)
                wf.unskilled -= upgrade_to_skilled
                wf.skilled += upgrade_to_skilled

                # Skilled → specialist
                upgrade_to_spec = min(train_speed * 0.3, wf.skilled)
                wf.skilled -= upgrade_to_spec
                wf.specialist += upgrade_to_spec

            # 6. Skill decay — specialists degrade without training capacity
            supported_specialists = centers * BASE_TRAINING_RATE * tick_fraction * 0.5
            excess_specialists = max(0, wf.specialist - supported_specialists)
            if excess_specialists > 0:
                decay = excess_specialists * SKILL_DECAY_RATE
                wf.specialist = max(0, wf.specialist - decay)
                wf.skilled += decay

            # Sync workforce total with demographics working_age
            # If workforce drifted, normalize
            wf_total = wf.total()
            if wf_total > 0 and abs(wf_total - demo.working_age) > 0.01:
                scale = demo.working_age / wf_total
                wf.unskilled *= scale
                wf.skilled *= scale
                wf.specialist *= scale

        return events
