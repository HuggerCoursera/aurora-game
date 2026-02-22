"""Tests for extraction processor."""

import random
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.extraction import ExtractionProcessor
from aurora.models.resources import ResourceType, ResourceDeposit
from aurora.models.colony import InstallationType


class TestExtractionProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = ExtractionProcessor()

    def test_mining_adds_to_raw(self):
        colony = self.state.colonies[0]
        body = self.state.system.get_body(colony.body_id)
        # Ensure there's a shallow, accessible deposit
        body.deposits = [ResourceDeposit(ResourceType.FERRITE, 5000, 0.9, 0.1)]
        old_raw = colony.stockpile.raw[ResourceType.FERRITE]

        random.seed(999)  # Avoid instability events
        self.processor.process(self.state)
        self.assertGreater(colony.stockpile.raw[ResourceType.FERRITE], old_raw)

    def test_mining_reduces_deposit(self):
        colony = self.state.colonies[0]
        body = self.state.system.get_body(colony.body_id)
        body.deposits = [ResourceDeposit(ResourceType.FERRITE, 5000, 0.9, 0.1)]
        old_qty = body.deposits[0].quantity

        random.seed(999)
        self.processor.process(self.state)
        self.assertLess(body.deposits[0].quantity, old_qty)

    def test_accessibility_decays(self):
        colony = self.state.colonies[0]
        body = self.state.system.get_body(colony.body_id)
        body.deposits = [ResourceDeposit(ResourceType.FERRITE, 5000, 0.9, 0.1)]
        old_access = body.deposits[0].accessibility

        random.seed(999)
        self.processor.process(self.state)
        self.assertLessEqual(body.deposits[0].accessibility, old_access)

    def test_instability_increases(self):
        colony = self.state.colonies[0]
        body = self.state.system.get_body(colony.body_id)
        body.deposits = [ResourceDeposit(ResourceType.FERRITE, 5000, 0.9, 0.1)]

        random.seed(999)
        self.processor.process(self.state)
        self.assertGreater(body.deposits[0].instability, 0.0)

    def test_deep_deposit_no_tech(self):
        colony = self.state.colonies[0]
        body = self.state.system.get_body(colony.body_id)
        body.deposits = [ResourceDeposit(ResourceType.FERRITE, 5000, 0.9, 0.8)]  # deep
        old_raw = colony.stockpile.raw[ResourceType.FERRITE]

        random.seed(999)
        self.processor.process(self.state)
        # Deep deposit should not be mined without tech
        self.assertAlmostEqual(colony.stockpile.raw[ResourceType.FERRITE], old_raw)

    def test_habitability_changes_from_heat(self):
        colony = self.state.colonies[0]
        body = self.state.system.get_body(colony.body_id)
        body.deposits = [ResourceDeposit(ResourceType.STELLARIUM, 5000, 0.9, 0.1)]
        old_hab = colony.habitability

        random.seed(999)
        self.processor.process(self.state)
        # Stellarium has heat_per_unit = 1.0, should reduce habitability
        self.assertLess(colony.habitability, old_hab)

    def test_cryonite_improves_habitability(self):
        colony = self.state.colonies[0]
        body = self.state.system.get_body(colony.body_id)
        body.deposits = [ResourceDeposit(ResourceType.CRYONITE, 5000, 0.9, 0.1)]
        colony.habitability = 0.5
        old_hab = colony.habitability

        random.seed(999)
        self.processor.process(self.state)
        # Cryonite has heat_per_unit = -0.5, should improve habitability
        self.assertGreater(colony.habitability, old_hab)

    def test_no_extractors_no_mining(self):
        colony = self.state.colonies[0]
        colony.state_installations[InstallationType.EXTRACTOR] = 0
        body = self.state.system.get_body(colony.body_id)
        body.deposits = [ResourceDeposit(ResourceType.FERRITE, 5000, 0.9, 0.1)]
        old_raw = colony.stockpile.raw[ResourceType.FERRITE]

        self.processor.process(self.state)
        self.assertAlmostEqual(colony.stockpile.raw[ResourceType.FERRITE], old_raw)


if __name__ == "__main__":
    unittest.main()
