from src.chat import floating_chat
from src.engagement import engagement
import streamlit as st
import plotly.express as px
import pandas as pd

from src.dashboard_data import (
    load_dashboard_orders,
    load_store_nights,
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
    safe_divide,
    dashboard_header,
    style_chart
)


# Page configuration

st.set_page_config(

    page_title="Zippto Night Owl",

    page_icon="🌙",

    layout="wide",

    initial_sidebar_state="expanded"

)

load_css()
floating_chat()


# Load dashboard datasets

try:

    data = load_dashboard_orders()

    store_nights = load_store_nights()



except FileNotFoundError:

    st.error(
        "Dashboard datasets are missing. "
        "Run python src/prepare_dashboard_data.py first."
    )

    st.stop()


# Apply global filters

filters = sidebar_filters(data)

filtered = apply_filters(data, filters)


# Dashboard header

dashboard_header(

    "🌙 ZIPPTO | NIGHT OWL",

    "Executive Overview · Business Intelligence "
    "& Decision Support"

)

st.caption(
    "Post-launch analysis | "
    "28 September – 22 November 2026 | IST"
)


# Handle empty filter selections

if filtered.empty:

    st.warning(
        "No orders match the selected filters."
    )

    st.stop()


# Calculate selected metrics

total_orders = filtered["orders"].sum()

total_gmv = filtered["gmv"].sum()

total_net_gmv = filtered["net_gmv"].sum()

total_refunds = filtered["refunds"].sum()

total_on_time = filtered["on_time_orders"].sum()

average_order_value = safe_divide(

    total_gmv,

    total_orders

)

on_time_rate = safe_divide(

    total_on_time,

    total_orders

) * 100


# Night-specific metrics

night_data = filtered[

    filtered["hour_band"] == "Night"

]

night_orders = night_data["orders"].sum()

night_share = safe_divide(

    night_orders,

    total_orders

) * 100

night_margin = night_data[

    "contribution_margin"

].sum()


# Include zero-order store-night costs
# for complete experiment-group selections

all_groups_selected = (

    set(filters["groups"]) ==

    set(data["experiment_group"].unique())

)

zero_order_cost = 0

if (

    filters["hour_band"] != "Day"

    and all_groups_selected

):

    zero_nights = store_nights[

        (store_nights["night_orders"] == 0) &

        store_nights["city"].isin(filters["cities"]) &

        store_nights["launch_week"].isin(filters["weeks"])

    ]

    zero_order_cost = zero_nights["fixed_cost"].sum()

night_margin -= zero_order_cost

night_margin_per_order = safe_divide(

    night_margin,

    night_orders

)

total_margin = (

    filtered["contribution_margin"].sum() -

    zero_order_cost

)


# Primary KPI cards

st.subheader("Business Performance")

col1, col2, col3 = st.columns(3)

col1.metric(

    "Delivered Orders",

    indian_number(total_orders)

)

col2.metric(

    "Gross GMV",

    format_currency(total_gmv, 0)

)

col3.metric(

    "Average Order Value",

    format_currency(average_order_value)

)


col4, col5, col6 = st.columns(3)

col4.metric(

    "Night Orders",

    indian_number(night_orders)

)

col5.metric(

    "Night Order Share",

    f"{night_share:.2f}%"

)

col6.metric(

    "On-Time Delivery",

    f"{on_time_rate:.2f}%"

)


engagement(filters)

# Financial KPI cards

st.subheader("Financial Performance")

col7, col8, col9, per_order = st.columns(4)
per_order.metric("Margin per order", format_currency(total_margin / total_orders))

col7.metric(

    "Net GMV",

    format_currency(total_net_gmv, 0)

)

col8.metric(

    "Total Contribution",

    format_currency(total_margin, 0)

)

col9.metric(

    "Total Refunds",

    format_currency(total_refunds, 0)

)


if filters["hour_band"] == "All Hours":

    col10, col11 = st.columns(2)

    col10.metric(

        "Night Contribution",

        format_currency(night_margin)

    )

    col11.metric(

        "Night Margin per Order",

        format_currency(night_margin_per_order)

        if night_orders > 0 else "N/A"

    )


