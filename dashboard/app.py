
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# -------------------------------------------------
# 1. PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 Zippto Night Owl Analytics")
st.caption("Late-night orders: Growth, profitability and experiment analysis")

BASE = Path(__file__).resolve().parents[1]

# -------------------------------------------------
# 2. LOAD DATA
# -------------------------------------------------

@st.cache_data
def load_data():
    orders = pd.read_csv(BASE / "data/cleaned/clean_orders.csv")
    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
    orders["order_date"] = orders["created_at_ist"].dt.date

    city_economics = pd.read_csv(
        BASE / "reports/city_night_unit_economics.csv"
    )

    experiment = pd.read_csv(
        BASE / "reports/experiment_unit_economics.csv"
    )

    weekly = pd.read_csv(
        BASE / "reports/q12_weekly_experiment.csv"
    )

    rider_cost = pd.read_csv(
        BASE / "data/raw/cost_rider_by_hour.csv"
    )

    with open(BASE / "data/raw/cost_sheet.json") as f:
        cost_sheet = json.load(f)

    return orders, city_economics, experiment, weekly, rider_cost, cost_sheet


orders, city_economics, experiment, weekly, rider_cost, cost_sheet = load_data()

# -------------------------------------------------
# 3. SIDEBAR FILTERS
# -------------------------------------------------

st.sidebar.header("Dashboard Filters")

launch_date = pd.Timestamp("2026-09-28").date()

min_date = launch_date
max_date = orders["order_date"].max()

selected_dates = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

cities = ["All"] + sorted(orders["city"].dropna().unique().tolist())

selected_city = st.sidebar.selectbox(
    "Select city",
    cities
)

if len(selected_dates) == 2:
    start_date, end_date = selected_dates

    filtered = orders[
        (orders["order_date"] >= start_date) &
        (orders["order_date"] <= end_date)
    ].copy()
else:
    filtered = orders.copy()

if selected_city != "All":
    filtered = filtered[filtered["city"] == selected_city]

if filtered.empty:
    st.warning("No orders available for the selected filters.")
    st.stop()

# -------------------------------------------------
# 4. CALCULATE UNIT ECONOMICS
# -------------------------------------------------

filtered = filtered.merge(
    rider_cost,
    left_on="hour",
    right_on="hour",
    how="left"
)

gross_margin = cost_sheet["gross_margin_on_goods"]
packaging_cost = cost_sheet["packaging_cost_per_order"]

filtered["net_revenue"] = (
    gross_margin * (filtered["gmv"] - filtered["discount"])
    + filtered["delivery_fee"]
)

filtered["variable_cost"] = (
    filtered["rider_cost_per_order"] + packaging_cost
)

filtered["variable_contribution"] = (
    filtered["net_revenue"] - filtered["variable_cost"]
)

night = filtered[filtered["hour_band"] == "Night"].copy()
day = filtered[filtered["hour_band"] == "Day"].copy()

# Store cost for selected nights and cities.
number_of_nights = (
    end_date - start_date
).days + 1 if len(selected_dates) == 2 else 0

if selected_city == "All":
    night_store_count = 16
else:
    night_store_count = 4

night_store_cost = (
    number_of_nights
    * night_store_count
    * cost_sheet["night_store_cost_per_store_per_night_inr"]
)

night_variable_contribution = night["variable_contribution"].sum()
night_total_cm = night_variable_contribution - night_store_cost

# -------------------------------------------------
# 5. OVERVIEW KPIs
# -------------------------------------------------

total_orders = len(filtered)
net_gmv = (filtered["gmv"] - filtered["discount"]).sum()

night_share = (
    len(night) / total_orders * 100
    if total_orders else 0
)

night_cm_per_order = (
    night_total_cm / len(night)
    if len(night) else 0
)

avg_aov = filtered["gmv"].mean()

on_time = (
    filtered["delivered_minutes"] <= filtered["promised_minutes"]
).mean() * 100

st.subheader("Business Overview")

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("Net GMV", f"₹{net_gmv:,.0f}")
c3.metric("Night Order Share", f"{night_share:.2f}%")
c4.metric("Average Order Value", f"₹{avg_aov:,.2f}")
c5.metric("On-time Delivery", f"{on_time:.2f}%")

st.divider()

# -------------------------------------------------
# 6. NIGHT VS DAY ECONOMICS
# -------------------------------------------------

st.subheader("Night vs Day Performance")

comparison = pd.DataFrame({
    "Hour Band": ["Night", "Day"],
    "Orders": [len(night), len(day)],
    "Variable Contribution": [
        night_variable_contribution,
        day["variable_contribution"].sum()
    ],
    "Total Contribution Margin": [
        night_total_cm,
        day["variable_contribution"].sum()
    ]
})

col1, col2 = st.columns(2)

