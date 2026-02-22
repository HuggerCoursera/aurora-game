"""Tests for divestment — grace period, percentage decay, liquidation value."""

import random
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.economy import EconomyProcessor
from aurora.models.colony import InstallationType, INSTALLATION_BUILD_COSTS
from aurora.models.resources import ResourceType
from aurora.models.economy import PrivateInstallations


class TestDivestment(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = EconomyProcessor()

    def _colony(self):
        return self.state.colonies[0]

    def test_grace_period_no_divestment(self):
        """No divestment before 30 unprofitable ticks."""
        colony = self._colony()
        pi = colony.private_sector.get(InstallationType.FARM)
        pi.count = 50
        pi.unprofitable_ticks = 25  # below 30 grace period
        pi.profitability = -1.0

        old_count = pi.count
        events = self.processor._divestment(colony, self.state)
        self.assertEqual(pi.count, old_count)
        self.assertEqual(len(events), 0)

    def test_divestment_after_grace(self):
        """Divestment occurs after 30 unprofitable ticks."""
        colony = self._colony()
        pi = colony.private_sector.get(InstallationType.FARM)
        pi.count = 100
        pi.unprofitable_ticks = 35

        old_count = pi.count
        events = self.processor._divestment(colony, self.state)
        self.assertLess(pi.count, old_count)
        self.assertGreater(len(events), 0)

    def test_decay_rate_increases_over_time(self):
        """Decay rate should be higher at tick 60 than tick 31."""
        colony = self._colony()
        pi = colony.private_sector.get(InstallationType.FARM)

        # At tick 31 (excess=1)
        pi.count = 1000
        pi.unprofitable_ticks = 31
        self.processor._divestment(colony, self.state)
        count_31 = pi.count

        # Reset
        pi.count = 1000
        pi.unprofitable_ticks = 60  # excess=30, higher decay
        self.processor._divestment(colony, self.state)
        count_60 = pi.count

        lost_31 = 1000 - count_31
        lost_60 = 1000 - count_60
        self.assertGreater(lost_60, lost_31)

    def test_decay_rate_capped_at_2_percent(self):
        """Decay rate should never exceed 2% per tick."""
        colony = self._colony()
        pi = colony.private_sector.get(InstallationType.FARM)
        pi.count = 1000
        pi.unprofitable_ticks = 200  # very long unprofitable

        self.processor._divestment(colony, self.state)
        lost = 1000 - pi.count
        # 2% of 1000 = 20
        self.assertLessEqual(lost, 20)

    def test_minimum_one_lost(self):
        """At least 1 installation lost per divestment tick."""
        colony = self._colony()
        pi = colony.private_sector.get(InstallationType.FARM)
        pi.count = 2  # small count, 0.3% would be < 1
        pi.unprofitable_ticks = 31

        self.processor._divestment(colony, self.state)
        self.assertLess(pi.count, 2)

    def test_liquidation_value_to_system_pool(self):
        """Divested installations should contribute 50% build cost to system pool."""
        colony = self._colony()
        pi = colony.private_sector.get(InstallationType.FARM)
        pi.count = 100
        pi.unprofitable_ticks = 35

        old_pool = self.state.system_finance.capital_pool
        self.processor._divestment(colony, self.state)

        lost = 100 - pi.count
        expected_value = sum(INSTALLATION_BUILD_COSTS[InstallationType.FARM].values()) * 0.5 * lost
        actual_gain = self.state.system_finance.capital_pool - old_pool
        self.assertAlmostEqual(actual_gain, expected_value, places=1)

    def test_profitable_sector_no_divestment(self):
        """Profitable sectors (unprofitable_ticks = 0) should never divest."""
        colony = self._colony()
        pi = colony.private_sector.get(InstallationType.FARM)
        pi.count = 50
        pi.unprofitable_ticks = 0
        pi.profitability = 1.0

        events = self.processor._divestment(colony, self.state)
        self.assertEqual(pi.count, 50)

    def test_zero_count_no_crash(self):
        """Divesting with count=0 should not crash."""
        colony = self._colony()
        pi = colony.private_sector.get(InstallationType.FARM)
        pi.count = 0
        pi.unprofitable_ticks = 50

        events = self.processor._divestment(colony, self.state)
        self.assertEqual(len(events), 0)


if __name__ == "__main__":
    unittest.main()
