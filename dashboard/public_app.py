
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
st.caption(
    "Late-night orders: Growth, profitability and experiment analysis"
)

BASE = Path(__file__).resolve().parents[1]
PUBLIC = BASE / "data/public_dashboard"


# -------------------------------------------------
# 2. LOAD PUBLIC AGGREGATED DATA
# -------------------------------------------------

@st.cache_data
def load_data():

    city_band = pd.read_csv(
        PUBLIC / "daily_city_band_aggregates.csv"
    )

    hourly = pd.read_csv(
        PUBLIC / "daily_hour_aggregates.csv"
    )

    city_band["order_date"] = pd.to_datetime(
        city_band["order_date"]
    ).dt.date

    hourly["order_date"] = pd.to_datetime(
        hourly["order_date"]
    ).dt.date

    experiment = pd.read_csv(
        BASE / "reports/experiment_unit_economics.csv"
    )

    weekly = pd.read_csv(
        BASE / "reports/q12_weekly_experiment.csv"
    )

    stores = pd.read_csv(
      BASE / "data/raw/stores.csv"
    )

   # Keep only night-enabled stores
    stores["night_enabled"] = (
      stores["night_enabled"]
      .astype(str)
      .str.lower()
      .eq("true")
    )

    stores = stores[
       stores["night_enabled"]
    ].copy()

    with open(BASE / "data/raw/cost_sheet.json") as f:
        cost_sheet = json.load(f)

    return city_band, hourly, experiment, weekly, stores, cost_sheet


city_band, hourly, experiment, weekly, stores, cost_sheet = load_data()


# -------------------------------------------------
# 3. SIDEBAR FILTERS
# -------------------------------------------------

st.sidebar.header("Dashboard Filters")

launch_date = pd.Timestamp("2026-09-28").date()

min_date = city_band["order_date"].min()
max_date = city_band["order_date"].max()

selected_dates = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

cities = ["All"] + sorted(
    city_band["city"].unique().tolist()
)

selected_city = st.sidebar.selectbox(
    "Select city",
    cities
)

if len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date = selected_dates[0]
    end_date = selected_dates[0]

filtered = city_band[
    (city_band["order_date"] >= start_date)
    & (city_band["order_date"] <= end_date)
].copy()

if selected_city != "All":
    filtered = filtered[
        filtered["city"] == selected_city
    ]

if filtered.empty:
    st.warning("No data available for these filters.")
    st.stop()


# -------------------------------------------------
# 4. CALCULATE OVERVIEW METRICS
# -------------------------------------------------

summary = filtered.groupby("hour_band").agg(
    orders=("order_count", "sum"),
    net_gmv=("net_gmv", "sum"),
    gmv_sum=("gmv_sum", "sum"),
    on_time_count=("on_time_count", "sum"),
    variable_contribution=("variable_contribution", "sum")
)

total_orders = filtered["order_count"].sum()

net_gmv = filtered["net_gmv"].sum()

avg_aov = (
    filtered["gmv_sum"].sum() / total_orders
)

on_time = (
    filtered["on_time_count"].sum()
    / total_orders * 100
)

night_orders = (
    summary.loc["Night", "orders"]
    if "Night" in summary.index else 0
)

day_orders = (
    summary.loc["Day", "orders"]
    if "Day" in summary.index else 0
)

night_share = night_orders / total_orders * 100


# -------------------------------------------------
# 5. NIGHT STORE COST
# -------------------------------------------------

number_of_nights = (
    (end_date - start_date).days + 1
)

night_store_cost_per_store = cost_sheet[
    "night_store_cost_per_store_per_night_inr"
]

if selected_city == "All":
    night_store_count = stores["store_id"].nunique()
else:
    night_store_count = stores[
        stores["city"].str.strip() == selected_city
    ]["store_id"].nunique()

night_store_cost = (
    number_of_nights
    * night_store_count
    * night_store_cost_per_store
)

night_variable_contribution = (
    summary.loc["Night", "variable_contribution"]
    if "Night" in summary.index else 0
)

day_variable_contribution = (
    summary.loc["Day", "variable_contribution"]
    if "Day" in summary.index else 0
)

night_total_cm = (
    night_variable_contribution - night_store_cost
)

night_cm_per_order = (
    night_total_cm / night_orders
    if night_orders else 0
)


# -------------------------------------------------
# 6. BUSINESS OVERVIEW
# -------------------------------------------------

