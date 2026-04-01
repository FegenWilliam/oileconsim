# engine.py - GameState and game logic for Earth 2 Oil Refinery

import copy
import random
from data import CRUDES, BUILDINGS, PRODUCT_PRICES, SOUR_MULTIPLIERS, BLEND_RECIPES, WORLD_EVENTS


class GameState:
    def __init__(self):
        self.turn = 1
        self.capital = 200_000.0

        # Building counts
        self.buildings = {
            "distillation": 1,
            "fcc": 0,
            "hydrocracker": 0,
            "coker": 0,
            "reformer": 0,
            "hydrotreater": 0,
        }

        # Crude oil in storage (crude_key -> barrels)
        self.crude_inventory: dict = {}

        # Processed product inventory (product_key -> barrels)
        # Sour products use "sour_X" keys.
        self.inventory: dict = {}

        # Residue sits in its own storage and causes clogs when full
        self.residue_storage: float = 0.0

        # Hydrotreater queue: treated products available next turn
        self.hydrotreater_queue: dict = {}

        # Per-turn distillation usage tracker (resets on end_turn)
        self._distillation_used: float = 0.0

        # Per-turn processing usage per unit (resets on end_turn)
        self._unit_used: dict = {k: 0.0 for k in BUILDINGS}

        # Current market prices (fluctuate each turn)
        self.market_prices: dict = copy.deepcopy(PRODUCT_PRICES)

        # Narrative state
        self.last_event: str = "Welcome to Earth 2. Your refinery is operational."
        self.clogged: bool = False

    # ------------------------------------------------------------------ #
    # Properties                                                           #
    # ------------------------------------------------------------------ #

    @property
    def residue_capacity(self) -> float:
        return 10_000.0 * self.buildings["distillation"]

    @property
    def distillation_capacity(self) -> float:
        return 5_000.0 * self.buildings["distillation"]

    def unit_remaining_capacity(self, unit_key: str) -> float:
        total = BUILDINGS[unit_key]["throughput"] * self.buildings.get(unit_key, 0)
        return total - self._unit_used.get(unit_key, 0.0)

    # ------------------------------------------------------------------ #
    # Inventory helpers                                                    #
    # ------------------------------------------------------------------ #

    def get(self, key: str) -> float:
        if key == "residue":
            return self.residue_storage
        return self.inventory.get(key, 0.0)

    def _add(self, key: str, amount: float):
        if key == "residue":
            self.residue_storage += amount
        else:
            self.inventory[key] = self.inventory.get(key, 0.0) + amount

    def _take(self, key: str, amount: float) -> bool:
        if key == "residue":
            if amount > self.residue_storage + 0.5:
                return False
            self.residue_storage = max(0.0, self.residue_storage - amount)
            return True
        have = self.inventory.get(key, 0.0)
        if amount > have + 0.5:
            return False
        self.inventory[key] = max(0.0, have - amount)
        return True

    # ------------------------------------------------------------------ #
    # Actions                                                              #
    # ------------------------------------------------------------------ #

    def buy_crude(self, crude_key: str, barrels: float) -> tuple[bool, str]:
        if crude_key not in CRUDES:
            return False, "Unknown crude type."
        if barrels <= 0:
            return False, "Must buy a positive amount."
        crude = CRUDES[crude_key]
        cost = crude["price"] * barrels
        if cost > self.capital + 0.01:
            return False, f"Need ${cost:,.0f} — only have ${self.capital:,.0f}."
        self.capital -= cost
        self.crude_inventory[crude_key] = self.crude_inventory.get(crude_key, 0.0) + barrels
        return True, f"Purchased {barrels:,.0f} bbl of {crude['name']} for ${cost:,.2f}."

    def distill(self, crude_key: str, barrels: float) -> tuple[bool, str]:
        if self.clogged:
            return False, "Distillation is CLOGGED — residue storage is full. Clear residue first."
        if crude_key not in CRUDES:
            return False, "Unknown crude type."

        have = self.crude_inventory.get(crude_key, 0.0)
        if barrels > have + 0.5:
            return False, f"Only {have:,.0f} bbl of {CRUDES[crude_key]['name']} in inventory."

        remaining_cap = self.distillation_capacity - self._distillation_used
        if barrels > remaining_cap + 0.5:
            return False, f"Distillation capacity: {remaining_cap:,.0f} bbl remaining this turn."

        crude = CRUDES[crude_key]
        residue_pct = crude["yields"]["residue"]
        residue_produced = barrels * residue_pct
        residue_space = self.residue_capacity - self.residue_storage

        if residue_produced > residue_space + 0.5:
            if residue_space <= 0:
                return False, "Residue storage FULL — cannot distill until residue is cleared."
            max_barrels = residue_space / residue_pct if residue_pct > 0 else barrels
            barrels = min(barrels, max_barrels)
            barrels = max(0, int(barrels))
            if barrels <= 0:
                return False, "Residue storage FULL — cannot distill."
            residue_produced = barrels * residue_pct

        proc_cost = BUILDINGS["distillation"]["per_barrel_cost"] * barrels
        if proc_cost > self.capital + 0.01:
            return False, f"Cannot afford processing cost (${proc_cost:,.0f})."

        self.capital -= proc_cost
        self.crude_inventory[crude_key] -= barrels
        self._distillation_used += barrels

        is_sour = crude["sour"]
        lines = [f"Distilled {barrels:,.0f} bbl of {crude['name']} (cost ${proc_cost:,.0f}):"]

        for fraction, pct in crude["yields"].items():
            amount = barrels * pct
            if fraction == "residue":
                self.residue_storage += amount
                lines.append(f"  Residue:  {amount:,.0f} bbl  → storage ({self.residue_storage:,.0f}/{self.residue_capacity:,.0f})")
            elif is_sour and fraction in SOUR_MULTIPLIERS:
                key = f"sour_{fraction}"
                self._add(key, amount)
                lines.append(f"  {fraction.title():10s} {amount:,.0f} bbl  [SOUR]")
            else:
                self._add(fraction, amount)
                lines.append(f"  {fraction.title():10s} {amount:,.0f} bbl")

        if self.residue_storage >= self.residue_capacity:
            self.clogged = True
            lines.append("  !! RESIDUE STORAGE FULL — DISTILLATION NOW CLOGGED !!")

        return True, "\n".join(lines)

    def process_unit(self, unit_key: str, input_key: str, barrels: float) -> tuple[bool, str]:
        if self.buildings.get(unit_key, 0) == 0:
            return False, f"No {BUILDINGS[unit_key]['name']} built."

        bdef = BUILDINGS[unit_key]
        remaining = self.unit_remaining_capacity(unit_key)
        if barrels > remaining + 0.5:
            return False, f"Only {remaining:,.0f} bbl capacity remaining this turn."

        # Validate input
        if unit_key == "coker":
            if self.residue_storage < barrels - 0.5:
                return False, f"Only {self.residue_storage:,.0f} bbl of residue available."
        elif unit_key == "reformer":
            if input_key not in ("naphtha", "low_naphtha"):
                return False, "Reformer only accepts naphtha or low_naphtha."
            if self.get(input_key) < barrels - 0.5:
                return False, f"Only {self.get(input_key):,.0f} bbl of {input_key} available."
        else:
            expected = bdef.get("input", "")
            if input_key != expected:
                return False, f"{bdef['name']} requires {expected}, not {input_key}."
            if self.get(input_key) < barrels - 0.5:
                return False, f"Only {self.get(input_key):,.0f} bbl of {input_key} available."

        proc_cost = bdef["per_barrel_cost"] * barrels
        if proc_cost > self.capital + 0.01:
            return False, f"Cannot afford processing cost (${proc_cost:,.0f})."

        self.capital -= proc_cost
        self._take(input_key, barrels)
        self._unit_used[unit_key] = self._unit_used.get(unit_key, 0.0) + barrels

        # Unclog if coker freed residue space
        if unit_key == "coker" and self.clogged:
            if self.residue_storage < self.residue_capacity:
                self.clogged = False

        lines = [f"Processed {barrels:,.0f} bbl through {bdef['name']} (cost ${proc_cost:,.0f}):"]
        for product, pct in bdef["outputs"].items():
            amount = barrels * pct
            self._add(product, amount)
            lines.append(f"  {product.replace('_',' ').title():25s} {amount:,.0f} bbl")

        return True, "\n".join(lines)

    def hydrotreat(self, sour_key: str, barrels: float) -> tuple[bool, str]:
        if self.buildings.get("hydrotreater", 0) == 0:
            return False, "No Hydrotreater built."
        if not sour_key.startswith("sour_"):
            return False, "That product is not sour-tagged."

        cap = BUILDINGS["hydrotreater"]["throughput"] * self.buildings["hydrotreater"]
        already_queued = sum(self.hydrotreater_queue.values())
        if already_queued + barrels > cap + 0.5:
            return False, f"Hydrotreater capacity: {cap - already_queued:,.0f} bbl remaining."

        have = self.get(sour_key)
        if barrels > have + 0.5:
            return False, f"Only {have:,.0f} bbl of {sour_key} available."

        proc_cost = BUILDINGS["hydrotreater"]["per_barrel_cost"] * barrels
        if proc_cost > self.capital + 0.01:
            return False, f"Cannot afford treatment cost (${proc_cost:,.0f})."

        self.capital -= proc_cost
        self._take(sour_key, barrels)

        clean_key = sour_key[5:]  # strip "sour_"
        self.hydrotreater_queue[clean_key] = self.hydrotreater_queue.get(clean_key, 0.0) + barrels

        return True, (
            f"Queued {barrels:,.0f} bbl of {sour_key} for treatment (${proc_cost:,.0f}).\n"
            f"Clean {clean_key} will be ready at the start of next turn."
        )

    def blend(self, recipe_index: int, total_input: float) -> tuple[bool, str]:
        if recipe_index < 0 or recipe_index >= len(BLEND_RECIPES):
            return False, "Invalid recipe."
        recipe = BLEND_RECIPES[recipe_index]
        if total_input <= 0:
            return False, "Must blend a positive amount."

        scale = total_input / 100.0

        # Check all ingredients
        for ingredient, amount_per_100 in recipe["inputs"].items():
            needed = amount_per_100 * scale
            have = self.get(ingredient)
            if have < needed - 0.5:
                from data import PRODUCT_NAMES
                pname = PRODUCT_NAMES.get(ingredient, ingredient)
                return False, f"Need {needed:,.0f} bbl of {pname}, only have {have:,.0f}."

        # Deduct inputs
        for ingredient, amount_per_100 in recipe["inputs"].items():
            self._take(ingredient, amount_per_100 * scale)

        output_amount = recipe["output_units"] * scale
        self._add(recipe["output"], output_amount)

        return True, (
            f"Blended {total_input:,.0f} input units → "
            f"{output_amount:,.0f} bbl of {recipe['output'].replace('_', ' ').title()}."
        )

    def sell(self, product_key: str, barrels: float) -> tuple[bool, str]:
        price = self.sell_price(product_key)
        if price is None:
            return False, f"{product_key} is not sellable on the open market."

        have = self.get(product_key)
        if barrels > have + 0.5:
            return False, f"Only {have:,.0f} bbl available."

        self._take(product_key, barrels)
        revenue = price * barrels
        self.capital += revenue

        from data import PRODUCT_NAMES
        pname = PRODUCT_NAMES.get(product_key, product_key.replace("_", " ").title())
        sour_note = " [sour discount]" if product_key.startswith("sour_") else ""
        return True, f"Sold {barrels:,.0f} bbl of {pname}{sour_note} @ ${price:.2f} = ${revenue:,.2f}"

    def sell_all(self) -> list[str]:
        """Sell all sellable products and residue. Returns list of sale lines."""
        results = []
        # Sell residue from storage first
        if self.residue_storage > 0.5:
            ok, msg = self.sell("residue", self.residue_storage)
            if ok:
                results.append(msg)
                if self.clogged:
                    self.clogged = False
        # Sell all inventory products
        for key in list(self.inventory.keys()):
            amt = self.inventory.get(key, 0.0)
            if amt < 0.5:
                continue
            if self.sell_price(key) is not None:
                ok, msg = self.sell(key, amt)
                if ok:
                    results.append(msg)
        return results

    def emergency_clear_residue(self) -> tuple[bool, str]:
        """Pay to dispose of 2,000 bbl of residue at $10/bbl."""
        if self.residue_storage <= 0:
            return False, "No residue in storage."
        clear_amount = min(self.residue_storage, 2_000.0)
        cost = clear_amount * 10.0
        if cost > self.capital + 0.01:
            return False, f"Need ${cost:,.0f} to dispose of {clear_amount:,.0f} bbl — only have ${self.capital:,.0f}."
        self.capital -= cost
        self.residue_storage -= clear_amount
        if self.residue_storage < self.residue_capacity:
            self.clogged = False
        return True, (
            f"Disposed of {clear_amount:,.0f} bbl of residue at ${cost:,.0f}.\n"
            f"Residue storage: {self.residue_storage:,.0f}/{self.residue_capacity:,.0f} bbl."
            + (" Clog cleared." if not self.clogged else "")
        )

    def build(self, unit_key: str) -> tuple[bool, str]:
        if unit_key not in BUILDINGS:
            return False, "Unknown building type."
        bdef = BUILDINGS[unit_key]
        if bdef["build_cost"] > self.capital + 0.01:
            return False, f"Need ${bdef['build_cost']:,.0f} — only have ${self.capital:,.0f}."
        self.capital -= bdef["build_cost"]
        self.buildings[unit_key] = self.buildings.get(unit_key, 0) + 1
        return True, f"Built {bdef['name']} for ${bdef['build_cost']:,.0f}."

    # ------------------------------------------------------------------ #
    # End of turn                                                          #
    # ------------------------------------------------------------------ #

    def end_turn(self) -> list[str]:
        events = []

        # Pay maintenance
        total_maint = sum(
            BUILDINGS[bk]["monthly_maintenance"] * count
            for bk, count in self.buildings.items() if count > 0
        )
        self.capital -= total_maint
        events.append(f"Monthly maintenance paid: ${total_maint:,.0f}")
        if self.capital < 0:
            events.append(f"  !! CAPITAL IS NEGATIVE: ${self.capital:,.0f} !!")

        # Deliver hydrotreater queue
        for product, barrels in self.hydrotreater_queue.items():
            self._add(product, barrels)
            events.append(f"Hydrotreater delivered: {barrels:,.0f} bbl of {product}.")
        self.hydrotreater_queue = {}

        # World event — price changes
        event_name, price_changes = random.choice(WORLD_EVENTS)
        self.last_event = event_name
        events.append(f"\nEARTH 2 NEWS: {event_name}")
        for product, change in price_changes.items():
            if product in self.market_prices:
                old = self.market_prices[product]
                self.market_prices[product] = round(old * (1 + change), 2)
                sign = "+" if change > 0 else ""
                events.append(f"  {product:20s}: ${old:.0f} → ${self.market_prices[product]:.0f}  ({sign}{change*100:.0f}%)")

        # Small random drift on all prices (±4%)
        for product in self.market_prices:
            drift = random.uniform(-0.04, 0.04)
            self.market_prices[product] = round(self.market_prices[product] * (1 + drift), 2)
            # Floor prices to prevent negative
            self.market_prices[product] = max(1.0, self.market_prices[product])

        # Reset per-turn capacity trackers
        self._distillation_used = 0.0
        self._unit_used = {k: 0.0 for k in BUILDINGS}

        # Check for clog carry-over
        if self.residue_storage >= self.residue_capacity:
            self.clogged = True
            events.append("\n!! RESIDUE CLOGGED — Distillation is offline until cleared !!")

        self.turn += 1
        return events

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #

    def sell_price(self, product_key: str) -> float | None:
        if product_key.startswith("sour_"):
            base = product_key[5:]
            base_price = self.market_prices.get(base)
            if base_price is None:
                return None
            mult = SOUR_MULTIPLIERS.get(base, 1.0)
            return round(base_price * mult, 2)
        return self.market_prices.get(product_key)

    def monthly_maintenance_total(self) -> float:
        return sum(
            BUILDINGS[bk]["monthly_maintenance"] * count
            for bk, count in self.buildings.items() if count > 0
        )

    # ------------------------------------------------------------------ #
    # Serialization                                                        #
    # ------------------------------------------------------------------ #

    def to_dict(self) -> dict:
        return {
            "turn": self.turn,
            "capital": self.capital,
            "buildings": self.buildings,
            "crude_inventory": self.crude_inventory,
            "inventory": self.inventory,
            "residue_storage": self.residue_storage,
            "hydrotreater_queue": self.hydrotreater_queue,
            "market_prices": self.market_prices,
            "last_event": self.last_event,
            "clogged": self.clogged,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "GameState":
        gs = cls.__new__(cls)
        gs.turn = d["turn"]
        gs.capital = d["capital"]
        gs.buildings = d["buildings"]
        gs.crude_inventory = d["crude_inventory"]
        gs.inventory = d["inventory"]
        gs.residue_storage = d["residue_storage"]
        gs.hydrotreater_queue = d["hydrotreater_queue"]
        gs.market_prices = d["market_prices"]
        gs.last_event = d["last_event"]
        gs.clogged = d.get("clogged", False)
        gs._distillation_used = 0.0
        gs._unit_used = {k: 0.0 for k in BUILDINGS}
        return gs
