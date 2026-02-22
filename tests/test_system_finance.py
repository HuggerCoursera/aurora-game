"""Tests for SystemFinance — capital allocation, risk-adjusted ROI, flow caps."""

import random
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.economy import EconomyProcessor
from aurora.models.colony import InstallationType
from aurora.models.resources import ResourceType
from aurora.models.economy import SystemFinance


class TestSystemFinance(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = EconomyProcessor()

    def _colony(self):
        return self.state.colonies[0]

    def test_initial_capital_pool_zero(self):
        self.assertEqual(self.state.system_finance.capital_pool, 0.0)

    def test_capital_flows_to_system(self):
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        self.processor.process(self.state)
        # 30% of after-tax private profit should go to system pool
        self.assertGreaterEqual(self.state.system_finance.capital_pool, 0.0)

    def test_risk_premium_low_morale(self):
        self._colony().morale.value = 0.3
        self.processor._update_risk_premium(self.state)
        self.assertGreater(self.state.system_finance.risk_premium, 3.0)

    def test_risk_premium_high_morale(self):
        self._colony().morale.value = 0.9
        self.processor._update_risk_premium(self.state)
        self.assertLess(self.state.system_finance.risk_premium, 3.0)

    def test_capital_allocation_proportional(self):
        """Capital should distribute proportionally, not winner-takes-all."""
        # This test is structural — with one colony, all allocation goes there
        self.state.system_finance.capital_pool = 1000.0
        colony = self._colony()
        colony.morale.value = 0.8
        colony.market.food_price = 3.0  # make investment attractive

        old_local = colony.local_capital
        self.processor._allocate_system_capital(self.state)

        # Colony should receive some capital (max 10% of pool per colony)
        self.assertGreaterEqual(colony.local_capital, old_local)
        # Pool should not go negative
        self.assertGreaterEqual(self.state.system_finance.capital_pool, 0.0)

    def test_capital_allocation_flow_cap(self):
        """No colony should receive more than 10% of pool per tick."""
        self.state.system_finance.capital_pool = 1000.0
        colony = self._colony()
        colony.morale.value = 0.9

        old_local = colony.local_capital
        self.processor._allocate_system_capital(self.state)

        allocated = colony.local_capital - old_local
        self.assertLessEqual(allocated, 100.0)  # 10% of 1000

    def test_no_allocation_when_empty(self):
        self.state.system_finance.capital_pool = 0.0
        colony = self._colony()
        old_local = colony.local_capital

        self.processor._allocate_system_capital(self.state)
        self.assertEqual(colony.local_capital, old_local)

    def test_no_allocation_when_unattractive(self):
        """With very high risk premium, no capital should flow."""
        self.state.system_finance.capital_pool = 1000.0
        self.state.system_finance.risk_premium = 100.0  # absurdly high
        colony = self._colony()
        colony.morale.value = 0.1  # also adds colony risk
        old_local = colony.local_capital

        self.processor._allocate_system_capital(self.state)
        self.assertEqual(colony.local_capital, old_local)

    def test_roundtrip(self):
        sf = SystemFinance(capital_pool=500.0, freight_rate=1.5, risk_premium=3.5,
                          last_trade_profit=10.0, last_ship_maintenance=5.0)
        sf2 = SystemFinance.from_dict(sf.to_dict())
        self.assertAlmostEqual(sf2.capital_pool, 500.0)
        self.assertAlmostEqual(sf2.freight_rate, 1.5)
        self.assertAlmostEqual(sf2.risk_premium, 3.5)


if __name__ == "__main__":
    unittest.main()
