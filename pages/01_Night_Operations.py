from src.chat import floating_chat
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from src.dashboard_data import (
    load_dashboard_orders,
    load_store_nights
)

from src.dashboard_filters import (
    sidebar_filters,
    apply_filters
)

from src.dashboard_utils import (
    COLORS,
    load_css,
    indian_number,
    format_currency,
    dashboard_header,
    style_chart
)


st.set_page_config(
    page_title="Night Operations | Zippto",
    page_icon="🌙",
    layout="wide"
)

load_css()
floating_chat()

data = load_dashboard_orders()
store_nights = load_store_nights()

filters = sidebar_filters(data, night_only=True)

dashboard_header(
    "Night Operations & Profitability",
    "Hourly performance, city profitability and store economics"
)

st.caption(
    "This page focuses on night operations "
    "between 00:00 and 04:00 IST."
)

# Apply city, week and experiment filters

night_filters = filters.copy()
night_filters["hour_band"] = "Night"

night = apply_filters(data, night_filters)

st.caption(
    "Hour Band is fixed to Night on this page."
)

all_groups = (
    set(filters["groups"]) ==
    set(data["experiment_group"].unique())
)

ledger = store_nights[
    store_nights["city"].isin(filters["cities"]) &
    store_nights["launch_week"].isin(filters["weeks"])
].copy()

zero_nights = ledger[
    ledger["night_orders"] == 0
].copy()

zero_cost = (
    zero_nights["fixed_cost"].sum()
    if all_groups else 0
)

if night.empty and zero_cost == 0:
    st.warning("No night operations match the filters.")
    st.stop()


# Financial totals

orders = night["orders"].sum()

revenue = night["net_revenue"].sum()

variable_cost = night["variable_cost"].sum()

fixed_cost = night["fixed_cost"].sum() + zero_cost

variable_contribution = revenue - variable_cost

margin = variable_contribution - fixed_cost

margin_per_order = (
    margin / orders if orders > 0 else np.nan
)


# KPI cards

st.subheader("Night Operations Performance")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Night Orders",
    indian_number(orders)
)

c2.metric(
    "Net Revenue",
    format_currency(revenue)
)

c3.metric(
    "Variable Contribution",
    format_currency(variable_contribution)
)

c4, c5, c6 = st.columns(3)

c4.metric(
    "Fixed Operating Cost",
    format_currency(fixed_cost)
)

c5.metric(
    "Total Contribution",
    format_currency(margin)
)

c6.metric(
    "Margin per Order",
    format_currency(margin_per_order)
    if orders > 0 else "N/A"
)

if not all_groups:
    st.caption(
        "Selected experiment groups use allocated "
        "fixed costs, not standalone operating costs."
    )

if margin < 0:
    st.warning(
        f"Selected night operations recorded a "
        f"contribution loss of "
        f"{format_currency(abs(margin))}."
    )
else:
    st.success(
        "Selected night operations have "
        "non-negative contribution."
    )


# Hourly performance

st.divider()
st.subheader("Hourly Performance")

hourly = night.groupby("hour").agg(
    Orders=("orders", "sum"),
    Revenue=("net_revenue", "sum"),
    Contribution=("contribution_margin", "sum")
).reindex(range(4), fill_value=0).reset_index()

hourly["Hour"] = hourly["hour"].apply(
    lambda h: f"{h:02d}:00–{h+1:02d}:00"
)

hourly["Margin_Per_Order"] = (
    hourly["Contribution"] /
    hourly["Orders"].replace(0, np.nan)
)

left, right = st.columns(2)

with left:

    fig = px.bar(
        hourly,
        x="Hour",
        y="Orders",
        title="Night Orders by Hour",
        text_auto=",d"
    )

    fig.update_traces(
        marker_color=COLORS["night"],
        textposition="outside",
        cliponaxis=False
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )

