"""CLI command implementations."""

from __future__ import annotations

from aurora.state import GameState
from aurora.simulation.engine import GameEngine
from aurora.models.colony import InstallationType, BuildOrder, ShipBuildOrder
from aurora.models.resources import ResourceType
from aurora.cli.display import format_table, format_bar


def _active_colony(state: GameState):
    """Get the active colony or the first one."""
    return state.active_colony()


def cmd_status(state: GameState) -> str:
    lines = [
        f"Date: {state.current_date}  |  Turn: {state.turn}  |  Tick: {state.tick_days} days",
        "",
    ]
    for colony in state.colonies:
        pop = colony.demographics
        active = " [ACTIVE]" if state.active_colony_id == colony.id else ""
        lines.append(f"Colony: {colony.name}{active}")
        lines.append(f"  Population: {pop.total():.1f}M  |  Morale: {format_bar(colony.morale.value)}")
        lines.append(f"  Habitability: {format_bar(colony.habitability)}")
        lines.append(f"  Treasury: ${colony.treasury.balance:.1f}")

        if colony.needs.food_satisfaction() < 0.5:
            lines.append("  !! FOOD SHORTAGE - Starvation occurring !!")
        if colony.needs.life_support_satisfaction() < 0.5:
            lines.append("  !! LIFE SUPPORT CRITICAL !!")
        if colony.morale.value < 0.3:
            lines.append("  !! UNREST - Risk of installation damage !!")
        if colony.treasury.balance < -50:
            lines.append("  !! TREASURY CRISIS - Installations degrading !!")

    return "\n".join(lines)


def cmd_system(state: GameState) -> str:
    headers = ["Name", "Type", "Orbit (AU)", "Radius (km)", "Habitability"]
    rows = []
    for body in state.system.bodies:
        hab = f"{body.base_habitability:.2f}" if body.base_habitability > 0 else "-"
        parent = f" ({body.orbit.parent_id[:6]})" if body.orbit.parent_id else ""
        rows.append([
            body.name,
            body.body_type.name,
            f"{body.orbit.semi_major_axis:.2f}{parent}",
            f"{body.radius:.0f}",
            hab,
        ])
    return format_table(headers, rows)


def cmd_body(state: GameState, name: str) -> str:
    body = None
    for b in state.system.bodies:
        if b.name.lower() == name.lower():
            body = b
            break
    if not body:
        return f"Body not found: {name}"

    lines = [
        f"Name: {body.name}  |  Type: {body.body_type.name}",
        f"Orbit: {body.orbit.semi_major_axis:.2f} AU  |  Radius: {body.radius:.0f} km",
        f"Mass: {body.mass:.2f} Earth masses  |  Habitability: {body.base_habitability:.2f}",
        "",
    ]
    if body.deposits:
        headers = ["Resource", "Quantity", "Access", "Depth", "Instability"]
        rows = []
        for d in body.deposits:
            rows.append([
                d.resource.name,
                f"{d.quantity:.0f}",
                f"{d.accessibility:.2f}",
                f"{d.depth:.2f}",
                f"{d.instability:.3f}",
            ])
        lines.append(format_table(headers, rows))
    else:
        lines.append("No resource deposits.")
    return "\n".join(lines)


def cmd_select(state: GameState, name: str) -> str:
    """Select active colony by name (partial match)."""
    name_lower = name.lower()
    for colony in state.colonies:
        if name_lower in colony.name.lower():
            state.active_colony_id = colony.id
            return f"Active colony set to: {colony.name}"
    return f"Colony not found: {name}"


