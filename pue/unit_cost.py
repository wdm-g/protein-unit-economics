"""Cost to make one protein, step by step, including yield loss.

The key idea: if 15% of proteins fail at expression, the cost of the ones that
fail is carried by the ones that succeed. So the cost per *delivered* protein is
higher than the sum of the costs per step.
"""
import pandas as pd

from .assumptions import (DEVELOPABILITY, INSTRUMENTS, LABOUR_COST_PER_HOUR,
                          PRODUCTS, STAGES)

ALL_STAGES = {s.name: s for s in STAGES + [DEVELOPABILITY]}


def instrument_cost_per_minute(instrument_name: str, utilisation: float = 0.75) -> float:
    """Monthly cost of owning the instrument divided by the minutes it actually runs.

    Monthly cost = straight-line depreciation + maintenance.
    Minutes used = available hours x utilisation x 60.
    Lower utilisation means each protein carries more of the instrument's cost.
    """
    inst = INSTRUMENTS[instrument_name]
    monthly_cost = inst.purchase_price / inst.useful_life_months + inst.maintenance_per_month
    minutes_used = inst.available_hours_per_month * utilisation * 60
    return monthly_cost / minutes_used


def stage_cost(stage_name: str, utilisation: float = 0.75) -> dict:
    """Cost of putting one protein through one step (before yield)."""
    s = ALL_STAGES[stage_name]
    instrument = s.instrument_minutes * instrument_cost_per_minute(s.instrument, utilisation)
    labour = s.labour_minutes / 60 * LABOUR_COST_PER_HOUR
    return {"stage": s.name, "materials": s.material_cost, "instrument": instrument,
            "labour": labour, "total": s.material_cost + instrument + labour,
            "success_rate": s.success_rate}


def product_unit_cost(product: str, utilisation: float = 0.75) -> pd.DataFrame:
    """Cost per protein *delivered* for one product, with the yield effect shown.

    For each step we track how many proteins enter it, per 1 protein ordered.
    Cost per ordered protein = sum over steps of (proteins entering x step cost).
    Cost per delivered protein = cost per ordered protein / overall yield.
    """
    rows, entering = [], 1.0
    for name in PRODUCTS[product]["stages"]:
        c = stage_cost(name, utilisation)
        c["proteins_entering"] = entering
        c["cost_per_ordered"] = entering * c["total"]
        rows.append(c)
        entering *= c["success_rate"]
    df = pd.DataFrame(rows)
    df.attrs["overall_yield"] = entering
    df.attrs["cost_per_ordered"] = df["cost_per_ordered"].sum()
    df.attrs["cost_per_delivered"] = df.attrs["cost_per_ordered"] / entering
    return df


def product_summary(utilisation: float = 0.75) -> pd.DataFrame:
    """One line per product: unit cost, yield, list price and gross margin.

    Customers here pay per protein *delivered*, so the price is compared with
    the cost per delivered protein.
    """
    rows = []
    for product, spec in PRODUCTS.items():
        df = product_unit_cost(product, utilisation)
        cost = df.attrs["cost_per_delivered"]
        price = spec["list_price"]
        rows.append({"product": product, "overall_yield": df.attrs["overall_yield"],
                     "materials": (df["proteins_entering"] * df["materials"]).sum() / df.attrs["overall_yield"],
                     "instrument": (df["proteins_entering"] * df["instrument"]).sum() / df.attrs["overall_yield"],
                     "labour": (df["proteins_entering"] * df["labour"]).sum() / df.attrs["overall_yield"],
                     "cost_per_delivered": cost, "list_price": price,
                     "gross_margin_pct": (price - cost) / price})
    return pd.DataFrame(rows).set_index("product")


def customer_margin(orders: pd.DataFrame, utilisation: float = 0.75) -> pd.DataFrame:
    """Gross margin by customer, after the discount each customer negotiated.

    `orders` needs columns: customer, product, proteins_delivered, discount.
    """
    costs = product_summary(utilisation)
    o = orders.copy()
    o["price"] = o["product"].map(costs["list_price"]) * (1 - o["discount"])
    o["revenue"] = o["price"] * o["proteins_delivered"]
    o["cogs"] = o["product"].map(costs["cost_per_delivered"]) * o["proteins_delivered"]
    g = o.groupby("customer")[["revenue", "cogs"]].sum()
    g["gross_margin"] = g["revenue"] - g["cogs"]
    g["gross_margin_pct"] = g["gross_margin"] / g["revenue"]
    return g.sort_values("gross_margin_pct")


def price_floor(product: str, target_margin: float, utilisation: float = 0.75) -> float:
    """Lowest price per delivered protein that still earns `target_margin`."""
    cost = product_unit_cost(product, utilisation).attrs["cost_per_delivered"]
    return cost / (1 - target_margin)
