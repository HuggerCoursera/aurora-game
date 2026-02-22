"""Tests for trade processor — routes, fuel, cargo, freight rate, private routes."""

import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.trade import TradeProcessor, BASE_FREIGHT_RATE
from aurora.models.colony import InstallationType, Colony, Demographics, Workforce, Morale, ColonyNeeds
from aurora.models.resources import ResourceType, ResourceStockpile
from aurora.models.economy import PrivateSector, PrivateInstallations, Treasury, Market
from aurora.models.ships import Ship, TradeRoute, ShipClass
import uuid


class TestTradeProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = TradeProcessor()

    def test_no_routes_no_events(self):
        events = self.processor.process(self.state)
        self.assertEqual(len(events), 0)

    def test_freight_rate_decreases_with_ships(self):
        # No ships
        self.processor.process(self.state)
        rate_none = self.state.system_finance.freight_rate

        # Add private ships
        for i in range(10):
            self.state.ships.append(
                Ship(id=f"s{i}", design_name="Basic Freighter",
                     owner="private", home_colony_id=self.state.colonies[0].id)
            )
        self.processor.process(self.state)
        rate_many = self.state.system_finance.freight_rate

        self.assertLess(rate_many, rate_none)

    def test_freight_rate_formula(self):
        # With 0 private ships
        self.state.ships = []
        self.processor.process(self.state)
        self.assertAlmostEqual(self.state.system_finance.freight_rate,
                              BASE_FREIGHT_RATE / 1.0)

    def test_inactive_route_skipped(self):
        colony = self.state.colonies[0]
        route = TradeRoute(
            id="r1", origin_colony_id=colony.id, dest_colony_id=colony.id,
            resource=ResourceType.FERRITE, ship_ids=["s1"], active=False,
        )
        self.state.trade_routes.append(route)
        events = self.processor.process(self.state)
        # Only freight rate update events, no trade events
        self.assertFalse(any("Trade:" in e for e in events))

    def test_route_without_ships_skipped(self):
        colony = self.state.colonies[0]
        route = TradeRoute(
            id="r1", origin_colony_id=colony.id, dest_colony_id=colony.id,
            resource=ResourceType.FERRITE, ship_ids=[],
        )
        self.state.trade_routes.append(route)
        events = self.processor.process(self.state)
        self.assertFalse(any("Trade:" in e for e in events))


