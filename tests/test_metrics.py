from pathlib import Path
import pandas as pd
import numpy as np
import pytest
from src.chat import reply
from src.engagement import distribution

base = Path("data/dashboard")
data = pd.read_parquet(base / "dashboard_orders.parquet")
counts = pd.read_parquet(base / "frequencies.parquet")


def test_costs():
    schedule = pd.read_parquet(base / "store_nights.parquet")
    assert len(schedule) == 896 and schedule.fixed_cost.sum() == 2060800
    assert (
        schedule.night_orders > 0
    ).all()  # v1.1, revisit chat allocation if data changes
    assert data.orders.sum() == 173726
    assert abs(data.fixed_cost.sum() - 2060800) < 0.01
    assert (
        abs(data[data.hour_band == "Night"].contribution_margin.sum() + 631513.4296)
        < 0.01
    )
    assert np.allclose(
        data.contribution_margin,
        0.22 * (data.gmv - data.discounts)
        + data.delivery_fees
        - data.rider_cost
        - data.packaging_cost
        - data.fixed_cost,
    )


@pytest.mark.parametrize(
    "question,expected",
    [
        ("Night orders", 29343),
        ("Night margin per order by city", -21.52),
        ("Night GMV for free delivery", 7491593.21),
        ("Day AOV", 575.30),
        ("Night margin per order in Hyderabad", -52.14),
        ("Night repeat rate", 85.72),
        ("Day on time rate", 66.58),
        ("Night refund rate", 2.72),
        ("Net GMV Mumbai", 29164027.49),
        ("control night orders", 13589),
        ("Week 1 night orders", 3946),
    ],
)
def test_question(question, expected):
    v = reply(question)["value"]
    assert (
        float(v.replace(",", "").replace("₹", "").replace("%", "").replace("−", "-"))
        == expected
    )


def test_reject():
    for q in [
        "delete orders",
        "orders Delhi",
        "night orders week 9",
        "orders by product",
    ]:
        assert "error" in reply(q)


@pytest.mark.skipif(
    not Path("data/cleaned/cleaned_orders.parquet").exists(),
    reason="Private data required",
)
def test_independent():
    from src.bonus import load

    orders, people = load()
    assert len(orders) == 316981 and orders.order_id.is_unique
    for band in ["Night", "Day", "All Hours"]:
        for weeks in [[1, 3, 8], [3], list(range(1, 9))]:
            for cities, groups in [
                (["Mumbai"], ["control"]),
                (list(data.city.unique()), list(data.experiment_group.unique())),
            ]:
                f = dict(cities=cities, groups=groups, weeks=weeks, hour_band=band)
                part = orders[
                    orders.week.isin(weeks)
                    & orders.city.isin(cities)
                    & orders.experiment_group.isin(groups)
                ]
                if band != "All Hours":
                    part = part[part.hour_band == band]
                x = part.groupby("customer_id").size().clip(upper=6)
                assert np.array_equal(
                    distribution(counts, f), np.bincount(x, minlength=7)[1:]
                )


@pytest.mark.skipif(
    not Path("data/raw/orders.csv").exists(), reason="Private data required"
)
def test_sql():
    import duckdb

    queries = (
        pd.read_csv("reports/Answer_Table.csv")
        .groupby("Question", sort=False)
        .SQL_Query.first()
    )
    assert len(queries) == 12
    with duckdb.connect() as con:
        con.execute(Path("sql/business_questions.sql").read_text()).fetchall()
        for key, query in queries.items():
            actual = con.sql(query).df()
            expected = pd.read_csv(f"data/processed/sql_{key.lower()}_result.csv")
            pd.testing.assert_frame_equal(
                actual, expected, check_dtype=False, atol=1e-6, rtol=0
            )
