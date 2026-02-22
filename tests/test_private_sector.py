"""Tests for PrivateSector model, profitability estimation, diminishing returns."""

import unittest

from aurora.generation.starsystem import create_new_game
from aurora.models.colony import InstallationType, INSTALLATION_BUILD_COSTS
from aurora.models.economy import PrivateSector, PrivateInstallations
from aurora.simulation.economy import EconomyProcessor


class TestPrivateSectorModel(unittest.TestCase):
    def test_total_installations(self):
        ps = PrivateSector(installations={
            InstallationType.FARM: PrivateInstallations(count=5),
            InstallationType.CONSUMER_FACTORY: PrivateInstallations(count=3),
            InstallationType.EXTRACTOR: PrivateInstallations(count=10),
        })
        self.assertEqual(ps.total_installations(), 18)

    def test_total_employed(self):
        ps = PrivateSector(installations={
            InstallationType.FARM: PrivateInstallations(count=5, employed=2.5),
            InstallationType.CONSUMER_FACTORY: PrivateInstallations(count=3, employed=1.0),
        })
        self.assertAlmostEqual(ps.total_employed(), 3.5)

    def test_get_creates_missing(self):
        ps = PrivateSector(installations={})
        pi = ps.get(InstallationType.SHIPYARD)
        self.assertEqual(pi.count, 0)
        self.assertIn(InstallationType.SHIPYARD, ps.installations)

    def test_get_returns_existing(self):
        ps = PrivateSector(installations={
            InstallationType.FARM: PrivateInstallations(count=7),
        })
        pi = ps.get(InstallationType.FARM)
        self.assertEqual(pi.count, 7)

    def test_empty_sector(self):
        ps = PrivateSector(installations={})
        self.assertEqual(ps.total_installations(), 0)
        self.assertAlmostEqual(ps.total_employed(), 0.0)


class TestProfitabilityEstimation(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = EconomyProcessor()

    def test_estimate_farm_positive(self):
        colony = self.state.colonies[0]
        tick_fraction = self.state.tick_days / 365.0
        # High food price should make farms profitable
        colony.market.food_price = 5.0
        colony.habitability = 0.8
        roi = self.processor._estimate_profitability(colony, InstallationType.FARM, tick_fraction)
        self.assertGreater(roi, 0)

    def test_estimate_diminishing_returns(self):
        colony = self.state.colonies[0]
        tick_fraction = self.state.tick_days / 365.0
        colony.market.food_price = 5.0
        colony.habitability = 0.8

        # No existing farms
        colony.private_sector.get(InstallationType.FARM).count = 0
        roi_zero = self.processor._estimate_profitability(colony, InstallationType.FARM, tick_fraction)

        # Many existing farms — diminishing returns
        colony.private_sector.get(InstallationType.FARM).count = 50
        roi_fifty = self.processor._estimate_profitability(colony, InstallationType.FARM, tick_fraction)

        self.assertGreater(roi_zero, roi_fifty)

    def test_estimate_research_lab_zero(self):
        colony = self.state.colonies[0]
        tick_fraction = self.state.tick_days / 365.0
        roi = self.processor._estimate_profitability(colony, InstallationType.RESEARCH_LAB, tick_fraction)
        self.assertAlmostEqual(roi, 0.0)

    def test_estimate_training_center_zero(self):
        colony = self.state.colonies[0]
        tick_fraction = self.state.tick_days / 365.0
        roi = self.processor._estimate_profitability(colony, InstallationType.TRAINING_CENTER, tick_fraction)
        self.assertAlmostEqual(roi, 0.0)

    def test_all_types_can_be_estimated(self):
        colony = self.state.colonies[0]
        tick_fraction = self.state.tick_days / 365.0
        investable = [
            InstallationType.EXTRACTOR, InstallationType.REFINERY,
            InstallationType.FACTORY, InstallationType.FARM,
            InstallationType.CONSUMER_FACTORY, InstallationType.SHIPYARD,
        ]
        for it in investable:
            roi = self.processor._estimate_profitability(colony, it, tick_fraction)
            # Should not crash, result is a number
            self.assertIsInstance(roi, float)


class TestNewInstallationTypes(unittest.TestCase):
    def test_farm_has_build_cost(self):
        self.assertIn(InstallationType.FARM, INSTALLATION_BUILD_COSTS)

    def test_consumer_factory_has_build_cost(self):
        self.assertIn(InstallationType.CONSUMER_FACTORY, INSTALLATION_BUILD_COSTS)

    def test_shipyard_has_build_cost(self):
        self.assertIn(InstallationType.SHIPYARD, INSTALLATION_BUILD_COSTS)

    def test_all_types_have_costs(self):
        for it in InstallationType:
            self.assertIn(it, INSTALLATION_BUILD_COSTS)


if __name__ == "__main__":
    unittest.main()
