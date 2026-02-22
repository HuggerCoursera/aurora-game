"""Tests for refinement processor."""

import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.refinement import RefinementProcessor
from aurora.models.resources import ResourceType, RESOURCE_PROPERTIES
from aurora.models.colony import InstallationType


class TestRefinementProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = RefinementProcessor()

    def test_raw_to_refined(self):
        colony = self.state.colonies[0]
        colony.stockpile.raw[ResourceType.FERRITE] = 500.0
        old_refined = colony.stockpile.refined[ResourceType.FERRITE]

        self.processor.process(self.state)
        self.assertGreater(colony.stockpile.refined[ResourceType.FERRITE], old_refined)

    def test_efficiency_respected(self):
        colony = self.state.colonies[0]
        # Clear everything and set just one resource
        for rt in ResourceType:
            colony.stockpile.raw[rt] = 0.0
        colony.stockpile.raw[ResourceType.GRAVITITE] = 1000.0
        colony.stockpile.refined[ResourceType.GRAVITITE] = 0.0

        self.processor.process(self.state)

        raw_consumed = 1000.0 - colony.stockpile.raw[ResourceType.GRAVITITE]
        refined_gained = colony.stockpile.refined[ResourceType.GRAVITITE]
        if raw_consumed > 0:
            actual_eff = refined_gained / raw_consumed
            expected_eff = RESOURCE_PROPERTIES[ResourceType.GRAVITITE]["refine_efficiency"]
            self.assertAlmostEqual(actual_eff, expected_eff, places=2)

    def test_throughput_scales_with_refineries(self):
        colony = self.state.colonies[0]
        for rt in ResourceType:
            colony.stockpile.raw[rt] = 0.0
        colony.stockpile.raw[ResourceType.FERRITE] = 10000.0
        colony.stockpile.refined[ResourceType.FERRITE] = 0.0

        colony.state_installations[InstallationType.REFINERY] = 5
        self.processor.process(self.state)
        refined_5 = colony.stockpile.refined[ResourceType.FERRITE]

        # Reset
        colony.stockpile.raw[ResourceType.FERRITE] = 10000.0
        colony.stockpile.refined[ResourceType.FERRITE] = 0.0
        colony.state_installations[InstallationType.REFINERY] = 20
        self.processor.process(self.state)
        refined_20 = colony.stockpile.refined[ResourceType.FERRITE]

        self.assertGreater(refined_20, refined_5)

    def test_no_refineries_no_refinement(self):
        colony = self.state.colonies[0]
        colony.state_installations[InstallationType.REFINERY] = 0
        colony.stockpile.raw[ResourceType.FERRITE] = 500.0
        old_refined = colony.stockpile.refined[ResourceType.FERRITE]

        self.processor.process(self.state)
        self.assertAlmostEqual(colony.stockpile.refined[ResourceType.FERRITE], old_refined)


if __name__ == "__main__":
    unittest.main()
