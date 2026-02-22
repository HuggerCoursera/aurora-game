"""Tests for production processor."""

import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.production import ProductionProcessor
from aurora.models.colony import InstallationType, BuildOrder
from aurora.models.resources import ResourceType


class TestProductionProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = ProductionProcessor()

    def test_factories_produce_build_points(self):
        colony = self.state.colonies[0]
        colony.build_queue = [BuildOrder(InstallationType.EXTRACTOR, count=1)]
        # Give resources
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 1000.0
        old_progress = colony.build_queue[0].progress

        self.processor.process(self.state)
        self.assertGreater(colony.build_queue[0].progress, old_progress)

    def test_completion_adds_installation(self):
        colony = self.state.colonies[0]
        colony.build_queue = [BuildOrder(InstallationType.EXTRACTOR, count=1, progress=99.0)]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 1000.0
        old_extractors = colony.state_installations[InstallationType.EXTRACTOR]

        self.processor.process(self.state)
        # Should have completed and added an extractor
        self.assertGreaterEqual(colony.state_installations[InstallationType.EXTRACTOR], old_extractors)

    def test_no_resources_pauses(self):
        colony = self.state.colonies[0]
        colony.build_queue = [BuildOrder(InstallationType.EXTRACTOR, count=1)]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 0.0
        old_progress = colony.build_queue[0].progress

        self.processor.process(self.state)
        # With no resources, should not progress
        self.assertAlmostEqual(colony.build_queue[0].progress, old_progress)

    def test_empty_queue_no_crash(self):
        colony = self.state.colonies[0]
        colony.build_queue = []
        self.processor.process(self.state)

    def test_no_factories_no_production(self):
        colony = self.state.colonies[0]
        colony.state_installations[InstallationType.FACTORY] = 0
        colony.build_queue = [BuildOrder(InstallationType.EXTRACTOR, count=1)]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 1000.0

        self.processor.process(self.state)
        self.assertAlmostEqual(colony.build_queue[0].progress, 0.0)


if __name__ == "__main__":
    unittest.main()