if not all_groups_selected:

    st.caption(

        "Experiment-group contribution uses allocated "
        "store fixed costs. It is not the standalone "
        "profitability of operating that group."

    )


st.divider()


# Day versus night summary

band_summary = filtered.groupby(

    "hour_band"

).agg(

    Orders=("orders", "sum"),

    GMV=("gmv", "sum"),

    Contribution=("contribution_margin", "sum")

).reset_index()

if zero_order_cost > 0:

    if "Night" in band_summary["hour_band"].values:

        band_summary.loc[

            band_summary["hour_band"] == "Night",

            "Contribution"

        ] -= zero_order_cost

    else:

        band_summary = pd.concat([

            band_summary,

            pd.DataFrame({

                "hour_band": ["Night"],

                "Orders": [0],

                "GMV": [0],

                "Contribution": [-zero_order_cost]

            })

        ], ignore_index=True)

band_summary["Margin_Per_Order"] = (

    band_summary["Contribution"] /

    band_summary["Orders"].replace(0, float("nan"))

)


# Chart 1: Order distribution

left, right = st.columns(2)

with left:

    fig = px.pie(

        band_summary,

        names="hour_band",

        values="Orders",

        hole=0.60,

        title="Day vs Night Order Distribution",

        color="hour_band",

        color_discrete_map={

            "Day": COLORS["day"],

            "Night": COLORS["night"]

        }

    )

    fig.update_traces(

        textinfo="percent+label",

        hovertemplate=(

            "%{label}<br>"

            "Orders: %{value:,.0f}<br>"

            "Share: %{percent}"

            "<extra></extra>"

        )

    )

    st.plotly_chart(

        style_chart(fig),

        width="stretch"

    )


# Chart 2: Contribution margin comparison

with right:

    fig = px.bar(

        band_summary,

        x="hour_band",

        y="Margin_Per_Order",

        title="Contribution Margin per Order",

        color="hour_band",

        color_discrete_map={

            "Day": COLORS["positive"],

            "Night": COLORS["negative"]

        },

        text_auto=".2f"

    )

    fig.update_traces(

        textposition="outside",

        hovertemplate=(

            "%{x}<br>"

            "Margin: ₹%{y:,.2f}"

            "<extra></extra>"

        )

    )

    fig.update_layout(

        showlegend=False,

        xaxis_title="Hour Band",

        yaxis_title="Contribution per Order (INR)"

    )

    fig.update_yaxes(

        zeroline=True,

        zerolinecolor="#94A3B8"

    )

    st.plotly_chart(

        style_chart(fig),

        width="stretch"

    )


# Chart 3: Weekly order trend

weekly = filtered.groupby(

    ["launch_week", "hour_band"]

).agg(

    Orders=("orders", "sum"),

    GMV=("gmv", "sum")

).reset_index()

fig = px.line(

    weekly,

    x="launch_week",

    y="Orders",

    color="hour_band",

    markers=True,

    title="Weekly Order Volume Trend",

    color_discrete_map={

        "Day": COLORS["day"],

        "Night": COLORS["night"]

    }

)

fig.update_traces(

    line_width=3,

    marker_size=8,

    hovertemplate=(

        "Week %{x}<br>"

        "Orders: %{y:,.0f}"

        "<extra></extra>"

    )

)

fig.update_layout(

    xaxis_title="Launch Week",

    yaxis_title="Delivered Orders"

)

fig.update_xaxes(

    dtick=1

)

st.plotly_chart(

    style_chart(fig),

    width="stretch"

)


# Chart 4: City contribution margin

city_summary = filtered.groupby(

    "city"

).agg(

    Orders=("orders", "sum"),

    GMV=("gmv", "sum"),

    Net_GMV=("net_gmv", "sum"),

    Contribution=("contribution_margin", "sum"),

    On_Time_Orders=("on_time_orders", "sum")

).reset_index()

if zero_order_cost > 0:

    city_zero_cost = zero_nights.groupby(

        "city"

    )["fixed_cost"].sum()

    city_summary["Contribution"] -= (

        city_summary["city"]

        .map(city_zero_cost)

        .fillna(0)

    )

