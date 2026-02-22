"""Research processor — discovery, refinement, breakthroughs."""

from __future__ import annotations

import random

from aurora.state import GameState
from aurora.models.colony import InstallationType
from aurora.models.research import ResearchProject

BASE_IP_RATE = 5.0  # insight points per lab per year
REFINEMENT_COST_BASE = 50.0  # IP per refinement point, increases with level


class ResearchProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []
        for colony in state.colonies:
            if not colony.active_research:
                continue

            tech = state.tech_tree.get_tech(colony.active_research)
            if not tech:
                continue

            if not state.tech_tree.prerequisites_met(tech.id):
                continue

            lab_count = colony.state_installations.get(InstallationType.RESEARCH_LAB, 0)
            if lab_count <= 0:
                continue

            tick_fraction = state.tick_days / 365.0

            # Morale modifier
            morale = colony.morale.value
            if morale >= 0.8:
                morale_mod = 1.2
            elif morale >= 0.5:
                morale_mod = 1.0
            elif morale >= 0.3:
                morale_mod = 0.8
            else:
                morale_mod = 0.5

            # Specialist bonus
            wf = colony.workforce
            specialist_bonus = 1.0 + 0.5 * (wf.specialist / max(wf.total(), 0.001))

            ip = lab_count * BASE_IP_RATE * tick_fraction * morale_mod * specialist_bonus

            # Get or create project
            if tech.id not in state.tech_tree.projects:
                state.tech_tree.projects[tech.id] = ResearchProject(tech_id=tech.id)
            project = state.tech_tree.projects[tech.id]

            if not project.is_discovered:
                project.discovery_progress += ip
                if project.discovery_progress >= tech.discovery_cost:
                    project.is_discovered = True
                    project.refinement_level = 0
                    events.append(
                        f"Discovery: {tech.name}! Prototype level (50% effectiveness)."
                    )
            else:
                # Refinement
                if project.refinement_level < tech.max_refinement:
                    cost_per_level = REFINEMENT_COST_BASE * (1.0 + project.refinement_level / 20.0)
                    project.refinement_progress += ip
                    while (
                        project.refinement_progress >= cost_per_level
                        and project.refinement_level < tech.max_refinement
                    ):
                        project.refinement_progress -= cost_per_level
                        project.refinement_level = min(project.refinement_level + 5, tech.max_refinement)
                        cost_per_level = REFINEMENT_COST_BASE * (1.0 + project.refinement_level / 20.0)

            # Breakthrough risk
            project.breakthrough_risk += 0.001 * tick_fraction
            if random.random() < project.breakthrough_risk:
                project.breakthrough_risk = 0.0
                if random.random() < 0.6:
                    # Breakthrough
                    gain = min(20, tech.max_refinement - project.refinement_level)
                    if project.is_discovered and gain > 0:
                        project.refinement_level += gain
                        events.append(
                            f"Breakthrough in {tech.name}! +{gain} refinement."
                        )
                else:
                    # Accident
                    lab_damage = min(2, colony.state_installations.get(InstallationType.RESEARCH_LAB, 0))
                    colony.state_installations[InstallationType.RESEARCH_LAB] -= lab_damage
                    project.discovery_progress *= 0.9
                    events.append(
                        f"Lab accident during {tech.name} research! {lab_damage} labs damaged."
                    )

        return events
