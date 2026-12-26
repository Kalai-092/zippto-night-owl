
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]

orders = pd.read_csv(
    BASE / "data/cleaned/clean_orders.csv"
)

rider_cost = pd.read_csv(
    BASE / "data/raw/cost_rider_by_hour.csv"
)

# Keep the challenge's since-launch period
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

orders = orders[
    orders["created_at_ist"] >= "2026-09-28"
].copy()

orders["order_date"] = (
    orders["created_at_ist"].dt.strftime("%Y-%m-%d")
)

orders["hour"] = orders["created_at_ist"].dt.hour

orders = orders.merge(
    rider_cost,
    on="hour",
    how="left"
)

orders["net_gmv"] = orders["gmv"] - orders["discount"]

orders["net_revenue"] = (
    0.22 * orders["net_gmv"] + orders["delivery_fee"]
)

orders["variable_cost"] = (
    orders["rider_cost_per_order"] + 7.0
)

orders["variable_contribution"] = (
    orders["net_revenue"] - orders["variable_cost"]
)

orders["on_time_count"] = (
    orders["delivered_minutes"]
    <= orders["promised_minutes"]
).astype(int)

output_folder = BASE / "data/public_dashboard"
output_folder.mkdir(parents=True, exist_ok=True)

metrics = {
    "order_count": ("order_id", "count"),
    "net_gmv": ("net_gmv", "sum"),
    "gmv_sum": ("gmv", "sum"),
    "on_time_count": ("on_time_count", "sum"),
    "variable_contribution": ("variable_contribution", "sum")
}

# Dataset 1: Date + City + Night/Day
city_band = (
    orders.groupby(
        ["order_date", "city", "hour_band"],
        as_index=False
    )
    .agg(**metrics)
)

city_band.to_csv(
    output_folder / "daily_city_band_aggregates.csv",
    index=False
)

# Dataset 2: Date + Hour across all cities
daily_hour = (
    orders.groupby(
        ["order_date", "hour", "hour_band"],
        as_index=False
    )
    .agg(**metrics)
)

daily_hour.to_csv(
    output_folder / "daily_hour_aggregates.csv",
    index=False
)

print("\nPUBLIC DATASETS CREATED")
print("------------------------------")

for name, data in [
    ("City-band", city_band),
    ("Daily-hour", daily_hour)
]:
    print(f"\n{name}")
    print("Rows:", len(data))
    print("Minimum group size:", data["order_count"].min())
    print("Groups below 10:", (data["order_count"] < 10).sum())
    print("Total orders:", data["order_count"].sum())

print("\nVALIDATION")
print("------------------------------")
print("Original since-launch orders:", len(orders))
print("City-band total matches:",
      city_band["order_count"].sum() == len(orders))
print("Daily-hour total matches:",
      daily_hour["order_count"].sum() == len(orders))
print("Net GMV matches:",
      round(city_band["net_gmv"].sum(), 2)
      == round(orders["net_gmv"].sum(), 2))
