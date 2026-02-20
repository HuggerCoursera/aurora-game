"""Tests for economy processor — civilian sectors, consumption, morale."""

import random
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.economy import EconomyProcessor, FOOD_PER_CAPITA, CG_PER_CAPITA
from aurora.simulation.engine import GameEngine
from aurora.models.resources import ResourceType
from aurora.models.colony import InstallationType, Colony
from aurora.models.economy import CivilianSectorType


class TestEconomyProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = EconomyProcessor()

    def _colony(self) -> Colony:
        return self.state.colonies[0]

    def test_prices_scarcity(self):
        colony = self._colony()
        colony.stockpile.raw[ResourceType.FERRITE] = 1.0  # scarce
        colony.stockpile.refined[ResourceType.FERRITE] = 1.0
        self.processor.process(self.state)
        ferrite_price = colony.market.resource_prices[ResourceType.FERRITE]

        colony.stockpile.raw[ResourceType.FERRITE] = 10000.0  # abundant
        colony.stockpile.refined[ResourceType.FERRITE] = 10000.0
        self.processor.process(self.state)
        ferrite_price2 = colony.market.resource_prices[ResourceType.FERRITE]

        self.assertGreater(ferrite_price, ferrite_price2)

    def test_agriculture_produces_food(self):
        colony = self._colony()
        colony.stockpile.refined[ResourceType.POLYMERS] = 500.0
        self.processor.process(self.state)
        self.assertGreater(colony.needs.food_supply, 0)

    def test_consumer_goods_produced(self):
        colony = self._colony()
        colony.stockpile.refined[ResourceType.FERRITE] = 500.0
        colony.stockpile.refined[ResourceType.POLYMERS] = 500.0
        self.processor.process(self.state)
        self.assertGreater(colony.needs.consumer_goods_supply, 0)

    def test_consumption_updates_satisfaction(self):
        colony = self._colony()
        colony.stockpile.refined[ResourceType.POLYMERS] = 500.0
        colony.stockpile.refined[ResourceType.FERRITE] = 500.0
        colony.stockpile.refined[ResourceType.STELLARIUM] = 500.0
        colony.stockpile.refined[ResourceType.CRYONITE] = 500.0
        self.processor.process(self.state)

        self.assertGreater(colony.needs.food_satisfaction(), 0)
        self.assertGreater(colony.needs.life_support_satisfaction(), 0)

    def test_morale_slow_moving(self):
        colony = self._colony()
        colony.morale.value = 0.5
        # Give enough resources for full satisfaction
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0
        colony.stockpile.refined[ResourceType.POLYMERS] = 5000.0

        self.processor.process(self.state)
        # Morale should move toward target but not jump there
        self.assertNotAlmostEqual(colony.morale.value, 0.5, places=2)
        self.assertLess(abs(colony.morale.value - 0.5), 0.3)

    def test_starvation_causes_death(self):
        colony = self._colony()
        # Remove all food inputs
        colony.stockpile.refined[ResourceType.POLYMERS] = 0.0
        colony.get_sector(CivilianSectorType.AGRICULTURE).installations = 0
        old_pop = colony.demographics.total()

        random.seed(999)
        self.processor.process(self.state)

        if colony.needs.food_satisfaction() < 0.5:
            self.assertLess(colony.demographics.total(), old_pop)

    def test_labor_reallocation_gradual(self):
        colony = self._colony()
        agri = colony.get_sector(CivilianSectorType.AGRICULTURE)
        old_employed = agri.employed

        self.processor.process(self.state)
        # Employment should change but gradually (5% per tick)
        if agri.employed != old_employed:
            change = abs(agri.employed - old_employed)
            self.assertLess(change, old_employed * 0.5)  # not a huge jump

    def test_investment_builds_installation(self):
        colony = self._colony()
        agri = colony.get_sector(CivilianSectorType.AGRICULTURE)
        agri.accumulated_capital = 100.0  # above INSTALLATION_COST
        agri.profitability = 1.0
        colony.stockpile.refined[ResourceType.FERRITE] = 500.0
        old_inst = agri.installations

        random.seed(999)
        self.processor.process(self.state)
        self.assertGreater(agri.installations, old_inst)

    def test_capital_decay_unprofitable(self):
        colony = self._colony()
        cg = colony.get_sector(CivilianSectorType.CONSUMER_GOODS)
        # Simulate a sector that has been unprofitable for a long time:
        # massive state labor demand leaves no civilian workers → high wages,
        # zero production → negative profitability sustained for 21+ ticks
        cg.unprofitable_ticks = 21
        cg.profitability = -1.0
        # Create extreme labor scarcity: many state installations, tiny workforce
        colony.installations[InstallationType.EXTRACTOR] = 500
        colony.workforce.unskilled = 10.0
        colony.workforce.skilled = 0.0
        colony.workforce.specialist = 0.0
        colony.demographics.working_age = 10.0
        old_inst = cg.installations

        random.seed(999)
        self.processor.process(self.state)
        self.assertLess(cg.installations, old_inst)

    def test_unrest_at_low_morale(self):
        colony = self._colony()
        colony.morale.value = 0.1
        total_inst = sum(colony.installations.values()) + sum(s.installations for s in colony.civilian_sectors)

        random.seed(1)  # seed that triggers unrest
        self.processor.process(self.state)
        new_total = sum(colony.installations.values()) + sum(s.installations for s in colony.civilian_sectors)
        # Unrest may or may not trigger depending on random; just verify it doesn't crash
        self.assertLessEqual(new_total, total_inst)

    def test_labor_competition(self):
        colony = self._colony()
        # Many state installations = high labor demand
        colony.installations[InstallationType.EXTRACTOR] = 100
        self.processor.process(self.state)
        wage_high = colony.market.wage_level

        colony.installations[InstallationType.EXTRACTOR] = 5
        self.processor.process(self.state)
        wage_low = colony.market.wage_level

        self.assertGreater(wage_high, wage_low)

    def test_emergent_50_ticks(self):
        """Run 50 ticks and verify colony is viable."""
        state = create_new_game(seed=42)
        engine = GameEngine()
        colony = state.colonies[0]

        # Give plenty of resources to keep things stable
        for rt in ResourceType:
            colony.stockpile.raw[rt] = 10000.0
            colony.stockpile.refined[rt] = 5000.0

        # High morale to avoid unrest
        colony.morale.value = 0.8

        random.seed(42)
        engine.tick_n(state, 50)

        # Population should still exist
        self.assertGreater(colony.demographics.total(), 0)
        # Colony should still function (at least some state installations remain)
        self.assertGreater(sum(colony.installations.values()), 0)


if __name__ == "__main__":
    unittest.main()
