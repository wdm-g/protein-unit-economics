"""Consistency checks between the unit cost model and the forecast."""
import pytest

from pue.assumptions import LABOUR_COST_PER_HOUR, ForecastAssumptions
from pue.forecast import blended_yield, run_forecast


def test_lab_labour_is_counted_once():
    """Lab staff are costed through lab FTE in COGS, not also through a per-protein labour cost."""
    df = run_forecast()
    assert "lab_fte" in df and "other_fte" in df
    assert (df["fte"] - df["lab_fte"] - df["other_fte"]).abs().max() < 1e-9
    a = ForecastAssumptions()
    lab_cost = df["lab_fte"] * a.cost_per_fte_month
    assert (df["cogs_lab_staff"] - lab_cost).abs().max() < 1e-6
    assert (df["opex_staff"] - df["other_fte"] * a.cost_per_fte_month).abs().max() < 1e-6


def test_fte_cost_matches_hourly_rate_of_unit_cost_model():
    a = ForecastAssumptions()
    assert a.cost_per_fte_month / a.productive_hours_per_lab_fte == pytest.approx(LABOUR_COST_PER_HOUR, rel=0.02)


def test_capacity_counts_proteins_processed_not_delivered():
    df = run_forecast()
    assert (df["processed"] <= df["capacity"] + 1e-9).all()
    assert (df["delivered"] - df["processed"] * blended_yield()).abs().max() < 1e-6
    assert (df["delivered"] < df["processed"]).all()


def test_leased_lines_carry_no_separate_maintenance():
    owned = run_forecast(ForecastAssumptions(lease_lines=False))
    leased = run_forecast(ForecastAssumptions(lease_lines=True))
    a = ForecastAssumptions()
    last = owned.index[-1]
    extra_lines = len(a.new_line_months)
    assert owned.loc[last, "maintenance"] == pytest.approx((1 + extra_lines) * a.maintenance_per_line)
    assert leased.loc[last, "maintenance"] == pytest.approx(1 * a.maintenance_per_line)


def test_cost_per_delivered_protein_reported_each_month():
    df = run_forecast()
    assert (df["cost_per_delivered"] - df["cogs"] / df["delivered"]).abs().max() < 1e-9


def test_base_case_cash_floor_is_about_15m():
    df = run_forecast()
    assert 14e6 <= df["cash"].min() <= 16e6


def test_runway_is_zero_and_cash_out_month_flagged_when_cash_runs_out():
    from pue.forecast import cash_out_month, runway_months, run_scenarios
    low = run_scenarios()["low"]
    if low["cash"].iloc[-1] < 0:
        assert runway_months(low) == 0
        m = cash_out_month(low)
        assert low.loc[m, "cash"] < 0 and (m == 1 or low.loc[m - 1, "cash"] >= 0)
