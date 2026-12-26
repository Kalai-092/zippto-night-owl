
from pathlib import Path
import pandas as pd
import json

# --------------------------------------------------
# 1. Project paths
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_DIR / "data" / "raw"
CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. Load cleaned data and cost files
# --------------------------------------------------

orders = pd.read_csv(CLEAN_DIR / "clean_orders.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")
rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

with open(RAW_DIR / "cost_sheet.json") as file:
    costs = json.load(file)

# Use since-launch orders only
orders = orders[orders["since_launch"] == True].copy()

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)


# --------------------------------------------------
# 3. Merge rider cost by hour
# --------------------------------------------------

orders = orders.merge(
    rider_cost,
    on="hour",
    how="left",
    validate="many_to_one"
)

# Check missing rider costs
print("Missing rider costs:", orders["rider_cost_per_order"].isna().sum())


# --------------------------------------------------
# 4. Calculate revenue and variable costs
# --------------------------------------------------

gross_margin = costs["gross_margin_on_goods"]
packaging_cost = costs["packaging_cost_per_order"]

orders["net_revenue"] = (
    (orders["gmv"] - orders["discount"]) * gross_margin
    + orders["delivery_fee"]
)

orders["variable_cost"] = (
    orders["rider_cost_per_order"] + packaging_cost
)

orders["variable_contribution"] = (
    orders["net_revenue"] - orders["variable_cost"]
)


# --------------------------------------------------
# 5. Calculate the number of calendar nights
# --------------------------------------------------

launch_date = pd.Timestamp("2026-09-28")
last_date = orders["created_at_ist"].max().normalize()

all_nights = pd.date_range(
    start=launch_date,
    end=last_date,
    freq="D"
)

number_of_nights = len(all_nights)

night_store_cost = costs[
    "night_store_cost_per_store_per_night_inr"
]

print("\nNumber of calendar nights:", number_of_nights)


# --------------------------------------------------
# 6. Calculate night store costs by city
# --------------------------------------------------

stores["city"] = stores["city"].str.strip()

night_stores = stores[
    stores["night_enabled"] == True
].copy()

store_count_by_city = (
    night_stores.groupby("city")["store_id"]
    .nunique()
)

night_cost_by_city = (
    store_count_by_city * number_of_nights * night_store_cost
)

total_night_store_cost = night_cost_by_city.sum()

print("\nNight-enabled stores by city:")
print(store_count_by_city)

print("\nNight store cost by city:")
print(night_cost_by_city)

print("\nTotal night store cost:", total_night_store_cost)


# --------------------------------------------------
# 7. Calculate night and day contribution margin
# --------------------------------------------------

night_orders = orders[
    orders["hour_band"] == "Night"
].copy()

day_orders = orders[
    orders["hour_band"] == "Day"
].copy()

night_variable_total = night_orders["variable_contribution"].sum()

day_variable_total = day_orders["variable_contribution"].sum()

night_total_cm = (
    night_variable_total - total_night_store_cost
)

day_total_cm = day_variable_total

night_cm_per_order = (
    night_total_cm / len(night_orders)
)

day_cm_per_order = (
    day_total_cm / len(day_orders)
)

summary = pd.DataFrame({
    "hour_band": ["Night", "Day"],
    "total_orders": [
        len(night_orders),
        len(day_orders)
    ],
    "net_revenue": [
        night_orders["net_revenue"].sum(),
        day_orders["net_revenue"].sum()
    ],
    "variable_contribution": [
        night_variable_total,
        day_variable_total
    ],
    "store_cost": [
        total_night_store_cost,
        0
    ],
    "total_contribution_margin": [
        night_total_cm,
        day_total_cm
    ],
    "cm_per_order": [
        night_cm_per_order,
        day_cm_per_order
    ]
})

print("\nNIGHT VS DAY CONTRIBUTION MARGIN")
print(summary.to_string(index=False))


# --------------------------------------------------
# 8. City-wise night contribution margin
# --------------------------------------------------

city_night = (
    night_orders.groupby("city")
    .agg(
        total_orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
)

city_night["store_cost"] = (
    night_cost_by_city.reindex(
        city_night.index,
        fill_value=0
    )
)

city_night["total_contribution_margin"] = (
    city_night["variable_contribution"]
    - city_night["store_cost"]
)

city_night["cm_per_order"] = (
    city_night["total_contribution_margin"]
    / city_night["total_orders"]
)

city_night = city_night.sort_values("cm_per_order")

print("\nCITY-WISE NIGHT CONTRIBUTION MARGIN")
print(city_night.to_string())


# --------------------------------------------------
# 9. Store-night coverage and zero-order nights
# --------------------------------------------------

# Every night-enabled store must have one cost record
# for every calendar night, including zero-order nights.

store_nights = (
    night_stores[["store_id", "city"]]
    .assign(key=1)
    .merge(
        pd.DataFrame({"night_date": all_nights, "key": 1}),
        on="key"
    )
    .drop(columns="key")
)

night_orders["night_date"] = (
    night_orders["created_at_ist"].dt.normalize()
)

store_night_orders = (
    night_orders.groupby(
        ["store_id", "night_date"]
    )
    .size()
    .rename("order_count")
    .reset_index()
)

store_nights = store_nights.merge(
    store_night_orders,
    on=["store_id", "night_date"],
    how="left"
)

store_nights["order_count"] = (
    store_nights["order_count"].fillna(0).astype(int)
)

zero_order_store_nights = (
    store_nights["order_count"] == 0
).sum()

print("\nSTORE-NIGHT VALIDATION")
print("Expected store-nights:", len(store_nights))
print("Zero-order store-nights:", zero_order_store_nights)
print(
    "Total allocated store cost:",
    len(store_nights) * night_store_cost
)


# --------------------------------------------------
# 10. Save financial reports
# --------------------------------------------------

summary.to_csv(
    REPORT_DIR / "night_day_unit_economics.csv",
    index=False
)

city_night.to_csv(
    REPORT_DIR / "city_night_unit_economics.csv"
)

store_nights.to_csv(
    REPORT_DIR / "store_night_coverage.csv",
    index=False
)

print("\n===================================")
print("UNIT ECONOMICS ANALYSIS COMPLETED")
print("===================================")
print("Reports saved in reports folder.")
