"""36-month driver-based forecast: lab capacity -> revenue -> gross margin -> cash -> runway.

Bottom-up logic, month by month:
1. Demand grows at a monthly rate.
2. Proteins delivered = the lower of demand and lab capacity (capacity is the constraint).
3. Revenue = proteins delivered x average price.
4. COGS = variable cost per protein + fixed lab cost per line (+ depreciation or lease).
5. OPEX = headcount x cost per FTE + other costs.
6. Cash moves with profit, capex and working capital (customers pay later than we pay suppliers).
7. Runway = months until cash runs out at the current burn.
"""
from dataclasses import replace

import pandas as pd

from .assumptions import SCENARIOS, ForecastAssumptions, PRODUCTS
from .unit_cost import product_unit_cost


def blended_variable_cost(utilisation: float = 0.75) -> float:
    """Average materials + labour cost per delivered protein across products (equal mix).

    Instrument cost is excluded here because the forecast carries instruments as a
    fixed cost per lab line (depreciation or lease), not per protein.
    """
    costs = []
    for p in PRODUCTS:
        df = product_unit_cost(p, utilisation)
        y = df.attrs["overall_yield"]
        costs.append(((df["proteins_entering"] * (df["materials"] + df["labour"])).sum()) / y)
    return sum(costs) / len(costs)


def run_forecast(a: ForecastAssumptions = ForecastAssumptions()) -> pd.DataFrame:
    var_cost = a.variable_cost_per_protein or blended_variable_cost()
    rows, cash = [], a.starting_cash
    lines, owned_extra_lines, leased_lines = a.lines_at_start, 0, 0
    prev_revenue = prev_cogs_var = 0.0
    for m in range(1, a.months + 1):
        capex = 0.0
        if m in a.new_line_months:
            lines += 1
            if a.lease_lines:
                leased_lines += 1
            else:
                owned_extra_lines += 1
                capex = a.line_capex
        demand = a.demand_month_1 * (1 + a.demand_growth_monthly) ** (m - 1)
        capacity = lines * a.capacity_per_line
        delivered = min(demand, capacity)
        price = a.average_price * (1 + a.price_change_yearly) ** ((m - 1) // 12)
        revenue = delivered * price
        cogs_variable = delivered * var_cost
        # Lines owned at the start are already paid for; we still depreciate them.
        depreciation = (a.lines_at_start + owned_extra_lines) * a.line_capex / 60
        lease = leased_lines * a.line_lease_per_month
        cogs = cogs_variable + lines * a.lab_fixed_cost_per_line + depreciation + lease
        gross_margin = revenue - cogs
        fte = a.headcount_start + (a.headcount_end - a.headcount_start) * (m - 1) / (a.months - 1)
        opex = fte * a.cost_per_fte_month + a.other_opex_month
        ebitda = gross_margin + depreciation - opex  # depreciation is not cash
        # Working capital: change in receivables and payables (monthly approximation).
        delta_ar = (revenue - prev_revenue) * a.dso_days / 30
        delta_ap = (cogs_variable - prev_cogs_var) * a.dpo_days / 30
        cash_flow = ebitda - capex - delta_ar + delta_ap
        cash += cash_flow
        rows.append({"month": m, "lines": lines, "demand": demand, "capacity": capacity,
                     "delivered": delivered, "utilisation": delivered / capacity,
                     "price": price, "revenue": revenue, "cogs": cogs,
                     "gross_margin": gross_margin, "gross_margin_pct": gross_margin / revenue,
                     "fte": fte, "opex": opex, "ebitda": ebitda, "capex": capex,
                     "cash_flow": cash_flow, "cash": cash})
        prev_revenue, prev_cogs_var = revenue, cogs_variable
    df = pd.DataFrame(rows).set_index("month")
    return df


def runway_months(df: pd.DataFrame) -> float:
    """Months of cash left after the last forecast month, at the average burn of the last 3 months.

    Returns infinity if the company is cash-flow positive at the end.
    """
    burn = -df["cash_flow"].tail(3).mean()
    if burn <= 0:
        return float("inf")
    return df["cash"].iloc[-1] / burn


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
                     "months_capacity_constrained": int((df["demand"] > df["capacity"]).sum())})
    return pd.DataFrame(rows).set_index("scenario")