with right:

    fig = px.bar(
        hourly,
        x="Hour",
        y="Margin_Per_Order",
        title="Allocated Margin per Order by Hour",
        text_auto=".2f"
    )

    fig.update_traces(
        marker_color=[
            COLORS["positive"] if value >= 0
            else COLORS["negative"]
            for value in hourly["Margin_Per_Order"]
        ],
        textposition="outside",
        cliponaxis=False
    )

    fig.update_yaxes(
        title="Margin per Order (INR)"
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )

st.caption(
    "Fixed costs are allocated across store-night orders. "
    "Closing one hour does not necessarily eliminate "
    "its allocated fixed cost."
)


# City profitability

st.divider()
st.subheader("City Profitability")

city = night.groupby("city").agg(
    Orders=("orders", "sum"),
    Revenue=("net_revenue", "sum"),
    Variable_Cost=("variable_cost", "sum"),
    Fixed_Cost=("fixed_cost", "sum"),
    Contribution=("contribution_margin", "sum")
).reindex(filters["cities"], fill_value=0).reset_index()

if all_groups:

    city_zero = zero_nights.groupby(
        "city"
    )["fixed_cost"].sum()

    adjustment = city["city"].map(
        city_zero
    ).fillna(0)

    city["Fixed_Cost"] += adjustment
    city["Contribution"] -= adjustment

city["Margin_Per_Order"] = (
    city["Contribution"] /
    city["Orders"].replace(0, np.nan)
)

city["Status"] = np.where(
    city["Contribution"] < 0,
    "Loss-Making",
    "Non-Negative"
)

fig = px.bar(
    city.sort_values("Margin_Per_Order"),
    x="Margin_Per_Order",
    y="city",
    orientation="h",
    color="Status",
    text_auto=".2f",
    title="Night Contribution per Order by City",
    color_discrete_map={
        "Loss-Making": COLORS["negative"],
        "Non-Negative": COLORS["positive"]
    }
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_xaxes(
    title="Contribution per Order (INR)"
)

st.plotly_chart(
    style_chart(fig),
    width="stretch"
)

st.dataframe(
    city.round(2),
    hide_index=True,
    width="stretch"
)


# Revenue and cost breakdown

st.divider()
st.subheader("Night Unit Economics")

if orders > 0:

    breakdown = pd.DataFrame({
        "Component": [
            "Net Revenue",
            "Rider Cost",
            "Packaging Cost",
            "Fixed Cost",
            "Contribution"
        ],
        "Amount": [
            revenue / orders,
            -night["rider_cost"].sum() / orders,
            -night["packaging_cost"].sum() / orders,
            -fixed_cost / orders,
            margin_per_order
        ]
    })

    fig = px.bar(
        breakdown,
        x="Component",
        y="Amount",
        text_auto=".2f",
        title="Revenue, Costs and Contribution per Order"
    )

    fig.update_traces(
        marker_color=[
            COLORS["positive"] if value >= 0
            else COLORS["negative"]
            for value in breakdown["Amount"]
        ],
        textposition="outside",
        cliponaxis=False
    )

    fig.update_yaxes(
        title="Amount per Order (INR)"
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )


# Weekly night trend

st.divider()
st.subheader("Weekly Night Performance")

weekly = night.groupby("launch_week").agg(
    Orders=("orders", "sum"),
    Contribution=("contribution_margin", "sum")
).reindex(filters["weeks"], fill_value=0).reset_index()

if all_groups:

    weekly_zero = zero_nights.groupby(
        "launch_week"
    )["fixed_cost"].sum()

    weekly["Contribution"] -= (
        weekly["launch_week"].map(
            weekly_zero
        ).fillna(0)
    )

weekly["Margin_Per_Order"] = (
    weekly["Contribution"] /
    weekly["Orders"].replace(0, np.nan)
)

weekly = weekly.sort_values("launch_week")

left, right = st.columns(2)

with left:

    fig = px.line(
        weekly,
        x="launch_week",
        y="Orders",
        markers=True,
        title="Weekly Night Orders"
    )

    fig.update_traces(
        line_color=COLORS["night"],
        line_width=3
    )

    fig.update_xaxes(dtick=1)

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )

