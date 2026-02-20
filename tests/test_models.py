"""Tests for all game models — creation, defaults, serialization."""

import unittest
from aurora.models.resources import ResourceType, ResourceDeposit, ResourceStockpile
from aurora.models.body import BodyType, OrbitalParameters, SystemBody
from aurora.models.system import StarSystem
from aurora.models.colony import (
    Demographics, Workforce, Morale, ColonyNeeds, BuildOrder,
    InstallationType, Colony,
)
from aurora.models.economy import CivilianSector, CivilianSectorType, Market
from aurora.models.research import Technology, ResearchProject, TechTree


class TestResourceDeposit(unittest.TestCase):
    def test_roundtrip(self):
        d = ResourceDeposit(ResourceType.FERRITE, 1000, 0.8, 0.2, 0.05)
        d2 = ResourceDeposit.from_dict(d.to_dict())
        self.assertEqual(d.resource, d2.resource)
        self.assertAlmostEqual(d.quantity, d2.quantity)
        self.assertAlmostEqual(d.instability, d2.instability)


class TestResourceStockpile(unittest.TestCase):
    def test_defaults(self):
        s = ResourceStockpile()
        for rt in ResourceType:
            self.assertEqual(s.raw[rt], 0.0)
            self.assertEqual(s.refined[rt], 0.0)

    def test_roundtrip(self):
        s = ResourceStockpile()
        s.raw[ResourceType.STELLARIUM] = 42.5
        s.refined[ResourceType.CRYONITE] = 10.0
        s2 = ResourceStockpile.from_dict(s.to_dict())
        self.assertAlmostEqual(s2.raw[ResourceType.STELLARIUM], 42.5)
        self.assertAlmostEqual(s2.refined[ResourceType.CRYONITE], 10.0)


class TestDemographics(unittest.TestCase):
    def test_total(self):
        d = Demographics(children=75, working_age=375, elderly=50)
        self.assertAlmostEqual(d.total(), 500.0)

    def test_dependency_ratio(self):
        d = Demographics(children=75, working_age=375, elderly=50)
        self.assertAlmostEqual(d.dependency_ratio(), (75 + 50) / 375)

    def test_dependency_ratio_zero_working(self):
        d = Demographics(children=10, working_age=0, elderly=5)
        self.assertEqual(d.dependency_ratio(), float("inf"))

    def test_roundtrip(self):
        d = Demographics(children=75, working_age=375, elderly=50, fertility_rate=2.3)
        d2 = Demographics.from_dict(d.to_dict())
        self.assertAlmostEqual(d.total(), d2.total())
        self.assertAlmostEqual(d.fertility_rate, d2.fertility_rate)


class TestWorkforce(unittest.TestCase):
    def test_effective(self):
        w = Workforce(unskilled=100, skilled=50, specialist=10)
        self.assertAlmostEqual(w.effective(), 100 + 50 * 1.5 + 10 * 3.0)

    def test_total(self):
        w = Workforce(unskilled=100, skilled=50, specialist=10)
        self.assertAlmostEqual(w.total(), 160.0)

    def test_roundtrip(self):
        w = Workforce(unskilled=100, skilled=50, specialist=10)
        w2 = Workforce.from_dict(w.to_dict())
        self.assertAlmostEqual(w.effective(), w2.effective())


class TestColonyNeeds(unittest.TestCase):
    def test_satisfaction_full(self):
        n = ColonyNeeds(food_demand=10, food_supply=10)
        self.assertAlmostEqual(n.food_satisfaction(), 1.0)

    def test_satisfaction_partial(self):
        n = ColonyNeeds(food_demand=10, food_supply=5)
        self.assertAlmostEqual(n.food_satisfaction(), 0.5)

    def test_satisfaction_over(self):
        n = ColonyNeeds(food_demand=10, food_supply=20)
        self.assertAlmostEqual(n.food_satisfaction(), 1.0)

    def test_roundtrip(self):
        n = ColonyNeeds(food_demand=10, food_supply=8, life_support_demand=5, life_support_supply=4)
        n2 = ColonyNeeds.from_dict(n.to_dict())
        self.assertAlmostEqual(n.food_satisfaction(), n2.food_satisfaction())


class TestCivilianSector(unittest.TestCase):
    def test_defaults(self):
        s = CivilianSector(sector_type=CivilianSectorType.AGRICULTURE)
        self.assertEqual(s.installations, 0)
        self.assertEqual(s.employed, 0.0)

    def test_roundtrip(self):
        s = CivilianSector(
            sector_type=CivilianSectorType.AGRICULTURE,
            installations=5, employed=2.0, profitability=0.5,
        )
        s2 = CivilianSector.from_dict(s.to_dict())
        self.assertEqual(s2.sector_type, CivilianSectorType.AGRICULTURE)
        self.assertEqual(s2.installations, 5)
        self.assertAlmostEqual(s2.profitability, 0.5)


class TestMarket(unittest.TestCase):
    def test_defaults(self):
        m = Market()
        for rt in ResourceType:
            self.assertEqual(m.resource_prices[rt], 1.0)
        self.assertEqual(m.food_price, 1.0)
        self.assertEqual(m.wage_level, 1.0)

    def test_roundtrip(self):
        m = Market()
        m.resource_prices[ResourceType.FERRITE] = 2.5
        m.food_price = 1.5
        m2 = Market.from_dict(m.to_dict())
        self.assertAlmostEqual(m2.resource_prices[ResourceType.FERRITE], 2.5)
        self.assertAlmostEqual(m2.food_price, 1.5)


