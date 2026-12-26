
from pathlib import Path
import pandas as pd
import json

# --------------------------------------------------
# 1. Set project paths
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_DIR / "data" / "raw"
CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"

CLEAN_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. Load raw data
# --------------------------------------------------

orders = pd.read_csv(RAW_DIR / "orders.csv")

print("RAW DATA LOADED")
print("Rows:", len(orders))
print("Columns:", orders.columns.tolist())


# --------------------------------------------------
# 3. Create data quality log
# --------------------------------------------------

quality_log = []

quality_log.append({
    "step": "Raw data loaded",
    "rows": len(orders)
})


# --------------------------------------------------
# 4. Identify UTC timestamps
# --------------------------------------------------

orders["was_utc"] = (
    orders["created_at"].astype(str).str.endswith("Z")
)

utc_count = int(orders["was_utc"].sum())

print("\nUTC timestamp rows:", utc_count)


# --------------------------------------------------
# 5. Convert all timestamps into IST
# --------------------------------------------------

orders["created_at_ist"] = pd.NaT

# Legacy POS timestamps are in UTC
legacy_mask = orders["source_system"] == "legacy_pos"

orders.loc[legacy_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[legacy_mask, "created_at"],
        utc=True
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# App timestamps are already in IST
app_mask = orders["source_system"] == "app"

orders.loc[app_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
)

print("\nTimestamp conversion completed.")
print(orders[["created_at", "source_system", "created_at_ist"]].head())


# --------------------------------------------------
# 6. Standardise city names
# --------------------------------------------------

orders["city"] = orders["city"].astype(str).str.strip().str.lower()

city_mapping = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",

    "mumbai": "Mumbai",
    "bombay": "Mumbai",

    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",

    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

orders["city"] = orders["city"].map(city_mapping)

print("\nStandardised city counts:")
print(orders["city"].value_counts(dropna=False))


# --------------------------------------------------
# 7. Remove duplicate order records
# --------------------------------------------------

duplicate_rows = int(orders.duplicated("order_id").sum())

# Prefer app records when duplicate records exist.
# This is a deterministic rule for choosing one record.
orders["source_priority"] = orders["source_system"].map({
    "app": 0,
    "legacy_pos": 1
})

orders = orders.sort_values(
    ["order_id", "source_priority"]
)

orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

orders = orders.drop(columns=["source_priority"])

print("\nDuplicate rows removed:", duplicate_rows)
print("Rows after deduplication:", len(orders))


# --------------------------------------------------
# 8. Separate delivered orders and refunds
# --------------------------------------------------

# Delivered orders only; remove test orders
clean_orders = orders[
    (orders["status"] == "DELIVERED") &
    (orders["is_test"] == False)
].copy()

# Keep refund rows separately
refunds = orders[
    (orders["status"] == "REFUNDED") &
    (orders["is_test"] == False)
].copy()

# Link each refund to its original order
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

print("\nDelivered non-test orders:", len(clean_orders))
print("Refund records:", len(refunds))


# --------------------------------------------------
# 9. Create hour and night/day columns
# --------------------------------------------------

clean_orders["hour"] = clean_orders["created_at_ist"].dt.hour

clean_orders["hour_band"] = clean_orders["hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)

refunds["hour"] = refunds["created_at_ist"].dt.hour

refunds["hour_band"] = refunds["hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)


# --------------------------------------------------
# 10. Create launch-period flag
# --------------------------------------------------

launch_date = pd.Timestamp("2026-09-28 00:00:00")

clean_orders["since_launch"] = (
    clean_orders["created_at_ist"] >= launch_date
)

refunds["since_launch"] = (
    refunds["created_at_ist"] >= launch_date
)


# --------------------------------------------------
# 11. Add data quality log
# --------------------------------------------------

quality_log.append({
    "step": "Duplicate rows removed",
    "rows": duplicate_rows
})

quality_log.append({
    "step": "Delivered non-test orders retained",
    "rows": len(clean_orders)
})

quality_log.append({
    "step": "Refund records retained separately",
    "rows": len(refunds)
})

quality_log.append({
    "step": "UTC timestamp rows identified",
    "rows": utc_count
})


# --------------------------------------------------
# 12. Save cleaned datasets
# --------------------------------------------------

clean_orders.to_csv(
    CLEAN_DIR / "clean_orders.csv",
    index=False
)

refunds.to_csv(
    CLEAN_DIR / "clean_refunds.csv",
    index=False
)

with open(CLEAN_DIR / "data_quality_log.json", "w") as file:
    json.dump(quality_log, file, indent=4)

print("\n===================================")
print("DATA CLEANING COMPLETED")
print("===================================")

print("Clean orders:", len(clean_orders))
print("Clean refunds:", len(refunds))
print("UTC rows identified:", utc_count)

print("\nFiles saved:")
print("1. clean_orders.csv")
print("2. clean_refunds.csv")
print("3. data_quality_log.json")

print("\nFinal city distribution:")
print(clean_orders["city"].value_counts())

print("\nNight and Day distribution:")
print(clean_orders["hour_band"].value_counts())
