from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

CLEANED = ROOT / "data" / "cleaned"

OUTPUT = ROOT / "data" / "dashboard"

OUTPUT.mkdir(parents=True, exist_ok=True)

orders = pd.read_parquet(
    CLEANED / "cleaned_orders.parquet"
)

experiment = pd.read_csv(
    CLEANED / "experiment_assignment.csv"
)

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

launch = pd.Timestamp("2026-09-28")

end = pd.Timestamp("2026-11-23")

night = orders[
    (orders["created_at_ist"] >= launch) &
    (orders["created_at_ist"] < end) &
    (orders["created_at_ist"].dt.hour.between(0, 3))
].copy()

night["launch_week"] = (
    (night["created_at_ist"].dt.normalize() - launch)
    .dt.days // 7 + 1
)

night = night.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Encode customer identifiers locally.
# These are pseudonymous, not anonymous.

night["customer_key"] = pd.factorize(
    night["customer_id"]
)[0]

activity = night.groupby([
    "customer_key",
    "city",
    "launch_week",
    "experiment_group"
]).size().reset_index(
    name="night_orders"
)

assert activity["night_orders"].sum() == 29343

customer_counts = activity.groupby(
    "customer_key"
)["night_orders"].sum()

assert len(customer_counts) == 8968

assert (customer_counts >= 2).sum() == 7687

activity.to_parquet(
    OUTPUT / "customer_activity.local.parquet",
    index=False
)

print("Customer activity preparation completed.")

print("Night orders:", activity["night_orders"].sum())

print("Night customers:", len(customer_counts))

print("Repeat customers:", (customer_counts >= 2).sum())