class TestTechnology(unittest.TestCase):
    def test_effective_strength_prototype(self):
        t = Technology(id="t1", name="T1", category="test", discovery_cost=100)
        self.assertAlmostEqual(t.effective_strength(0), 0.5)

    def test_effective_strength_half(self):
        t = Technology(id="t1", name="T1", category="test", discovery_cost=100)
        self.assertAlmostEqual(t.effective_strength(50), 0.75)

    def test_effective_strength_full(self):
        t = Technology(id="t1", name="T1", category="test", discovery_cost=100)
        self.assertAlmostEqual(t.effective_strength(100), 1.0)

    def test_roundtrip(self):
        t = Technology(id="t1", name="T1", category="test", discovery_cost=100,
                       effects={"bonus": 0.5})
        t2 = Technology.from_dict(t.to_dict())
        self.assertEqual(t2.id, "t1")
        self.assertEqual(t2.effects["bonus"], 0.5)


class TestTechTree(unittest.TestCase):
    def test_initial_techs(self):
        tt = TechTree()
        self.assertEqual(len(tt.technologies), 10)

    def test_prerequisites(self):
        tt = TechTree()
        # cryogenic_processing requires advanced_metallurgy
        self.assertFalse(tt.prerequisites_met("cryogenic_processing"))
        tt.projects["advanced_metallurgy"] = ResearchProject(
            tech_id="advanced_metallurgy", is_discovered=True,
        )
        self.assertTrue(tt.prerequisites_met("cryogenic_processing"))

    def test_effective_bonus_undiscovered(self):
        tt = TechTree()
        self.assertAlmostEqual(tt.get_effective_bonus("efficient_extraction", "extractor_bonus"), 0.0)

    def test_effective_bonus_discovered(self):
        tt = TechTree()
        tt.projects["efficient_extraction"] = ResearchProject(
            tech_id="efficient_extraction", is_discovered=True, refinement_level=100,
        )
        bonus = tt.get_effective_bonus("efficient_extraction", "extractor_bonus")
        self.assertAlmostEqual(bonus, 0.5)  # 0.5 effect * 1.0 strength


class TestSystemBody(unittest.TestCase):
    def test_roundtrip(self):
        b = SystemBody(
            id="b1", name="Planet", body_type=BodyType.ROCKY_PLANET,
            orbit=OrbitalParameters(semi_major_axis=1.0, parent_id="star1"),
            radius=6000, mass=1.0, base_habitability=0.7,
            deposits=[ResourceDeposit(ResourceType.FERRITE, 500, 0.8, 0.1)],
        )
        b2 = SystemBody.from_dict(b.to_dict())
        self.assertEqual(b2.name, "Planet")
        self.assertEqual(b2.body_type, BodyType.ROCKY_PLANET)
        self.assertEqual(len(b2.deposits), 1)


class TestStarSystem(unittest.TestCase):
    def test_roundtrip(self):
        s = StarSystem(name="Test", bodies=[
            SystemBody(id="s1", name="Star", body_type=BodyType.STAR,
                       orbit=OrbitalParameters(semi_major_axis=0.0),
                       radius=696000, mass=333000),
        ])
        s2 = StarSystem.from_dict(s.to_dict())
        self.assertEqual(s2.name, "Test")
        self.assertEqual(len(s2.bodies), 1)


class TestColony(unittest.TestCase):
    def test_roundtrip(self):
        c = Colony(
            id="c1", name="Test Colony", body_id="b1",
            demographics=Demographics(75, 375, 50),
            workforce=Workforce(250, 100, 25),
            morale=Morale(0.7),
            needs=ColonyNeeds(),
            installations={InstallationType.EXTRACTOR: 10, InstallationType.REFINERY: 5,
                          InstallationType.FACTORY: 5, InstallationType.RESEARCH_LAB: 2,
                          InstallationType.TRAINING_CENTER: 1},
            civilian_sectors=[
                CivilianSector(CivilianSectorType.AGRICULTURE, installations=3),
            ],
            habitability=0.6,
        )
        c2 = Colony.from_dict(c.to_dict())
        self.assertEqual(c2.name, "Test Colony")
        self.assertEqual(c2.installations[InstallationType.EXTRACTOR], 10)
        self.assertAlmostEqual(c2.demographics.total(), 500.0)
        self.assertEqual(len(c2.civilian_sectors), 1)

    def test_state_labor_demand(self):
        c = Colony(
            id="c1", name="T", body_id="b1",
            demographics=Demographics(0, 100, 0),
            workforce=Workforce(100, 0, 0),
            morale=Morale(),
            needs=ColonyNeeds(),
            installations={InstallationType.EXTRACTOR: 10, InstallationType.REFINERY: 5,
                          InstallationType.FACTORY: 0, InstallationType.RESEARCH_LAB: 0,
                          InstallationType.TRAINING_CENTER: 0},
        )
        self.assertAlmostEqual(c.state_labor_demand(), 15 * 0.5)


if __name__ == "__main__":
    unittest.main()
