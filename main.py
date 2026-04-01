#!/usr/bin/env python3
# main.py - Earth 2 Oil Refinery  (menus, save/load, game loop)

import os
import json
import sys

from engine import GameState
from data import CRUDES, BUILDINGS, PRODUCT_NAMES, BLEND_RECIPES, PRODUCT_PRICES, SOUR_MULTIPLIERS

SAVE_DIR = os.path.join(os.path.dirname(__file__), "saves")
NUM_SLOTS = 3

# ------------------------------------------------------------------ #
# Terminal helpers                                                     #
# ------------------------------------------------------------------ #

def clr():
    os.system("cls" if os.name == "nt" else "clear")

def pause(msg="[Press Enter to continue]"):
    input(f"\n{msg}")

def divider(char="─", width=62):
    print(char * width)

def header(title: str):
    divider("═")
    print(f"  {title}")
    divider("═")

def sub_header(title: str):
    divider()
    print(f"  {title}")
    divider()

def m(amount: float) -> str:
    """Format as money."""
    return f"${amount:,.0f}"

def b(amount: float) -> str:
    """Format as barrels."""
    return f"{amount:,.0f} bbl"

def pname(key: str) -> str:
    return PRODUCT_NAMES.get(key, key.replace("_", " ").title())

def ask_float(prompt: str, min_val: float = 0.0) -> float | None:
    try:
        val = float(input(prompt).strip())
        if val < min_val:
            print(f"  Must be ≥ {min_val}.")
            return None
        return val
    except ValueError:
        print("  Invalid number.")
        return None

def ask_int(prompt: str, low: int, high: int) -> int | None:
    raw = input(prompt).strip()
    if raw == "" or raw == "0":
        return None
    try:
        val = int(raw)
        if low <= val <= high:
            return val
        print(f"  Out of range ({low}–{high}).")
        return None
    except ValueError:
        print("  Invalid input.")
        return None

# ------------------------------------------------------------------ #
# Save / Load                                                          #
# ------------------------------------------------------------------ #

def _slot_path(slot: int) -> str:
    os.makedirs(SAVE_DIR, exist_ok=True)
    return os.path.join(SAVE_DIR, f"slot_{slot}.json")

def _slot_summary(slot: int) -> str:
    path = _slot_path(slot)
    if not os.path.exists(path):
        return "Empty"
    try:
        with open(path) as f:
            d = json.load(f)
        return f"Turn {d['turn']:>3}  |  Capital: {m(d['capital'])}  |  {d['last_event'][:38]}"
    except Exception:
        return "Corrupt save"

def do_save(gs: GameState):
    clr()
    header("SAVE GAME")
    for s in range(1, NUM_SLOTS + 1):
        print(f"  [{s}]  {_slot_summary(s)}")
    print("  [0]  Cancel")
    divider()
    choice = ask_int("Save to slot: ", 0, NUM_SLOTS)
    if not choice:
        return
    with open(_slot_path(choice), "w") as f:
        json.dump(gs.to_dict(), f, indent=2)
    print(f"  Saved to slot {choice}.")
    pause()

def do_load() -> GameState | None:
    clr()
    header("LOAD GAME")
    slots_with_data = []
    for s in range(1, NUM_SLOTS + 1):
        summary = _slot_summary(s)
        marker = f"[{s}]" if summary != "Empty" else f" {s} "
        print(f"  {marker}  {summary}")
        if summary not in ("Empty", "Corrupt save"):
            slots_with_data.append(s)
    print("  [0]  Back")
    divider()
    if not slots_with_data:
        print("  No saved games found.")
        pause()
        return None
    choice = ask_int("Load slot: ", 0, NUM_SLOTS)
    if not choice:
        return None
    path = _slot_path(choice)
    if not os.path.exists(path):
        print("  Empty slot.")
        pause()
        return None
    with open(path) as f:
        d = json.load(f)
    gs = GameState.from_dict(d)
    print(f"  Loaded slot {choice}  (Turn {gs.turn}).")
    pause()
    return gs

