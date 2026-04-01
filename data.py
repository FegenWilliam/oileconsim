# data.py - Static game data for Earth 2 Oil Refinery

CRUDES = {
    "condensate": {
        "name": "Condensate", "price": 57, "sour": False,
        "yields": {"lpg": 0.10, "naphtha": 0.65, "kerosene": 0.10, "gas_oil": 0.10, "residue": 0.05},
    },
    "light_sweet": {
        "name": "Light Sweet", "price": 60, "sour": False,
        "yields": {"lpg": 0.05, "naphtha": 0.30, "kerosene": 0.10, "gas_oil": 0.35, "residue": 0.20},
    },
    "light_sour": {
        "name": "Light Sour", "price": 54, "sour": True,
        "yields": {"lpg": 0.04, "naphtha": 0.23, "kerosene": 0.10, "gas_oil": 0.38, "residue": 0.25},
    },
    "medium_sour": {
        "name": "Medium Sour", "price": 48, "sour": True,
        "yields": {"lpg": 0.04, "naphtha": 0.20, "kerosene": 0.10, "gas_oil": 0.33, "residue": 0.33},
    },
    "heavy_sour": {
        "name": "Heavy Sour", "price": 45, "sour": True,
        "yields": {"lpg": 0.03, "naphtha": 0.15, "kerosene": 0.12, "gas_oil": 0.25, "residue": 0.45},
    },
    "ultra_heavy_sour": {
        "name": "Ultra Heavy Sour", "price": 20, "sour": True,
        "yields": {"lpg": 0.03, "naphtha": 0.05, "kerosene": 0.05, "gas_oil": 0.10, "residue": 0.77},
    },
}

# Sour multipliers applied when selling sour-tagged products
SOUR_MULTIPLIERS = {
    "lpg":      0.95,
    "naphtha":  0.85,
    "kerosene": 0.80,
    "gas_oil":  0.75,
    "residue":  0.75,
}

BUILDINGS = {
    "distillation": {
        "name": "Distillation Column",
        "build_cost": 40_000,
        "per_barrel_cost": 2,
        "monthly_maintenance": 8_000,
        "throughput": 5_000,
        "description": "Separates crude into raw fractions. Start unit.",
    },
    "fcc": {
        "name": "FCC (Fluid Catalytic Cracker)",
        "build_cost": 75_000,
        "per_barrel_cost": 4,
        "monthly_maintenance": 15_000,
        "throughput": 5_000,
        "description": "Converts gas oil to gasoline products.",
        "input": "gas_oil",
        "outputs": {"regular_gasoline": 0.50, "good_lpg": 0.20, "low_gasoline_base": 0.20},
        # 10% waste/coke used as internal fuel, not tracked
    },
    "hydrocracker": {
        "name": "Hydrocracker",
        "build_cost": 100_000,
        "per_barrel_cost": 6,
        "monthly_maintenance": 20_000,
        "throughput": 5_000,
        "description": "Converts gas oil to high-value diesel and jet fuel.",
        "input": "gas_oil",
        "outputs": {"high_diesel": 0.50, "regular_jet_fuel": 0.20, "naphtha": 0.25},
        # 5% waste
    },
    "coker": {
        "name": "Coker",
        "build_cost": 90_000,
        "per_barrel_cost": 5,
        "monthly_maintenance": 18_000,
        "throughput": 5_000,
        "description": "Processes residue into useful products. Unlocks heavy crude viability.",
        "input": "residue",
        "outputs": {"low_gas_oil": 0.40, "low_naphtha": 0.30, "petroleum_coke": 0.20},
        # 10% waste
    },
    "reformer": {
        "name": "Reformer",
        "build_cost": 60_000,
        "per_barrel_cost": 4,
        "monthly_maintenance": 12_000,
        "throughput": 5_000,
        "description": "Upgrades naphtha to premium gasoline base. Accepts naphtha or low naphtha.",
        "input": "naphtha",  # also accepts low_naphtha
        "outputs": {"high_gasoline_base": 0.80, "lpg": 0.20},
    },
    "hydrotreater": {
        "name": "Hydrotreater",
        "build_cost": 35_000,
        "per_barrel_cost": 1,
        "monthly_maintenance": 7_000,
        "throughput": 10_000,
        "description": "Removes sour tag from any product stream. Output available next turn.",
    },
}

