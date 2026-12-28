import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)

branches = {
    "Branch A": {"price": 13500, "base": 1250, "breakage": 0.008, "credit": 0.10, "trend": 0.4},
    "Branch B": {"price": 13500, "base": 1100, "breakage": 0.012, "credit": 0.28, "trend": 0.1},
    "Branch C": {"price": 13000, "base": 1050, "breakage": 0.028, "credit": 0.15, "trend": 0.0},
    "Branch D": {"price": 13000, "base": 1150, "breakage": 0.014, "credit": 0.18, "trend": -2.2},
}

dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=90, freq="D")
rows = []

for branch, cfg in branches.items():
    opening = int(rng.integers(180, 320))

    for i, date in enumerate(dates):
        weekend_factor = 1.08 if date.dayofweek >= 5 else 1.0
        expected = (cfg["base"] + cfg["trend"] * i) * weekend_factor
        sold = int(max(750, rng.normal(expected, 55)))
        broken = int(max(2, rng.normal(sold * cfg["breakage"], 3)))

        target_closing = int(rng.integers(160, 340))
        received = max(0, sold + broken + target_closing - opening)
        closing = opening + received - sold - broken

        revenue = sold * cfg["price"]
        credit = int(revenue * rng.normal(cfg["credit"], 0.025))
        mobile = int((revenue - credit) * rng.normal(0.35, 0.05))
        cash = revenue - credit - mobile

        # Plant 2 money mismatches for CEO alerts
        if branch == "Branch C" and i == 84:
            cash -= 185000
        if branch == "Branch D" and i == 87:
            cash -= 120000

        rows.append({
            "Date": date.date(),
            "Branch": branch,
            "Price": cfg["price"],
            "Opening": opening,
            "Received": received,
            "Sold": sold,
            "Broken": broken,
            "Closing": closing,
            "Cash": cash,
            "MobileMoney": mobile,
            "Credit": credit,
        })
        opening = closing

df = pd.DataFrame(rows)
Path("data").mkdir(exist_ok=True)
df.to_csv("data/demo_sales.csv", index=False)

print(df.tail(8).to_string(index=False))
print("\nRows:", len(df))
print(df.groupby("Branch")[["Sold", "Broken"]].mean().round(1))