# ------------------------------------------------------------------ #
# Main Menu                                                            #
# ------------------------------------------------------------------ #

def main_menu():
    while True:
        clr()
        print()
        print("  ╔══════════════════════════════════════════╗")
        print("  ║      EARTH 2  OIL REFINERY  v0.2         ║")
        print("  ╚══════════════════════════════════════════╝")
        print()
        print("    [1]  New Game")
        print("    [2]  Load Game")
        print("    [3]  Quit")
        print()
        divider()
        choice = input("  > ").strip()

        if choice == "1":
            gs = GameState()
            game_loop(gs)
        elif choice == "2":
            gs = do_load()
            if gs:
                game_loop(gs)
        elif choice == "3":
            print("\n  Goodbye.\n")
            sys.exit(0)

# ------------------------------------------------------------------ #
# In-game main menu                                                    #
# ------------------------------------------------------------------ #

def game_loop(gs: GameState):
    while True:
        clr()
        _print_game_header(gs)
        print()
        print("    [1]  Status & Inventory")
        print("    [2]  Market Prices")
        print("    [3]  Buy Crude")
        print("    [4]  Distill Crude")
        print("    [5]  Process Fractions  (FCC / Hydrocracker / Coker / Reformer)")
        print("    [6]  Hydrotreat  (remove sour tag)")
        print("    [7]  Blend Products")
        print("    [8]  Sell Products")
        print("    [9]  Build / Expand")
        print()
        print("    [E]  End Turn")
        print("    [S]  Save Game")
        print("    [Q]  Quit to Main Menu")

        if gs.clogged:
            print()
            print("  !! DISTILLATION CLOGGED — residue storage full !!")
            print("    [C]  Emergency residue disposal  ($10/bbl, 2,000 bbl)")

        print()
        divider()
        choice = input("  > ").strip().upper()

        if choice == "1":
            screen_status(gs)
        elif choice == "2":
            screen_market(gs)
        elif choice == "3":
            screen_buy_crude(gs)
        elif choice == "4":
            screen_distill(gs)
        elif choice == "5":
            screen_process(gs)
        elif choice == "6":
            screen_hydrotreat(gs)
        elif choice == "7":
            screen_blend(gs)
        elif choice == "8":
            screen_sell(gs)
        elif choice == "9":
            screen_build(gs)
        elif choice == "E":
            screen_end_turn(gs)
        elif choice == "S":
            do_save(gs)
        elif choice == "C" and gs.clogged:
            ok, msg = gs.emergency_clear_residue()
            print(f"\n  {msg}")
            pause()
        elif choice == "Q":
            if input("\n  Return to main menu? (y/n): ").strip().lower() == "y":
                return

def _print_game_header(gs: GameState):
    divider("═")
    clog_tag = "  !! CLOGGED !!" if gs.clogged else ""
    print(f"  Turn {gs.turn}  |  Capital: {m(gs.capital)}{clog_tag}")
    print(f"  {gs.last_event[:60]}")
    divider("═")

# ------------------------------------------------------------------ #
# Status screen                                                        #
# ------------------------------------------------------------------ #

