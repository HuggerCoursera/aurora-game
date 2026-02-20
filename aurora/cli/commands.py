"""CLI command implementations."""

from __future__ import annotations

from aurora.state import GameState
from aurora.simulation.engine import GameEngine
from aurora.models.colony import InstallationType, BuildOrder
from aurora.models.resources import ResourceType
from aurora.cli.display import format_table, format_bar


def cmd_status(state: GameState) -> str:
    lines = [
        f"Date: {state.current_date}  |  Turn: {state.turn}  |  Tick: {state.tick_days} days",
        "",
    ]
    for colony in state.colonies:
        pop = colony.demographics
        lines.append(f"Colony: {colony.name}")
        lines.append(f"  Population: {pop.total():.1f}M  |  Morale: {format_bar(colony.morale.value)}")
        lines.append(f"  Habitability: {format_bar(colony.habitability)}")

        # Alerts
        if colony.needs.food_satisfaction() < 0.5:
            lines.append("  !! FOOD SHORTAGE - Starvation occurring !!")
        if colony.needs.life_support_satisfaction() < 0.5:
            lines.append("  !! LIFE SUPPORT CRITICAL !!")
        if colony.morale.value < 0.3:
            lines.append("  !! UNREST - Risk of installation damage !!")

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


def cmd_colony(state: GameState) -> str:
    if not state.colonies:
        return "No colonies."
    colony = state.colonies[0]
    pop = colony.demographics
    wf = colony.workforce

    lines = [
        f"Colony: {colony.name}",
        f"Habitability: {format_bar(colony.habitability)}",
        f"Morale: {format_bar(colony.morale.value)}",
        "",
        f"Population: {pop.total():.1f}M (Children: {pop.children:.1f}M, Working: {pop.working_age:.1f}M, Elderly: {pop.elderly:.1f}M)",
        f"Workforce: {wf.total():.1f}M effective (Unskilled: {wf.unskilled:.1f}M, Skilled: {wf.skilled:.1f}M, Specialist: {wf.specialist:.1f}M)",
        f"Dependency Ratio: {pop.dependency_ratio():.2f}",
        "",
        "State Installations:",
    ]
    for it, count in colony.installations.items():
        lines.append(f"  {it.name}: {count}")

    if colony.build_queue:
        lines.append("\nBuild Queue:")
        for order in colony.build_queue:
            lines.append(f"  {order.installation_type.name} x{order.count} ({order.progress:.0f} BP)")

    return "\n".join(lines)


def cmd_population(state: GameState) -> str:
    if not state.colonies:
        return "No colonies."
    colony = state.colonies[0]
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
    if not state.colonies:
        return "No colonies."
    colony = state.colonies[0]

    lines = ["Civilian Economy:"]
    headers = ["Sector", "Installations", "Employed (M)", "Profitability", "Capital", "Unprofit. Ticks"]
    rows = []
    for s in colony.civilian_sectors:
        rows.append([
            s.sector_type.name,
            str(s.installations),
            f"{s.employed:.2f}",
            f"{s.profitability:.3f}",
            f"{s.accumulated_capital:.1f}",
            str(s.unprofitable_ticks),
        ])
    lines.append(format_table(headers, rows))
    return "\n".join(lines)


def cmd_market(state: GameState) -> str:
    if not state.colonies:
        return "No colonies."
    colony = state.colonies[0]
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
    if not state.colonies:
        return "No colonies."
    colony = state.colonies[0]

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
    if not state.colonies:
        return "No colonies."
    colony = state.colonies[0]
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
    if not state.colonies:
        return "No colonies."

    type_map = {it.name.lower(): it for it in InstallationType}
    it = type_map.get(type_name.lower())
    if not it:
        return f"Unknown installation type: {type_name}. Options: {', '.join(type_map.keys())}"

    colony = state.colonies[0]
    colony.build_queue.append(BuildOrder(installation_type=it, count=count))
    return f"Queued {count}x {it.name} for construction."


def cmd_research(state: GameState, tech_id: str | None = None) -> str:
    if tech_id:
        if not state.colonies:
            return "No colonies."
        tech = state.tech_tree.get_tech(tech_id)
        if not tech:
            return f"Unknown technology: {tech_id}"
        if not state.tech_tree.prerequisites_met(tech_id):
            return f"Prerequisites not met for {tech.name}."
        state.colonies[0].active_research = tech_id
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
        prereqs = ", ".join(tech.prerequisites) if tech.prerequisites else "-"
        rows.append([tech.id, tech.name, tech.category, str(tech.discovery_cost), status, ref])
    lines.append(format_table(headers, rows))

    if state.colonies and state.colonies[0].active_research:
        lines.append(f"\nActive research: {state.colonies[0].active_research}")

    return "\n".join(lines)


def cmd_tick(state: GameState, engine: GameEngine, n: int = 1) -> str:
    events = engine.tick_n(state, n)
    lines = [f"Advanced {n} tick(s). Date: {state.current_date}, Turn: {state.turn}"]
    if events:
        lines.append("\nEvents:")
        for e in events[-50:]:  # Show last 50 events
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
  colony              - Colony demographics, workforce, installations
  population          - Detailed demographics and needs
  economy             - Civilian sectors and profitability
  market              - Resource prices, supply/demand, wages
  stockpile           - Raw and refined resource amounts
  deposits            - Mineral deposits on colony body
  build <type> <n>    - Queue installation construction
  research [tech_id]  - Show tech tree or set active research
  tick [n]            - Advance n ticks (default 1)
  set tick <days>     - Change tick duration
  save [name]         - Save game
  load <name>         - Load game
  help                - This help message
  quit                - Exit game"""
