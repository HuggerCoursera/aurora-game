"""Tests for ship models and serialization."""

import unittest

from aurora.models.ships import Ship, TradeRoute, ShipDesign, ShipClass, DEFAULT_SHIP_DESIGNS
from aurora.models.resources import ResourceType


class TestShipDesign(unittest.TestCase):
    def test_default_designs_exist(self):
        self.assertEqual(len(DEFAULT_SHIP_DESIGNS), 3)

    def test_freighter_design(self):
        freighter = next(d for d in DEFAULT_SHIP_DESIGNS if d.ship_class == ShipClass.FREIGHTER)
        self.assertEqual(freighter.name, "Basic Freighter")
        self.assertGreater(freighter.cargo_capacity, 0)
        self.assertEqual(freighter.passenger_capacity, 0)

    def test_tanker_design(self):
        tanker = next(d for d in DEFAULT_SHIP_DESIGNS if d.ship_class == ShipClass.TANKER)
        self.assertEqual(tanker.name, "Basic Tanker")
        self.assertGreater(tanker.cargo_capacity, 0)

    def test_passenger_design(self):
        passenger = next(d for d in DEFAULT_SHIP_DESIGNS if d.ship_class == ShipClass.PASSENGER)
        self.assertEqual(passenger.name, "Basic Passenger")
        self.assertGreater(passenger.passenger_capacity, 0)
        self.assertEqual(passenger.cargo_capacity, 0)

    def test_design_roundtrip(self):
        d = ShipDesign(
            ship_class=ShipClass.FREIGHTER, name="Custom Ship",
            cargo_capacity=200, passenger_capacity=0,
            fuel_per_au=3.0, crew=0.002, maintenance_cost=1.0,
            build_cost={ResourceType.FERRITE: 50.0, ResourceType.GRAVITITE: 25.0},
            build_points=300.0,
        )
        d2 = ShipDesign.from_dict(d.to_dict())
        self.assertEqual(d2.name, "Custom Ship")
        self.assertEqual(d2.ship_class, ShipClass.FREIGHTER)
        self.assertAlmostEqual(d2.cargo_capacity, 200)
        self.assertAlmostEqual(d2.build_cost[ResourceType.FERRITE], 50.0)
        self.assertAlmostEqual(d2.build_points, 300.0)

    def test_all_designs_have_build_costs(self):
        for d in DEFAULT_SHIP_DESIGNS:
            self.assertGreater(len(d.build_cost), 0)
            self.assertGreater(d.build_points, 0)


class TestShip(unittest.TestCase):
    def test_defaults(self):
        s = Ship(id="s1", design_name="Basic Freighter", owner="state", home_colony_id="c1")
        self.assertAlmostEqual(s.condition, 1.0)

    def test_roundtrip(self):
        s = Ship(id="s1", design_name="Basic Freighter", owner="private",
                home_colony_id="c1", condition=0.8)
        s2 = Ship.from_dict(s.to_dict())
        self.assertEqual(s2.id, "s1")
        self.assertEqual(s2.owner, "private")
        self.assertAlmostEqual(s2.condition, 0.8)

    def test_owner_state(self):
        s = Ship(id="s1", design_name="Test", owner="state", home_colony_id="c1")
        self.assertEqual(s.owner, "state")

    def test_owner_private(self):
        s = Ship(id="s1", design_name="Test", owner="private", home_colony_id="c1")
        self.assertEqual(s.owner, "private")


class TestTradeRoute(unittest.TestCase):
    def test_cargo_route(self):
        r = TradeRoute(id="r1", origin_colony_id="c1", dest_colony_id="c2",
                      resource=ResourceType.FERRITE, ship_ids=["s1", "s2"])
        self.assertEqual(r.resource, ResourceType.FERRITE)
        self.assertEqual(len(r.ship_ids), 2)
        self.assertTrue(r.active)

    def test_passenger_route(self):
        r = TradeRoute(id="r1", origin_colony_id="c1", dest_colony_id="c2", resource=None)
        self.assertIsNone(r.resource)

    def test_roundtrip_cargo(self):
        r = TradeRoute(id="r1", origin_colony_id="c1", dest_colony_id="c2",
                      resource=ResourceType.STELLARIUM, ship_ids=["s1"],
                      owner="private", active=False)
        r2 = TradeRoute.from_dict(r.to_dict())
        self.assertEqual(r2.resource, ResourceType.STELLARIUM)
        self.assertEqual(r2.owner, "private")
        self.assertFalse(r2.active)

    def test_roundtrip_passenger(self):
        r = TradeRoute(id="r1", origin_colony_id="c1", dest_colony_id="c2", resource=None)
        r2 = TradeRoute.from_dict(r.to_dict())
        self.assertIsNone(r2.resource)


if __name__ == "__main__":
    unittest.main()