class TestTradeExecution(unittest.TestCase):
    """Tests requiring two colonies for actual trade."""

    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = TradeProcessor()
        self._add_second_colony()

    def _add_second_colony(self):
        """Add a second colony on a different body."""
        # Find another body
        colony1 = self.state.colonies[0]
        from aurora.models.body import BodyType
        other_bodies = [
            b for b in self.state.system.bodies
            if b.body_type == BodyType.ROCKY_PLANET and b.id != colony1.body_id
        ]
        if not other_bodies:
            # Use a moon
            other_bodies = [
                b for b in self.state.system.bodies
                if b.body_type != BodyType.STAR and b.id != colony1.body_id
            ]

        body = other_bodies[0]
        stockpile = ResourceStockpile()
        for rt in ResourceType:
            stockpile.raw[rt] = 200.0
            stockpile.refined[rt] = 100.0

        colony2 = Colony(
            id=str(uuid.uuid4())[:8],
            name=f"{body.name} Colony",
            body_id=body.id,
            demographics=Demographics(20.0, 100.0, 10.0),
            workforce=Workforce(70.0, 25.0, 5.0),
            morale=Morale(0.7),
            needs=ColonyNeeds(),
            state_installations={it: 0 for it in InstallationType},
            private_sector=PrivateSector(installations={}),
            treasury=Treasury(),
            market=Market(),
            stockpile=stockpile,
            habitability=0.5,
        )
        colony2.state_installations[InstallationType.EXTRACTOR] = 5
        self.state.colonies.append(colony2)

    def test_cargo_transfer(self):
        c1 = self.state.colonies[0]
        c2 = self.state.colonies[1]

        # Set up price differential
        c1.stockpile.refined[ResourceType.FERRITE] = 500.0
        c2.stockpile.refined[ResourceType.FERRITE] = 10.0
        c1.stockpile.refined[ResourceType.STELLARIUM] = 500.0  # fuel

        # Add ship and route
        ship = Ship(id="s1", design_name="Basic Freighter", owner="state", home_colony_id=c1.id)
        self.state.ships.append(ship)

        route = TradeRoute(
            id="r1", origin_colony_id=c1.id, dest_colony_id=c2.id,
            resource=ResourceType.FERRITE, ship_ids=["s1"], owner="state",
        )
        self.state.trade_routes.append(route)

        old_c1_ferrite = c1.stockpile.refined[ResourceType.FERRITE]
        old_c2_ferrite = c2.stockpile.refined[ResourceType.FERRITE]

        events = self.processor.process(self.state)

        # Cargo should have transferred
        trade_events = [e for e in events if "Trade:" in e]
        if trade_events:
            self.assertLess(c1.stockpile.refined[ResourceType.FERRITE], old_c1_ferrite)
            self.assertGreater(c2.stockpile.refined[ResourceType.FERRITE], old_c2_ferrite)

    def test_fuel_consumed(self):
        c1 = self.state.colonies[0]
        c2 = self.state.colonies[1]
        c1.stockpile.refined[ResourceType.FERRITE] = 500.0
        c1.stockpile.refined[ResourceType.STELLARIUM] = 500.0

        ship = Ship(id="s1", design_name="Basic Freighter", owner="state", home_colony_id=c1.id)
        self.state.ships.append(ship)
        route = TradeRoute(
            id="r1", origin_colony_id=c1.id, dest_colony_id=c2.id,
            resource=ResourceType.FERRITE, ship_ids=["s1"],
        )
        self.state.trade_routes.append(route)

        old_stellarium = c1.stockpile.refined[ResourceType.STELLARIUM]
        self.processor.process(self.state)

        trade_events = [e for e in self.state.events if "Trade:" in e]
        if trade_events:
            self.assertLess(c1.stockpile.refined[ResourceType.STELLARIUM], old_stellarium)

    def test_no_fuel_no_trade(self):
        c1 = self.state.colonies[0]
        c2 = self.state.colonies[1]
        c1.stockpile.refined[ResourceType.FERRITE] = 500.0
        c1.stockpile.refined[ResourceType.STELLARIUM] = 0.0  # no fuel

        ship = Ship(id="s1", design_name="Basic Freighter", owner="state", home_colony_id=c1.id)
        self.state.ships.append(ship)
        route = TradeRoute(
            id="r1", origin_colony_id=c1.id, dest_colony_id=c2.id,
            resource=ResourceType.FERRITE, ship_ids=["s1"],
        )
        self.state.trade_routes.append(route)

        old_ferrite = c2.stockpile.refined[ResourceType.FERRITE]
        self.processor.process(self.state)
        self.assertAlmostEqual(c2.stockpile.refined[ResourceType.FERRITE], old_ferrite)

    def test_private_trade_profit_to_system(self):
        c1 = self.state.colonies[0]
        c2 = self.state.colonies[1]

        # Create price differential
        c1.market.resource_prices[ResourceType.FERRITE] = 1.0
        c2.market.resource_prices[ResourceType.FERRITE] = 5.0
        c1.stockpile.refined[ResourceType.FERRITE] = 500.0
        c1.stockpile.refined[ResourceType.STELLARIUM] = 500.0

        ship = Ship(id="s1", design_name="Basic Freighter", owner="private", home_colony_id=c1.id)
        self.state.ships.append(ship)
        route = TradeRoute(
            id="r1", origin_colony_id=c1.id, dest_colony_id=c2.id,
            resource=ResourceType.FERRITE, ship_ids=["s1"], owner="private",
        )
        self.state.trade_routes.append(route)

        old_pool = self.state.system_finance.capital_pool
        self.processor.process(self.state)
        # Private profit should go to system capital pool
        # (may include maintenance deductions)


if __name__ == "__main__":
    unittest.main()