with right:

    fig = px.line(
        weekly,
        x="launch_week",
        y="Margin_Per_Order",
        markers=True,
        title="Weekly Night Margin per Order"
    )

    fig.update_traces(
        line_color=COLORS["negative"],
        line_width=3
    )

    fig.update_xaxes(dtick=1)

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )


# Store-level drill-down

st.divider()
st.subheader("Store Performance & Drill-Down")

store_summary = night.groupby(
    ["city", "store_id"]
).agg(
    Orders=("orders", "sum"),
    Revenue=("net_revenue", "sum"),
    Contribution=("contribution_margin", "sum")
)

if all_groups:

    store_index = ledger.groupby(
        ["city", "store_id"]
    ).size().index

    store_summary = store_summary.reindex(
        store_index,
        fill_value=0
    )

    store_zero = zero_nights.groupby(
        ["city", "store_id"]
    )["fixed_cost"].sum()

    store_summary["Contribution"] -= (
        store_zero.reindex(
            store_summary.index,
            fill_value=0
        )
    )

store_summary = store_summary.reset_index()

store_summary["Margin_Per_Order"] = (
    store_summary["Contribution"] /
    store_summary["Orders"].replace(0, np.nan)
)

store_summary = store_summary.sort_values(
    "Contribution",
    ascending=False
)

st.dataframe(
    store_summary.round(2),
    hide_index=True,
    width="stretch"
)

if not store_summary.empty:

    selected_store = st.selectbox(
        "Select a store to explore",
        store_summary["store_id"].tolist()
    )

    store_data = night[
        night["store_id"] == selected_store
    ]

    daily = store_data.groupby("order_date").agg(
        Orders=("orders", "sum"),
        Contribution=("contribution_margin", "sum")
    )

    if all_groups:

        store_ledger = ledger[
            ledger["store_id"] == selected_store
        ]

        daily = daily.reindex(
            store_ledger["order_date"],
            fill_value=0
        )

        daily_zero = zero_nights[
            zero_nights["store_id"] == selected_store
        ].set_index("order_date")["fixed_cost"]

        daily["Contribution"] -= (
            daily_zero.reindex(
                daily.index,
                fill_value=0
            )
        )

    daily = daily.reset_index().sort_values(
        "order_date"
    )

    fig = px.line(
        daily,
        x="order_date",
        y="Contribution",
        markers=True,
        title=f"Daily Contribution — {selected_store}"
    )

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color=COLORS["neutral"]
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )


# Break-even analysis

st.divider()
st.subheader("Operational Break-Even")

if all_groups and orders > 0 and variable_contribution > 0:

    variable_per_order = (
        variable_contribution / orders
    )

    required_orders = int(
        np.ceil(fixed_cost / variable_per_order)
    )

    additional_orders = max(
        required_orders - orders,
        0
    )

    required_growth = (
        additional_orders / orders * 100
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Break-Even Orders",
        indian_number(required_orders)
    )

    c2.metric(
        "Additional Orders Required",
        indian_number(additional_orders)
    )

    c3.metric(
        "Required Order Growth",
        f"{required_growth:.2f}%"
    )

    st.caption(
        "Assumes unchanged variable contribution "
        "per order and unchanged fixed costs."
    )

else:

    st.info(
        "Select both experiment groups and a scope "
        "with positive variable contribution to "
        "calculate operational break-even."
    )


st.download_button(
    "Download Night City Analysis",
    city.to_csv(index=False),
    file_name="zippto_night_city_analysis.csv",
    mime="text/csv"
)

st.divider()

st.caption(
    "Zippto Night Owl | Night Operations & Profitability"
)
