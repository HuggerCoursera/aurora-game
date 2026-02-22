"""Tests for economy processor — private sectors, consumption, morale, treasury."""

import random
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.economy import EconomyProcessor, FOOD_PER_CAPITA, CG_PER_CAPITA
from aurora.simulation.engine import GameEngine
from aurora.models.resources import ResourceType
from aurora.models.colony import InstallationType, Colony
from aurora.models.economy import PrivateInstallations


class TestEconomyProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = EconomyProcessor()

    def _colony(self) -> Colony:
        return self.state.colonies[0]

    def test_prices_scarcity(self):
        colony = self._colony()
        colony.stockpile.raw[ResourceType.FERRITE] = 1.0
        colony.stockpile.refined[ResourceType.FERRITE] = 1.0
        self.processor.process(self.state)
        ferrite_price = colony.market.resource_prices[ResourceType.FERRITE]

        colony.stockpile.raw[ResourceType.FERRITE] = 10000.0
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
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        self.processor.process(self.state)
        self.assertNotAlmostEqual(colony.morale.value, 0.5, places=2)
        self.assertLess(abs(colony.morale.value - 0.5), 0.3)

    def test_starvation_causes_death(self):
        colony = self._colony()
        colony.stockpile.refined[ResourceType.POLYMERS] = 0.0
        colony.private_sector.get(InstallationType.FARM).count = 0
        old_pop = colony.demographics.total()

        random.seed(999)
        self.processor.process(self.state)

        if colony.needs.food_satisfaction() < 0.5:
            self.assertLess(colony.demographics.total(), old_pop)

    def test_labor_reallocation_gradual(self):
        colony = self._colony()
        farm_pi = colony.private_sector.get(InstallationType.FARM)
        old_employed = farm_pi.employed

        self.processor.process(self.state)
        if farm_pi.employed != old_employed:
            change = abs(farm_pi.employed - old_employed)
            self.assertLess(change, old_employed * 0.5)

    def test_investment_builds_installation(self):
        colony = self._colony()
        colony.local_capital = 200.0
        colony.stockpile.refined[ResourceType.FERRITE] = 500.0
        colony.stockpile.refined[ResourceType.POLYMERS] = 500.0
        colony.stockpile.refined[ResourceType.GRAVITITE] = 500.0
        old_total = colony.private_sector.total_installations()

        random.seed(999)
        self.processor.process(self.state)
        self.assertGreaterEqual(colony.private_sector.total_installations(), old_total)

    def test_divestment_unprofitable(self):
        colony = self._colony()
        farm_pi = colony.private_sector.get(InstallationType.FARM)
        farm_pi.count = 100
        # Create extreme labor scarcity: tons of state demand, tiny workforce
        colony.state_installations[InstallationType.EXTRACTOR] = 500
        colony.workforce.unskilled = 10.0
        colony.workforce.skilled = 0.0
        colony.workforce.specialist = 0.0
        colony.demographics.working_age = 10.0
        # Remove polymers so farms can't produce
        colony.stockpile.refined[ResourceType.POLYMERS] = 0.0
        colony.habitability = 0.01

        # Run enough ticks to accumulate 31+ unprofitable ticks
        random.seed(999)
        for _ in range(35):
            self.processor.process(self.state)

        self.assertGreaterEqual(farm_pi.unprofitable_ticks, 30)
        old_count = farm_pi.count

        # One more tick should trigger divestment
        self.processor.process(self.state)
        self.assertLess(farm_pi.count, old_count)

    def test_unrest_at_low_morale(self):
        colony = self._colony()
        colony.morale.value = 0.1
        total_inst = sum(colony.state_installations.values()) + colony.private_sector.total_installations()

        random.seed(1)
        self.processor.process(self.state)
        new_total = sum(colony.state_installations.values()) + colony.private_sector.total_installations()
        self.assertLessEqual(new_total, total_inst)

    def test_labor_competition(self):
        colony = self._colony()
        colony.state_installations[InstallationType.EXTRACTOR] = 100
        self.processor.process(self.state)
        wage_high = colony.market.wage_level

        colony.state_installations[InstallationType.EXTRACTOR] = 5
        self.processor.process(self.state)
        wage_low = colony.market.wage_level

        self.assertGreater(wage_high, wage_low)

    def test_treasury_collects_taxes(self):
        colony = self._colony()
        old_balance = colony.treasury.balance
        # Give resources so economy runs
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0
        colony.stockpile.raw[ResourceType.FERRITE] = 5000.0

        self.processor.process(self.state)
        # Treasury should have collected some revenue
        self.assertGreater(colony.treasury.last_revenue, 0)

    def test_treasury_pays_expenses(self):
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        self.processor.process(self.state)
        self.assertGreater(colony.treasury.last_expenses, 0)

    def test_treasury_crisis_degrades_installations(self):
        colony = self._colony()
        colony.treasury.balance = -100.0  # severe crisis
        old_extractors = colony.state_installations[InstallationType.EXTRACTOR]

        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        random.seed(999)
        self.processor.process(self.state)
        self.assertLess(colony.state_installations[InstallationType.EXTRACTOR], old_extractors)

    def test_system_capital_pool_grows(self):
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        self.processor.process(self.state)
        # Some after-tax profit should flow to system pool
        # (depends on whether private sector is profitable)
        # Just verify it doesn't crash and pool >= 0
        self.assertGreaterEqual(self.state.system_finance.capital_pool, 0.0)

    def test_risk_premium_adjusts(self):
        self.state.colonies[0].morale.value = 0.3  # low morale
        self.processor.process(self.state)
        high_risk = self.state.system_finance.risk_premium

        self.state.colonies[0].morale.value = 0.9  # high morale
        self.processor.process(self.state)
        low_risk = self.state.system_finance.risk_premium

        self.assertGreater(high_risk, low_risk)

    def test_emergent_50_ticks(self):
        """Run 50 ticks and verify colony is viable."""
        state = create_new_game(seed=42)
        engine = GameEngine()
        colony = state.colonies[0]

        for rt in ResourceType:
            colony.stockpile.raw[rt] = 10000.0
            colony.stockpile.refined[rt] = 5000.0

        colony.morale.value = 0.8

        random.seed(42)
        engine.tick_n(state, 50)

        self.assertGreater(colony.demographics.total(), 0)
        self.assertGreater(sum(colony.state_installations.values()), 0)


if __name__ == "__main__":
    unittest.main()
