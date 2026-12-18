"""Checks that the model does what the README says it does."""
import math

import pandas as pd
import pytest

from pue.assumptions import ForecastAssumptions
from pue.forecast import run_forecast, runway_months
from pue.lease_vs_buy import LeaseBuyInputs, breakeven_discount_rate, compare
from pue.unit_cost import customer_margin, price_floor, product_unit_cost, product_summary


def test_yield_raises_cost_per_delivered_protein():
    df = product_unit_cost("Binding screen")
    assert df.attrs["overall_yield"] < 1
    assert df.attrs["cost_per_delivered"] == pytest.approx(df.attrs["cost_per_ordered"] / df.attrs["overall_yield"])
    assert df.attrs["cost_per_delivered"] > df["total"].sum() * 0.99


def test_cost_components_add_up():
    s = product_summary()
    assert (s[["materials", "instrument", "labour"]].sum(axis=1) - s["cost_per_delivered"]).abs().max() < 1e-9


def test_price_floor_gives_target_margin():
    floor = price_floor("Binding screen", 0.5)
    cost = product_unit_cost("Binding screen").attrs["cost_per_delivered"]
    assert (floor - cost) / floor == pytest.approx(0.5)


def test_customer_margin_reconciles_to_orders():
    orders = pd.read_csv("data/orders.csv")
    g = customer_margin(orders)
    assert g["revenue"].sum() > 0
    assert (g["gross_margin"] == g["revenue"] - g["cogs"]).all()


def test_forecast_never_delivers_more_than_capacity():
    df = run_forecast()
    assert (df["delivered"] <= df["capacity"] + 1e-9).all()


def test_cash_reconciles():
    a = ForecastAssumptions()
    df = run_forecast(a)
    assert df["cash"].iloc[-1] == pytest.approx(a.starting_cash + df["cash_flow"].sum())


def test_runway_is_infinite_when_cash_flow_positive():
    df = run_forecast()
    if df["cash_flow"].tail(3).mean() > 0:
        assert math.isinf(runway_months(df))


def test_lease_and_buy_cost_the_same_at_breakeven_rate():
    rate = breakeven_discount_rate()
    res = compare(LeaseBuyInputs(annual_discount_rate=rate))
    assert res["pv_buy"] == pytest.approx(res["pv_lease"], rel=1e-6)
