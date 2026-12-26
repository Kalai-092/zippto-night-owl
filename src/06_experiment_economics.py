
import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats

# 1. Load the required datasets
base = Path("data")

orders = pd.read_csv(base / "cleaned" / "clean_orders.csv")
assignment = pd.read_csv(base / "raw" / "experiment_assignment.csv")

# 2. Keep only since-launch night orders
night_orders = orders[
    (orders["since_launch"] == True) &
    (orders["hour_band"] == "Night")
].copy()

# 3. Calculate variable contribution for each order
# Night rider cost = Rs. 58
# Packaging cost = Rs. 7

night_orders["net_revenue"] = (
    0.22 * (night_orders["gmv"] - night_orders["discount"])
    + night_orders["delivery_fee"]
)

night_orders["variable_cost"] = 58 + 7

night_orders["variable_contribution"] = (
    night_orders["net_revenue"] - night_orders["variable_cost"]
)

# 4. Summarise night-order economics for each customer
customer_results = night_orders.groupby("customer_id").agg(
    night_orders=("order_id", "nunique"),
    total_gmv=("gmv", "sum"),
    total_discount=("discount", "sum"),
    total_delivery_fee=("delivery_fee", "sum"),
    total_variable_contribution=("variable_contribution", "sum")
).reset_index()

# 5. Include every assigned customer, even those with zero night orders
customer_results = assignment.merge(
    customer_results,
    on="customer_id",
    how="left"
)

numeric_columns = [
    "night_orders",
    "total_gmv",
    "total_discount",
    "total_delivery_fee",
    "total_variable_contribution"
]

customer_results[numeric_columns] = (
    customer_results[numeric_columns].fillna(0)
)

# 6. Compare control and free-delivery groups
summary = customer_results.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    night_orders=("night_orders", "sum"),
    total_variable_contribution=("total_variable_contribution", "sum"),
    total_delivery_fee=("total_delivery_fee", "sum"),
    avg_orders_per_user=("night_orders", "mean"),
    avg_contribution_per_user=("total_variable_contribution", "mean")
)

summary["contribution_per_order"] = (
    summary["total_variable_contribution"] / summary["night_orders"]
)

print("\nEXPERIMENT UNIT ECONOMICS")
print("-------------------------")
print(summary.round(2).to_string())

# 7. Statistical test: contribution per assigned user
control = customer_results.loc[
    customer_results["experiment_group"] == "control",
    "total_variable_contribution"
]

treatment = customer_results.loc[
    customer_results["experiment_group"] == "free_delivery",
    "total_variable_contribution"
]

test = stats.ttest_ind(treatment, control, equal_var=False)

difference = treatment.mean() - control.mean()

# Welch confidence interval
se = np.sqrt(
    treatment.var(ddof=1) / len(treatment)
    + control.var(ddof=1) / len(control)
)

df_num = (
    treatment.var(ddof=1) / len(treatment)
    + control.var(ddof=1) / len(control)
) ** 2

df_den = (
    (treatment.var(ddof=1) / len(treatment)) ** 2 / (len(treatment) - 1)
    + (control.var(ddof=1) / len(control)) ** 2 / (len(control) - 1)
)

degrees_freedom = df_num / df_den
critical_value = stats.t.ppf(0.975, degrees_freedom)

ci_lower = difference - critical_value * se
ci_upper = difference + critical_value * se

print("\nCONTRIBUTION PER ASSIGNED USER")
print("------------------------------")
print(f"Control:       Rs. {control.mean():.2f}")
print(f"Free delivery: Rs. {treatment.mean():.2f}")
print(f"Difference:    Rs. {difference:.2f}")
print(f"95% CI:        [{ci_lower:.2f}, {ci_upper:.2f}]")
print(f"Welch t-test p-value: {test.pvalue:.8f}")

# 8. Save customer-level results and summary
customer_results.to_csv(
    base / "cleaned" / "experiment_customer_economics.csv",
    index=False
)

summary.to_csv(
    "reports/experiment_unit_economics.csv"
)

print("\nFiles saved successfully.")
