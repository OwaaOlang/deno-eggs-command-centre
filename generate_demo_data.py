import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
EGGS_PER_TRAY = 30

branches = {
    "Branch A": {"price": 13500, "base": 1250, "breakage": 0.0008, "credit": 0.10, "trend": 0.4},
    "Branch B": {"price": 13500, "base": 1100, "breakage": 0.0012, "credit": 0.28, "trend": 0.1},
    "Branch C": {"price": 13000, "base": 1050, "breakage": 0.0028, "credit": 0.15, "trend": 0.0},
    "Branch D": {"price": 13000, "base": 1150, "breakage": 0.0014, "credit": 0.18, "trend": -2.2},
}

dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=90, freq="D")
rows = []

for branch, cfg in branches.items():
    opening_eggs = int(rng.integers(180, 320)) * EGGS_PER_TRAY

    for i, date in enumerate(dates):
        weekend_factor = 1.08 if date.dayofweek >= 5 else 1.0
        expected = (cfg["base"] + cfg["trend"] * i) * weekend_factor
        sold = int(max(750, rng.normal(expected, 55)))

        broken_eggs = int(max(3, rng.normal(sold * EGGS_PER_TRAY * cfg["breakage"], 8)))
        target_closing_eggs = int(rng.integers(160, 340)) * EGGS_PER_TRAY

        received = int(np.ceil(
            (sold * EGGS_PER_TRAY + broken_eggs + target_closing_eggs - opening_eggs)
            / EGGS_PER_TRAY
        ))
        received = max(0, received)

        closing_eggs_total = (
            opening_eggs + received * EGGS_PER_TRAY
            - sold * EGGS_PER_TRAY - broken_eggs
        )

        revenue = sold * cfg["price"]
        credit = int(revenue * rng.normal(cfg["credit"], 0.025))
        mobile = int((revenue - credit) * rng.normal(0.35, 0.05))
        cash = revenue - credit - mobile

        if branch == "Branch C" and i == 84:
            cash -= 185000
        if branch == "Branch D" and i == 87:
            cash -= 120000

        rows.append({
            "Date": date.date(),
            "Branch": branch,
            "Price": cfg["price"],
            "Opening": opening_eggs // EGGS_PER_TRAY,
            "OpeningEggs": opening_eggs % EGGS_PER_TRAY,
            "Received": received,
            "Sold": sold,
            "BrokenEggs": broken_eggs,
            "Closing": closing_eggs_total // EGGS_PER_TRAY,
            "ClosingEggs": closing_eggs_total % EGGS_PER_TRAY,
            "Cash": cash,
            "MobileMoney": mobile,
            "Credit": credit,
        })
        opening_eggs = closing_eggs_total

df = pd.DataFrame(rows)
Path("data").mkdir(exist_ok=True)
df.to_csv("data/demo_sales.csv", index=False)

print(df.tail(4).to_string(index=False))
print("\nRows:", len(df))
print(df.groupby("Branch")[["Sold", "BrokenEggs"]].mean().round(1))