"""Research and technology models."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Technology:
    id: str
    name: str
    category: str
    discovery_cost: int
    max_refinement: int = 100
    prerequisites: list[str] = field(default_factory=list)
    effects: dict = field(default_factory=dict)

    def effective_strength(self, refinement: int) -> float:
        """Prototype (0) = 50% effect. Perfected (100) = 100%."""
        return 0.5 + (refinement / self.max_refinement) * 0.5

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "discovery_cost": self.discovery_cost,
            "max_refinement": self.max_refinement,
            "prerequisites": self.prerequisites,
            "effects": self.effects,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Technology:
        return cls(**d)


@dataclass
class ResearchProject:
    tech_id: str
    discovery_progress: float = 0.0
    refinement_level: int = 0
    refinement_progress: float = 0.0
    is_discovered: bool = False
    breakthrough_risk: float = 0.0

    def to_dict(self) -> dict:
        return {
            "tech_id": self.tech_id,
            "discovery_progress": self.discovery_progress,
            "refinement_level": self.refinement_level,
            "refinement_progress": self.refinement_progress,
            "is_discovered": self.is_discovered,
            "breakthrough_risk": self.breakthrough_risk,
        }

    @classmethod
    def from_dict(cls, d: dict) -> ResearchProject:
        return cls(**d)


def create_tech_tree() -> list[Technology]:
    """Create the initial v0.1 tech tree (10 techs)."""
    return [
        Technology(
            id="deep_core_mining",
            name="Deep Core Mining",
            category="extraction",
            discovery_cost=500,
            effects={"deep_access": 1.0},
        ),
        Technology(
            id="efficient_extraction",
            name="Efficient Extraction",
            category="extraction",
            discovery_cost=400,
            effects={"extractor_bonus": 0.5},
        ),
        Technology(
            id="advanced_metallurgy",
            name="Advanced Metallurgy",
            category="refinement",
            discovery_cost=450,
            effects={"refine_bonus": 0.3},
        ),
        Technology(
            id="cryogenic_processing",
            name="Cryogenic Processing",
            category="refinement",
            discovery_cost=400,
            prerequisites=["advanced_metallurgy"],
            effects={"cryonite_refine_bonus": 0.5},
        ),
        Technology(
            id="automated_assembly",
            name="Automated Assembly",
            category="production",
            discovery_cost=500,
            effects={"factory_bonus": 0.4},
        ),
        Technology(
            id="modular_construction",
            name="Modular Construction",
            category="production",
            discovery_cost=350,
            effects={"build_cost_reduction": 0.2},
        ),
        Technology(
            id="advanced_training",
            name="Advanced Training",
            category="population",
            discovery_cost=300,
            effects={"training_bonus": 0.5},
        ),
        Technology(
            id="life_support_systems",
            name="Life Support Systems",
            category="population",
            discovery_cost=350,
            effects={"habitability_bonus": 0.15},
        ),
        Technology(
            id="stellarium_containment",
            name="Stellarium Containment",
            category="energy",
            discovery_cost=450,
            effects={"stellarium_decay_reduction": 0.5},
        ),
        Technology(
            id="fusion_basics",
            name="Fusion Basics",
            category="energy",
            discovery_cost=600,
            prerequisites=["stellarium_containment"],
            effects={"energy_bonus": 0.3},
        ),
    ]


@dataclass
class TechTree:
    technologies: list[Technology] = field(default_factory=create_tech_tree)
    projects: dict[str, ResearchProject] = field(default_factory=dict)

    def get_tech(self, tech_id: str) -> Technology | None:
        for t in self.technologies:
            if t.id == tech_id:
                return t
        return None

    def get_project(self, tech_id: str) -> ResearchProject | None:
        return self.projects.get(tech_id)

    def get_refinement(self, tech_id: str) -> int:
        proj = self.projects.get(tech_id)
        if proj and proj.is_discovered:
            return proj.refinement_level
        return -1

    def get_effective_bonus(self, tech_id: str, effect_key: str) -> float:
        tech = self.get_tech(tech_id)
        proj = self.projects.get(tech_id)
        if not tech or not proj or not proj.is_discovered:
            return 0.0
        base = tech.effects.get(effect_key, 0.0)
        return base * tech.effective_strength(proj.refinement_level)

    def prerequisites_met(self, tech_id: str) -> bool:
        tech = self.get_tech(tech_id)
        if not tech:
            return False
        for prereq_id in tech.prerequisites:
            proj = self.projects.get(prereq_id)
            if not proj or not proj.is_discovered:
                return False
        return True

    def to_dict(self) -> dict:
        return {
            "technologies": [t.to_dict() for t in self.technologies],
            "projects": {k: v.to_dict() for k, v in self.projects.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> TechTree:
        return cls(
            technologies=[Technology.from_dict(t) for t in d["technologies"]],
            projects={k: ResearchProject.from_dict(v) for k, v in d["projects"].items()},
        )
