"""Civilian economy models — sectors, markets, prices."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

from aurora.models.resources import ResourceType


class CivilianSectorType(Enum):
    AGRICULTURE = auto()
    CONSUMER_GOODS = auto()
    PROCESSING = auto()


@dataclass
class CivilianSector:
    sector_type: CivilianSectorType
    installations: int = 0
    employed: float = 0.0
    accumulated_capital: float = 0.0
    profitability: float = 0.0
    unprofitable_ticks: int = 0

    def to_dict(self) -> dict:
        return {
            "sector_type": self.sector_type.name,
            "installations": self.installations,
            "employed": self.employed,
            "accumulated_capital": self.accumulated_capital,
            "profitability": self.profitability,
            "unprofitable_ticks": self.unprofitable_ticks,
        }

    @classmethod
    def from_dict(cls, d: dict) -> CivilianSector:
        return cls(
            sector_type=CivilianSectorType[d["sector_type"]],
            installations=d.get("installations", 0),
            employed=d.get("employed", 0.0),
            accumulated_capital=d.get("accumulated_capital", 0.0),
            profitability=d.get("profitability", 0.0),
            unprofitable_ticks=d.get("unprofitable_ticks", 0),
        )


def _default_prices() -> dict[ResourceType, float]:
    return {rt: 1.0 for rt in ResourceType}


@dataclass
class Market:
    resource_prices: dict[ResourceType, float] = field(default_factory=_default_prices)
    food_price: float = 1.0
    consumer_goods_price: float = 1.0
    wage_level: float = 1.0

    def to_dict(self) -> dict:
        return {
            "resource_prices": {rt.name: v for rt, v in self.resource_prices.items()},
            "food_price": self.food_price,
            "consumer_goods_price": self.consumer_goods_price,
            "wage_level": self.wage_level,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Market:
        return cls(
            resource_prices={ResourceType[k]: v for k, v in d["resource_prices"].items()},
            food_price=d.get("food_price", 1.0),
            consumer_goods_price=d.get("consumer_goods_price", 1.0),
            wage_level=d.get("wage_level", 1.0),
        )