def screen_status(gs: GameState):
    clr()
    header(f"STATUS — Turn {gs.turn}")

    print("  BUILDINGS:")
    for bk, count in gs.buildings.items():
        if count > 0:
            bdef = BUILDINGS[bk]
            cap = bdef["throughput"] * count
            maint = bdef["monthly_maintenance"] * count
            print(f"    {bdef['name']:<30} x{count}  cap {cap:,} bbl  maint {m(maint)}/mo")
    total_maint = gs.monthly_maintenance_total()
    print(f"    {'TOTAL MAINTENANCE':<30}           {m(total_maint)}/mo")

    print()
    clog = "  !! CLOGGED !!" if gs.clogged else ""
    pct = gs.residue_storage / gs.residue_capacity * 100 if gs.residue_capacity else 0
    print(f"  RESIDUE STORAGE: {b(gs.residue_storage)} / {b(gs.residue_capacity)}  ({pct:.0f}%){clog}")

    print()
    print("  CRUDE INVENTORY:")
    any_crude = False
    for ck, amt in gs.crude_inventory.items():
        if amt > 0.5:
            print(f"    {CRUDES[ck]['name']:<22} {b(amt)}")
            any_crude = True
    if not any_crude:
        print("    (none)")

    print()
    print("  PRODUCT INVENTORY:")
    any_prod = False
    for pk in sorted(gs.inventory.keys()):
        amt = gs.inventory[pk]
        if amt < 0.5:
            continue
        price = gs.sell_price(pk)
        price_str = f"@ {m(price)}/bbl" if price else "(not sellable)"
        print(f"    {pname(pk):<28} {b(amt):>14}   {price_str}")
        any_prod = True
    if not any_prod:
        print("    (none)")

    if gs.hydrotreater_queue:
        print()
        print("  HYDROTREATER QUEUE (ready next turn):")
        for pk, amt in gs.hydrotreater_queue.items():
            print(f"    {pname(pk):<28} {b(amt)}")

    print()
    print(f"  CAPITAL: {m(gs.capital)}")
    pause()

# ------------------------------------------------------------------ #
# Market screen                                                        #
# ------------------------------------------------------------------ #

def screen_market(gs: GameState):
    clr()
    header("MARKET PRICES")
    print(f"  {'Product':<28}  {'Current':>8}  {'Baseline':>8}  {'Δ':>6}")
    divider()
    for pk in sorted(gs.market_prices.keys()):
        current = gs.market_prices[pk]
        baseline = PRODUCT_PRICES.get(pk, current)
        delta = current - baseline
        sign = "+" if delta >= 0 else ""
        print(f"  {pname(pk):<28}  ${current:>7.2f}  ${baseline:>7.0f}  {sign}{delta:>5.0f}")

    print()
    sub_header("SOUR DISCOUNTS (applied when selling sour-tagged products)")
    for frac, mult in SOUR_MULTIPLIERS.items():
        base = gs.market_prices.get(frac, 0)
        sour = base * mult
        print(f"  Sour {frac:<18} ${sour:>7.2f}  (x{mult}  vs clean ${base:.2f})")
    pause()

# ------------------------------------------------------------------ #
# Buy crude                                                            #
# ------------------------------------------------------------------ #

def screen_buy_crude(gs: GameState):
    while True:
        clr()
        header("BUY CRUDE")
        print(f"  Capital: {m(gs.capital)}\n")
        crude_list = list(CRUDES.items())
        for i, (ck, c) in enumerate(crude_list, 1):
            sour_tag = "[SOUR]" if c["sour"] else "      "
            have = gs.crude_inventory.get(ck, 0.0)
            yields_str = "  ".join(f"{int(v*100)}%{k[:3]}" for k, v in c["yields"].items())
            print(f"  [{i}] {c['name']:<20} ${c['price']:>3}/bbl  {sour_tag}  have:{have:>7,.0f}  ({yields_str})")
        print("  [0] Back")
        divider()
        choice = ask_int("> ", 0, len(crude_list))
        if not choice:
            return

        ck, crude = crude_list[choice - 1]
        print(f"\n  {crude['name']} @ ${crude['price']}/bbl")
        print(f"  Yields: " + ", ".join(f"{int(v*100)}% {k}" for k, v in crude["yields"].items()))
        amt = ask_float("  Barrels to buy (0 to cancel): ", 0)
        if amt and amt > 0:
            ok, msg = gs.buy_crude(ck, amt)
            print(f"\n  {msg}")
            pause()

# ------------------------------------------------------------------ #
# Distill                                                              #
# ------------------------------------------------------------------ #