def cmd_colony(state: GameState) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."
    pop = colony.demographics
    wf = colony.workforce

    lines = [
        f"Colony: {colony.name}",
        f"Habitability: {format_bar(colony.habitability)}",
        f"Morale: {format_bar(colony.morale.value)}",
        f"Treasury: ${colony.treasury.balance:.1f}  (Income tax: {colony.treasury.income_tax_rate:.0%}  Corporate tax: {colony.treasury.corporate_tax_rate:.0%})",
        f"  Last revenue: ${colony.treasury.last_revenue:.2f}  Last expenses: ${colony.treasury.last_expenses:.2f}",
        "",
        f"Population: {pop.total():.1f}M (Children: {pop.children:.1f}M, Working: {pop.working_age:.1f}M, Elderly: {pop.elderly:.1f}M)",
        f"Workforce: {wf.total():.1f}M effective (Unskilled: {wf.unskilled:.1f}M, Skilled: {wf.skilled:.1f}M, Specialist: {wf.specialist:.1f}M)",
        f"Dependency Ratio: {pop.dependency_ratio():.2f}",
        "",
        "State Installations:",
    ]
    for it, count in colony.state_installations.items():
        if count > 0:
            lines.append(f"  {it.name}: {count}")

    lines.append("")
    lines.append("Private Sector:")
    headers = ["Type", "Count", "Employed", "Profitability", "Unprofit. Ticks"]
    rows = []
    for it, pi in colony.private_sector.installations.items():
        if pi.count > 0:
            rows.append([
                it.name,
                str(pi.count),
                f"{pi.employed:.2f}",
                f"{pi.profitability:.3f}",
                str(pi.unprofitable_ticks),
            ])
    if rows:
        lines.append(format_table(headers, rows))
    else:
        lines.append("  (none)")

    lines.append(f"\nLocal Capital: ${colony.local_capital:.1f}")

    if colony.build_queue:
        lines.append("\nBuild Queue:")
        for order in colony.build_queue:
            lines.append(f"  {order.installation_type.name} x{order.count} ({order.progress:.0f} BP)")

    if colony.ship_build_queue:
        lines.append("\nShip Build Queue:")
        for order in colony.ship_build_queue:
            lines.append(f"  {order.design_name} ({order.owner}) ({order.progress:.0f} BP)")

    return "\n".join(lines)


def cmd_population(state: GameState) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."
    pop = colony.demographics

    lines = [
        "Demographics:",
        f"  Children (0-15):   {pop.children:.2f}M",
        f"  Working (16-64):   {pop.working_age:.2f}M",
        f"  Elderly (65+):     {pop.elderly:.2f}M",
        f"  Total:             {pop.total():.2f}M",
        "",
        f"  Fertility Rate:    {pop.fertility_rate:.3f} (replacement ~2.1)",
        f"  Base Mortality:    {pop.base_mortality:.4f}",
        f"  Infant Mortality:  {pop.infant_mortality:.4f}",
        f"  Dependency Ratio:  {pop.dependency_ratio():.3f}",
        "",
        "Needs Satisfaction:",
        f"  Food:           {format_bar(colony.needs.food_satisfaction())}",
        f"  Life Support:   {format_bar(colony.needs.life_support_satisfaction())}",
        f"  Consumer Goods: {format_bar(colony.needs.consumer_goods_satisfaction())}",
    ]
    return "\n".join(lines)


def cmd_economy(state: GameState) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."

    lines = ["Private Economy:"]
    headers = ["Type", "Count", "Employed (M)", "Profitability", "Unprofit. Ticks"]
    rows = []
    for it, pi in colony.private_sector.installations.items():
        rows.append([
            it.name,
            str(pi.count),
            f"{pi.employed:.2f}",
            f"{pi.profitability:.3f}",
            str(pi.unprofitable_ticks),
        ])
    lines.append(format_table(headers, rows))

    lines.append(f"\nLocal Capital: ${colony.local_capital:.1f}")
    lines.append(f"System Capital Pool: ${state.system_finance.capital_pool:.1f}")
    lines.append(f"Freight Rate: ${state.system_finance.freight_rate:.2f}/ton-AU")
    lines.append(f"Risk Premium: {state.system_finance.risk_premium:.2f}")

    return "\n".join(lines)


def cmd_finance(state: GameState) -> str:
    """System-level finance overview."""
    sf = state.system_finance
    lines = [
        "System Finance:",
        f"  Capital Pool:      ${sf.capital_pool:.1f}",
        f"  Freight Rate:      ${sf.freight_rate:.2f}/ton-AU",
        f"  Risk Premium:      {sf.risk_premium:.2f}",
        f"  Last Trade Profit: ${sf.last_trade_profit:.1f}",
        f"  Ship Maintenance:  ${sf.last_ship_maintenance:.1f}",
        "",
        "Colony Treasuries:",
    ]
    headers = ["Colony", "Balance", "Revenue", "Expenses", "Income Tax", "Corp Tax"]
    rows = []
    for colony in state.colonies:
        t = colony.treasury
        rows.append([
            colony.name,
            f"${t.balance:.1f}",
            f"${t.last_revenue:.2f}",
            f"${t.last_expenses:.2f}",
            f"{t.income_tax_rate:.0%}",
            f"{t.corporate_tax_rate:.0%}",
        ])
    lines.append(format_table(headers, rows))
    return "\n".join(lines)


