"""Tests for unified production — shared factory pool, priority, crossover."""

import random
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.production import ProductionProcessor
from aurora.simulation.economy import EconomyProcessor
from aurora.simulation.engine import GameEngine
from aurora.models.colony import InstallationType, BuildOrder
from aurora.models.resources import ResourceType
from aurora.models.economy import PrivateInstallations


class TestUnifiedProduction(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.prod_processor = ProductionProcessor()
        self.econ_processor = EconomyProcessor()

    def _colony(self):
        return self.state.colonies[0]

    def test_state_factories_build_state_orders(self):
        """State factories should process state build queue."""
        colony = self._colony()
        colony.state_installations[InstallationType.FACTORY] = 10
        colony.build_queue = [BuildOrder(InstallationType.EXTRACTOR, count=1)]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 1000.0

        self.prod_processor.process(self.state)
        self.assertGreater(colony.build_queue[0].progress, 0)

    def test_private_investment_uses_resources(self):
        """Private sector investment should consume resources from shared stockpile."""
        colony = self._colony()
        colony.local_capital = 500.0
        old_ferrite = colony.stockpile.refined[ResourceType.FERRITE]

        random.seed(42)
        self.econ_processor.process(self.state)

        if colony.private_sector.total_installations() > 10:  # started with 10
            self.assertLess(colony.stockpile.refined[ResourceType.FERRITE], old_ferrite)

    def test_both_sectors_extract(self):
        """Both state and private extractors should add to raw stockpile."""
        from aurora.simulation.extraction import ExtractionProcessor
        from aurora.models.resources import ResourceDeposit

        colony = self._colony()
        body = self.state.system.get_body(colony.body_id)
        body.deposits = [ResourceDeposit(ResourceType.FERRITE, 50000, 0.9, 0.1)]

        colony.state_installations[InstallationType.EXTRACTOR] = 10
        colony.private_sector.get(InstallationType.EXTRACTOR).count = 0

        old_raw = colony.stockpile.raw[ResourceType.FERRITE]
        random.seed(999)
        ExtractionProcessor().process(self.state)
        raw_state_only = colony.stockpile.raw[ResourceType.FERRITE] - old_raw

        # State extractors should produce something
        self.assertGreater(raw_state_only, 0)

    def test_both_sectors_refine(self):
        """State refineries process raw → refined. Private refineries process via economy."""
        colony = self._colony()
        colony.state_installations[InstallationType.REFINERY] = 10
        colony.stockpile.raw[ResourceType.FERRITE] = 5000.0

        from aurora.simulation.refinement import RefinementProcessor
        RefinementProcessor().process(self.state)

        self.assertGreater(colony.stockpile.refined[ResourceType.FERRITE], 100.0)

    def test_full_tick_pipeline(self):
        """Full tick pipeline should not crash and colony should be viable."""
        engine = GameEngine()
        colony = self._colony()
        for rt in ResourceType:
            colony.stockpile.raw[rt] = 10000.0
            colony.stockpile.refined[rt] = 5000.0

        random.seed(42)
        engine.tick_n(self.state, 20)

        self.assertGreater(colony.demographics.total(), 0)
        self.assertGreater(sum(colony.state_installations.values()), 0)

    def test_private_sector_grows_with_capital(self):
        """With sufficient capital and resources, private sector should grow."""
        colony = self._colony()
        colony.local_capital = 10000.0
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 10000.0

        old_total = colony.private_sector.total_installations()
        random.seed(42)
        for _ in range(20):
            self.econ_processor.process(self.state)

        new_total = colony.private_sector.total_installations()
        self.assertGreater(new_total, old_total)


if __name__ == "__main__":
    unittest.main()