def screen_distill(gs: GameState):
    clr()
    header("DISTILLATION")

    cap_used = gs._distillation_used
    cap_total = gs.distillation_capacity
    cap_left = cap_total - cap_used
    res_pct = gs.residue_storage / gs.residue_capacity * 100 if gs.residue_capacity else 0

    print(f"  Capacity this turn: {b(cap_left)} remaining  (total {b(cap_total)})")
    print(f"  Processing cost: $2/bbl")
    print(f"  Residue storage: {b(gs.residue_storage)} / {b(gs.residue_capacity)}  ({res_pct:.0f}%)")
    if gs.clogged:
        print("  !! CLOGGED — cannot distill until residue is cleared !!")
    print()

    crude_avail = [(ck, amt) for ck, amt in gs.crude_inventory.items() if amt > 0.5]
    if not crude_avail:
        print("  No crude in inventory. Buy some first.")
        pause()
        return

    for i, (ck, amt) in enumerate(crude_avail, 1):
        c = CRUDES[ck]
        res_p = int(c["yields"]["residue"] * 100)
        sour = "[SOUR]" if c["sour"] else ""
        print(f"  [{i}] {c['name']:<20} {b(amt):>14}   {res_p}% residue  {sour}")
    print("  [0] Back")
    divider()
    choice = ask_int("> ", 0, len(crude_avail))
    if not choice:
        return

    ck, have = crude_avail[choice - 1]
    max_d = min(have, cap_left)
    print(f"\n  Max distillable this turn: {b(max_d)}")
    amt = ask_float("  Barrels to distill: ", 0)
    if amt and amt > 0:
        ok, msg = gs.distill(ck, amt)
        print()
        for line in msg.split("\n"):
            print(f"  {line}")
        pause()

# ------------------------------------------------------------------ #
# Process fractions                                                    #
# ------------------------------------------------------------------ #

PROCESS_MENU_UNITS = [
    ("fcc",         "gas_oil",  None),
    ("hydrocracker","gas_oil",  None),
    ("coker",       "residue",  None),
    ("reformer",    None,       None),   # input chosen at runtime
]

def screen_process(gs: GameState):
    while True:
        clr()
        header("PROCESS FRACTIONS")
        print(f"  Capital: {m(gs.capital)}\n")

        options = []
        for uk, ik, _ in PROCESS_MENU_UNITS:
            if gs.buildings.get(uk, 0) == 0:
                continue
            bdef = BUILDINGS[uk]
            remaining = gs.unit_remaining_capacity(uk)
            if ik == "residue":
                avail = gs.residue_storage
            elif ik:
                avail = gs.get(ik)
            else:
                avail = gs.get("naphtha") + gs.get("low_naphtha")
            options.append((uk, ik, bdef, remaining, avail))

        if not options:
            print("  No secondary processing units built.")
            pause()
            return

        for i, (uk, ik, bdef, remaining, avail) in enumerate(options, 1):
            input_label = ik if ik else "naphtha / low_naphtha"
            print(f"  [{i}] {bdef['name']}")
            print(f"       Input: {input_label:<20} available: {b(avail)}")
            print(f"       Cap remaining: {b(remaining)}   cost: ${bdef['per_barrel_cost']}/bbl")
            print(f"       Outputs: " + "  ".join(f"{int(v*100)}% {k}" for k, v in bdef.get("outputs", {}).items()))
            print()

        print("  [0] Back")
        divider()
        choice = ask_int("> ", 0, len(options))
        if not choice:
            return

        uk, ik, bdef, remaining, avail = options[choice - 1]

        # Reformer: pick naphtha type
        if uk == "reformer":
            naphtha = gs.get("naphtha")
            low_n = gs.get("low_naphtha")
            print(f"\n  Naphtha: {b(naphtha)}    Low Naphtha: {b(low_n)}")
            print("  [1] Naphtha   [2] Low Naphtha   [0] Cancel")
            sub = input("  > ").strip()
            if sub == "1":
                ik = "naphtha"
            elif sub == "2":
                ik = "low_naphtha"
            else:
                continue

        if ik == "residue":
            avail = gs.residue_storage
        else:
            avail = gs.get(ik)

        max_proc = min(avail, remaining)
        print(f"\n  Max processable: {b(max_proc)}")
        amt = ask_float("  Barrels to process: ", 0)
        if amt and amt > 0:
            ok, msg = gs.process_unit(uk, ik, amt)
            print()
            for line in msg.split("\n"):
                print(f"  {line}")
            pause()