def cmd_market(state: GameState) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."
    m = colony.market

    lines = [
        "Market Prices:",
        f"  Food Price:           {m.food_price:.3f}",
        f"  Consumer Goods Price: {m.consumer_goods_price:.3f}",
        f"  Wage Level:           {m.wage_level:.3f}",
        "",
        "Resource Prices:",
    ]
    headers = ["Resource", "Price"]
    rows = [[rt.name, f"{price:.3f}"] for rt, price in m.resource_prices.items()]
    lines.append(format_table(headers, rows))
    return "\n".join(lines)


def cmd_stockpile(state: GameState) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."

    headers = ["Resource", "Raw", "Refined"]
    rows = []
    for rt in ResourceType:
        rows.append([
            rt.name,
            f"{colony.stockpile.raw[rt]:.1f}",
            f"{colony.stockpile.refined[rt]:.1f}",
        ])
    return format_table(headers, rows)


def cmd_deposits(state: GameState) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."
    body = state.system.get_body(colony.body_id)
    if not body:
        return "Colony body not found."

    headers = ["Resource", "Quantity", "Accessibility", "Depth", "Instability"]
    rows = []
    for d in body.deposits:
        rows.append([
            d.resource.name,
            f"{d.quantity:.0f}",
            f"{d.accessibility:.3f}",
            f"{d.depth:.2f}",
            f"{d.instability:.4f}",
        ])
    return format_table(headers, rows)


def cmd_build(state: GameState, type_name: str, count: int) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."

    type_map = {it.name.lower(): it for it in InstallationType}
    it = type_map.get(type_name.lower())
    if not it:
        return f"Unknown installation type: {type_name}. Options: {', '.join(type_map.keys())}"

    colony.build_queue.append(BuildOrder(installation_type=it, count=count))
    return f"Queued {count}x {it.name} for construction."


def cmd_tax(state: GameState, tax_type: str, rate_str: str) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."

    try:
        rate = float(rate_str)
    except ValueError:
        return "Rate must be a number (e.g. 0.15 for 15%)."

    if rate < 0 or rate > 0.5:
        return "Rate must be between 0 and 0.5 (50%)."

    if tax_type == "income":
        colony.treasury.income_tax_rate = rate
        return f"Income tax rate set to {rate:.0%}."
    elif tax_type == "corporate":
        colony.treasury.corporate_tax_rate = rate
        return f"Corporate tax rate set to {rate:.0%}."
    else:
        return "Usage: tax income <rate> or tax corporate <rate>"


def cmd_ships(state: GameState) -> str:
    if not state.ships:
        return "No ships."

    headers = ["ID", "Design", "Owner", "Home Colony", "Condition"]
    rows = []
    for ship in state.ships:
        home = state.get_colony(ship.home_colony_id)
        home_name = home.name if home else "?"
        rows.append([
            ship.id,
            ship.design_name,
            ship.owner,
            home_name,
            f"{ship.condition:.0%}",
        ])
    return format_table(headers, rows)


def cmd_trade(state: GameState) -> str:
    if not state.trade_routes:
        return "No trade routes."

    headers = ["ID", "Origin", "Dest", "Resource", "Ships", "Owner", "Active"]
    rows = []
    for route in state.trade_routes:
        origin = state.get_colony(route.origin_colony_id)
        dest = state.get_colony(route.dest_colony_id)
        rows.append([
            route.id,
            origin.name if origin else "?",
            dest.name if dest else "?",
            route.resource.name if route.resource else "Passenger",
            str(len(route.ship_ids)),
            route.owner,
            "Yes" if route.active else "No",
        ])
    return format_table(headers, rows)


def cmd_trade_add(state: GameState, origin_name: str, dest_name: str, resource_name: str) -> str:
    """Create a state trade route."""
    origin = None
    dest = None
    for c in state.colonies:
        if origin_name.lower() in c.name.lower():
            origin = c
        if dest_name.lower() in c.name.lower():
            dest = c

    if not origin:
        return f"Origin colony not found: {origin_name}"
    if not dest:
        return f"Destination colony not found: {dest_name}"
    if origin.id == dest.id:
        return "Origin and destination must be different."

    rt_map = {rt.name.lower(): rt for rt in ResourceType}
    rt = rt_map.get(resource_name.lower())
    if not rt:
        return f"Unknown resource: {resource_name}. Options: {', '.join(rt_map.keys())}"

    import uuid
    from aurora.models.ships import TradeRoute
    route = TradeRoute(
        id=str(uuid.uuid4())[:8],
        origin_colony_id=origin.id,
        dest_colony_id=dest.id,
        resource=rt,
        owner="state",
    )
    state.trade_routes.append(route)
    return f"Trade route created: {rt.name} from {origin.name} to {dest.name} (assign ships with 'trade assign')"


