"""Tests for treasury — tax collection, expenses, negative balance."""

import random
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.economy import EconomyProcessor
from aurora.models.colony import InstallationType
from aurora.models.resources import ResourceType
from aurora.models.economy import Treasury


class TestTreasury(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = EconomyProcessor()

    def _colony(self):
        return self.state.colonies[0]

    def test_initial_balance(self):
        colony = self._colony()
        self.assertEqual(colony.treasury.balance, 100.0)

    def test_tax_rates_default(self):
        t = Treasury()
        self.assertEqual(t.income_tax_rate, 0.10)
        self.assertEqual(t.corporate_tax_rate, 0.15)

    def test_tax_rates_clamp(self):
        t = Treasury(income_tax_rate=0.5, corporate_tax_rate=0.5)
        self.assertEqual(t.income_tax_rate, 0.5)

    def test_revenue_collected(self):
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        self.processor.process(self.state)
        self.assertGreater(colony.treasury.last_revenue, 0)

    def test_expenses_paid(self):
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        self.processor.process(self.state)
        self.assertGreater(colony.treasury.last_expenses, 0)

    def test_higher_tax_more_revenue(self):
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        colony.treasury.income_tax_rate = 0.05
        colony.treasury.corporate_tax_rate = 0.05
        self.processor.process(self.state)
        rev_low = colony.treasury.last_revenue

        # Reset state
        self.state = create_new_game(seed=42)
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        colony.treasury.income_tax_rate = 0.40
        colony.treasury.corporate_tax_rate = 0.40
        self.processor.process(self.state)
        rev_high = colony.treasury.last_revenue

        self.assertGreater(rev_high, rev_low)

    def test_negative_balance_morale_penalty(self):
        colony = self._colony()
        colony.treasury.balance = -10.0
        colony.morale.value = 0.7
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        self.processor.process(self.state)
        # Morale target gets -0.1 penalty, so morale should be lower than normal
        self.assertLess(colony.morale.value, 0.75)

    def test_severe_deficit_degrades_state(self):
        colony = self._colony()
        colony.treasury.balance = -100.0
        old_extractors = colony.state_installations[InstallationType.EXTRACTOR]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        random.seed(999)
        self.processor.process(self.state)
        self.assertLess(colony.state_installations[InstallationType.EXTRACTOR], old_extractors)

    def test_more_state_installations_more_expenses(self):
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        colony.state_installations[InstallationType.EXTRACTOR] = 5
        self.processor.process(self.state)
        exp_few = colony.treasury.last_expenses

        self.state = create_new_game(seed=42)
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 5000.0

        colony.state_installations[InstallationType.EXTRACTOR] = 100
        self.processor.process(self.state)
        exp_many = colony.treasury.last_expenses

        self.assertGreater(exp_many, exp_few)

    def test_treasury_roundtrip(self):
        t = Treasury(balance=42.0, income_tax_rate=0.20, corporate_tax_rate=0.30,
                     last_revenue=5.0, last_expenses=3.0)
        t2 = Treasury.from_dict(t.to_dict())
        self.assertAlmostEqual(t2.balance, 42.0)
        self.assertAlmostEqual(t2.income_tax_rate, 0.20)
        self.assertAlmostEqual(t2.last_revenue, 5.0)


if __name__ == "__main__":
    unittest.main()
