from pathlib import Path

import json
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

CLEANED = ROOT / "data" / "cleaned"

OUTPUT = ROOT / "data" / "dashboard"

OUTPUT.mkdir(parents=True, exist_ok=True)


# Load verified datasets

orders = pd.read_parquet(
    CLEANED / "cleaned_orders.parquet"
)

experiment = pd.read_csv(
    CLEANED / "experiment_assignment.csv"
)

stores = pd.read_csv(
    CLEANED / "stores.csv"
)

rider_costs = pd.read_csv(
    CLEANED / "cost_rider_by_hour.csv"
)

with open(CLEANED / "cost_sheet.json") as file:

    costs = json.load(file)


# Select post-launch orders

launch_date = pd.Timestamp("2026-09-28")

end_date = pd.Timestamp("2026-11-23")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

orders = orders[

    (orders["created_at_ist"] >= launch_date) &

    (orders["created_at_ist"] < end_date)

].copy()


# Prepare date and time columns

orders["order_date"] = (
    orders["created_at_ist"].dt.normalize()
)

orders["hour"] = (
    orders["created_at_ist"].dt.hour
)

orders["hour_band"] = np.where(

    orders["hour"].between(0, 3),

    "Night",

    "Day"

)

orders["launch_week"] = (

    (orders["order_date"] - launch_date).dt.days // 7

    + 1

)


# Attach experiment assignments

orders = orders.merge(

    experiment[["customer_id", "experiment_group"]],

    on="customer_id",

    how="left",

    validate="many_to_one"

)


# Attach hourly rider costs

orders = orders.merge(

    rider_costs,

    on="hour",

    how="left",

    validate="many_to_one"

)


# Calculate financial metrics

orders["net_revenue"] = (

    costs["gross_margin_on_goods"] *

    (orders["gmv"] - orders["discount"])

    + orders["delivery_fee"]

)

orders["packaging_cost"] = (
    costs["packaging_cost_per_order"]
)

orders["variable_cost"] = (

    orders["rider_cost_per_order"] +

    orders["packaging_cost"]

)

orders["variable_contribution"] = (

    orders["net_revenue"] -

    orders["variable_cost"]

)

orders["on_time"] = (

    orders["delivered_minutes"] <=

    orders["promised_minutes"]

).astype(int)


# Prepare the complete store-night ledger

night_dates = pd.DataFrame({

    "order_date": pd.date_range(

        launch_date,

        end_date - pd.Timedelta(days=1)

    )

})

enabled_stores = stores.loc[

    stores["night_enabled"] == True,

    ["store_id", "city"]

]

store_nights = enabled_stores.merge(

    night_dates,

    how="cross"

)

night_orders = orders[
    orders["hour_band"] == "Night"
].copy()

night_counts = night_orders.groupby(

    ["store_id", "order_date"]

).size().reset_index(
    name="night_orders"
)

store_nights = store_nights.merge(

    night_counts,

    on=["store_id", "order_date"],

    how="left"

)

store_nights["night_orders"] = (

    store_nights["night_orders"]

    .fillna(0)

    .astype(int)

)

store_nights["fixed_cost"] = (

    costs["night_store_cost_per_store_per_night_inr"]

)

store_nights["fixed_cost_per_order"] = (

    store_nights["fixed_cost"] /

    store_nights["night_orders"].replace(0, np.nan)

)

store_nights["launch_week"] = (

    (store_nights["order_date"] - launch_date)

    .dt.days // 7 + 1

)


# Allocate night fixed costs

orders = orders.merge(

    store_nights[[

        "store_id",

        "order_date",

        "fixed_cost_per_order"

    ]],

    on=["store_id", "order_date"],

    how="left",

    validate="many_to_one"

)

orders["allocated_fixed_cost"] = np.where(

    orders["hour_band"] == "Night",

    orders["fixed_cost_per_order"],

    0

)

orders["contribution_margin"] = (

    orders["variable_contribution"] -

    orders["allocated_fixed_cost"]

)


# Aggregate additive dashboard metrics

dashboard_orders = orders.groupby(

    [

        "city",

        "store_id",

        "order_date",

        "launch_week",

        "hour",

        "hour_band",

        "experiment_group"

    ],

    dropna=False

).agg(

    orders=("order_id", "count"),

    gmv=("gmv", "sum"),

    refunds=("refund_amount", "sum"),

    net_gmv=("net_gmv", "sum"),

    discounts=("discount", "sum"),

    delivery_fees=("delivery_fee", "sum"),

    net_revenue=("net_revenue", "sum"),

    rider_cost=("rider_cost_per_order", "sum"),

    packaging_cost=("packaging_cost", "sum"),

    variable_cost=("variable_cost", "sum"),

    variable_contribution=("variable_contribution", "sum"),

    fixed_cost=("allocated_fixed_cost", "sum"),

    contribution_margin=("contribution_margin", "sum"),

    on_time_orders=("on_time", "sum"),

    total_delivery_minutes=("delivered_minutes", "sum")

).reset_index()


# Keep zero-order fixed costs separately

zero_order_nights = store_nights[

    store_nights["night_orders"] == 0

].copy()


# Verify the dashboard financial totals

assert len(orders) == 173726

assert len(night_orders) == 29343

assert len(store_nights) == 896

assert orders["experiment_group"].notna().all()

assert orders["rider_cost_per_order"].notna().all()

assert orders["allocated_fixed_cost"].notna().all()

assert dashboard_orders["orders"].sum() == 173726

assert np.isclose(

    store_nights["fixed_cost"].sum(),

    2060800

)

assert np.isclose(

    dashboard_orders["fixed_cost"].sum() +

    zero_order_nights["fixed_cost"].sum(),

    store_nights["fixed_cost"].sum(),

    atol=0.01,

    rtol=0

)

night_margin = dashboard_orders.loc[

    dashboard_orders["hour_band"] == "Night",

    "contribution_margin"

].sum() - zero_order_nights["fixed_cost"].sum()

assert np.isclose(

    night_margin,

    -631513.4296,

    atol=0.01,

    rtol=0

)


# Export dashboard datasets

dashboard_orders.to_parquet(

    OUTPUT / "dashboard_orders.parquet",

    index=False

)

store_nights.to_parquet(

    OUTPUT / "store_nights.parquet",

    index=False

)


# Prepare overall repeat-rate summary

night_customer_counts = night_orders.groupby(

    "customer_id"

).size()

repeat_summary = pd.DataFrame({

    "night_customers": [len(night_customer_counts)],

    "repeat_customers": [

        (night_customer_counts >= 2).sum()

    ]

})

repeat_summary.to_csv(

    OUTPUT / "overall_repeat_summary.csv",

    index=False

)


# Final summary

print("=" * 55)

print("ZIPPTO DASHBOARD DATA PREPARATION")

print("=" * 55)

print("Post-launch orders:", len(orders))

print("Night orders:", len(night_orders))

print("Dashboard aggregate rows:", len(dashboard_orders))

print("Store-nights:", len(store_nights))

print("Zero-order store-nights:", len(zero_order_nights))

print("Night contribution:", round(night_margin, 2))

print("Dashboard data preparation completed.")

print("=" * 55)
