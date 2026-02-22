"""Ship models — classes, designs, routes."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

from aurora.models.resources import ResourceType


class ShipClass(Enum):
    FREIGHTER = auto()
    TANKER = auto()
    PASSENGER = auto()


@dataclass
class ShipDesign:
    ship_class: ShipClass
    name: str
    cargo_capacity: float
    passenger_capacity: float
    fuel_per_au: float
    crew: float
    maintenance_cost: float
    build_cost: dict[ResourceType, float] = field(default_factory=dict)
    build_points: float = 200.0

    def to_dict(self) -> dict:
        return {
            "ship_class": self.ship_class.name,
            "name": self.name,
            "cargo_capacity": self.cargo_capacity,
            "passenger_capacity": self.passenger_capacity,
            "fuel_per_au": self.fuel_per_au,
            "crew": self.crew,
            "maintenance_cost": self.maintenance_cost,
            "build_cost": {rt.name: v for rt, v in self.build_cost.items()},
            "build_points": self.build_points,
        }

    @classmethod
    def from_dict(cls, d: dict) -> ShipDesign:
        return cls(
            ship_class=ShipClass[d["ship_class"]],
            name=d["name"],
            cargo_capacity=d.get("cargo_capacity", 0.0),
            passenger_capacity=d.get("passenger_capacity", 0.0),
            fuel_per_au=d.get("fuel_per_au", 2.0),
            crew=d.get("crew", 0.001),
            maintenance_cost=d.get("maintenance_cost", 0.5),
            build_cost={ResourceType[k]: v for k, v in d.get("build_cost", {}).items()},
            build_points=d.get("build_points", 200.0),
        )


@dataclass
class Ship:
    id: str
    design_name: str
    owner: str  # "state" or "private"
    home_colony_id: str
    condition: float = 1.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "design_name": self.design_name,
            "owner": self.owner,
            "home_colony_id": self.home_colony_id,
            "condition": self.condition,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Ship:
        return cls(
            id=d["id"],
            design_name=d["design_name"],
            owner=d.get("owner", "state"),
            home_colony_id=d.get("home_colony_id", ""),
            condition=d.get("condition", 1.0),
        )


@dataclass
class TradeRoute:
    id: str
    origin_colony_id: str
    dest_colony_id: str
    resource: ResourceType | None  # None for passenger
    ship_ids: list[str] = field(default_factory=list)
    owner: str = "state"
    active: bool = True

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "origin_colony_id": self.origin_colony_id,
            "dest_colony_id": self.dest_colony_id,
            "resource": self.resource.name if self.resource else None,
            "ship_ids": self.ship_ids,
            "owner": self.owner,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, d: dict) -> TradeRoute:
        res = d.get("resource")
        return cls(
            id=d["id"],
            origin_colony_id=d["origin_colony_id"],
            dest_colony_id=d["dest_colony_id"],
            resource=ResourceType[res] if res else None,
            ship_ids=d.get("ship_ids", []),
            owner=d.get("owner", "state"),
            active=d.get("active", True),
        )


# Predefined ship designs
DEFAULT_SHIP_DESIGNS = [
    ShipDesign(
        ship_class=ShipClass.FREIGHTER,
        name="Basic Freighter",
        cargo_capacity=100.0,
        passenger_capacity=0.0,
        fuel_per_au=2.0,
        crew=0.001,
        maintenance_cost=0.5,
        build_cost={ResourceType.FERRITE: 30.0, ResourceType.GRAVITITE: 15.0},
        build_points=200.0,
    ),
    ShipDesign(
        ship_class=ShipClass.TANKER,
        name="Basic Tanker",
        cargo_capacity=80.0,
        passenger_capacity=0.0,
        fuel_per_au=2.5,
        crew=0.001,
        maintenance_cost=0.6,
        build_cost={ResourceType.FERRITE: 35.0, ResourceType.GRAVITITE: 20.0, ResourceType.EXOTICS: 3.0},
        build_points=250.0,
    ),
    ShipDesign(
        ship_class=ShipClass.PASSENGER,
        name="Basic Passenger",
        cargo_capacity=0.0,
        passenger_capacity=0.01,
        fuel_per_au=1.5,
        crew=0.002,
        maintenance_cost=0.8,
        build_cost={ResourceType.FERRITE: 25.0, ResourceType.GRAVITITE: 10.0, ResourceType.POLYMERS: 5.0},
        build_points=300.0,
    ),
]
