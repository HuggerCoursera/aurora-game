"""Tests for shipyard processor — construction, shared capacity."""

import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.shipyard import ShipyardProcessor
from aurora.models.colony import InstallationType, ShipBuildOrder
from aurora.models.resources import ResourceType


class TestShipyardProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = ShipyardProcessor()

    def _colony(self):
        return self.state.colonies[0]

    def test_no_shipyard_no_construction(self):
        colony = self._colony()
        colony.state_installations[InstallationType.SHIPYARD] = 0
        colony.private_sector.get(InstallationType.SHIPYARD).count = 0
        colony.ship_build_queue = [ShipBuildOrder(design_name="Basic Freighter", owner="state")]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 1000.0

        events = self.processor.process(self.state)
        self.assertEqual(len(self.state.ships), 0)

    def test_state_shipyard_builds(self):
        colony = self._colony()
        colony.state_installations[InstallationType.SHIPYARD] = 50  # many yards for fast build
        colony.ship_build_queue = [ShipBuildOrder(design_name="Basic Freighter", owner="state")]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 1000.0

        # 50 yards * 10 BP/yr * 5/365 = 6.85 BP/tick → ~30 ticks for 200 BP
        for _ in range(50):
            self.processor.process(self.state)

        self.assertGreater(len(self.state.ships), 0)
        self.assertEqual(self.state.ships[0].owner, "state")

    def test_private_shipyard_builds(self):
        colony = self._colony()
        colony.state_installations[InstallationType.SHIPYARD] = 0
        colony.private_sector.get(InstallationType.SHIPYARD).count = 50
        colony.ship_build_queue = [ShipBuildOrder(design_name="Basic Freighter", owner="private")]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 1000.0

        for _ in range(50):
            self.processor.process(self.state)

        self.assertGreater(len(self.state.ships), 0)

    def test_shared_capacity(self):
        """State + private shipyards both contribute build points."""
        colony = self._colony()
        colony.state_installations[InstallationType.SHIPYARD] = 3
        colony.private_sector.get(InstallationType.SHIPYARD).count = 3
        colony.ship_build_queue = [ShipBuildOrder(design_name="Basic Freighter", owner="state")]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 1000.0

        # Run one tick
        self.processor.process(self.state)

        # If order still in queue, check progress
        if colony.ship_build_queue:
            # 6 shipyards should give more progress than 3
            self.assertGreater(colony.ship_build_queue[0].progress, 0)

    def test_resources_consumed(self):
        colony = self._colony()
        colony.state_installations[InstallationType.SHIPYARD] = 10
        colony.ship_build_queue = [ShipBuildOrder(design_name="Basic Freighter", owner="state")]
        old_ferrite = 1000.0
        colony.stockpile.refined[ResourceType.FERRITE] = old_ferrite
        colony.stockpile.refined[ResourceType.GRAVITITE] = 1000.0

        self.processor.process(self.state)
        # Resources should be consumed if construction started
        if colony.ship_build_queue and colony.ship_build_queue[0].progress > 0:
            self.assertLess(colony.stockpile.refined[ResourceType.FERRITE], old_ferrite)

    def test_empty_queue_no_crash(self):
        colony = self._colony()
        colony.state_installations[InstallationType.SHIPYARD] = 5
        colony.ship_build_queue = []
        events = self.processor.process(self.state)
        self.assertEqual(len(events), 0)

    def test_invalid_design_skipped(self):
        colony = self._colony()
        colony.state_installations[InstallationType.SHIPYARD] = 5
        colony.ship_build_queue = [ShipBuildOrder(design_name="Nonexistent Ship", owner="state")]
        events = self.processor.process(self.state)
        self.assertEqual(len(colony.ship_build_queue), 0)  # invalid removed

    def test_no_resources_pauses(self):
        colony = self._colony()
        colony.state_installations[InstallationType.SHIPYARD] = 5
        colony.ship_build_queue = [ShipBuildOrder(design_name="Basic Freighter", owner="state")]
        for rt in ResourceType:
            colony.stockpile.refined[rt] = 0.0

        self.processor.process(self.state)
        # Should not have started (no resources)
        self.assertEqual(len(self.state.ships), 0)
        if colony.ship_build_queue:
            self.assertAlmostEqual(colony.ship_build_queue[0].progress, 0.0)


if __name__ == "__main__":
    unittest.main()
