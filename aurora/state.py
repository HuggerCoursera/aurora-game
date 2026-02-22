"""Game state — top-level container with save/load."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import date, timedelta

from aurora.models.system import StarSystem
from aurora.models.colony import Colony
from aurora.models.research import TechTree
from aurora.models.economy import SystemFinance


@dataclass
class GameState:
    system: StarSystem
    colonies: list[Colony] = field(default_factory=list)
    tech_tree: TechTree = field(default_factory=TechTree)
    system_finance: SystemFinance = field(default_factory=SystemFinance)
    ships: list = field(default_factory=list)  # list[Ship]
    trade_routes: list = field(default_factory=list)  # list[TradeRoute]
    ship_designs: list = field(default_factory=list)  # list[ShipDesign]
    current_date: date = field(default_factory=lambda: date(2250, 1, 1))
    tick_days: int = 5
    turn: int = 0
    events: list[str] = field(default_factory=list)
    active_colony_id: str | None = None

    def get_colony(self, colony_id: str) -> Colony | None:
        for c in self.colonies:
            if c.id == colony_id:
                return c
        return None

    def active_colony(self) -> Colony | None:
        if self.active_colony_id:
            return self.get_colony(self.active_colony_id)
        if self.colonies:
            return self.colonies[0]
        return None

    def advance_date(self):
        self.current_date += timedelta(days=self.tick_days)
        self.turn += 1

    def to_dict(self) -> dict:
        return {
            "system": self.system.to_dict(),
            "colonies": [c.to_dict() for c in self.colonies],
            "tech_tree": self.tech_tree.to_dict(),
            "system_finance": self.system_finance.to_dict(),
            "ships": [s.to_dict() for s in self.ships],
            "trade_routes": [r.to_dict() for r in self.trade_routes],
            "ship_designs": [d.to_dict() for d in self.ship_designs],
            "current_date": self.current_date.isoformat(),
            "tick_days": self.tick_days,
            "turn": self.turn,
            "active_colony_id": self.active_colony_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> GameState:
        from aurora.models.ships import Ship, TradeRoute, ShipDesign
        return cls(
            system=StarSystem.from_dict(d["system"]),
            colonies=[Colony.from_dict(c) for c in d["colonies"]],
            tech_tree=TechTree.from_dict(d["tech_tree"]),
            system_finance=SystemFinance.from_dict(d.get("system_finance", {})),
            ships=[Ship.from_dict(s) for s in d.get("ships", [])],
            trade_routes=[TradeRoute.from_dict(r) for r in d.get("trade_routes", [])],
            ship_designs=[ShipDesign.from_dict(sd) for sd in d.get("ship_designs", [])],
            current_date=date.fromisoformat(d["current_date"]),
            tick_days=d.get("tick_days", 5),
            turn=d.get("turn", 0),
            active_colony_id=d.get("active_colony_id"),
        )

    def save(self, name: str, save_dir: str = "saves") -> str:
        os.makedirs(save_dir, exist_ok=True)
        path = os.path.join(save_dir, f"{name}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
        return path

    @classmethod
    def load(cls, name: str, save_dir: str = "saves") -> GameState:
        path = os.path.join(save_dir, f"{name}.json")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Save file not found: {path}")
        with open(path, "r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))
