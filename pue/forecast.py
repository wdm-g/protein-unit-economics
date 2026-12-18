"""36-month driver-based forecast: lab capacity -> revenue -> gross margin -> cash -> runway.

Bottom-up logic, month by month:
1. Demand (proteins ordered) grows at a monthly rate.
2. Proteins processed = the lower of demand and lab capacity. Capacity counts every protein
   that goes through the lab, including the ones that will fail.
3. Proteins delivered = processed x overall yield. Customers pay per protein delivered.
4. COGS = materials (per protein processed) + lab staff + lab fixed cost per line
   + maintenance on owned lines + depreciation or lease.
   Lab staff (FTE) are derived from volume: hands-on hours needed / productive hours per FTE.
   They are costed once, here, and not again in OPEX.
5. OPEX = other staff (hiring plan) + platform R&D + other costs.
6. Cash moves with profit, capex and working capital (customers pay later than we pay suppliers).
7. Runway = months until cash runs out at the current burn.
"""
from dataclasses import replace

import pandas as pd

from .assumptions import SCENARIOS, ForecastAssumptions, PRODUCTS
from .unit_cost import product_unit_cost


def _per_product(fn) -> float:
    """Equal-mix average across products of fn(unit cost table)."""
    vals = [fn(product_unit_cost(p)) for p in PRODUCTS]
    return sum(vals) / len(vals)


def blended_yield() -> float:
    """Share of proteins processed that are delivered (equal product mix)."""
    return _per_product(lambda df: df.attrs["overall_yield"])


def blended_materials_per_ordered() -> float:
    """Materials cost per protein ordered (= processed), equal product mix."""
    return _per_product(lambda df: (df["proteins_entering"] * df["materials"]).sum())


def blended_labour_hours_per_ordered() -> float:
    """Hands-on lab hours per protein ordered (= processed), equal product mix."""
    from .unit_cost import ALL_STAGES
    def hours(df):
        return sum(e * ALL_STAGES[n].labour_minutes for n, e in zip(df["stage"], df["proteins_entering"])) / 60
    return _per_product(hours)


def run_forecast(a: ForecastAssumptions = ForecastAssumptions()) -> pd.DataFrame:
    materials = a.materials_cost_per_ordered or blended_materials_per_ordered()
    hours_per_protein = blended_labour_hours_per_ordered()
    yld = blended_yield()
    rows, cash = [], a.starting_cash
    lines, owned_lines, leased_lines = a.lines_at_start, a.lines_at_start, 0
    prev_revenue = prev_materials = 0.0
    for m in range(1, a.months + 1):
        capex = 0.0
        if m in a.new_line_months:
            lines += 1
            if a.lease_lines:
                leased_lines += 1
            else:
                owned_lines += 1
                capex = a.line_capex
        demand = a.demand_month_1 * (1 + a.demand_growth_monthly) ** (m - 1)
        capacity = lines * a.capacity_per_line
        processed = min(demand, capacity)
        delivered = processed * yld
        price = a.average_price * (1 + a.price_change_yearly) ** ((m - 1) // 12)
        revenue = delivered * price
        cogs_materials = processed * materials
        lab_fte = processed * hours_per_protein / a.productive_hours_per_lab_fte
        cogs_lab_staff = lab_fte * a.cost_per_fte_month
        depreciation = owned_lines * a.line_capex / 60
        maintenance = owned_lines * a.maintenance_per_line
        lease = leased_lines * a.line_lease_per_month
        cogs = cogs_materials + cogs_lab_staff + lines * a.lab_fixed_cost_per_line + maintenance + depreciation + lease
        gross_margin = revenue - cogs
        other_fte = a.other_headcount_start + (a.other_headcount_end - a.other_headcount_start) * (m - 1) / (a.months - 1)
        opex_staff = other_fte * a.cost_per_fte_month
        rd_platform = a.rd_platform_month_1 * (1 + a.rd_platform_growth_monthly) ** (m - 1)
        opex = opex_staff + rd_platform + a.other_opex_month
        ebitda = gross_margin + depreciation - opex  # depreciation is not cash
        # Working capital: change in receivables and payables (monthly approximation).
        delta_ar = (revenue - prev_revenue) * a.dso_days / 30
        delta_ap = (cogs_materials - prev_materials) * a.dpo_days / 30
        cash_flow = ebitda - capex - delta_ar + delta_ap
        cash += cash_flow
        rows.append({"month": m, "lines": lines, "demand": demand, "capacity": capacity,
                     "processed": processed, "delivered": delivered, "utilisation": processed / capacity,
                     "price": price, "revenue": revenue, "cogs_materials": cogs_materials,
                     "lab_fte": lab_fte, "cogs_lab_staff": cogs_lab_staff, "maintenance": maintenance,
                     "depreciation": depreciation, "lease": lease, "cogs": cogs,
                     "cost_per_delivered": cogs / delivered,
                     "gross_margin": gross_margin, "gross_margin_pct": gross_margin / revenue,
                     "other_fte": other_fte, "fte": lab_fte + other_fte, "opex_staff": opex_staff,
                     "rd_platform": rd_platform, "opex": opex, "ebitda": ebitda, "capex": capex,
                     "cash_flow": cash_flow, "cash": cash})
        prev_revenue, prev_materials = revenue, cogs_materials
    return pd.DataFrame(rows).set_index("month")


def runway_months(df: pd.DataFrame) -> float:
    """Months of cash left after the last forecast month, at the average burn of the last 3 months.

    Returns infinity if the company is cash-flow positive at the end, and 0 if cash has run out.
    """
    if df["cash"].iloc[-1] <= 0:
        return 0.0
    burn = -df["cash_flow"].tail(3).mean()
    if burn <= 0:
        return float("inf")
    return df["cash"].iloc[-1] / burn


def cash_out_month(df: pd.DataFrame):
    """First month in which cash goes below zero (the latest date for new funding), or None."""
    neg = df.index[df["cash"] < 0]
    return int(neg[0]) if len(neg) else None


def run_scenarios(base: ForecastAssumptions = ForecastAssumptions()) -> dict:
    """Run the low, base and high scenarios defined in assumptions.SCENARIOS."""
    return {name: run_forecast(replace(base, **changes)) for name, changes in SCENARIOS.items()}


def scenario_summary(results: dict) -> pd.DataFrame:
    rows = []
    for name, df in results.items():
        rows.append({"scenario": name,
                     "revenue_year_3": df["revenue"].iloc[-12:].sum(),
                     "gross_margin_pct_year_3": df["gross_margin"].iloc[-12:].sum() / df["revenue"].iloc[-12:].sum(),
                     "min_cash": df["cash"].min(),
                     "cash_end": df["cash"].iloc[-1],
                     "runway_after_month_36": runway_months(df),
                     "cash_out_month": cash_out_month(df),
                     "months_capacity_constrained": int((df["demand"] > df["capacity"]).sum())})
    return pd.DataFrame(rows).set_index("scenario")
