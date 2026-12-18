"""All model inputs in one place.

Every number here is invented for illustration. Change a value here and every
output (unit cost, margin, forecast, runway) updates.
Currency: CHF. Time unit for the forecast: one month.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Stage:
    """One step a protein goes through in the lab."""
    name: str
    material_cost: float      # CHF of DNA, reagents and consumables per protein entering the step
    instrument: str           # which instrument the step runs on
    instrument_minutes: float # instrument time per protein
    labour_minutes: float     # hands-on scientist time per protein
    success_rate: float       # share of proteins that pass the step (yield)


# The lab workflow, in order. A protein that fails a step is lost, but the
# money already spent on it is not: that is why yield matters so much.
STAGES = [
    Stage("DNA synthesis",   60.0, "liquid_handler",  1.0, 0.5, 0.97),
    Stage("Expression",      14.0, "incubator",      20.0, 1.0, 0.85),
    Stage("Purification",    12.0, "purifier",        6.0, 1.5, 0.92),
    Stage("Binding assay",   18.0, "plate_reader",    4.0, 1.0, 1.00),
]

# Extra step for the premium product only.
DEVELOPABILITY = Stage("Developability panel", 35.0, "plate_reader", 8.0, 2.0, 1.00)


@dataclass(frozen=True)
class Instrument:
    name: str
    purchase_price: float     # CHF
    useful_life_months: int   # straight-line depreciation period
    maintenance_per_month: float
    available_hours_per_month: float  # hours the instrument can run, after downtime


INSTRUMENTS = {
    "liquid_handler": Instrument("liquid_handler", 250_000, 60, 2_000, 500),
    "incubator":      Instrument("incubator",       90_000, 84,   500, 650),
    "purifier":       Instrument("purifier",       180_000, 60, 1_500, 450),
    "plate_reader":   Instrument("plate_reader",   120_000, 60,   800, 500),
}

# Fully loaded cost of one lab scientist hour (salary, social charges, overhead).
LABOUR_COST_PER_HOUR = 85.0

# Products sold. A product is a set of stages and a list price per protein ordered.
PRODUCTS = {
    "Expression check":     {"stages": ["DNA synthesis", "Expression"],                                   "list_price": 180.0},
    "Binding screen":       {"stages": ["DNA synthesis", "Expression", "Purification", "Binding assay"],  "list_price": 290.0},
    "Developability panel": {"stages": ["DNA synthesis", "Expression", "Purification", "Binding assay",
                                         "Developability panel"],                                       "list_price": 420.0},
}


@dataclass(frozen=True)
class ForecastAssumptions:
    """Drivers of the 36-month forecast."""
    months: int = 36
    starting_cash: float = 35_000_000.0
    # Demand: proteins ordered in month 1 and monthly growth.
    demand_month_1: int = 3_000
    demand_growth_monthly: float = 0.06
    # Capacity: proteins one "lab line" (one set of instruments) can process per month,
    # at the planned utilisation. Processed, not delivered: failed proteins use capacity too.
    capacity_per_line: int = 5_000
    lines_at_start: int = 1
    # Month in which each new lab line comes online (one entry per extra line).
    new_line_months: tuple = (7, 16, 25)
    line_capex: float = 640_000.0          # cost of one line of instruments if bought
    line_lease_per_month: float = 15_500.0 # cost of one line if leased (maintenance included)
    lease_lines: bool = False              # True: lease new lines, False: buy them
    # Pricing (customers pay per protein delivered).
    average_price: float = 280.0           # CHF per protein delivered, after discounts
    price_change_yearly: float = -0.05     # price pressure each year
    # Lab costs.
    materials_cost_per_ordered: float = 0.0     # filled from the unit cost model if 0
    lab_fixed_cost_per_line: float = 40_200.0   # rent and utilities per line per month
    maintenance_per_line: float = 4_800.0       # owned lines only; a lease includes it
    # People. Lab staff are derived from volume and sit in COGS; everyone else is OPEX.
    productive_hours_per_lab_fte: float = 165.0 # hands-on hours per lab FTE per month
    other_headcount_start: int = 20
    other_headcount_end: int = 48
    cost_per_fte_month: float = 14_000.0   # salary + social charges + benefits
    # Other spending.
    rd_platform_month_1: float = 430_000.0 # platform R&D (automation, ML, assay development)
    rd_platform_growth_monthly: float = 0.02
    other_opex_month: float = 150_000.0    # software, travel, external advisers
    # Working capital.
    dso_days: int = 45                     # days customers take to pay
    dpo_days: int = 30                     # days the company takes to pay suppliers


SCENARIOS = {
    "low":  {"demand_growth_monthly": 0.03, "average_price": 260.0},
    "base": {},
    "high": {"demand_growth_monthly": 0.09, "average_price": 300.0},
}