# ------------------------------------------------------------------ #
# Hydrotreat                                                           #
# ------------------------------------------------------------------ #

def screen_hydrotreat(gs: GameState):
    clr()
    header("HYDROTREAT — Remove Sour Tag")

    if gs.buildings.get("hydrotreater", 0) == 0:
        print(f"  No Hydrotreater built.  Build cost: {m(BUILDINGS['hydrotreater']['build_cost'])}")
        pause()
        return

    cap = BUILDINGS["hydrotreater"]["throughput"] * gs.buildings["hydrotreater"]
    queued = sum(gs.hydrotreater_queue.values())
    print(f"  Capacity: {cap:,} bbl/turn   Queued: {b(queued)}   Available: {b(cap - queued)}")
    print("  Cost: $1/bbl   |   Treated output ready at START of next turn\n")

    sour = [(pk, amt) for pk, amt in gs.inventory.items() if pk.startswith("sour_") and amt > 0.5]
    if not sour:
        print("  No sour-tagged products in inventory.")
        pause()
        return

    for i, (pk, amt) in enumerate(sour, 1):
        clean = pk[5:]
        sour_p = gs.sell_price(pk) or 0
        clean_p = gs.market_prices.get(clean, 0)
        print(f"  [{i}] {pname(pk):<28} {b(amt):>14}   sour ${sour_p:.2f} → clean ${clean_p:.2f}/bbl")
    print("  [0] Back")
    divider()
    choice = ask_int("> ", 0, len(sour))
    if not choice:
        return

    pk, have = sour[choice - 1]
    print(f"\n  Max: {b(have)}")
    amt = ask_float("  Barrels to queue for treatment: ", 0)
    if amt and amt > 0:
        ok, msg = gs.hydrotreat(pk, amt)
        print(f"\n  {msg}")
        pause()

# ------------------------------------------------------------------ #
# Blend                                                                #
# ------------------------------------------------------------------ #

def screen_blend(gs: GameState):
    clr()
    header("BLEND PRODUCTS")
    print()

    for i, recipe in enumerate(BLEND_RECIPES, 1):
        print(f"  [{i}] {recipe['name']}")
        print(f"       Inputs per 100 units:")
        for ing, amt_per_100 in recipe["inputs"].items():
            have = gs.get(ing)
            print(f"         {pname(ing):<28} need {amt_per_100}   have {have:,.0f}")
        out_price = gs.market_prices.get(recipe["output"], 0)
        print(f"       Output: {recipe['output_units']} bbl of {pname(recipe['output'])}  @ ${out_price:.2f}/bbl")
        print()

    print("  [0] Back")
    divider()
    choice = ask_int("> ", 0, len(BLEND_RECIPES))
    if not choice:
        return

    recipe = BLEND_RECIPES[choice - 1]
    print(f"\n  Enter total input volume to blend (must be divisible by 100).")
    print(f"  Example: 200 input → {recipe['output_units'] * 2:.0f} bbl of {pname(recipe['output'])}")
    amt = ask_float("  Input units: ", 0)
    if amt and amt > 0:
        ok, msg = gs.blend(choice - 1, amt)
        print(f"\n  {msg}")
        pause()

# ------------------------------------------------------------------ #
# Sell                                                                 #
# ------------------------------------------------------------------ #

