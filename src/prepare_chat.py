"""Generate aggregate-only evidence. Requires the original cleaned data."""

from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "data/cleaned"
out = ROOT / "data/dashboard"


def build():
    d = pd.read_parquet(src / "cleaned_orders.parquet")
    d = d.merge(
        pd.read_csv(src / "experiment_assignment.csv"), on="customer_id", validate="m:1"
    )
    d = d.merge(pd.read_csv(src / "cost_rider_by_hour.csv"), on="hour", validate="m:1")
    costs = json.loads((src / "cost_sheet.json").read_text())
    assert len(d) == d.order_id.nunique() == 316981
    d["date"] = d.created_at_ist.dt.normalize()
    d["week"] = (d.date - pd.Timestamp("2026-09-28")).dt.days // 7 + 1
    d["code"] = d.promo_code.fillna("No code")
    d["on_time"] = d.delivered_minutes <= d.promised_minutes
    d["refunded"] = d.refund_amount > 0
    d["delay"] = (d.delivered_minutes - d.promised_minutes).clip(lower=0)
    d["revenue"] = (
        costs["gross_margin_on_goods"] * (d.gmv - d.discount) + d.delivery_fee
    )
    d["packaging"] = costs["packaging_cost_per_order"]
    d["fixed"] = 0.0
    night = d[d.hour_band == "Night"]
    counts = night.groupby(["store_id", "date"]).order_id.transform("size")
    d.loc[night.index, "fixed"] = (
        costs["night_store_cost_per_store_per_night_inr"] / counts
    )
    assert (
        abs(d.fixed.sum() - 2060800) < 0.01
    )  # For v1.1 every scheduled store-night had orders
    keys = [
        "city",
        "store_id",
        "date",
        "week",
        "hour",
        "hour_band",
        "experiment_group",
        "code",
    ]
    a = (
        d.groupby(keys, observed=True)
        .agg(
            orders=("order_id", "size"),
            gmv=("gmv", "sum"),
            refunds=("refund_amount", "sum"),
            refunded=("refunded", "sum"),
            discount=("discount", "sum"),
            fees=("delivery_fee", "sum"),
            revenue=("revenue", "sum"),
            rider=("rider_cost_per_order", "sum"),
            packaging=("packaging", "sum"),
            fixed=("fixed", "sum"),
            ontime=("on_time", "sum"),
            minutes=("delivered_minutes", "sum"),
            promised=("promised_minutes", "sum"),
            delay=("delay", "sum"),
        )
        .reset_index()
    )
    assert a.orders.sum() == len(d)
    a.to_parquet(out / "chat_metrics.parquet", index=False, compression="zstd")
    counts = {}
    for name in ["customers", "riders", "stores"]:
        table = pd.read_csv(src / f"{name}.csv")
        counts[name] = table.groupby("city").size()
    counts["night_stores"] = table[table.night_enabled].groupby("city").size()
    pd.DataFrame(counts).to_csv(out / "network.csv")
    questions = (ROOT / "data/raw/questions.md").read_text().splitlines()
    titles = [
        line.split(". ", 1)[1].replace("**", "")
        for line in questions
        if line[:1].isdigit()
    ]
    assert len(titles) == 12
    (out / "questions.json").write_text(json.dumps(titles, indent=2), encoding="utf8")


if __name__ == "__main__":
    build()