with col1:
    fig = px.bar(
        comparison,
        x="Hour Band",
        y="Orders",
        color="Hour Band",
        title="Order Volume: Night vs Day"
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = px.bar(
        comparison,
        x="Hour Band",
        y="Total Contribution Margin",
        color="Hour Band",
        title="Contribution Margin: Night vs Day"
    )
    st.plotly_chart(fig, use_container_width=True)

st.metric(
    "Night Contribution Margin per Order",
    f"₹{night_cm_per_order:,.2f}"
)

st.caption(
    "Night store costs are allocated across all night-enabled stores "
    "for every calendar night in the selected date range. "
    "Day store cost is treated as zero under the supplied cost model."
)

st.divider()

# -------------------------------------------------
# 7. CITY PROFITABILITY
# -------------------------------------------------


st.subheader("City-wise Night Profitability")

city_night = night.copy()

# Calculate number of calendar nights in selected date range
number_of_nights = (
    (end_date - start_date).days + 1
    if len(selected_dates) == 2 else 0
)

# Aggregate variable contribution by city
city_dynamic = city_night.groupby("city").agg(
    total_orders=("order_id", "nunique"),
    variable_contribution=("variable_contribution", "sum")
).reset_index()

# Count night-enabled stores in each city
stores = pd.read_csv(BASE / "data/raw/stores.csv")

stores["city"] = stores["city"].str.strip()

store_counts = (
    stores.groupby("city")["store_id"]
    .nunique()
    .reset_index(name="night_stores")
)

city_dynamic = city_dynamic.merge(
    store_counts,
    on="city",
    how="left"
)

# Allocate fixed night store cost
city_dynamic["store_cost"] = (
    city_dynamic["night_stores"]
    * number_of_nights
    * cost_sheet["night_store_cost_per_store_per_night_inr"]
)

city_dynamic["total_contribution_margin"] = (
    city_dynamic["variable_contribution"]
    - city_dynamic["store_cost"]
)

city_dynamic["cm_per_order"] = (
    city_dynamic["total_contribution_margin"]
    / city_dynamic["total_orders"]
)

if selected_city != "All":
    city_dynamic = city_dynamic[
        city_dynamic["city"] == selected_city
    ]

fig = px.bar(
    city_dynamic,
    x="city",
    y="cm_per_order",
    color="cm_per_order",
    title="Filtered Night Contribution Margin per Order",
    labels={
        "city": "City",
        "cm_per_order": "Contribution per Order (₹)"
    }
)

st.plotly_chart(fig, use_container_width=True)

st.dataframe(city_dynamic, use_container_width=True)


# -------------------------------------------------
# 8. HOURLY ORDER TREND
# -------------------------------------------------

st.subheader("Hourly Order Distribution")

hourly = (
    filtered.groupby("hour")
    .size()
    .reset_index(name="total_orders")
    .sort_values("hour")
)

fig = px.line(
    hourly,
    x="hour",
    y="total_orders",
    markers=True,
    title="Orders by Hour",
    labels={
        "hour": "Hour of Day",
        "total_orders": "Number of Orders"
    }
)

st.plotly_chart(fig, use_container_width=True)

st.divider()

# -------------------------------------------------
# 9. EXPERIMENT ANALYSIS
# -------------------------------------------------

st.subheader("Free Delivery Experiment")

st.caption(
    "42,000 assigned customers | Since-launch experiment period"
)

# Load experiment summary
st.dataframe(experiment, use_container_width=True)

control = experiment[
    experiment["experiment_group"] == "control"
].iloc[0]

treatment = experiment[
    experiment["experiment_group"] == "free_delivery"
].iloc[0]

# Calculate order frequency lift
order_lift = (
    treatment["avg_orders_per_user"] /
    control["avg_orders_per_user"] - 1
) * 100

# Calculate contribution difference
contribution_difference = (
    treatment["avg_contribution_per_user"] -
    control["avg_contribution_per_user"]
)

# KPI cards
e1, e2, e3, e4 = st.columns(4)

e1.metric(
    "Night Order Lift",
    f"{order_lift:.2f}%"
)

e2.metric(
    "Control Contribution/User",
    f"₹{control['avg_contribution_per_user']:.2f}"
)

e3.metric(
    "Treatment Contribution/User",
    f"₹{treatment['avg_contribution_per_user']:.2f}"
)

e4.metric(
    "Contribution Difference/User",
    f"₹{contribution_difference:.2f}"
)

st.markdown("### Statistical Significance")

stat_data = pd.DataFrame({
    "Metric": [
        "Night orders per assigned user",
        "Night conversion rate",
        "Variable contribution per assigned user"
    ],
    "Observed result": [
        "+14.85% relative lift",
        "+0.35 percentage points",
        "−₹12.48"
    ],
    "95% Confidence Interval": [
        "[+0.067, +0.126] orders/user (absolute difference)",
        "Not calculated",
        "[−₹14.16, −₹10.80]"
    ],
    "P-value": [
        "1.66e-10",
        "0.3773",
        "<0.0001"
    ],
    "Conclusion": [
        "Statistically significant",
        "Not statistically significant",
        "Statistically significant"
    ]
})

st.dataframe(stat_data, use_container_width=True)

st.markdown("### Weekly Experiment Trend")

weekly = weekly.copy()

fig = px.line(
    weekly,
    x="week",
    y="orders_per_user",
    color="experiment_group",
    markers=True,
    title="Weekly Night Orders per Assigned User",
    labels={
        "week": "Week",
        "orders_per_user": "Orders per Assigned User",
        "experiment_group": "Experiment Group"
    }
)

st.plotly_chart(fig, use_container_width=True)

st.info(
    "Novelty effect observation: The free-delivery group's "
    "frequency advantage narrowed over the experiment period "
    "and nearly disappeared in the final week. This is consistent "
    "with a possible novelty effect, but does not prove one."
)

st.markdown("### Business Recommendation")

st.warning(
    "Do not roll out blanket free delivery yet. "
    "It increased night-order frequency by 14.85%, "
    "but reduced variable contribution by ₹12.48 per assigned user. "
    "Test targeted incentives and evaluate incremental profitability."
)


# -------------------------------------------------
# 10. RAW DATA VIEW
# -------------------------------------------------

with st.expander("Explore filtered order records"):
    st.write(f"Showing {len(filtered):,} orders")
    st.dataframe(filtered, use_container_width=True)

st.caption("Zippto Night Owl | Data Analyst Challenge | 2026")
