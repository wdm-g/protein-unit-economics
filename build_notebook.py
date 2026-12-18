"""Builds notebooks/walkthrough.ipynb from the cells below, then runs it."""
import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
 md("# What does a protein cost to make?\n\nA walkthrough of the model, on **synthetic data**. "
    "Questions it answers:\n1. What does one delivered protein cost, including yield loss?\n"
    "2. Which products and customers make or lose money?\n3. What is the price floor?\n"
    "4. How do lab capacity and demand drive revenue, margin, cash and runway?\n5. Should we lease or buy the next lab line?"),
 code("import sys; sys.path.insert(0, '..')\nimport pandas as pd\npd.set_option('display.float_format', '{:,.2f}'.format)\n"
      "from pue.unit_cost import product_unit_cost, product_summary, customer_margin, price_floor\n"
      "from pue.forecast import run_scenarios, scenario_summary\nfrom pue.lease_vs_buy import compare, breakeven_discount_rate"),
 md("## 1. Cost of one protein, step by step\n`proteins_entering` shows the yield effect: of 1 protein ordered, only 0.97 reach expression. "
    "The cost of the proteins that fail is carried by the ones delivered."),
 code("df = product_unit_cost('Binding screen')\ndf[['stage','materials','instrument','labour','success_rate','proteins_entering','cost_per_ordered']]"),
 code("print(f\"Overall yield: {df.attrs['overall_yield']:.1%}\")\n"
      "print(f\"Cost per protein ordered:   CHF {df.attrs['cost_per_ordered']:.2f}\")\n"
      "print(f\"Cost per protein delivered: CHF {df.attrs['cost_per_delivered']:.2f}\")"),
 md("## 2. Margin by product"),
 code("product_summary()"),
 md("### What if the lab runs less full?\nInstrument cost per protein rises when utilisation falls."),
 code("pd.DataFrame({u: product_summary(u)['cost_per_delivered'] for u in [0.4, 0.6, 0.75, 0.9]}).add_prefix('utilisation ')"),
 md("## 3. Margin by customer\nDiscounts negotiated by each customer decide who is profitable."),
 code("orders = pd.read_csv('../data/orders.csv')\ncustomer_margin(orders)"),
 md("## 4. Price floor\nLowest price that still earns a target gross margin."),
 code("pd.DataFrame({m: {p: price_floor(p, m) for p in ['Expression check','Binding screen','Developability panel']} for m in [0.3, 0.5]}).add_prefix('floor at margin ')"),
 md("## 5. 36-month forecast: capacity -> revenue -> cash -> runway"),
 code("results = run_scenarios()\nscenario_summary(results)"),
 code("results['base'][['lines','demand','capacity','processed','delivered','utilisation','lab_fte','other_fte','revenue','cost_per_delivered','gross_margin_pct','opex','ebitda','cash']].iloc[::3]"),
 md("Capacity counts proteins **processed**: failed proteins use the lab too. Lab staff are derived from volume and costed once, in COGS. "
    "When a new line comes online, utilisation drops and the cost per delivered protein jumps."),
 md("## 6. Lease or buy the next lab line?"),
 code("res = compare()\nres"),
 code("print(f\"Leasing and buying cost the same at a discount rate of {breakeven_discount_rate():.1%}. \"\n"
      "      \"Above it (a startup's usual cost of capital), leasing is cheaper and protects runway.\")"),
]
nb = nbf.v4.new_notebook(); nb["cells"] = cells
nbf.write(nb, "notebooks/walkthrough.ipynb")