def screen_sell(gs: GameState):
    while True:
        clr()
        header("SELL PRODUCTS")
        print(f"  Capital: {m(gs.capital)}\n")

        items = []
        # Residue from storage
        if gs.residue_storage > 0.5:
            price = gs.sell_price("residue") or 0
            items.append(("residue", gs.residue_storage, price))

        for pk in sorted(gs.inventory.keys()):
            amt = gs.inventory.get(pk, 0.0)
            if amt < 0.5:
                continue
            price = gs.sell_price(pk)
            if price is not None:
                items.append((pk, amt, price))

        if not items:
            print("  Nothing sellable in inventory.")
            pause()
            return

        for i, (pk, amt, price) in enumerate(items, 1):
            value = price * amt
            print(f"  [{i}] {pname(pk):<30} {b(amt):>14}  @ ${price:>7.2f}/bbl  = {m(value)}")

        print()
        print(f"  [A] Sell ALL products (total: {m(sum(p*a for _, a, p in items))})")
        print("  [0] Back")
        divider()
        choice = input("  > ").strip().upper()

        if choice == "0":
            return

        elif choice == "A":
            results = gs.sell_all()
            print()
            for line in results:
                print(f"  {line}")
            if results:
                print(f"\n  New capital: {m(gs.capital)}")
            else:
                print("  Nothing sold.")
            pause()
            return

        else:
            idx = ask_int("> ", 1, len(items)) if not choice.isdigit() else (int(choice) if choice.isdigit() else None)
            if choice.isdigit():
                idx = int(choice)
            if idx is None or idx < 1 or idx > len(items):
                continue

            pk, have, price = items[idx - 1]
            print(f"\n  {pname(pk)}: {b(have)} @ ${price:.2f}/bbl")
            print("  [A] Sell all   or enter barrels:")
            raw = input("  > ").strip().upper()
            if raw == "A":
                amt = have
            else:
                try:
                    amt = float(raw)
                except ValueError:
                    continue
            ok, msg = gs.sell(pk, amt)
            if ok and pk == "residue" and gs.clogged:
                if gs.residue_storage < gs.residue_capacity:
                    gs.clogged = False
            print(f"\n  {msg}")
            pause()

# ------------------------------------------------------------------ #
# Build                                                                #
# ------------------------------------------------------------------ #

def screen_build(gs: GameState):
    clr()
    header("BUILD / EXPAND")
    print(f"  Capital: {m(gs.capital)}\n")

    build_list = list(BUILDINGS.items())
    for i, (bk, bdef) in enumerate(build_list, 1):
        count = gs.buildings.get(bk, 0)
        can_afford = "✓" if gs.capital >= bdef["build_cost"] else "✗"
        print(f"  [{i}] {bdef['name']}")
        print(f"       Cost: {m(bdef['build_cost'])}  {can_afford}   Maint: {m(bdef['monthly_maintenance'])}/mo")
        print(f"       {bdef['description']}")
        print(f"       Owned: {count}   Throughput: {bdef['throughput']:,} bbl/turn each")
        print()

    print("  [0] Back")
    divider()
    choice = ask_int("> ", 0, len(build_list))
    if not choice:
        return

    bk, bdef = build_list[choice - 1]
    print(f"\n  Build {bdef['name']} for {m(bdef['build_cost'])}?")
    print(f"  (Monthly maintenance: {m(bdef['monthly_maintenance'])}/mo)")
    if input("  Confirm (y/n): ").strip().lower() == "y":
        ok, msg = gs.build(bk)
        print(f"\n  {msg}")
        pause()

# ------------------------------------------------------------------ #
# End Turn                                                             #
# ------------------------------------------------------------------ #

def screen_end_turn(gs: GameState):
    clr()
    header(f"END OF TURN {gs.turn}")

    maint = gs.monthly_maintenance_total()
    capital_after = gs.capital - maint
    print(f"  Current capital:       {m(gs.capital)}")
    print(f"  Maintenance due:     - {m(maint)}")
    print(f"  Capital after maint:   {m(capital_after)}")

    if capital_after < 0:
        print(f"\n  !! WARNING: You will go into debt: {m(capital_after)} !!")

    print()
    if input("  End turn? (y/n): ").strip().lower() != "y":
        return

    events = gs.end_turn()

    clr()
    header(f"TURN {gs.turn - 1} COMPLETE — Now Turn {gs.turn}")
    for line in events:
        print(f"  {line}")
    print(f"\n  Capital: {m(gs.capital)}")
    pause()

# ------------------------------------------------------------------ #
# Entry point                                                          #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    main_menu()
