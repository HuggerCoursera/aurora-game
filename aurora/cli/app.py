"""Main CLI application loop."""

from __future__ import annotations

from aurora.state import GameState
from aurora.simulation.engine import GameEngine
from aurora.generation.starsystem import create_new_game
from aurora.cli import commands


def run():
    print("=== Stellar Echoes v0.2 ===")
    print("Type 'help' for commands.\n")

    state = create_new_game()
    engine = GameEngine()

    print(commands.cmd_status(state))
    print()

    while True:
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if not raw:
            continue

        parts = raw.split()
        cmd = parts[0].lower()

        try:
            if cmd == "quit" or cmd == "exit":
                print("Goodbye.")
                break
            elif cmd == "help":
                print(commands.cmd_help())
            elif cmd == "status":
                print(commands.cmd_status(state))
            elif cmd == "system":
                print(commands.cmd_system(state))
            elif cmd == "body":
                if len(parts) < 2:
                    print("Usage: body <name>")
                else:
                    name = " ".join(parts[1:])
                    print(commands.cmd_body(state, name))
            elif cmd == "select":
                if len(parts) < 2:
                    print("Usage: select <colony name>")
                else:
                    name = " ".join(parts[1:])
                    print(commands.cmd_select(state, name))
            elif cmd == "colony":
                print(commands.cmd_colony(state))
            elif cmd == "population":
                print(commands.cmd_population(state))
            elif cmd == "economy":
                print(commands.cmd_economy(state))
            elif cmd == "finance":
                print(commands.cmd_finance(state))
            elif cmd == "market":
                print(commands.cmd_market(state))
            elif cmd == "stockpile":
                print(commands.cmd_stockpile(state))
            elif cmd == "deposits":
                print(commands.cmd_deposits(state))
            elif cmd == "build":
                if len(parts) < 3:
                    print("Usage: build <type> <count>")
                else:
                    try:
                        count = int(parts[2])
                    except ValueError:
                        print("Count must be a number.")
                        continue
                    print(commands.cmd_build(state, parts[1], count))
            elif cmd == "tax":
                if len(parts) < 3:
                    print("Usage: tax income <rate> or tax corporate <rate>")
                else:
                    print(commands.cmd_tax(state, parts[1].lower(), parts[2]))
            elif cmd == "ships":
                print(commands.cmd_ships(state))
            elif cmd == "trade":
                if len(parts) == 1:
                    print(commands.cmd_trade(state))
                elif parts[1].lower() == "add" and len(parts) >= 5:
                    print(commands.cmd_trade_add(state, parts[2], parts[3], parts[4]))
                elif parts[1].lower() == "assign" and len(parts) >= 4:
                    print(commands.cmd_trade_assign(state, parts[2], parts[3]))
                else:
                    print("Usage: trade | trade add <origin> <dest> <resource> | trade assign <route_id> <ship_id>")
            elif cmd == "shipbuild":
                if len(parts) < 2:
                    print("Usage: shipbuild <design name>")
                else:
                    design_name = " ".join(parts[1:])
                    print(commands.cmd_shipbuild(state, design_name))
            elif cmd == "research":
                tech_id = parts[1] if len(parts) > 1 else None
                print(commands.cmd_research(state, tech_id))
            elif cmd == "tick":
                n = 1
                if len(parts) > 1:
                    try:
                        n = int(parts[1])
                    except ValueError:
                        print("Tick count must be a number.")
                        continue
                print(commands.cmd_tick(state, engine, n))
            elif cmd == "set":
                if len(parts) >= 3 and parts[1].lower() == "tick":
                    try:
                        days = int(parts[2])
                        state.tick_days = days
                        print(f"Tick duration set to {days} days.")
                    except ValueError:
                        print("Days must be a number.")
                else:
                    print("Usage: set tick <days>")
            elif cmd == "save":
                name = parts[1] if len(parts) > 1 else "quicksave"
                print(commands.cmd_save(state, name))
            elif cmd == "load":
                if len(parts) < 2:
                    print("Usage: load <name>")
                else:
                    try:
                        state, msg = commands.cmd_load(parts[1])
                        engine = GameEngine()
                        print(msg)
                    except FileNotFoundError as e:
                        print(str(e))
            else:
                print(f"Unknown command: {cmd}. Type 'help' for available commands.")
        except Exception as e:
            print(f"Error: {e}")

        print()
