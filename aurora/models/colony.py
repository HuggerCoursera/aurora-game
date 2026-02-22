"""Colony model — demographics, workforce, morale, installations."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

from aurora.models.resources import ResourceStockpile, ResourceType
from aurora.models.economy import PrivateSector, PrivateInstallations, Treasury, Market


class InstallationType(Enum):
    EXTRACTOR = auto()
    REFINERY = auto()
    FACTORY = auto()
    RESEARCH_LAB = auto()
    TRAINING_CENTER = auto()
    FARM = auto()
    CONSUMER_FACTORY = auto()
    SHIPYARD = auto()


INSTALLATION_BUILD_COSTS: dict[InstallationType, dict[ResourceType, float]] = {
    InstallationType.EXTRACTOR: {ResourceType.FERRITE: 15.0, ResourceType.GRAVITITE: 5.0},
    InstallationType.REFINERY: {ResourceType.FERRITE: 20.0, ResourceType.GRAVITITE: 10.0},
    InstallationType.FACTORY: {ResourceType.FERRITE: 25.0, ResourceType.GRAVITITE: 15.0},
    InstallationType.RESEARCH_LAB: {ResourceType.FERRITE: 10.0, ResourceType.GRAVITITE: 5.0, ResourceType.EXOTICS: 2.0},
    InstallationType.TRAINING_CENTER: {ResourceType.FERRITE: 10.0, ResourceType.POLYMERS: 5.0},
    InstallationType.FARM: {ResourceType.FERRITE: 8.0, ResourceType.POLYMERS: 5.0},
    InstallationType.CONSUMER_FACTORY: {ResourceType.FERRITE: 12.0, ResourceType.POLYMERS: 8.0},
    InstallationType.SHIPYARD: {ResourceType.FERRITE: 30.0, ResourceType.GRAVITITE: 20.0, ResourceType.EXOTICS: 5.0},
}


@dataclass
class Demographics:
    children: float
    working_age: float
    elderly: float
    fertility_rate: float = 2.5
    base_mortality: float = 0.005
    infant_mortality: float = 0.01

    def total(self) -> float:
        return self.children + self.working_age + self.elderly

    def dependency_ratio(self) -> float:
        if self.working_age <= 0:
            return float("inf")
        return (self.children + self.elderly) / self.working_age

    def to_dict(self) -> dict:
        return {
            "children": self.children,
            "working_age": self.working_age,
            "elderly": self.elderly,
            "fertility_rate": self.fertility_rate,
            "base_mortality": self.base_mortality,
            "infant_mortality": self.infant_mortality,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Demographics:
        return cls(**d)


@dataclass
class Workforce:
    unskilled: float
    skilled: float
    specialist: float

    def effective(self) -> float:
        return self.unskilled + self.skilled * 1.5 + self.specialist * 3.0

    def total(self) -> float:
        return self.unskilled + self.skilled + self.specialist

    def to_dict(self) -> dict:
        return {
            "unskilled": self.unskilled,
            "skilled": self.skilled,
            "specialist": self.specialist,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Workforce:
        return cls(**d)


@dataclass
class Morale:
    value: float = 0.70

    def to_dict(self) -> dict:
        return {"value": self.value}

    @classmethod
    def from_dict(cls, d: dict) -> Morale:
        return cls(value=d["value"])


@dataclass
class ColonyNeeds:
    food_demand: float = 0.0
    food_supply: float = 0.0
    life_support_demand: float = 0.0
    life_support_supply: float = 0.0
    consumer_goods_demand: float = 0.0
    consumer_goods_supply: float = 0.0

    def food_satisfaction(self) -> float:
        return min(self.food_supply / max(self.food_demand, 0.001), 1.0)

    def life_support_satisfaction(self) -> float:
        return min(self.life_support_supply / max(self.life_support_demand, 0.001), 1.0)

    def consumer_goods_satisfaction(self) -> float:
        return min(self.consumer_goods_supply / max(self.consumer_goods_demand, 0.001), 1.0)

    def to_dict(self) -> dict:
        return {
            "food_demand": self.food_demand,
            "food_supply": self.food_supply,
            "life_support_demand": self.life_support_demand,
            "life_support_supply": self.life_support_supply,
            "consumer_goods_demand": self.consumer_goods_demand,
            "consumer_goods_supply": self.consumer_goods_supply,
        }

    @classmethod
    def from_dict(cls, d: dict) -> ColonyNeeds:
        return cls(**d)


@dataclass
class BuildOrder:
    installation_type: InstallationType
    count: int
    progress: float = 0.0

    def to_dict(self) -> dict:
        return {
            "installation_type": self.installation_type.name,
            "count": self.count,
            "progress": self.progress,
        }

    @classmethod
    def from_dict(cls, d: dict) -> BuildOrder:
        return cls(
            installation_type=InstallationType[d["installation_type"]],
            count=d["count"],
            progress=d.get("progress", 0.0),
        )


def _default_installations() -> dict[InstallationType, int]:
    return {it: 0 for it in InstallationType}


def _default_private_sector() -> PrivateSector:
    return PrivateSector(installations={})


@dataclass
class ShipBuildOrder:
    design_name: str
    owner: str  # "state" or "private"
    progress: float = 0.0

    def to_dict(self) -> dict:
        return {
            "design_name": self.design_name,
            "owner": self.owner,
            "progress": self.progress,
        }

    @classmethod
    def from_dict(cls, d: dict) -> ShipBuildOrder:
        return cls(
            design_name=d["design_name"],
            owner=d.get("owner", "state"),
            progress=d.get("progress", 0.0),
        )


@dataclass
class Colony:
    id: str
    name: str
    body_id: str
    demographics: Demographics
    workforce: Workforce
    morale: Morale
    needs: ColonyNeeds
    state_installations: dict[InstallationType, int] = field(default_factory=_default_installations)
    private_sector: PrivateSector = field(default_factory=_default_private_sector)
    treasury: Treasury = field(default_factory=Treasury)
    market: Market = field(default_factory=Market)
    stockpile: ResourceStockpile = field(default_factory=ResourceStockpile)
    build_queue: list[BuildOrder] = field(default_factory=list)
    ship_build_queue: list[ShipBuildOrder] = field(default_factory=list)
    local_capital: float = 0.0  # capital available for private investment this colony
    habitability: float = 0.5
    active_research: str | None = None

    def state_labor_demand(self) -> float:
        workers_per = 0.5
        return sum(self.state_installations.values()) * workers_per

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "body_id": self.body_id,
            "demographics": self.demographics.to_dict(),
            "workforce": self.workforce.to_dict(),
            "morale": self.morale.to_dict(),
            "needs": self.needs.to_dict(),
            "state_installations": {it.name: v for it, v in self.state_installations.items()},
            "private_sector": self.private_sector.to_dict(),
            "treasury": self.treasury.to_dict(),
            "market": self.market.to_dict(),
            "stockpile": self.stockpile.to_dict(),
            "build_queue": [b.to_dict() for b in self.build_queue],
            "ship_build_queue": [b.to_dict() for b in self.ship_build_queue],
            "local_capital": self.local_capital,
            "habitability": self.habitability,
            "active_research": self.active_research,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Colony:
        from aurora.models.economy import Treasury
        inst = {InstallationType[k]: v for k, v in d.get("state_installations", d.get("installations", {})).items()}
        for it in InstallationType:
            inst.setdefault(it, 0)
        return cls(
            id=d["id"],
            name=d["name"],
            body_id=d["body_id"],
            demographics=Demographics.from_dict(d["demographics"]),
            workforce=Workforce.from_dict(d["workforce"]),
            morale=Morale.from_dict(d["morale"]),
            needs=ColonyNeeds.from_dict(d["needs"]),
            state_installations=inst,
            private_sector=PrivateSector.from_dict(d.get("private_sector", {"installations": {}})),
            treasury=Treasury.from_dict(d["treasury"]) if "treasury" in d else Treasury(),
            market=Market.from_dict(d["market"]),
            stockpile=ResourceStockpile.from_dict(d["stockpile"]),
            build_queue=[BuildOrder.from_dict(b) for b in d["build_queue"]],
            ship_build_queue=[ShipBuildOrder.from_dict(b) for b in d.get("ship_build_queue", [])],
            local_capital=d.get("local_capital", 0.0),
            habitability=d.get("habitability", 0.5),
            active_research=d.get("active_research"),
        )
