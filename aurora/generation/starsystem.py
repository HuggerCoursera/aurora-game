"""Procedural star system generator."""

from __future__ import annotations

import random
import uuid

from aurora.models.resources import ResourceType, ResourceDeposit, ResourceStockpile
from aurora.models.body import BodyType, OrbitalParameters, SystemBody
from aurora.models.system import StarSystem
from aurora.models.colony import (
    Colony, Demographics, Workforce, Morale, ColonyNeeds,
    InstallationType, BuildOrder,
)
from aurora.models.economy import PrivateSector, PrivateInstallations, Treasury, Market
from aurora.models.ships import DEFAULT_SHIP_DESIGNS
from aurora.models.research import TechTree
from aurora.state import GameState


# Star name pool
_STAR_NAMES = [
    "Solara", "Kethis", "Vyrenn", "Aldara", "Tarvos",
    "Pyraxis", "Zenthar", "Novalis", "Heliora", "Drakonis",
]

_PLANET_PREFIXES = [
    "Prime", "Secunda", "Tertia", "Quarta", "Quinta",
    "Sexta", "Septima", "Octava",
]

# Resource distribution weights by distance zone (inner / mid / outer)
_ZONE_WEIGHTS: dict[str, dict[ResourceType, float]] = {
    "inner": {
        ResourceType.FERRITE: 1.0, ResourceType.CRYONITE: 0.1,
        ResourceType.STELLARIUM: 1.5, ResourceType.POLYMERS: 0.3,
        ResourceType.GRAVITITE: 0.8, ResourceType.EXOTICS: 0.05,
    },
    "mid": {
        ResourceType.FERRITE: 1.0, ResourceType.CRYONITE: 0.5,
        ResourceType.STELLARIUM: 0.8, ResourceType.POLYMERS: 1.0,
        ResourceType.GRAVITITE: 0.6, ResourceType.EXOTICS: 0.1,
    },
    "outer": {
        ResourceType.FERRITE: 0.5, ResourceType.CRYONITE: 1.5,
        ResourceType.STELLARIUM: 0.3, ResourceType.POLYMERS: 0.5,
        ResourceType.GRAVITITE: 0.3, ResourceType.EXOTICS: 0.2,
    },
}


def _distance_zone(au: float) -> str:
    if au < 0.8:
        return "inner"
    elif au < 2.5:
        return "mid"
    else:
        return "outer"


def _generate_deposits(au: float, rng: random.Random) -> list[ResourceDeposit]:
    zone = _distance_zone(au)
    weights = _ZONE_WEIGHTS[zone]
    deposits = []
    for rt, w in weights.items():
        if rng.random() < w * 0.7:
            deposits.append(ResourceDeposit(
                resource=rt,
                quantity=rng.uniform(500, 5000) * w,
                accessibility=rng.uniform(0.3, 1.0),
                depth=rng.uniform(0.0, 0.8),
                instability=0.0,
            ))
    return deposits


def _generate_moons(parent: SystemBody, count: int, rng: random.Random, star_name: str) -> list[SystemBody]:
    moons = []
    for i in range(count):
        moon_id = str(uuid.uuid4())[:8]
        moon_au = rng.uniform(0.002, 0.02) * (i + 1)
        moon = SystemBody(
            id=moon_id,
            name=f"{parent.name}-M{i+1}",
            body_type=BodyType.MOON,
            orbit=OrbitalParameters(
                semi_major_axis=moon_au,
                eccentricity=rng.uniform(0.0, 0.05),
                parent_id=parent.id,
            ),
            radius=rng.uniform(500, 3000),
            mass=rng.uniform(0.001, 0.05),
            base_habitability=rng.uniform(0.0, 0.15),
            deposits=_generate_deposits(parent.orbit.semi_major_axis, rng),
        )
        moons.append(moon)
    return moons


