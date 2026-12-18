"""Generate a synthetic order book: 8 fictional customers, 3 products, 12 months.

Run: python data/make_orders.py  -> writes data/orders.csv
Customer names are invented. A fixed random seed makes the file reproducible.
"""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
CUSTOMERS = {  # name: (segment, negotiated discount)
    "Pharma A": ("Pharma", 0.10), "Pharma B": ("Pharma", 0.15),
    "AI Lab A": ("AI lab", 0.25), "AI Lab B": ("AI lab", 0.35),
    "Techbio A": ("Techbio", 0.05), "Techbio B": ("Techbio", 0.20),
    "Academic A": ("Academic", 0.40), "Academic B": ("Academic", 0.30),
}
PRODUCTS = ["Expression check", "Binding screen", "Developability panel"]

rows = []
for month in range(1, 13):
    for customer, (segment, discount) in CUSTOMERS.items():
        for product in PRODUCTS:
            if rng.random() < 0.5:
                continue
            rows.append({"month": month, "customer": customer, "segment": segment,
                         "product": product, "discount": discount,
                         "proteins_delivered": int(rng.integers(20, 400))})

out = Path(__file__).with_name("orders.csv")
pd.DataFrame(rows).to_csv(out, index=False)
print(f"wrote {len(rows)} order lines to {out}")
