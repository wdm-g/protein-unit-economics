"""Build the charts used in the README. Run: python make_figures.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pue.forecast import run_scenarios
from pue.unit_cost import product_summary

out = Path("docs")
out.mkdir(exist_ok=True)

# 1. What a protein costs, by component.
s = product_summary()
ax = s[["materials", "instrument", "labour"]].plot.barh(stacked=True, figsize=(8, 3.2), color=["#1c3b66", "#6c8ebf", "#b9c9e0"])
for i, (cost, price) in enumerate(zip(s["cost_per_delivered"], s["list_price"])):
    ax.plot(price, i, "k|", markersize=18)
    ax.text(cost + 4, i, f"CHF {cost:.0f} vs price {price:.0f}", va="center", fontsize=8)
ax.set_xlabel("CHF per delivered protein (yield loss included)")
ax.set_title("Cost per delivered protein, by component (| = list price)")
plt.tight_layout(); plt.savefig(out / "unit_cost.png", dpi=150); plt.close()

# 2. Cash by scenario.
r = run_scenarios()
fig, ax = plt.subplots(figsize=(8, 3.2))
for name, color in zip(["low", "base", "high"], ["#b94a48", "#1c3b66", "#468847"]):
    ax.plot(r[name].index, r[name]["cash"] / 1e6, label=name, color=color)
ax.set_xlabel("Month"); ax.set_ylabel("Cash (CHF M)"); ax.set_title("Cash by scenario")
ax.legend(); plt.tight_layout(); plt.savefig(out / "cash_scenarios.png", dpi=150); plt.close()

# 3. Demand vs capacity (base case).
b = r["base"]
fig, ax = plt.subplots(figsize=(8, 3.2))
ax.plot(b.index, b["demand"], label="demand", color="#1c3b66")
ax.step(b.index, b["capacity"], where="post", label="capacity (processed)", color="#b94a48")
ax.plot(b.index, b["delivered"], "--", label="delivered (after yield)", color="#6c8ebf")
ax.set_xlabel("Month"); ax.set_ylabel("Proteins per month"); ax.set_title("Base case: demand, lab capacity and deliveries")
ax.legend(); plt.tight_layout(); plt.savefig(out / "capacity.png", dpi=150); plt.close()
# 4. Cost per delivered protein vs utilisation (base case).
fig, ax = plt.subplots(figsize=(8, 3.2))
ax.plot(b.index, b["cost_per_delivered"], color="#1c3b66", label="COGS per delivered protein (CHF)")
ax.set_xlabel("Month"); ax.set_ylabel("CHF")
ax2 = ax.twinx()
ax2.bar(b.index, b["utilisation"] * 100, color="#b9c9e0", alpha=0.5, label="utilisation (%)")
ax2.set_ylabel("Utilisation %"); ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False)
ax.set_title("A new lab line lowers utilisation and raises the cost per protein")
fig.legend(loc="lower left", bbox_to_anchor=(0.08, 0.15), fontsize=8); plt.tight_layout(); plt.savefig(out / "cost_vs_utilisation.png", dpi=150); plt.close()
print("figures written to docs/")