st.subheader("Business Overview")

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Delivered Orders", f"{total_orders:,.0f}")
c2.metric("Net GMV", f"₹{net_gmv:,.0f}")
c3.metric("Night Order Share", f"{night_share:.2f}%")
c4.metric("Average Order Value", f"₹{avg_aov:,.2f}")
c5.metric("On-time Delivery", f"{on_time:.2f}%")

st.divider()


# -------------------------------------------------
# 7. NIGHT VS DAY PERFORMANCE
# -------------------------------------------------

st.subheader("Night vs Day Performance")

comparison = pd.DataFrame({
    "Hour Band": ["Night", "Day"],
    "Orders": [night_orders, day_orders],
    "Variable Contribution": [
        night_variable_contribution,
        day_variable_contribution
    ],
    "Total Contribution Margin": [
        night_total_cm,
        day_variable_contribution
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
# 8. CITY-WISE NIGHT PROFITABILITY
# -------------------------------------------------

st.subheader("City-wise Night Profitability")

city_night = filtered[
    filtered["hour_band"] == "Night"
].copy()

city_dynamic = city_night.groupby("city").agg(
    total_orders=("order_count", "sum"),
    variable_contribution=("variable_contribution", "sum")
).reset_index()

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

city_dynamic["store_cost"] = (
    city_dynamic["night_stores"]
    * number_of_nights
    * night_store_cost_per_store
)

city_dynamic["total_contribution_margin"] = (
    city_dynamic["variable_contribution"]
    - city_dynamic["store_cost"]
)

city_dynamic["cm_per_order"] = (
    city_dynamic["total_contribution_margin"]
    / city_dynamic["total_orders"]
)

fig = px.bar(
    city_dynamic,
    x="city",
    y="cm_per_order",
    color="cm_per_order",
    title="Night Contribution Margin per Order",
    labels={
        "city": "City",
        "cm_per_order": "Contribution per Order (₹)"
    }
)

st.plotly_chart(fig, use_container_width=True)
st.dataframe(city_dynamic, use_container_width=True)

st.divider()


# -------------------------------------------------
# 9. HOURLY ORDER TREND
# -------------------------------------------------

st.subheader("Hourly Order Distribution")

st.caption(
    "All cities combined. The city filter does not apply to this chart."
)

hourly_filtered = hourly[
    (hourly["order_date"] >= start_date)
    & (hourly["order_date"] <= end_date)
]

hourly_summary = (
    hourly_filtered.groupby("hour")["order_count"]
    .sum()
    .reset_index(name="total_orders")
    .sort_values("hour")
)

fig = px.line(
    hourly_summary,
    x="hour",
    y="total_orders",
    markers=True,
    title="Orders by Hour – All Cities",
    labels={
        "hour": "Hour of Day",
        "total_orders": "Number of Orders"
    }
)

st.plotly_chart(fig, use_container_width=True)

st.divider()


# -------------------------------------------------
# 10. EXPERIMENT ANALYSIS
# -------------------------------------------------

st.subheader("Free Delivery Experiment")

st.caption(
    "42,000 assigned customers | Since-launch experiment period"
)

st.dataframe(experiment, use_container_width=True)

control = experiment[
    experiment["experiment_group"] == "control"
].iloc[0]

treatment = experiment[
    experiment["experiment_group"] == "free_delivery"
].iloc[0]

order_lift = (
    treatment["avg_orders_per_user"]
    / control["avg_orders_per_user"] - 1
) * 100

contribution_difference = (
    treatment["avg_contribution_per_user"]
    - control["avg_contribution_per_user"]
)

e1, e2, e3, e4 = st.columns(4)

e1.metric("Night Order Lift", f"{order_lift:.2f}%")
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
        "[+0.067, +0.126] orders/user",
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
    "The free-delivery group's frequency advantage narrowed "
    "and nearly disappeared in the final week. This is consistent "
    "with a possible novelty effect, but does not prove one."
)

st.markdown("### Business Recommendation")

st.warning(
    "Do not roll out blanket free delivery yet. It increased "
    "night-order frequency by 14.85%, but reduced variable "
    "contribution by ₹12.48 per assigned user. "
    "Test targeted incentives and evaluate incremental profitability."
)


# -------------------------------------------------
# 11. PUBLIC AGGREGATED DATA EXPLORER
# -------------------------------------------------

with st.expander("Explore aggregated dashboard data"):

    st.write(
        "This view contains aggregated date, city and hour-band "
        "metrics. Individual order and customer records are not shown."
    )

    st.dataframe(
        filtered,
        use_container_width=True
    )

st.caption(
    "Zippto Night Owl | Data Analyst Challenge | 2026"
)
