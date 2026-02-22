"""Economy models — private sector, markets, treasury, system finance."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

from aurora.models.resources import ResourceType


@dataclass
class PrivateInstallations:
    """Per-installation-type tracking for private sector at a colony."""
    count: int = 0
    employed: float = 0.0
    profitability: float = 0.0
    unprofitable_ticks: int = 0

    def to_dict(self) -> dict:
        return {
            "count": self.count,
            "employed": self.employed,
            "profitability": self.profitability,
            "unprofitable_ticks": self.unprofitable_ticks,
        }

    @classmethod
    def from_dict(cls, d: dict) -> PrivateInstallations:
        return cls(
            count=d.get("count", 0),
            employed=d.get("employed", 0.0),
            profitability=d.get("profitability", 0.0),
            unprofitable_ticks=d.get("unprofitable_ticks", 0),
        )


@dataclass
class PrivateSector:
    """Local private economy on a colony. Capital is managed at system level."""
    installations: dict  # InstallationType -> PrivateInstallations (dict to avoid circular import)

    def get(self, installation_type) -> PrivateInstallations:
        """Get or create PrivateInstallations for a type."""
        if installation_type not in self.installations:
            self.installations[installation_type] = PrivateInstallations()
        return self.installations[installation_type]

    def total_installations(self) -> int:
        return sum(pi.count for pi in self.installations.values())

    def total_employed(self) -> float:
        return sum(pi.employed for pi in self.installations.values())

    def to_dict(self) -> dict:
        return {
            "installations": {
                it.name: pi.to_dict() for it, pi in self.installations.items()
            },
        }

    @classmethod
    def from_dict(cls, d: dict) -> PrivateSector:
        from aurora.models.colony import InstallationType
        installations = {}
        for k, v in d.get("installations", {}).items():
            installations[InstallationType[k]] = PrivateInstallations.from_dict(v)
        return cls(installations=installations)


@dataclass
class Treasury:
    """Colony-level state finances."""
    balance: float = 100.0
    income_tax_rate: float = 0.10
    corporate_tax_rate: float = 0.15
    last_revenue: float = 0.0
    last_expenses: float = 0.0

    def to_dict(self) -> dict:
        return {
            "balance": self.balance,
            "income_tax_rate": self.income_tax_rate,
            "corporate_tax_rate": self.corporate_tax_rate,
            "last_revenue": self.last_revenue,
            "last_expenses": self.last_expenses,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Treasury:
        return cls(
            balance=d.get("balance", 100.0),
            income_tax_rate=d.get("income_tax_rate", 0.10),
            corporate_tax_rate=d.get("corporate_tax_rate", 0.15),
            last_revenue=d.get("last_revenue", 0.0),
            last_expenses=d.get("last_expenses", 0.0),
        )


@dataclass
class SystemFinance:
    """System-wide private financial sector: capital allocation, shipping, trade."""
    capital_pool: float = 0.0
    freight_rate: float = 2.0
    risk_premium: float = 2.0
    last_trade_profit: float = 0.0
    last_ship_maintenance: float = 0.0

    def to_dict(self) -> dict:
        return {
            "capital_pool": self.capital_pool,
            "freight_rate": self.freight_rate,
            "risk_premium": self.risk_premium,
            "last_trade_profit": self.last_trade_profit,
            "last_ship_maintenance": self.last_ship_maintenance,
        }

    @classmethod
    def from_dict(cls, d: dict) -> SystemFinance:
        return cls(
            capital_pool=d.get("capital_pool", 0.0),
            freight_rate=d.get("freight_rate", 2.0),
            risk_premium=d.get("risk_premium", 2.0),
            last_trade_profit=d.get("last_trade_profit", 0.0),
            last_ship_maintenance=d.get("last_ship_maintenance", 0.0),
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
