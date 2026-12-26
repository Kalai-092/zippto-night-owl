
from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest
from statsmodels.stats.contingency_tables import Table2x2

# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_DIR / "data" / "raw"
CLEAN_DIR = PROJECT_DIR / "data" / "cleaned"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

orders = pd.read_csv(CLEAN_DIR / "clean_orders.csv")
refunds = pd.read_csv(CLEAN_DIR / "clean_refunds.csv")
raw_orders = pd.read_csv(RAW_DIR / "orders.csv")

assignments = pd.read_csv(
    RAW_DIR / "experiment_assignment.csv"
)

customers = pd.read_csv(
    RAW_DIR / "customers.csv"
)

rider_cost = pd.read_csv(
    RAW_DIR / "cost_rider_by_hour.csv"
)

print("BUSINESS QUESTIONS ANALYSIS STARTED")

# Use since-launch delivered orders
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

launch_orders = orders[
    orders["since_launch"] == True
].copy()


# --------------------------------------------------
# QUESTION 1: CLEAN DELIVERED ORDER COUNT
# --------------------------------------------------

print("\nQ1. CLEAN DELIVERED ORDERS")

print("All-period delivered orders:", len(orders))
print("Since-launch delivered orders:", len(launch_orders))


# --------------------------------------------------
# QUESTION 2: NET GMV BY CITY
# --------------------------------------------------

print("\nQ2. NET GMV BY CITY")

launch_orders["net_gmv"] = (
    launch_orders["gmv"] - launch_orders["discount"]
)

city_gmv = (
    launch_orders.groupby("city")
    .agg(
        total_orders=("order_id", "nunique"),
        gross_gmv=("gmv", "sum"),
        discounts=("discount", "sum"),
        net_gmv=("net_gmv", "sum")
    )
    .reset_index()
    .sort_values("net_gmv", ascending=False)
)

print(city_gmv.to_string(index=False))


# --------------------------------------------------
# QUESTION 3: NIGHT ORDER SHARE
# --------------------------------------------------

print("\nQ3. NIGHT ORDER SHARE")

night_orders = launch_orders[
    launch_orders["hour_band"] == "Night"
].copy()

day_orders = launch_orders[
    launch_orders["hour_band"] == "Day"
].copy()

night_share = (
    len(night_orders) / len(launch_orders) * 100
)

print("Night orders:", len(night_orders))
print("Total orders:", len(launch_orders))
print(f"Night share: {night_share:.2f}%")


# --------------------------------------------------
# QUESTION 4: NIGHT VS DAY AOV
# --------------------------------------------------

print("\nQ4. NIGHT VS DAY AOV")

print(
    "Night AOV:",
    round(night_orders["gmv"].mean(), 2)
)

print(
    "Day AOV:",
    round(day_orders["gmv"].mean(), 2)
)


# --------------------------------------------------
# QUESTION 5: ON-TIME DELIVERY
# --------------------------------------------------

print("\nQ5. ON-TIME DELIVERY")

launch_orders["is_on_time"] = (
    launch_orders["delivered_minutes"]
    <= launch_orders["promised_minutes"]
)

on_time = (
    launch_orders.groupby("hour_band")["is_on_time"]
    .agg(["sum", "count", "mean"])
)

on_time["on_time_percentage"] = (
    on_time["mean"] * 100
)

print(on_time.to_string())


# --------------------------------------------------
# QUESTION 6: NIGHT CONTRIBUTION MARGIN
# --------------------------------------------------

print("\nQ6. NIGHT CONTRIBUTION MARGIN")

unit_economics = pd.read_csv(
    REPORT_DIR / "night_day_unit_economics.csv"
)

print(unit_economics.to_string(index=False))


# --------------------------------------------------
# QUESTION 7: WORST CITY FOR NIGHT CM
# --------------------------------------------------

print("\nQ7. WORST CITY NIGHT CM")

city_cm = pd.read_csv(
    REPORT_DIR / "city_night_unit_economics.csv"
)

worst_city = city_cm.sort_values(
    "cm_per_order"
).iloc[0]

print("Worst city:", worst_city["city"])
print(
    "CM per order:",
    round(worst_city["cm_per_order"], 2)
)


# --------------------------------------------------
# QUESTION 8: NIGHT REPEAT CUSTOMER RATE
# --------------------------------------------------

print("\nQ8. NIGHT REPEAT RATE")

