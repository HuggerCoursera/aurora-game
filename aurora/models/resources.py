"""Resource types, deposits, and stockpiles."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto


class ResourceType(Enum):
    FERRITE = auto()
    CRYONITE = auto()
    STELLARIUM = auto()
    POLYMERS = auto()
    GRAVITITE = auto()
    EXOTICS = auto()


RESOURCE_PROPERTIES: dict[ResourceType, dict] = {
    ResourceType.FERRITE:    {"decay_rate": 0.0,  "refine_efficiency": 0.95, "heat_per_unit": 0.0},
    ResourceType.CRYONITE:   {"decay_rate": 0.0,  "refine_efficiency": 0.90, "heat_per_unit": -0.5},
    ResourceType.STELLARIUM: {"decay_rate": 0.02, "refine_efficiency": 0.85, "heat_per_unit": 1.0},
    ResourceType.POLYMERS:   {"decay_rate": 0.0,  "refine_efficiency": 0.90, "heat_per_unit": 0.0},
    ResourceType.GRAVITITE:  {"decay_rate": 0.0,  "refine_efficiency": 0.80, "heat_per_unit": 0.3},
    ResourceType.EXOTICS:    {"decay_rate": 0.0,  "refine_efficiency": 1.0,  "heat_per_unit": 0.0},
}


@dataclass
class ResourceDeposit:
    resource: ResourceType
    quantity: float
    accessibility: float
    depth: float
    instability: float = 0.0

    def to_dict(self) -> dict:
        return {
            "resource": self.resource.name,
            "quantity": self.quantity,
            "accessibility": self.accessibility,
            "depth": self.depth,
            "instability": self.instability,
        }

    @classmethod
    def from_dict(cls, d: dict) -> ResourceDeposit:
        return cls(
            resource=ResourceType[d["resource"]],
            quantity=d["quantity"],
            accessibility=d["accessibility"],
            depth=d["depth"],
            instability=d.get("instability", 0.0),
        )


def _empty_resource_dict() -> dict[ResourceType, float]:
    return {rt: 0.0 for rt in ResourceType}


@dataclass
class ResourceStockpile:
    raw: dict[ResourceType, float] = field(default_factory=_empty_resource_dict)
    refined: dict[ResourceType, float] = field(default_factory=_empty_resource_dict)

    def to_dict(self) -> dict:
        return {
            "raw": {rt.name: v for rt, v in self.raw.items()},
            "refined": {rt.name: v for rt, v in self.refined.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> ResourceStockpile:
        return cls(
            raw={ResourceType[k]: v for k, v in d["raw"].items()},
            refined={ResourceType[k]: v for k, v in d["refined"].items()},
        )