def generate_system(seed: int | None = None) -> StarSystem:
    rng = random.Random(seed)
    star_name = rng.choice(_STAR_NAMES)

    star = SystemBody(
        id=str(uuid.uuid4())[:8],
        name=star_name,
        body_type=BodyType.STAR,
        orbit=OrbitalParameters(semi_major_axis=0.0),
        radius=696000,
        mass=333000,
    )

    bodies: list[SystemBody] = [star]
    planet_count = rng.randint(4, 8)
    au = 0.3

    for i in range(planet_count):
        au += rng.uniform(0.3, 1.2)
        planet_id = str(uuid.uuid4())[:8]

        if au < 0.8:
            bt = BodyType.ROCKY_PLANET
        elif au < 2.5:
            bt = rng.choice([BodyType.ROCKY_PLANET, BodyType.ROCKY_PLANET, BodyType.GAS_GIANT])
        else:
            bt = rng.choice([BodyType.GAS_GIANT, BodyType.ICE_GIANT, BodyType.ROCKY_PLANET])

        hab = 0.0
        if bt == BodyType.ROCKY_PLANET and 0.7 < au < 2.0:
            hab = rng.uniform(0.3, 0.8)

        planet = SystemBody(
            id=planet_id,
            name=f"{star_name} {_PLANET_PREFIXES[i]}",
            body_type=bt,
            orbit=OrbitalParameters(
                semi_major_axis=round(au, 2),
                eccentricity=round(rng.uniform(0.0, 0.15), 3),
                parent_id=star.id,
            ),
            radius=rng.uniform(3000, 70000) if bt != BodyType.ROCKY_PLANET else rng.uniform(3000, 12000),
            mass=rng.uniform(0.3, 3.0) if bt == BodyType.ROCKY_PLANET else rng.uniform(10, 300),
            base_habitability=hab,
            deposits=_generate_deposits(au, rng),
        )
        bodies.append(planet)

        moon_count = rng.randint(0, 3)
        bodies.extend(_generate_moons(planet, moon_count, rng, star_name))

    return StarSystem(name=star_name, bodies=bodies)


def _find_home_planet(system: StarSystem) -> SystemBody:
    """Pick the most habitable rocky planet."""
    candidates = [
        b for b in system.bodies
        if b.body_type == BodyType.ROCKY_PLANET and b.base_habitability > 0.2
    ]
    if not candidates:
        candidates = [b for b in system.bodies if b.body_type == BodyType.ROCKY_PLANET]
    if not candidates:
        candidates = [b for b in system.bodies if b.body_type != BodyType.STAR]
    candidates.sort(key=lambda b: b.base_habitability, reverse=True)
    return candidates[0]


def _ensure_home_deposits(body: SystemBody, rng: random.Random):
    """Ensure the home planet has all resource types."""
    present = {d.resource for d in body.deposits}
    for rt in ResourceType:
        if rt not in present:
            body.deposits.append(ResourceDeposit(
                resource=rt,
                quantity=rng.uniform(1000, 3000),
                accessibility=rng.uniform(0.5, 0.9),
                depth=rng.uniform(0.0, 0.4),
                instability=0.0,
            ))


def create_new_game(seed: int | None = None) -> GameState:
    rng = random.Random(seed)
    system = generate_system(seed)

    home = _find_home_planet(system)
    _ensure_home_deposits(home, rng)
    home.base_habitability = max(home.base_habitability, 0.6)

    # Starting stockpile
    stockpile = ResourceStockpile()
    for rt in ResourceType:
        stockpile.raw[rt] = 200.0
        stockpile.refined[rt] = 100.0
    stockpile.refined[ResourceType.STELLARIUM] = 150.0

    # Starting private sector
    private_sector = PrivateSector(installations={
        InstallationType.FARM: PrivateInstallations(count=5, employed=2.5, profitability=0.0),
        InstallationType.CONSUMER_FACTORY: PrivateInstallations(count=3, employed=1.5, profitability=0.0),
        InstallationType.REFINERY: PrivateInstallations(count=2, employed=1.0, profitability=0.0),
    })

    colony = Colony(
        id=str(uuid.uuid4())[:8],
        name=f"{home.name} Colony",
        body_id=home.id,
        demographics=Demographics(
            children=75.0,
            working_age=375.0,
            elderly=50.0,
            fertility_rate=2.5,
            base_mortality=0.005,
            infant_mortality=0.01,
        ),
        workforce=Workforce(unskilled=250.0, skilled=100.0, specialist=25.0),
        morale=Morale(value=0.70),
        needs=ColonyNeeds(),
        state_installations={
            InstallationType.EXTRACTOR: 20,
            InstallationType.REFINERY: 10,
            InstallationType.FACTORY: 10,
            InstallationType.RESEARCH_LAB: 5,
            InstallationType.TRAINING_CENTER: 3,
        },
        private_sector=private_sector,
        treasury=Treasury(),
        market=Market(),
        stockpile=stockpile,
        build_queue=[],
        habitability=home.base_habitability,
    )

    return GameState(
        system=system,
        colonies=[colony],
        tech_tree=TechTree(),
        ship_designs=[d for d in DEFAULT_SHIP_DESIGNS],
    )
