"""Trade processor — intra-system trade routes."""

from __future__ import annotations

from aurora.state import GameState
from aurora.models.resources import ResourceType
from aurora.models.colony import InstallationType

BASE_FREIGHT_RATE = 3.0


class TradeProcessor:
    def process(self, state: GameState) -> list[str]:
        events: list[str] = []

        # Update freight rate based on private trade ships
        total_private_trade_ships = sum(
            1 for s in state.ships if s.owner == "private"
        )
        state.system_finance.freight_rate = BASE_FREIGHT_RATE / (1.0 + 0.1 * total_private_trade_ships)

        # Process active trade routes
        for route in state.trade_routes:
            if not route.active or not route.ship_ids:
                continue

            origin = state.get_colony(route.origin_colony_id)
            dest = state.get_colony(route.dest_colony_id)
            if not origin or not dest:
                continue

            # Count active ships on this route
            active_ships = []
            for sid in route.ship_ids:
                ship = next((s for s in state.ships if s.id == sid), None)
                if ship:
                    active_ships.append(ship)

            if not active_ships:
                continue

            for ship in active_ships:
                design = next((d for d in state.ship_designs if d.name == ship.design_name), None)
                if not design:
                    continue

                if route.resource is None:
                    # Passenger route — not implemented in v1
                    continue

                # Cargo transfer
                cargo = min(design.cargo_capacity, origin.stockpile.refined.get(route.resource, 0))
                if cargo <= 0:
                    continue

                # Fuel cost
                origin_body = state.system.get_body(origin.body_id)
                dest_body = state.system.get_body(dest.body_id)
                if not origin_body or not dest_body:
                    continue

                distance = abs(origin_body.orbit.semi_major_axis - dest_body.orbit.semi_major_axis)
                distance = max(distance, 0.1)
                fuel_cost = distance * design.fuel_per_au
                available_fuel = origin.stockpile.refined.get(ResourceType.STELLARIUM, 0)
                if available_fuel < fuel_cost:
                    continue

                # Execute trade
                origin.stockpile.refined[route.resource] -= cargo
                dest.stockpile.refined[route.resource] = dest.stockpile.refined.get(route.resource, 0) + cargo
                origin.stockpile.refined[ResourceType.STELLARIUM] -= fuel_cost

                # Revenue calculation
                origin_price = origin.market.resource_prices.get(route.resource, 1.0)
                dest_price = dest.market.resource_prices.get(route.resource, 1.0)
                revenue = cargo * (dest_price - origin_price)
                cost = fuel_cost * origin.market.resource_prices.get(ResourceType.STELLARIUM, 1.0) + design.maintenance_cost
                profit = revenue - cost

                # Maintenance
                if ship.owner == "state":
                    origin.treasury.balance -= design.maintenance_cost
                else:
                    state.system_finance.capital_pool -= design.maintenance_cost

                # Profit distribution
                if profit > 0:
                    if ship.owner == "state":
                        origin.treasury.balance += profit
                    else:
                        state.system_finance.capital_pool += profit
                        state.system_finance.last_trade_profit += profit

                events.append(
                    f"Trade: {cargo:.0f}t {route.resource.name} from {origin.name} to {dest.name} (profit: {profit:.1f}$)"
                )

        # Private trade route establishment
        ev = self._establish_private_routes(state)
        events.extend(ev)

        return events

    def _establish_private_routes(self, state: GameState) -> list[str]:
        """Autonomous: private sector opens routes when profitable."""
        events = []
        if len(state.colonies) < 2:
            return events

        # Find available private ships not on routes
        assigned_ships = set()
        for route in state.trade_routes:
            assigned_ships.update(route.ship_ids)

        available_private_ships = [
            s for s in state.ships
            if s.owner == "private" and s.id not in assigned_ships
        ]

        if not available_private_ships:
            return events

        # Check each colony pair for profitable routes
        for i, origin in enumerate(state.colonies):
            for dest in state.colonies[i + 1:]:
                origin_body = state.system.get_body(origin.body_id)
                dest_body = state.system.get_body(dest.body_id)
                if not origin_body or not dest_body:
                    continue

                distance = abs(origin_body.orbit.semi_major_axis - dest_body.orbit.semi_major_axis)
                distance = max(distance, 0.1)

                for rt in ResourceType:
                    origin_price = origin.market.resource_prices.get(rt, 1.0)
                    dest_price = dest.market.resource_prices.get(rt, 1.0)
                    price_diff = dest_price - origin_price

                    if price_diff <= 0:
                        continue

                    # Estimate profitability
                    if not available_private_ships:
                        return events

                    ship = available_private_ships[0]
                    design = next((d for d in state.ship_designs if d.name == ship.design_name), None)
                    if not design or design.cargo_capacity <= 0:
                        continue

                    revenue = price_diff * design.cargo_capacity
                    fuel_cost = distance * design.fuel_per_au * origin.market.resource_prices.get(ResourceType.STELLARIUM, 1.0)
                    cost = fuel_cost + design.maintenance_cost + state.system_finance.freight_rate * distance * design.cargo_capacity * 0.01

                    if revenue > cost * (1 + state.system_finance.risk_premium / 10):
                        import uuid
                        route_id = str(uuid.uuid4())[:8]
                        from aurora.models.ships import TradeRoute
                        new_route = TradeRoute(
                            id=route_id,
                            origin_colony_id=origin.id,
                            dest_colony_id=dest.id,
                            resource=rt,
                            ship_ids=[ship.id],
                            owner="private",
                        )
                        state.trade_routes.append(new_route)
                        available_private_ships.pop(0)
                        events.append(f"Private trade route opened: {rt.name} from {origin.name} to {dest.name}")

        return events
