"""Lease or buy one lab line? Compare the present value of the cash paid.

Buy: pay the price today, pay maintenance every month, sell the equipment at
the end for its residual value.
Lease: pay a fixed amount every month; maintenance is often included.
The cheaper option is the one with the lower present value of cash out.
Cash is only part of the decision: buying uses cash today (runway), leasing keeps it.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class LeaseBuyInputs:
    price: float = 640_000.0
    months: int = 60
    maintenance_per_month: float = 4_800.0
    residual_value: float = 64_000.0       # what the line can be sold for at the end
    lease_per_month: float = 15_500.0
    lease_includes_maintenance: bool = True
    annual_discount_rate: float = 0.12     # cost of capital: a startup's cash is expensive


def _pv(amount: float, month: int, monthly_rate: float) -> float:
    return amount / (1 + monthly_rate) ** month


def compare(i: LeaseBuyInputs = LeaseBuyInputs()) -> dict:
    r = (1 + i.annual_discount_rate) ** (1 / 12) - 1
    buy = i.price + sum(_pv(i.maintenance_per_month, m, r) for m in range(1, i.months + 1))
    buy -= _pv(i.residual_value, i.months, r)
    lease_payment = i.lease_per_month + (0 if i.lease_includes_maintenance else i.maintenance_per_month)
    lease = sum(_pv(lease_payment, m, r) for m in range(1, i.months + 1))
    return {"pv_buy": buy, "pv_lease": lease, "cheaper": "buy" if buy < lease else "lease",
            "difference": abs(buy - lease), "cash_out_month_1_buy": i.price + i.maintenance_per_month,
            "cash_out_month_1_lease": lease_payment}


def breakeven_discount_rate(i: LeaseBuyInputs = LeaseBuyInputs()) -> float:
    """Discount rate at which leasing and buying cost the same (bisection search).

    Above this rate, leasing is cheaper because cash today is worth more.
    """
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        res = compare(LeaseBuyInputs(**{**i.__dict__, "annual_discount_rate": mid}))
        if res["pv_buy"] < res["pv_lease"]:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
