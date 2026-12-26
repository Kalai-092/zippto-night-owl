
from pathlib import Path
import pandas as pd

# -----------------------------------------
# 1. Project paths
# -----------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]

CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------------------
# 2. Load cleaned orders
# -----------------------------------------

orders = pd.read_csv(
    CLEAN_DIR / "clean_orders.csv",
    parse_dates=["created_at_ist"]
)

print("EDA STARTED")
print("=" * 50)

# -----------------------------------------
# 3. Basic dataset information
# -----------------------------------------

print("\n1. DATASET OVERVIEW")

print("Total orders:", len(orders))

print("Start date:", orders["created_at_ist"].min())

print("End date:", orders["created_at_ist"].max())

print("\nMissing values:")
print(orders.isnull().sum())

# -----------------------------------------
# 4. Analyse orders since launch
# -----------------------------------------

launch_date = pd.Timestamp("2026-09-28 00:00:00")

launch_orders = orders[
    orders["created_at_ist"] >= launch_date
].copy()

print("\n2. SINCE LAUNCH ANALYSIS")

print("Orders since launch:", len(launch_orders))

# -----------------------------------------
# 5. City-wise order analysis
# -----------------------------------------

print("\n3. CITY-WISE ORDERS")

city_orders = (
    launch_orders.groupby("city")
    .agg(
        total_orders=("order_id", "nunique"),
        total_gmv=("gmv", "sum"),
        total_discount=("discount", "sum")
    )
    .reset_index()
)

city_orders["net_order_value"] = (
    city_orders["total_gmv"] -
    city_orders["total_discount"]
)

city_orders = city_orders.sort_values(
    "total_orders",
    ascending=False
)

print(city_orders)

city_orders.to_csv(
    REPORT_DIR / "city_wise_eda.csv",
    index=False
)

# -----------------------------------------
# 6. Night vs Day analysis
# -----------------------------------------

print("\n4. NIGHT VS DAY")

hour_analysis = (
    launch_orders.groupby("hour_band")
    .agg(
        total_orders=("order_id", "nunique"),
        total_gmv=("gmv", "sum"),
        total_discount=("discount", "sum"),
        average_gmv=("gmv", "mean")
    )
    .reset_index()
)

hour_analysis["net_order_value"] = (
    hour_analysis["total_gmv"] -
    hour_analysis["total_discount"]
)

print(hour_analysis)

hour_analysis.to_csv(
    REPORT_DIR / "night_day_eda.csv",
    index=False
)

# -----------------------------------------
# 7. Hour-wise order analysis
# -----------------------------------------

print("\n5. HOUR-WISE ORDER DISTRIBUTION")

hourly_orders = (
    launch_orders.groupby("hour")
    .agg(
        total_orders=("order_id", "nunique")
    )
    .reset_index()
    .sort_values("hour")
)

print(hourly_orders)

hourly_orders.to_csv(
    REPORT_DIR / "hourly_orders.csv",
    index=False
)

# -----------------------------------------
# 8. Weekly order trend
# -----------------------------------------

print("\n6. WEEKLY ORDER TREND")

launch_orders["week"] = (
    launch_orders["created_at_ist"]
    .dt.to_period("W")
    .astype(str)
)

weekly_orders = (
    launch_orders.groupby(["week", "hour_band"])
    .agg(
        total_orders=("order_id", "nunique"),
        total_gmv=("gmv", "sum")
    )
    .reset_index()
)

print(weekly_orders.head(15))

weekly_orders.to_csv(
    REPORT_DIR / "weekly_order_trend.csv",
    index=False
)

# -----------------------------------------
# 9. Night order percentage
# -----------------------------------------

night_count = (
    launch_orders["hour_band"] == "Night"
).sum()

total_count = len(launch_orders)

night_percentage = (
    night_count / total_count * 100
    if total_count else 0
)

print("\n7. NIGHT ORDER SHARE")

print("Night orders:", night_count)

print("Total orders:", total_count)

print("Night order percentage:", round(night_percentage, 2), "%")

# -----------------------------------------
# 10. Save final summary
# -----------------------------------------

print("\nEDA COMPLETED")
print("=" * 50)

print("Reports saved inside the reports folder.")
