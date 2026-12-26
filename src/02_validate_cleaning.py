
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"

orders = pd.read_csv(CLEAN_DIR / "clean_orders.csv")
refunds = pd.read_csv(CLEAN_DIR / "clean_refunds.csv")

print("DATA VALIDATION")
print("-----------------------------")

# 1. Check duplicate order IDs
print("Duplicate order IDs:", orders["order_id"].duplicated().sum())

# 2. Check order status
print("Delivered orders only:", orders["status"].eq("DELIVERED").all())

# 3. Check test orders
print("Test orders remaining:", orders["is_test"].sum())

# 4. Check city names
print("Unique cities:", sorted(orders["city"].dropna().unique()))

# 5. Check missing timestamps
print("Missing IST timestamps:", orders["created_at_ist"].isna().sum())

# 6. Check night/day classification
print("\nNight and Day counts:")
print(orders["hour_band"].value_counts())

# 7. Check duplicate refunds
print("\nDuplicate refund IDs:", refunds["order_id"].duplicated().sum())

# 8. Check refund links
delivered_ids = set(orders["order_id"])

refund_base_ids = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

print(
    "Unmatched refund records:",
    (~refund_base_ids.isin(delivered_ids)).sum()
)

print("\nVALIDATION COMPLETED")
