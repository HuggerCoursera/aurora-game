"""System bodies — stars, planets, moons."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

from aurora.models.resources import ResourceDeposit


class BodyType(Enum):
    STAR = auto()
    ROCKY_PLANET = auto()
    GAS_GIANT = auto()
    ICE_GIANT = auto()
    MOON = auto()
    DWARF_PLANET = auto()


@dataclass
class OrbitalParameters:
    semi_major_axis: float  # AU
    eccentricity: float = 0.0
    inclination: float = 0.0
    parent_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "semi_major_axis": self.semi_major_axis,
            "eccentricity": self.eccentricity,
            "inclination": self.inclination,
            "parent_id": self.parent_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> OrbitalParameters:
        return cls(**d)


@dataclass
class SystemBody:
    id: str
    name: str
    body_type: BodyType
    orbit: OrbitalParameters
    radius: float  # km
    mass: float  # Earth masses
    base_habitability: float = 0.0
    deposits: list[ResourceDeposit] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "body_type": self.body_type.name,
            "orbit": self.orbit.to_dict(),
            "radius": self.radius,
            "mass": self.mass,
            "base_habitability": self.base_habitability,
            "deposits": [d.to_dict() for d in self.deposits],
        }

    @classmethod
    def from_dict(cls, d: dict) -> SystemBody:
        return cls(
            id=d["id"],
            name=d["name"],
            body_type=BodyType[d["body_type"]],
            orbit=OrbitalParameters.from_dict(d["orbit"]),
            radius=d["radius"],
            mass=d["mass"],
            base_habitability=d.get("base_habitability", 0.0),
            deposits=[ResourceDeposit.from_dict(dep) for dep in d.get("deposits", [])],
        )