night_customer_orders = (
    night_orders.groupby("customer_id")["order_id"]
    .nunique()
)

total_night_customers = len(night_customer_orders)

repeat_night_customers = (
    night_customer_orders >= 2
).sum()

repeat_rate = (
    repeat_night_customers
    / total_night_customers * 100
)

print("Night customers:", total_night_customers)
print("Repeat night customers:", repeat_night_customers)
print(f"Night repeat rate: {repeat_rate:.2f}%")


# --------------------------------------------------
# QUESTION 9: NIGHT VS DAY REFUND RATE
# --------------------------------------------------

print("\nQ9. NIGHT VS DAY REFUND RATE")

# Match each refund to its original delivered order
refunds["original_order_id"] = (
    refunds["order_id"]
    .str.replace(r"-R$", "", regex=True)
)

refund_links = refunds.merge(
    orders[
        [
            "order_id",
            "hour_band",
            "since_launch",
            "created_at_ist"
        ]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_original")
)

# Attribute refunds to the original order's hour band
refund_links = refund_links[
    refund_links["since_launch_original"] == True
]

refunded_counts = (
    refund_links.groupby("hour_band_original")[
        "original_order_id"
    ].nunique()
)

delivered_counts = (
    launch_orders.groupby("hour_band")["order_id"]
    .nunique()
)

for band in ["Night", "Day"]:
    refunded = refunded_counts.get(band, 0)
    delivered = delivered_counts.get(band, 0)

    rate = refunded / delivered * 100

    print(
        f"{band}: {refunded} refunded orders / "
        f"{delivered} delivered orders = {rate:.2f}%"
    )


# --------------------------------------------------
# QUESTION 10: DUPLICATE RECORDS
# --------------------------------------------------

print("\nQ10. DUPLICATE RECORDS")

duplicate_count = raw_orders.duplicated(
    subset="order_id"
).sum()

print("Raw duplicate rows:", duplicate_count)


# --------------------------------------------------
# QUESTION 11: UTC TIMESTAMP RECORDS
# --------------------------------------------------

print("\nQ11. UTC TIMESTAMP RECORDS")

utc_count = (
    raw_orders["created_at"]
    .astype(str)
    .str.endswith("Z")
    .sum()
)

print("Raw UTC records:", utc_count)


# ==================================================
# QUESTION 12: FREE DELIVERY EXPERIMENT
# ==================================================

print("\nQ12. FREE DELIVERY EXPERIMENT")


# --------------------------------------------------
# 12A. Prepare all assigned customers
# --------------------------------------------------

experiment = assignments.merge(
    customers,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

# Include customers who placed zero night orders
user_orders = (
    night_orders.groupby("customer_id")
    .agg(
        night_orders=("order_id", "nunique"),
        night_aov=("gmv", "mean")
    )
    .reset_index()
)

experiment = experiment.merge(
    user_orders,
    on="customer_id",
    how="left"
)

experiment["night_orders"] = (
    experiment["night_orders"].fillna(0)
)

experiment["converted"] = (
    experiment["night_orders"] > 0
)

experiment["night_aov"] = (
    experiment["night_aov"].fillna(0)
)


# --------------------------------------------------
# 12B. Group-level performance
# --------------------------------------------------

group_results = (
    experiment.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        converted_users=("converted", "sum"),
        total_night_orders=("night_orders", "sum")
    )
)

group_results["orders_per_user"] = (
    group_results["total_night_orders"]
    / group_results["assigned_users"]
)

group_results["conversion_percentage"] = (
    group_results["converted_users"]
    / group_results["assigned_users"] * 100
)

print("\nEXPERIMENT GROUP RESULTS")
print(group_results.to_string())


# --------------------------------------------------
# 12C. Calculate percentage lift
# --------------------------------------------------

control_frequency = group_results.loc[
    "control", "orders_per_user"
]

treatment_frequency = group_results.loc[
    "free_delivery", "orders_per_user"
]

lift = (
    (treatment_frequency - control_frequency)
    / control_frequency * 100
)

print("\nControl orders per user:", round(control_frequency, 4))

print(
    "Free delivery orders per user:",
    round(treatment_frequency, 4)
)

print(f"Percentage lift: {lift:.2f}%")


# --------------------------------------------------
# 12D. Statistical significance: order frequency
# --------------------------------------------------

control_users = experiment[
    experiment["experiment_group"] == "control"
]["night_orders"].to_numpy()

treatment_users = experiment[
    experiment["experiment_group"] == "free_delivery"
]["night_orders"].to_numpy()

test = stats.ttest_ind(
    treatment_users,
    control_users,
    equal_var=False
)

# Welch confidence interval for the difference
difference = treatment_users.mean() - control_users.mean()

se_t = treatment_users.var(ddof=1) / len(treatment_users)
se_c = control_users.var(ddof=1) / len(control_users)

standard_error = np.sqrt(se_t + se_c)

degrees_freedom = (
    (se_t + se_c) ** 2
    / (
        se_t ** 2 / (len(treatment_users) - 1)
        + se_c ** 2 / (len(control_users) - 1)
    )
)

critical_value = stats.t.ppf(
    0.975,
    degrees_freedom
)

ci_lower = difference - critical_value * standard_error
ci_upper = difference + critical_value * standard_error

print("\nORDER FREQUENCY SIGNIFICANCE")
print("Difference in orders/user:", round(difference, 4))
print("95% CI:", round(ci_lower, 4), "to", round(ci_upper, 4))
print("P-value:", test.pvalue)


# --------------------------------------------------
# 12E. Statistical significance: conversion
# --------------------------------------------------

successes = [
    int(group_results.loc["free_delivery", "converted_users"]),
    int(group_results.loc["control", "converted_users"])
]

sample_sizes = [
    int(group_results.loc["free_delivery", "assigned_users"]),
    int(group_results.loc["control", "assigned_users"])
]

z_stat, conversion_p_value = proportions_ztest(
    successes,
    sample_sizes
)

print("\nCONVERSION SIGNIFICANCE")
print("Z-statistic:", round(z_stat, 4))
print("P-value:", conversion_p_value)


# --------------------------------------------------
# 12F. Randomisation balance check
# --------------------------------------------------

print("\nRANDOMISATION BALANCE")

city_table = pd.crosstab(
    experiment["experiment_group"],
    experiment["city"]
)

chi2, city_p_value, _, _ = stats.chi2_contingency(
    city_table
)

print("\nCity distribution:")
print(city_table)
print("City balance p-value:", city_p_value)

# Compare signup dates as a customer-tenure proxy
experiment["signup_date"] = pd.to_datetime(
    experiment["signup_date"]
)

signup_days = (
    pd.Timestamp("2026-09-28")
    - experiment["signup_date"]
).dt.days

control_tenure = signup_days[
    experiment["experiment_group"] == "control"
]

treatment_tenure = signup_days[
    experiment["experiment_group"] == "free_delivery"
]

tenure_test = stats.ttest_ind(
    treatment_tenure,
    control_tenure,
    equal_var=False
)

print("Signup tenure balance p-value:", tenure_test.pvalue)


# --------------------------------------------------
# 12G. AOV and weekly novelty trend
# --------------------------------------------------

night_orders["week"] = (
    night_orders["created_at_ist"]
    .dt.to_period("W-SUN")
    .astype(str)
)

weekly_orders = night_orders.merge(
    assignments,
    on="customer_id",
    how="inner"
)

weekly_orders = (
    weekly_orders.groupby(
        ["week", "experiment_group"]
    )
    .agg(
        night_orders=("order_id", "nunique"),
        night_aov=("gmv", "mean")
    )
    .reset_index()
)

weekly_user_counts = (
    experiment.groupby("experiment_group")["customer_id"]
    .nunique()
)

weekly_orders["assigned_users"] = (
    weekly_orders["experiment_group"]
    .map(weekly_user_counts)
)

weekly_orders["orders_per_user"] = (
    weekly_orders["night_orders"]
    / weekly_orders["assigned_users"]
)

print("\nWEEKLY EXPERIMENT TREND")
print(weekly_orders.to_string(index=False))


# --------------------------------------------------
# 13. SAVE REPORTS
# --------------------------------------------------

city_gmv.to_csv(
    REPORT_DIR / "q2_city_net_gmv.csv",
    index=False
)

group_results.to_csv(
    REPORT_DIR / "q12_experiment_summary.csv"
)

weekly_orders.to_csv(
    REPORT_DIR / "q12_weekly_experiment.csv",
    index=False
)

experiment.to_csv(
    REPORT_DIR / "q12_customer_level_results.csv",
    index=False
)

print("\n===================================")
print("BUSINESS QUESTIONS COMPLETED")
print("===================================")
print("Reports saved in reports folder.")
