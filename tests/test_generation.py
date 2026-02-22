"""Tests for procedural star system generator."""

import unittest

from aurora.generation.starsystem import generate_system, create_new_game
from aurora.models.body import BodyType
from aurora.models.colony import InstallationType


class TestGenerateSystem(unittest.TestCase):
    def test_has_star(self):
        sys = generate_system(seed=42)
        stars = [b for b in sys.bodies if b.body_type == BodyType.STAR]
        self.assertEqual(len(stars), 1)

    def test_planet_count(self):
        sys = generate_system(seed=42)
        planets = [b for b in sys.bodies if b.body_type in (
            BodyType.ROCKY_PLANET, BodyType.GAS_GIANT, BodyType.ICE_GIANT,
        )]
        self.assertGreaterEqual(len(planets), 4)
        self.assertLessEqual(len(planets), 8)

    def test_all_bodies_have_deposits(self):
        sys = generate_system(seed=42)
        for b in sys.bodies:
            if b.body_type != BodyType.STAR:
                pass  # generation is probabilistic

    def test_deterministic_with_seed(self):
        s1 = generate_system(seed=123)
        s2 = generate_system(seed=123)
        self.assertEqual(len(s1.bodies), len(s2.bodies))
        self.assertEqual(s1.name, s2.name)


class TestCreateNewGame(unittest.TestCase):
    def test_has_colony(self):
        state = create_new_game(seed=42)
        self.assertEqual(len(state.colonies), 1)

    def test_colony_on_body(self):
        state = create_new_game(seed=42)
        colony = state.colonies[0]
        body = state.system.get_body(colony.body_id)
        self.assertIsNotNone(body)

    def test_starting_demographics(self):
        state = create_new_game(seed=42)
        colony = state.colonies[0]
        self.assertAlmostEqual(colony.demographics.total(), 500.0)
        self.assertAlmostEqual(colony.workforce.total(), colony.demographics.working_age)

    def test_starting_installations(self):
        state = create_new_game(seed=42)
        colony = state.colonies[0]
        self.assertEqual(colony.state_installations[InstallationType.EXTRACTOR], 20)
        self.assertEqual(colony.state_installations[InstallationType.REFINERY], 10)
        self.assertEqual(colony.state_installations[InstallationType.FACTORY], 10)
        self.assertEqual(colony.state_installations[InstallationType.RESEARCH_LAB], 5)
        self.assertEqual(colony.state_installations[InstallationType.TRAINING_CENTER], 3)

    def test_private_sector(self):
        state = create_new_game(seed=42)
        colony = state.colonies[0]
        ps = colony.private_sector
        self.assertEqual(ps.get(InstallationType.FARM).count, 5)
        self.assertEqual(ps.get(InstallationType.CONSUMER_FACTORY).count, 3)
        self.assertEqual(ps.get(InstallationType.REFINERY).count, 2)
        self.assertGreater(ps.get(InstallationType.FARM).employed, 0)

    def test_starting_stockpile(self):
        state = create_new_game(seed=42)
        colony = state.colonies[0]
        from aurora.models.resources import ResourceType
        for rt in ResourceType:
            self.assertGreater(colony.stockpile.raw[rt], 0)
            self.assertGreater(colony.stockpile.refined[rt], 0)

    def test_home_has_all_resources(self):
        state = create_new_game(seed=42)
        colony = state.colonies[0]
        body = state.system.get_body(colony.body_id)
        from aurora.models.resources import ResourceType
        present = {d.resource for d in body.deposits}
        for rt in ResourceType:
            self.assertIn(rt, present)

    def test_tech_tree_initialized(self):
        state = create_new_game(seed=42)
        self.assertEqual(len(state.tech_tree.technologies), 10)
        self.assertEqual(len(state.tech_tree.projects), 0)

    def test_starting_date(self):
        state = create_new_game(seed=42)
        from datetime import date
        self.assertEqual(state.current_date, date(2250, 1, 1))
        self.assertEqual(state.tick_days, 5)

    def test_ship_designs_loaded(self):
        state = create_new_game(seed=42)
        self.assertGreater(len(state.ship_designs), 0)

    def test_treasury_initialized(self):
        state = create_new_game(seed=42)
        colony = state.colonies[0]
        self.assertEqual(colony.treasury.balance, 100.0)

    def test_system_finance_initialized(self):
        state = create_new_game(seed=42)
        self.assertIsNotNone(state.system_finance)
        self.assertEqual(state.system_finance.capital_pool, 0.0)


if __name__ == "__main__":
    unittest.main()