# Baseline product prices per barrel
PRODUCT_PRICES = {
    # Distillation / raw fractions
    "lpg":               45,
    "good_lpg":          60,
    "naphtha":           60,
    "low_naphtha":       35,
    "kerosene":          90,
    "gas_oil":           90,
    "low_gas_oil":       65,
    "residue":           15,
    "petroleum_coke":    25,
    # Secondary processed
    "regular_gasoline":  90,
    "low_gasoline_base": 60,
    "high_gasoline_base":100,
    "high_gasoline":     110,
    "high_diesel":       100,
    "regular_jet_fuel":  105,
    "premium_all_fuel":  400,
}

# Human-readable display names
PRODUCT_NAMES = {
    "lpg":               "LPG",
    "good_lpg":          "Good LPG",
    "naphtha":           "Naphtha",
    "low_naphtha":       "Low Naphtha",
    "kerosene":          "Kerosene",
    "gas_oil":           "Gas Oil",
    "low_gas_oil":       "Low Gas Oil",
    "residue":           "Residue (bunker fuel)",
    "petroleum_coke":    "Petroleum Coke",
    "regular_gasoline":  "Regular Gasoline",
    "low_gasoline_base": "Low Gasoline Base",
    "high_gasoline_base":"High Gasoline Base",
    "high_gasoline":     "High Gasoline",
    "high_diesel":       "High Diesel",
    "regular_jet_fuel":  "Regular Jet Fuel",
    "premium_all_fuel":  "Premium All Fuel",
    # Sour versions
    "sour_lpg":          "Sour LPG",
    "sour_naphtha":      "Sour Naphtha",
    "sour_kerosene":     "Sour Kerosene",
    "sour_gas_oil":      "Sour Gas Oil",
}

# Blending recipes. Inputs are per 100 units total input.
# output_units is the volume produced per 100 units consumed.
BLEND_RECIPES = [
    {
        "name": "High Gasoline  (HGB + Petcoke → 100 units)",
        "inputs": {"high_gasoline_base": 90, "petroleum_coke": 10},
        "output": "high_gasoline",
        "output_units": 100,
    },
    {
        "name": "Regular Gasoline boosted  (HGB + LGB → 130 units)",
        "inputs": {"high_gasoline_base": 85, "low_gasoline_base": 15},
        "output": "regular_gasoline",
        "output_units": 130,
    },
]

# Earth 2 world events: (headline, {product_key: price_change_fraction})
WORLD_EVENTS = [
    ("Earth 2 OPEC raises quotas — crude glut incoming",
        {"gas_oil": -0.10, "naphtha": -0.08}),
    ("Strait of Hormuz II blockade — tanker rates spike",
        {"kerosene": 0.15, "regular_jet_fuel": 0.20, "gas_oil": 0.10}),
    ("Condensate flood from North Sea II fields",
        {"naphtha": -0.18, "regular_gasoline": -0.12}),
    ("Petrodollar strengthens — export margins improve",
        {"high_diesel": 0.10, "regular_jet_fuel": 0.08, "high_gasoline": 0.06}),
    ("Earth 2 recession fears — fuel demand softens",
        {"regular_gasoline": -0.20, "high_diesel": -0.15, "lpg": -0.10}),
    ("Major refinery fire at competitor complex",
        {"regular_gasoline": 0.18, "high_gasoline": 0.22, "high_diesel": 0.15}),
    ("IMO Earth 2 sulfur regs tighten next month",
        {"kerosene": 0.12, "gas_oil": 0.10, "low_gas_oil": 0.08}),
    ("Shipping crisis — bunker fuel demand surges",
        {"residue": 0.45, "low_gas_oil": 0.25}),
    ("LPG winter demand spike across Earth 2 northern hemisphere",
        {"lpg": 0.28, "good_lpg": 0.22}),
    ("Petrocoke surplus — industrial buyers stepping back",
        {"petroleum_coke": -0.30}),
    ("Earth 2 EV mandate delayed — gasoline demand holds firm",
        {"regular_gasoline": 0.08, "high_gasoline": 0.10}),
    ("Quiet month — markets stable", {}),
    ("Quiet month — markets stable", {}),
    ("Quiet month — markets stable", {}),
    ("Quiet month — some minor drift across the board", {}),
]
