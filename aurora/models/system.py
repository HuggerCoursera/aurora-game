"""Star system container."""

from __future__ import annotations

from dataclasses import dataclass, field

from aurora.models.body import SystemBody


@dataclass
class StarSystem:
    name: str
    bodies: list[SystemBody] = field(default_factory=list)

    def get_body(self, body_id: str) -> SystemBody | None:
        for b in self.bodies:
            if b.id == body_id:
                return b
        return None

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "bodies": [b.to_dict() for b in self.bodies],
        }

    @classmethod
    def from_dict(cls, d: dict) -> StarSystem:
        return cls(
            name=d["name"],
            bodies=[SystemBody.from_dict(b) for b in d["bodies"]],
        )
