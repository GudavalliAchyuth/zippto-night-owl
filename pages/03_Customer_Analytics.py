from src.chat import floating_chat
from src.engagement import engagement
from pathlib import Path

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from src.dashboard_data import (
    load_dashboard_orders,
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
    page_title="Customer Analytics | Zippto",
    page_icon="👥",
    layout="wide"
)

load_css()
floating_chat()

data = load_dashboard_orders()

filters = sidebar_filters(data)

filtered = apply_filters(data, filters)

dashboard_header(
    "Customer Analytics",
    "Customer engagement, delivery performance and refunds"
)

if filtered.empty:

    st.warning(
        "No orders match the selected filters."
    )

    st.stop()


st.subheader("Customer engagement")
engagement(filters, chart=True)

# Delivery performance

st.divider()
st.subheader("Delivery Performance")

orders = filtered["orders"].sum()

on_time = filtered["on_time_orders"].sum()

late = orders - on_time

on_time_rate = on_time / orders * 100

average_delivery = (
    filtered["total_delivery_minutes"].sum() /
    orders
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "On-Time Delivery",
    f"{on_time_rate:.2f}%"
)

c2.metric(
    "Late Orders",
    indian_number(late)
)

c3.metric(
    "Average Delivery Time",
    f"{average_delivery:.2f} min"
)

delivery = filtered.groupby(
    "hour_band"
).agg(
    Orders=("orders", "sum"),
    On_Time_Orders=("on_time_orders", "sum"),
    Total_Minutes=("total_delivery_minutes", "sum")
).reset_index()

delivery["On_Time_Rate"] = (
    delivery["On_Time_Orders"] /
    delivery["Orders"] * 100
)

delivery["Average_Delivery_Time"] = (
    delivery["Total_Minutes"] /
    delivery["Orders"]
)

band_colors = {
    "Day": COLORS["day"],
    "Night": COLORS["night"]
}

left, right = st.columns(2)

with left:

    fig = px.bar(
        delivery,
        x="hour_band",
        y="On_Time_Rate",
        color="hour_band",
        color_discrete_map=band_colors,
        text_auto=".2f",
        title="On-Time Delivery Rate (%)"
    )

    fig.update_yaxes(range=[0, 110])

    fig.update_traces(
        textposition="outside"
    )

    fig.update_layout(
        showlegend=False
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )

with right:

    fig = px.bar(
        delivery,
        x="hour_band",
        y="Average_Delivery_Time",
        color="hour_band",
        color_discrete_map=band_colors,
        text_auto=".2f",
        title="Average Delivery Time (Minutes)"
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False
    )

    fig.update_layout(
        showlegend=False
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )

st.caption(
    "Night orders have a longer promised delivery "
    "window. Higher on-time performance does not "
    "necessarily mean faster delivery."
)


# City delivery performance

city_delivery = filtered.groupby([
    "city",
    "hour_band"
]).agg(
    Orders=("orders", "sum"),
    On_Time_Orders=("on_time_orders", "sum")
).reset_index()

city_delivery["On_Time_Rate"] = (
    city_delivery["On_Time_Orders"] /
    city_delivery["Orders"] * 100
)

fig = px.bar(
    city_delivery,
    x="city",
    y="On_Time_Rate",
    color="hour_band",
    barmode="group",
    color_discrete_map=band_colors,
    text_auto=".2f",
    title="On-Time Delivery by City and Hour Band"
)

fig.update_yaxes(range=[0, 110])

fig.update_traces(
    textposition="outside"
)

st.plotly_chart(
    style_chart(fig),
    width="stretch"
)


# Refund analysis

st.divider()
st.subheader("Refund Performance")

gmv = filtered["gmv"].sum()

refunds = filtered["refunds"].sum()

refund_rate = (
    refunds / gmv * 100
    if gmv > 0 else np.nan
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Gross GMV",
    format_currency(gmv)
)

c2.metric(
    "Refunded GMV",
    format_currency(refunds)
)

c3.metric(
    "Refund Rate",
    f"{refund_rate:.2f}%"
    if gmv > 0 else "N/A"
)

refund_summary = filtered.groupby(
    "hour_band"
).agg(
    GMV=("gmv", "sum"),
    Refunds=("refunds", "sum")
).reset_index()

refund_summary["Refund_Rate"] = (
    refund_summary["Refunds"] /
    refund_summary["GMV"].replace(0, np.nan)
    * 100
)

fig = px.bar(
    refund_summary,
    x="hour_band",
    y="Refund_Rate",
    color="hour_band",
    color_discrete_map=band_colors,
    text_auto=".2f",
    title="Refunded GMV Rate by Hour Band"
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    showlegend=False,
    yaxis_title="Refunded GMV (%)"
)

st.plotly_chart(
    style_chart(fig),
    width="stretch"
)


# City customer service summary

st.divider()
st.subheader("City Customer Service Summary")

city = filtered.groupby("city").agg(
    Orders=("orders", "sum"),
    GMV=("gmv", "sum"),
    Refunds=("refunds", "sum"),
    On_Time_Orders=("on_time_orders", "sum"),
    Total_Minutes=("total_delivery_minutes", "sum")
).reset_index()

city["On_Time_Rate"] = (
    city["On_Time_Orders"] /
    city["Orders"] * 100
)

city["Refund_Rate"] = (
    city["Refunds"] /
    city["GMV"].replace(0, np.nan) * 100
)

city["Average_Delivery_Time"] = (
    city["Total_Minutes"] /
    city["Orders"]
)

st.dataframe(
    city.round(2),
    hide_index=True,
    width="stretch"
)

st.download_button(
    "Download Customer Service Summary",
    city.to_csv(index=False),
    file_name="zippto_customer_service.csv",
    mime="text/csv"
)

st.divider()

st.caption(
    "Zippto Night Owl | Customer Analytics"
)