city_summary["Margin_Per_Order"] = (

    city_summary["Contribution"] /

    city_summary["Orders"]

)

city_summary["AOV"] = (

    city_summary["GMV"] /

    city_summary["Orders"]

)

city_summary["On_Time_Rate"] = (

    city_summary["On_Time_Orders"] /

    city_summary["Orders"] * 100

)

city_summary["Performance"] = (

    city_summary["Contribution"]

    .apply(

        lambda value:

        "Profitable" if value >= 0 else "Loss-Making"

    )

)

left, right = st.columns(2)

with left:

    fig = px.bar(

        city_summary.sort_values("Orders"),

        x="Orders",

        y="city",

        orientation="h",

        title="Delivered Orders by City",

        text_auto=True

    )

    fig.update_traces(

        marker_color=COLORS["night"],

        textposition="outside"

    )

    fig.update_layout(

        xaxis_title="Delivered Orders",

        yaxis_title="City"

    )

    st.plotly_chart(

        style_chart(fig),

        width="stretch"

    )


with right:

    fig = px.bar(

        city_summary.sort_values("Margin_Per_Order"),

        x="Margin_Per_Order",

        y="city",

        orientation="h",

        title="Contribution per Order by City",

        color="Performance",

        color_discrete_map={

            "Profitable": COLORS["positive"],

            "Loss-Making": COLORS["negative"]

        },

        text_auto=".2f"

    )

    fig.update_layout(

        xaxis_title="Contribution per Order (INR)",

        yaxis_title="City"

    )

    st.plotly_chart(

        style_chart(fig),

        width="stretch"

    )


# City performance table

st.subheader("City Performance Summary")

st.dataframe(

    city_summary[[

        "city",

        "Orders",

        "GMV",

        "Net_GMV",

        "AOV",

        "Margin_Per_Order",

        "On_Time_Rate"

    ]],

    hide_index=True,

    width="stretch",

    column_config={

        "city": "City",

        "Orders": st.column_config.NumberColumn(

            "Orders",

            format="%d"

        ),

        "GMV": st.column_config.NumberColumn(

            "GMV (INR)",

            format="₹%.2f"

        ),

        "Net_GMV": st.column_config.NumberColumn(

            "Net GMV (INR)",

            format="₹%.2f"

        ),

        "AOV": st.column_config.NumberColumn(

            "AOV (INR)",

            format="₹%.2f"

        ),

        "Margin_Per_Order": st.column_config.NumberColumn(

            "Margin / Order",

            format="₹%.2f"

        ),

        "On_Time_Rate": st.column_config.NumberColumn(

            "On-Time Rate",

            format="%.2f%%"

        )

    }

)


# Download filtered summary

st.download_button(

    label="Download Filtered City Summary",

    data=city_summary.to_csv(index=False),

    file_name="zippto_city_summary.csv",

    mime="text/csv"

)


# Dynamic executive insight

st.divider()

st.subheader("Executive Insight")

if filters["hour_band"] == "Day":

    st.info(

        "Day operations generated "

        f"{format_currency(total_margin)} "

        "in contribution within the selected filters."

    )

elif night_orders == 0:

    st.info(

        "No night orders are present in the "
        "selected filters."

    )

elif night_margin < 0:

    st.warning(

        f"Night operations recorded a contribution loss "

        f"of {format_currency(abs(night_margin))} "

        f"across {indian_number(night_orders)} orders. "

        "Review store utilization, delivery fees "

        "and variable contribution before expansion."

    )

else:

    st.success(

        f"Night operations generated "

        f"{format_currency(night_margin)} "

        "in contribution within the selected filters."

    )


# Footer

st.divider()

st.caption(

    "Zippto Night Owl | India AI Open Round 2 | "

    "Developed by Gudavalli Achyuth"

)

st.caption(

    "Source: Verified simulated competition dataset. "

    "Contribution calculations follow the supplied "

    "cost model."

)

st.caption(
    "The launch data contain no delivered orders from 04:00 to 05:59 IST. "
    "Both hours belong to Day. The data do not establish why there were no deliveries."
)
st.page_link("pages/04_Answers_and_Quality.py", label="View SQL answers and download the report, CFO memo and AI judgment")
