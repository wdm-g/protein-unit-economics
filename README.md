# What does a protein cost to make?

A small Python model of the unit economics of an automated protein lab: cost per delivered protein, gross margin by product and customer, price floors, a 36-month driver-based forecast from lab capacity to cash and runway, and a lease-or-buy decision for lab equipment.

**All data is synthetic.** Every price, cost, yield and customer is invented. No company's real figures are used.

![Cost per delivered protein](docs/unit_cost.png)

## Questions it answers

| Question | Where |
|---|---|
| What does one delivered protein cost, including the proteins lost along the way? | `pue/unit_cost.py` |
| Which products and which customers make or lose money? | `pue/unit_cost.py` (`product_summary`, `customer_margin`) |
| What is the lowest price that still earns a target margin? | `pue/unit_cost.py` (`price_floor`) |
| How do demand and lab capacity drive revenue, margin, cash and runway? | `pue/forecast.py` |
| Should the next lab line be leased or bought? | `pue/lease_vs_buy.py` |

## How the model works

**1. Unit cost with yield loss.** A protein goes through four steps: DNA synthesis, expression, purification, binding assay. Each step has a material cost, instrument time, hands-on time and a success rate. A protein that fails expression is lost, but the DNA already paid for is not. So:

```
cost per protein delivered = sum over steps of (proteins entering the step x cost of the step) / overall yield
```

Instrument cost per minute = (monthly depreciation + maintenance) / minutes the instrument actually runs. If the lab runs less full, each protein carries more instrument cost.

**2. Margin by product and customer.** Price minus cost per delivered protein, after each customer's negotiated discount (`data/orders.csv`).

**3. Forecast (36 months, bottom-up).**

```
demand (grows monthly) -> delivered = min(demand, capacity) -> revenue = delivered x price
COGS = delivered x variable cost + fixed lab cost per line + depreciation or lease
OPEX = headcount x cost per FTE + other costs
cash flow = EBITDA - capex - increase in receivables + increase in payables
runway = cash / average monthly burn
```

Capacity comes in steps: each new lab line adds capacity in a given month. Three scenarios (low, base, high) change demand growth and price.

![Demand vs capacity](docs/capacity.png)

**4. Lease or buy.** Present value of the cash paid under each option, at the company's cost of capital, plus the discount rate at which both cost the same.

## Results on the synthetic data

| Product | Overall yield | Cost per delivered protein (CHF) | List price (CHF) | Gross margin |
|---|---:|---:|---:|---:|
| Expression check | 82% | 93 | 180 | 48% |
| Binding screen | 76% | 138 | 290 | 52% |
| Developability panel | 76% | 177 | 420 | 58% |

- Materials (mostly DNA) are most of the cost; yield loss adds 22 to 32% on top of the cost per ordered protein, depending on the product.
- The most discounted customers (academic, one AI lab) earn 20 to 26% gross margin, against 46 to 53% for the best pharma and techbio accounts.
- In the base case, demand exceeds capacity in the last 4 months: a fifth lab line is needed before month 33.
- Leasing and buying a line cost the same at a 3.7% discount rate. Above it, which is where a startup's cost of capital sits, leasing is cheaper and keeps cash for runway.

![Cash by scenario](docs/cash_scenarios.png)

## Run it

```bash
pip install -r requirements.txt
python data/make_orders.py      # regenerate the synthetic order book
python make_figures.py          # rebuild the charts
pytest                          # 8 checks: yield maths, cash reconciliation, capacity limit, lease/buy breakeven
jupyter notebook notebooks/walkthrough.ipynb
```

All inputs are in `pue/assumptions.py`. Change a number there and every output updates.

## Limits

- Equal product mix in the forecast; a real model would use the order book mix.
- Working capital is a monthly approximation from DSO and DPO.
- No tax, FX or VAT.
- Instrument costs are carried per protein in the unit cost model, and per lab line in the forecast.

Built with Claude Code.
