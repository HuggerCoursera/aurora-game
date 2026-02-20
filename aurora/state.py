"""Game state — top-level container with save/load."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import date, timedelta

from aurora.models.system import StarSystem
from aurora.models.colony import Colony
from aurora.models.research import TechTree


@dataclass
class GameState:
    system: StarSystem
    colonies: list[Colony] = field(default_factory=list)
    tech_tree: TechTree = field(default_factory=TechTree)
    current_date: date = field(default_factory=lambda: date(2250, 1, 1))
    tick_days: int = 5
    turn: int = 0
    events: list[str] = field(default_factory=list)

    def get_colony(self, colony_id: str) -> Colony | None:
        for c in self.colonies:
            if c.id == colony_id:
                return c
        return None

    def advance_date(self):
        self.current_date += timedelta(days=self.tick_days)
        self.turn += 1

    def to_dict(self) -> dict:
        return {
            "system": self.system.to_dict(),
            "colonies": [c.to_dict() for c in self.colonies],
            "tech_tree": self.tech_tree.to_dict(),
            "current_date": self.current_date.isoformat(),
            "tick_days": self.tick_days,
            "turn": self.turn,
        }

    @classmethod
    def from_dict(cls, d: dict) -> GameState:
        return cls(
            system=StarSystem.from_dict(d["system"]),
            colonies=[Colony.from_dict(c) for c in d["colonies"]],
            tech_tree=TechTree.from_dict(d["tech_tree"]),
            current_date=date.fromisoformat(d["current_date"]),
            tick_days=d.get("tick_days", 5),
            turn=d.get("turn", 0),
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