def cmd_trade_assign(state: GameState, route_id: str, ship_id: str) -> str:
    """Assign a ship to a trade route."""
    route = next((r for r in state.trade_routes if r.id == route_id), None)
    if not route:
        return f"Route not found: {route_id}"

    ship = next((s for s in state.ships if s.id == ship_id), None)
    if not ship:
        return f"Ship not found: {ship_id}"

    if ship.id in route.ship_ids:
        return "Ship already assigned to this route."

    route.ship_ids.append(ship.id)
    return f"Ship {ship.design_name} assigned to route {route.id}."


def cmd_shipbuild(state: GameState, design_name: str) -> str:
    colony = _active_colony(state)
    if not colony:
        return "No colonies."

    design = next((d for d in state.ship_designs if d.name.lower() == design_name.lower()), None)
    if not design:
        names = [d.name for d in state.ship_designs]
        return f"Unknown design: {design_name}. Available: {', '.join(names)}"

    colony.ship_build_queue.append(ShipBuildOrder(design_name=design.name, owner="state"))
    return f"Queued {design.name} for construction at {colony.name}."


def cmd_research(state: GameState, tech_id: str | None = None) -> str:
    colony = _active_colony(state)
    if tech_id:
        if not colony:
            return "No colonies."
        tech = state.tech_tree.get_tech(tech_id)
        if not tech:
            return f"Unknown technology: {tech_id}"
        if not state.tech_tree.prerequisites_met(tech_id):
            return f"Prerequisites not met for {tech.name}."
        colony.active_research = tech_id
        return f"Research set to: {tech.name}"

    # Show tech tree
    lines = ["Technology Tree:"]
    headers = ["ID", "Name", "Category", "Cost", "Status", "Refinement"]
    rows = []
    for tech in state.tech_tree.technologies:
        proj = state.tech_tree.get_project(tech.id)
        if proj and proj.is_discovered:
            status = "Discovered"
            ref = f"{proj.refinement_level}/{tech.max_refinement} ({tech.effective_strength(proj.refinement_level):.0%})"
        elif proj:
            status = f"Researching ({proj.discovery_progress:.0f}/{tech.discovery_cost})"
            ref = "-"
        else:
            status = "Unknown"
            ref = "-"
        rows.append([tech.id, tech.name, tech.category, str(tech.discovery_cost), status, ref])
    lines.append(format_table(headers, rows))

    if colony and colony.active_research:
        lines.append(f"\nActive research: {colony.active_research}")

    return "\n".join(lines)


def cmd_tick(state: GameState, engine: GameEngine, n: int = 1) -> str:
    events = engine.tick_n(state, n)
    lines = [f"Advanced {n} tick(s). Date: {state.current_date}, Turn: {state.turn}"]
    if events:
        lines.append("\nEvents:")
        for e in events[-50:]:
            lines.append(f"  - {e}")
        if len(events) > 50:
            lines.append(f"  ... and {len(events) - 50} more events")
    return "\n".join(lines)


def cmd_save(state: GameState, name: str) -> str:
    path = state.save(name)
    return f"Game saved to {path}"


def cmd_load(name: str) -> tuple[GameState, str]:
    try:
        state = GameState.load(name)
        return state, f"Game loaded from saves/{name}.json"
    except FileNotFoundError as e:
        raise e


def cmd_help() -> str:
    return """Commands:
  status              - Date, turn, colony overview, alerts
  system              - List star system bodies
  body <name>         - Body details and deposits
  select <colony>     - Set active colony
  colony              - Colony demographics, workforce, installations
  population          - Detailed demographics and needs
  economy             - Private sector and capital markets
  finance             - System-level finance overview
  market              - Resource prices, supply/demand, wages
  stockpile           - Raw and refined resource amounts
  deposits            - Mineral deposits on colony body
  build <type> <n>    - Queue installation construction
  tax income <rate>   - Set income tax rate (0-0.5)
  tax corporate <rate> - Set corporate tax rate (0-0.5)
  ships               - List all ships
  trade               - List trade routes
  trade add <origin> <dest> <resource> - Create state trade route
  trade assign <route_id> <ship_id>    - Assign ship to route
  shipbuild <design>  - Queue ship construction
  research [tech_id]  - Show tech tree or set active research
  tick [n]            - Advance n ticks (default 1)
  set tick <days>     - Change tick duration
  save [name]         - Save game
  load <name>         - Load game
  help                - This help message
  quit                - Exit game"""
